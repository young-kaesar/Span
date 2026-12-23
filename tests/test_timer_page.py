import pytest
from PyQt6.QtCore import QTime
from tests.conftest import set_timer_fields, get_timer_fields, press_start_btn, press_cancel_btn, tick


@pytest.mark.parametrize(
    "h, m, s",
    [
        pytest.param("", "", "", id="all_empty"),
        pytest.param("00", "", "", id="hours_zeros_others_empty"),
        pytest.param("", "0", "", id="minutes_zero_others_empty"),
        pytest.param("00", "00", "00", id="all_zeros"),
    ]
)
def test_zero_or_empty_fails_to_start(qtbot, base, h, m, s):
    set_timer_fields(base, h, m, s)
    press_start_btn(qtbot, base)
    assert not base.timer_page.timer.isActive()


def test_start_with_no_time_turns_digits_red_for_a_moment(qtbot, base):
    page = base.timer_page
    page.empty_warning.setInterval(10)
    press_start_btn(qtbot, base)
    assert all(field.warning and field.isReadOnly() for field in page.digits_fields)

    qtbot.waitUntil(lambda: not page.seconds_field.warning)
    assert not any(field.isReadOnly() for field in page.digits_fields)


def test_preset_started_during_the_red_warning_keeps_fields_read_only(qtbot, base):
    page = base.timer_page
    page.empty_warning.setInterval(10)
    press_start_btn(qtbot, base)
    page.start_from_preset("00:30:00")

    qtbot.waitUntil(lambda: not page.seconds_field.warning)
    assert all(field.isReadOnly() for field in page.digits_fields)


def test_cancel_button_is_switches_on_off_dynamically(base):
    assert not base.timer_page.cancel_btn.isEnabled()
    set_timer_fields(base, s="03")
    assert base.timer_page.cancel_btn.isEnabled()
    set_timer_fields(base) #* All fields empty
    assert not base.timer_page.cancel_btn.isEnabled()


@pytest.mark.parametrize(
    "start, expected",
    [
        pytest.param(("01", "00", "00"), ("00", "59", "59"), id="1h_to_59min59sec"),
        pytest.param(("00", "01", "00"), ("00", "00", "59"), id="1min_to_59sec"),
        pytest.param(("10", "00", "00"), ("09", "59", "59"), id="10h_to_9h59min59sec"),        
    ]
)
def test_tick(qtbot, base, start, expected):
    set_timer_fields(base, *start)
    press_start_btn(qtbot, base)
    #* Updates the digits fields using the real app's method
    base.timer_page.update_display_time()
    assert get_timer_fields(base) == expected



@pytest.mark.parametrize(
    "start, expected",
    [
        pytest.param(("3", "", ""), QTime(3, 0, 0), id="3h"),
        pytest.param(("", "5", ""), QTime(0, 5, 0), id="5min"),
        pytest.param(("", "", "45"), QTime(0, 0, 45), id="45sec"),
        pytest.param(("23", "59", "59"), QTime(23, 59, 59), id="23h59min59sec"),
    ]
)
def test_digit_field_txt_turns_to_real_clock(qtbot, base, start, expected):
    set_timer_fields(base, *start)
    press_start_btn(qtbot, base)
    assert base.timer_page.time == expected



def test_finishes_exactly_at_zero(qtbot, base):
    set_timer_fields(base, s="02")
    press_start_btn(qtbot, base)
    tick(base) # 00:00:01
    assert base.timer_page.timer.isActive()
    tick(base) # 00:00:00
    assert not base.timer_page.timer.isActive()
    assert not base.timer_page.time.isValid()
    assert get_timer_fields(base) == ("", "", "")
    assert not base.timer_page.cancel_btn.isEnabled()
    assert not any(field.isReadOnly() for field in base.timer_page.digits_fields)



def test_pause_keeps_time_and_resume_continues(qtbot, base):
    set_timer_fields(base, s="10")
    press_start_btn(qtbot, base)
    tick(base) # 00:00:09
    press_start_btn(qtbot, base) #* Pause
    assert not base.timer_page.timer.isActive()
    assert get_timer_fields(base) == ("00", "00", "09")
    press_start_btn(qtbot, base) #* Resume
    assert base.timer_page.timer.isActive()
    tick(base)
    assert get_timer_fields(base) == ("00", "00", "08")



def test_timeout_signal_drives_the_display(qtbot, base):
    assert base.timer_page.timer.interval() == 1000
    base.timer_page.resume_ms = 1 #* The first tick comes right away
    set_timer_fields(base, s="05")
    press_start_btn(qtbot, base)
    qtbot.waitUntil(lambda: base.timer_page.seconds_field.text() == "04", timeout=1000)
    assert base.timer_page.timer.interval() == 1000



#* Bluetooth headphones would otherwise miss the start of the notification's sound, or all of it
def test_output_is_woken_up_right_before_the_warning(qtbot, base, monkeypatch):
    page = base.timer_page
    page.warning_bfr_end = 5
    calls = []
    monkeypatch.setattr(page.notif_sound, "wake_output", lambda: calls.append("wake"))
    monkeypatch.setattr(page, "play_warning_notif", lambda: calls.append("warning"))

    set_timer_fields(base, m="05", s="05")
    press_start_btn(qtbot, base)
    tick(base, 7)
    assert calls == ["wake", "wake", "wake", "warning"]


def test_cancel_button_clears_all(qtbot, base):
    set_timer_fields(base, s="10")
    press_start_btn(qtbot, base)
    assert base.timer_page.timer.isActive()
    press_cancel_btn(qtbot, base)
    assert not base.timer_page.timer.isActive()
    assert base.timer_page.time == QTime()
    assert base.timer_page.resume_ms == 1000
    assert base.timer_page.timer.interval() == 1000
    assert not base.timer_page.cancel_btn.isEnabled()