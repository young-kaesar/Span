import pytest
from PyQt6.QtGui import QValidator
from PyQt6.QtCore import QTime
from tests.conftest import set_fields, get_fields, press_start, press_cancel, tick


@pytest.mark.parametrize(
    "h, m, s",
    [
        pytest.param("", "", "", id="all_empty"),
        pytest.param("00", "", "", id="hours_zeros_others_empty"),
        pytest.param("", "0", "", id="minutes_zero_others_empty"),
        pytest.param("00", "00", "00", id="all_zeros"),
    ]
)
def test_zero_or_empty_fails_to_start(qtbot, window, h, m, s):
    set_fields(window, h, m, s)
    press_start(qtbot, window)
    assert not window.timer.isActive()


def test_cancel_button_is_switches_on_off_dynamically(window):
    assert not window.cancel_btn.isEnabled()
    set_fields(window, s="03")
    assert window.cancel_btn.isEnabled()
    set_fields(window) #* All fields empty
    assert not window.cancel_btn.isEnabled()


@pytest.mark.parametrize(
    "txt_input, state",
    [
        pytest.param("3", QValidator.State.Acceptable, id="3_valid"),
        pytest.param("23", QValidator.State.Acceptable, id="23_valid"),
        pytest.param("24", QValidator.State.Invalid, id="24_invalid"),
        pytest.param("a", QValidator.State.Invalid, id="not_number_invalid"),
    ]
)
def test_hours_validator(window, txt_input, state):
    #* .validate() returns a tuple in which the state is the first item
    assert window.hours_field.validator().validate(txt_input, len(txt_input))[0] == state



@pytest.mark.parametrize(
    "start, expected",
    [
        pytest.param(("01", "00", "00"), ("00", "59", "59"), id="1h_to_59min59sec"),
        pytest.param(("00", "01", "00"), ("00", "00", "59"), id="1min_to_59sec"),
        pytest.param(("10", "00", "00"), ("09", "59", "59"), id="10h_to_9h59min59sec"),        
    ]
)
def test_tick(qtbot, window, start, expected):
    set_fields(window, *start)
    press_start(qtbot, window)
    #* Updates the digits fields using the real app's method
    window.update_display_time()
    assert get_fields(window) == expected



@pytest.mark.parametrize(
    "start, expected",
    [
        pytest.param(("3", "", ""), QTime(3, 0, 0), id="3h"),
        pytest.param(("", "5", ""), QTime(0, 5, 0), id="5min"),
        pytest.param(("", "", "45"), QTime(0, 0, 45), id="45sec"),
        pytest.param(("23", "59", "59"), QTime(23, 59, 59), id="23h59min59sec"),
    ]
)
def test_digit_field_txt_turns_to_real_clock(qtbot, window, start, expected):
    set_fields(window, *start)
    press_start(qtbot, window)
    assert window.time == expected



def test_finishes_exactly_at_zero(qtbot, window):
    set_fields(window, s="02")
    press_start(qtbot, window)
    tick(window) # 00:00:01
    assert window.timer.isActive()
    tick(window) # 00:00:00
    assert not window.timer.isActive()
    assert not window.time.isValid()
    assert get_fields(window) == ("", "", "")
    assert not window.cancel_btn.isEnabled()
    assert not any(field.isReadOnly() for field in window.digits_fields)



def test_pause_keeps_time_and_resume_continues(qtbot, window):
    set_fields(window, s="10")
    press_start(qtbot, window)
    tick(window) # 00:00:09
    press_start(qtbot, window) #* Pause
    assert not window.timer.isActive()
    assert get_fields(window) == ("00", "00", "09")
    press_start(qtbot, window) #* Resume
    assert window.timer.isActive()
    tick(window)
    assert get_fields(window) == ("00", "00", "08")



def test_timeout_signal_drives_the_display(qtbot, window):
    assert window.timer.interval() == 1000
    set_fields(window, s="05")
    press_start(qtbot, window)
    #* waitUntil() returns as soon as the condition is true, while timeout is the max of time the test can go
    qtbot.waitUntil(lambda: window.seconds_field.text() == "04", timeout=2500)



def test_cancel_button_clears_all(qtbot, window):
    set_fields(window, s="10")
    press_start(qtbot, window)
    assert window.timer.isActive()
    press_cancel(qtbot, window)
    assert not window.timer.isActive()
    assert window.time == QTime()
    assert window.resume_ms == 1000
    assert window.timer.interval() == 1000
    assert not window.cancel_btn.isEnabled()