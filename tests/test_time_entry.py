import pytest
from PyQt6.QtCore import Qt, QTime
from PyQt6.QtGui import QColor, QPalette

from style import PLACEHOLDER_COLOR
from time_entry import shift_in, shift_out, to_digits, to_texts, total_seconds
from tests.conftest import get_timer_fields, set_timer_fields, press_start_btn, turn_preset_switch_on

SECONDS, MINUTES, HOURS = 2, 1, 0

#> ――――――――――――――― Digit math ―――――――――――――――

def type_digits(digits: str, typed: str, slot: int = SECONDS) -> str:
    for char in typed:
        digits = shift_in(digits, slot, char) or digits
    return digits


@pytest.mark.parametrize(
    "typed, expected",
    [
        pytest.param("3", "000003", id="3s"),
        pytest.param("30", "000030", id="30s"),
        pytest.param("300", "000300", id="3min"),
        pytest.param("3000", "003000", id="30min"),
        pytest.param("30000", "030000", id="3h"),
        pytest.param("300000", "030000", id="stops_at_3h_since_30h_is_over_24h"),
        pytest.param("235959", "235959", id="23h59min59sec_is_the_max"),
        pytest.param("900", "000900", id="9min_passes_through_90sec"),
    ]
)
def test_typing_shifts_digits_in_from_the_right(typed, expected):
    assert type_digits("000000", typed) == expected


def test_digit_that_would_reach_24h_is_refused():
    assert shift_in("024000", SECONDS, "0") is None #* would be 24:00:00
    assert shift_in("023599", SECONDS, "9") is None #* 23:59:99 overflows to 24:00:39
    assert shift_in("123456", SECONDS, "7") is None #* a non-zero digit would fall off


def test_typing_in_minutes_leaves_seconds_alone():
    assert type_digits("000030", "45", slot=MINUTES) == "004530"


def test_backspace_slides_digits_back_out():
    assert shift_out("030000", SECONDS) == "003000"
    assert shift_out("004530", MINUTES) == "000430"


def test_leading_zero_slots_are_left_empty_for_the_placeholder():
    assert to_texts("000030") == ["", "", "30"]
    assert to_texts("000300") == ["", "03", "00"]
    assert to_texts("000000") == ["", "", ""]
    assert to_digits(["", "5", "30"]) == "000530"
    assert total_seconds("010203") == 3723

#> ――――――――――――――― Keyboard on the real fields ―――――――――――――――

def type_keys(qtbot, field, text: str) -> None:
    for char in text:
        qtbot.keyClick(field, char)


def focus(qtbot, base, field):
    base.show()
    base.activateWindow()
    qtbot.waitUntil(base.isActiveWindow, timeout=1000)
    field.setFocus()
    qtbot.waitUntil(field.hasFocus, timeout=1000)


def test_typing_on_the_clock_works_like_google_timer(qtbot, base):
    seconds = base.timer_page.seconds_field
    type_keys(qtbot, seconds, "3")
    assert get_timer_fields(base) == ("", "", "03")
    type_keys(qtbot, seconds, "0")
    assert get_timer_fields(base) == ("", "", "30")
    type_keys(qtbot, seconds, "000")
    assert get_timer_fields(base) == ("03", "00", "00")
    type_keys(qtbot, seconds, "0") #* 30h is refused
    assert get_timer_fields(base) == ("03", "00", "00")


def test_backspace_on_the_clock(qtbot, base):
    seconds = base.timer_page.seconds_field
    type_keys(qtbot, seconds, "300")
    qtbot.keyClick(seconds, Qt.Key.Key_Backspace)
    assert get_timer_fields(base) == ("", "", "30")
    qtbot.keyClick(seconds, Qt.Key.Key_Backspace)
    qtbot.keyClick(seconds, Qt.Key.Key_Backspace)
    assert get_timer_fields(base) == ("", "", "")
    assert not base.timer_page.cancel_btn.isEnabled()


def test_non_digit_keys_are_ignored(qtbot, base):
    seconds = base.timer_page.seconds_field
    type_keys(qtbot, seconds, "a:-")
    qtbot.keyClick(seconds, Qt.Key.Key_Space)
    assert get_timer_fields(base) == ("", "", "")


def test_seconds_has_focus_by_default(qtbot, base):
    base.show()
    base.activateWindow()
    qtbot.waitUntil(base.isActiveWindow, timeout=1000)
    assert base.timer_page.seconds_field.hasFocus()


