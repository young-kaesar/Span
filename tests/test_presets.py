import pytest
from PyQt6.QtCore import QSettings, QTime, Qt
from PyQt6.QtGui import QValidator

from src import helpers
from src.config import DEFAULT_PREFERENCES, PRESET_TIME_PATTERN
from src.main import Base
from tests.conftest import (
    make_base, set_timer_fields, get_timer_fields, press_start_btn, turn_preset_switch_on
)


def commit_time(base, n: int, text: str) -> None:
    field = base.preferences_page.preset_time_fields[n]
    field.setText(text)
    field.editingFinished.emit()


def click_preset_btn(base, n: int) -> None:
    base.preferences_page.preset_buttons[n].click()


@pytest.mark.parametrize("n", (1, 2, 3))
def test_default_preset_times_are_valid(n):
    assert PRESET_TIME_PATTERN.fullmatch(DEFAULT_PREFERENCES[f"preset_time_0{n}"])


@pytest.mark.parametrize(
    "text, expected",
    [
        ("03:00:00", "03:00:00"),
        ("3", "03:00:00"),
        ("3:30", "03:30:00"),
        ("3:5:0", "03:05:00"),
        ("03", "03:00:00"),
        ("23:59:59", "23:59:59"),
        ("00:00:00", None),
        ("", None),
        (":", None),
        ("24:00:00", None),
        ("03:60:00", None),
        ("1:2:3:4", None),
        ("ab:cd", None),
        ("٣:٠٠", None),
    ]
)
def test_normalize_time(text, expected):
    assert helpers.normalize_time(text) == expected


@pytest.mark.parametrize(
    "typed, state",
    [
        ("03:30:00", QValidator.State.Acceptable),
        ("3:5:0", QValidator.State.Acceptable),
        ("03:", QValidator.State.Intermediate),
        ("24:00:00", QValidator.State.Invalid),
        ("03:60:00", QValidator.State.Invalid),
        ("03:30:000", QValidator.State.Invalid),
        ("ab", QValidator.State.Invalid),
    ]
)
def test_preset_time_validator(base, typed, state):
    field = base.preferences_page.preset_time_fields[1]
    assert field.validator().validate(typed, len(typed))[0] == state


@pytest.mark.parametrize(
    "typed, saved",
    [
        ("02:30:00", "02:30:00"),
        ("3", "03:00:00"),
        ("3:30", "03:30:00"),
        ("00:00:00", "00:30:00"), #* When rejected, fallbacks to default (in this case the first preset)
        ("", "00:30:00"),
    ]
)
def test_committing_a_preset_time(base, typed, saved):
    #* 1 = preset_time_01 which has a default time of 00:30:00
    commit_time(base, n=1, text=typed)
    assert base.prefs.get("preset_time_01") == saved
    assert base.preferences_page.preset_time_fields[1].text() == saved


def focus_preset_time_field(qtbot, base, n: int = 1):
    base.show()
    turn_preset_switch_on(base)
    base.show_preferences_page()
    base.activateWindow()
    qtbot.waitUntil(base.isActiveWindow, timeout=1000)
    field = base.preferences_page.preset_time_fields[n]
    field.setFocus()
    qtbot.waitUntil(field.hasFocus, timeout=1000)
    return field


@pytest.mark.parametrize(
    "typed, saved",
    [
        ("02:15", "02:15:00"),
        ("02:", "02:00:00"),
        ("2", "02:00:00"),
    ]
)
def test_leaving_a_typed_field_completes_it(qtbot, base, typed, saved):
    field = focus_preset_time_field(qtbot, base)
    field.selectAll()
    qtbot.keyClicks(field, typed)
    field.clearFocus()
    assert base.prefs.get("preset_time_01") == saved
    assert field.text() == saved


def test_leaving_an_emptied_field_restores_the_restores_the_saved_time(qtbot, base):
    field = focus_preset_time_field(qtbot, base)
    field.selectAll()
    qtbot.keyClick(field, Qt.Key.Key_Backspace)

    assert field.text() == ""
    field.clearFocus()
    assert field.text() == "00:30:00"
    assert base.prefs.get("preset_time_01") == "00:30:00"


def test_prefs_refuses_to_save_a_bad_time(base):
    for bad in ("abc", "99:99:99", "00:00:00", "3:30"):
        with pytest.raises(ValueError):
            base.prefs.set("preset_time_01", bad)


def test_edited_preset_updates_its_button_and_what_it_sends(qtbot, base):
    commit_time(base, n=1, text="05:15:00")
    label = base.preferences_page.preset_time_labels[1]
    label.setText("Lock in")
    label.editingFinished.emit()

    button = base.preferences_page.preset_buttons[1]
    assert button.text() == "05:15:00\nLock in"
    with qtbot.waitSignal(base.preferences_page.pref_btn_signal, timeout=100) as blocker:
        button.click()
    assert blocker.args == ["05:15:00"]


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
        assert base.preferences_page.preset_time_fields[n].text() == default
        assert base.preferences_page.preset_buttons[n].text().startswith(default)

    #* If by clicking on the preset button and the timer works, then it got
    #* corrected to the valid default value
    click_preset_btn(base, n=1)
    assert base.timer_page.timer.isActive()


def test_edited_preset_survive_a_restart(qtbot, settings_path):
    first = make_base(qtbot, settings_path)
    commit_time(base=first, n=3, text="4:45")
    first.settings.sync()

    #* Opening again using the same settings
    second = make_base(qtbot, settings_path)
    assert second.preferences_page.preset_time_fields[3].text() == "04:45:00"
    assert second.preferences_page.preset_buttons[3].text().startswith("04:45:00")