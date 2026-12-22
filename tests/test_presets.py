import pytest
from PyQt6.QtCore import QSettings, QTime, Qt
from PyQt6.QtWidgets import QApplication

from config import DEFAULT_PREFERENCES, PRESET_TIME_PATTERN
from main import Base
from tests.conftest import (
    press_preferences_close_btn, make_base, set_timer_fields, get_timer_fields, press_start_btn, turn_preset_switch_on
)


def commit_time(base, n: int, text: str) -> None:
    field = base.preferences_dialog.preset_time_fields[n]
    field.setText(text)
    field.committed.emit()


def click_preset_btn(base, n: int) -> None:
    base.timer_page.preset_buttons[n].click()


@pytest.mark.parametrize("n", (1, 2, 3))
def test_default_preset_times_are_valid(n):
    assert PRESET_TIME_PATTERN.fullmatch(DEFAULT_PREFERENCES[f"preset_time_0{n}"])


@pytest.mark.parametrize(
    "typed, saved",
    [
        ("02:30:00", "02:30:00"),
        ("00:00:90", "00:01:30"), #* Overflow allowed while typing gets normalized when saved
        ("00:90:00", "01:30:00"),
        ("00:00:00", "00:30:00"), #* When emptied, it goes back to the saved time (in this case the default)
    ]
)
def test_committing_a_preset_time(base, typed, saved):
    #* 1 = preset_time_01 which has a default time of 00:30:00
    commit_time(base, n=1, text=typed)
    assert base.prefs.get("preset_time_01") == saved
    assert base.preferences_dialog.preset_time_fields[1].text() == saved


def focus_preset_time_field(qtbot, base, n: int = 1, slot: int = 2):
    base.show()
    turn_preset_switch_on(base)
    dialog = base.preferences_dialog
    dialog.open()
    dialog.activateWindow()
    qtbot.waitUntil(dialog.isActiveWindow, timeout=1000)
    field = dialog.preset_time_fields[n]
    field.slots[slot].setFocus()
    qtbot.waitUntil(field.slots[slot].hasFocus, timeout=1000)
    return field


def type_keys(qtbot, keys) -> None:
    for key in keys:
        qtbot.keyClick(QApplication.focusWidget(), key)


def test_preset_time_digits_shift_in_like_the_timer_clock(qtbot, base):
    field = focus_preset_time_field(qtbot, base)
    for _ in range(4):
        qtbot.keyClick(field.slots[2], Qt.Key.Key_Backspace)
    assert field.text() == "00:00:00"

    type_keys(qtbot, "4500")
    assert field.text() == "00:45:00"
    assert [slot.text() for slot in field.slots] == ["", "45", "00"]


def test_preset_time_colons_cannot_be_erased(qtbot, base):
    #* Backspace slides digits back out instead of deleting characters
    field = focus_preset_time_field(qtbot, base)
    qtbot.keyClick(field.slots[2], Qt.Key.Key_Backspace)
    assert field.text() == "00:03:00"
    qtbot.keyClick(field.slots[2], Qt.Key.Key_Backspace)
    assert field.text() == "00:00:30"


def test_preset_time_arrows_move_between_slots(qtbot, base):
    field = focus_preset_time_field(qtbot, base)
    qtbot.keyClick(field.slots[2], Qt.Key.Key_Left)
    qtbot.waitUntil(field.slots[1].hasFocus, timeout=1000)
    qtbot.keyClick(field.slots[1], Qt.Key.Key_Left)
    qtbot.waitUntil(field.slots[0].hasFocus, timeout=1000)
    qtbot.keyClick(field.slots[0], "2")
    assert field.text() == "02:30:00"


def test_moving_between_slots_does_not_save_but_leaving_does(qtbot, base):
    field = focus_preset_time_field(qtbot, base)
    type_keys(qtbot, "1")
    qtbot.keyClick(field.slots[2], Qt.Key.Key_Left)
    qtbot.waitUntil(field.slots[1].hasFocus, timeout=1000)
    assert base.prefs.get("preset_time_01") == "00:30:00"

    base.preferences_dialog.preset_time_labels[1].setFocus()
    qtbot.waitUntil(lambda: not field.slots[1].hasFocus(), timeout=1000)
    assert base.prefs.get("preset_time_01") == "03:00:01"


def test_enter_saves_a_preset_time(qtbot, base):
    field = focus_preset_time_field(qtbot, base)
    type_keys(qtbot, "9")
    qtbot.keyClick(field.slots[2], Qt.Key.Key_Return)
    assert base.prefs.get("preset_time_01") == "03:00:09"
    assert not field.slots[2].hasFocus()