def test_arrow_keys_move_between_slots(qtbot, base):
    page = base.timer_page
    focus(qtbot, base, page.seconds_field)
    qtbot.keyClick(page.seconds_field, Qt.Key.Key_Left)
    assert page.minutes_field.hasFocus()
    qtbot.keyClick(page.minutes_field, Qt.Key.Key_Left)
    assert page.hours_field.hasFocus()
    qtbot.keyClick(page.hours_field, Qt.Key.Key_Left) #* Already at the first slot
    assert page.hours_field.hasFocus()
    qtbot.keyClick(page.hours_field, Qt.Key.Key_Right)
    qtbot.keyClick(page.minutes_field, Qt.Key.Key_Right)
    assert page.seconds_field.hasFocus()


def test_typing_after_moving_to_minutes(qtbot, base):
    page = base.timer_page
    type_keys(qtbot, page.seconds_field, "30")
    type_keys(qtbot, page.minutes_field, "45")
    assert get_timer_fields(base) == ("", "45", "30")


def test_overflowing_seconds_are_normalized_on_start(qtbot, base):
    type_keys(qtbot, base.timer_page.seconds_field, "90")
    press_start_btn(qtbot, base)
    assert base.timer_page.time == QTime(0, 1, 30)
    assert get_timer_fields(base) == ("00", "01", "30")


def test_typing_is_ignored_while_counting_down(qtbot, base):
    set_timer_fields(base, s="10")
    press_start_btn(qtbot, base)
    type_keys(qtbot, base.timer_page.seconds_field, "5")
    qtbot.keyClick(base.timer_page.seconds_field, Qt.Key.Key_Backspace)
    assert get_timer_fields(base) == ("00", "00", "10")


def test_24h_or_more_set_directly_fails_to_start(qtbot, base):
    set_timer_fields(base, h="24")
    press_start_btn(qtbot, base)
    assert not base.timer_page.timer.isActive()


@pytest.mark.parametrize("key", [Qt.Key.Key_Return, Qt.Key.Key_Enter], ids=["return", "numpad_enter"])
def test_enter_starts_the_timer(qtbot, base, key):
    seconds = base.timer_page.seconds_field
    type_keys(qtbot, seconds, "130")
    qtbot.keyClick(seconds, key)
    assert base.timer_page.timer.isActive()
    assert base.timer_page.time == QTime(0, 1, 30)


def test_enter_on_empty_fields_does_not_start(qtbot, base):
    qtbot.keyClick(base.timer_page.seconds_field, Qt.Key.Key_Return)
    assert not base.timer_page.timer.isActive()


def test_enter_never_pauses_but_resumes(qtbot, base):
    seconds = base.timer_page.seconds_field
    type_keys(qtbot, seconds, "10")
    qtbot.keyClick(seconds, Qt.Key.Key_Return)
    qtbot.keyClick(seconds, Qt.Key.Key_Return) #* Running: Enter again does nothing
    assert base.timer_page.timer.isActive()

    press_start_btn(qtbot, base) #* Pause with the button
    qtbot.keyClick(seconds, Qt.Key.Key_Return)
    assert base.timer_page.timer.isActive()


#> ――――――――――――――― Drawing of empty slots ―――――――――――――――

def ink_bounds(widget) -> tuple[int, int, int, int]:
    """Left, top, right, bottom of everything drawn that isn't the background"""
    image = widget.grab().toImage()
    background = image.pixel(0, 0)
    xs, ys = [], []
    for y in range(image.height()):
        for x in range(image.width()):
            if image.pixel(x, y) != background:
                xs.append(x)
                ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


@pytest.mark.parametrize("slot_of", (
    lambda base: base.timer_page.minutes_field,
    lambda base: base.preferences_dialog.preset_time_fields[1].slots[1],
))
def test_an_empty_slot_draws_its_00_where_real_digits_go(base, slot_of):
    #* So the gaps around the colons don't change with a slot being empty or not
    slot = slot_of(base)
    slot.setText("")
    empty = ink_bounds(slot)
    slot.setText("00")
    assert ink_bounds(slot) == empty


def test_preset_times_show_no_gray_00_while_presets_are_off(base):
    field = base.preferences_dialog.preset_time_fields[1]
    text_color = field.slots[0].palette().color(QPalette.ColorRole.Text)
    #* Off by default: the whole row is dimmed, so the empty hours look like the digits beside them
    assert field.slots[0].empty_color == text_color
    turn_preset_switch_on(base)
    assert field.slots[0].empty_color == QColor(PLACEHOLDER_COLOR)