def test_a_digit_reaching_24h_is_refused(qtbot, base):
    field = focus_preset_time_field(qtbot, base)
    type_keys(qtbot, "90") #* 03:00:09, then 30:00:90 would be over 24h
    assert field.text() == "03:00:09"


def test_leaving_an_emptied_field_restores_the_saved_time(qtbot, base):
    field = focus_preset_time_field(qtbot, base)
    for _ in range(6):
        qtbot.keyClick(field.slots[2], Qt.Key.Key_Backspace)
    assert all(slot.text() == "" for slot in field.slots)

    field.slots[2].clearFocus()
    assert field.text() == "00:30:00"
    assert base.prefs.get("preset_time_01") == "00:30:00"


def test_read_only_preset_time_refuses_typing(qtbot, base):
    field = focus_preset_time_field(qtbot, base)
    base.preferences_dialog.show_presets_switch.setChecked(False)
    qtbot.keyClick(field.slots[2], "5")
    qtbot.keyClick(field.slots[2], Qt.Key.Key_Backspace)
    assert field.text() == "00:30:00"


def test_prefs_refuses_to_save_a_bad_time(base):
    for bad in ("abc", "99:99:99", "00:00:00", "3:30"):
        with pytest.raises(ValueError):
            base.prefs.set("preset_time_01", bad)


def test_edited_preset_updates_its_button_and_what_it_sends(qtbot, base):
    commit_time(base, n=1, text="05:15:00")
    label = base.preferences_dialog.preset_time_labels[1]
    label.setText("Lock in")
    label.editingFinished.emit()

    button = base.timer_page.preset_buttons[1]
    assert button.text() == "05:15:00\nLock in"
    button.click()
    assert get_timer_fields(base) == ("05", "15", "00")


def test_clicking_a_preset_btn_fills_the_timer_clock(base):
    commit_time(base, n=2, text="01:30:05")
    click_preset_btn(base, n=2)
    assert get_timer_fields(base) == ("01", "30", "05")
    assert base.timer_page.cancel_btn.isEnabled()


def test_a_preset_starts_timer_right_away(qtbot, base):
    click_preset_btn(base, n=3)
    assert base.timer_page.timer.isActive()


@pytest.mark.parametrize("pause", (False, True))
def test_clicking_a_preset_btn_during_countdown_changes_nothing(qtbot, base, pause):
    set_timer_fields(base, m="10")
    press_start_btn(qtbot, base)
    if pause:
        press_start_btn(qtbot, base)
    
    before = get_timer_fields(base)
    click_preset_btn(base, n=1)

    assert get_timer_fields(base) == before
    assert base.timer_page.time == QTime(0, 10, 0)


def test_a_corrupt_saved_preset_falls_back_to_the_default(qtbot, settings_path):
    raw_default = QSettings(settings_path, QSettings.Format.IniFormat)
    raw_default.setValue("preset_time_01", "abc")
    raw_default.setValue("preset_time_02", "99:99:99")
    raw_default.setValue("preset_time_03", "3:30")
    raw_default.sync()

    base = make_base(qtbot, settings_path)
    for n in (1, 2, 3):
        default = DEFAULT_PREFERENCES[f"preset_time_0{n}"]
        assert base.preferences_dialog.preset_time_fields[n].text() == default
        assert base.timer_page.preset_buttons[n].text().startswith(default)

    #* If by clicking on the preset button and the timer works, then it got
    #* corrected to the valid default value
    click_preset_btn(base, n=1)
    assert base.timer_page.timer.isActive()


def test_edited_preset_survive_a_restart(qtbot, settings_path):
    first = make_base(qtbot, settings_path)
    commit_time(base=first, n=3, text="04:45:00")
    first.settings.sync()

    #* Opening again using the same settings
    second = make_base(qtbot, settings_path)
    assert second.preferences_dialog.preset_time_fields[3].text() == "04:45:00"
    assert second.timer_page.preset_buttons[3].text().startswith("04:45:00")

def test_escape_in_a_preset_time_closes_the_dialog(qtbot, base):
    field = focus_preset_time_field(qtbot, base)
    qtbot.keyClick(field.slots[2], Qt.Key.Key_Escape)
    assert not base.preferences_dialog.isVisible()


def test_closing_the_dialog_saves_a_typed_preset_time(qtbot, base):
    field = focus_preset_time_field(qtbot, base)
    type_keys(qtbot, "5")
    press_preferences_close_btn(qtbot, base)
    assert base.prefs.get("preset_time_01") == "03:00:05"
