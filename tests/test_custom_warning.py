import pytest
from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QWheelEvent
from PyQt6.QtWidgets import QApplication

from config import CUSTOM_WARNING
from tests.conftest import set_timer_fields, press_start_btn, tick


def pick(base, label):
    combo = base.preferences_dialog.warning_bfr_end
    combo.setCurrentIndex(combo.findText(label))
    combo.activated.emit(combo.currentIndex())


def is_active(base) -> bool:
    dialog = base.preferences_dialog
    active = not dialog.custom_warning_dim.isEnabled()
    assert dialog.custom_warning_box.isHidden() == dialog.custom_warning_unit.isHidden() == (not active)
    return active


def scroll(widget, notches) -> None:
    pos = QPointF(widget.rect().center())
    QApplication.sendEvent(widget, QWheelEvent(
        pos, widget.mapToGlobal(pos), QPoint(), QPoint(0, 120 * notches), Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))


def test_custom_time_only_appears_while_custom_is_picked(base):
    box = base.preferences_dialog.custom_warning_box
    assert not is_active(base)
    pick(base, "Custom")
    assert is_active(base)
    #* A real value from the start
    assert box.text() == "1"
    assert base.timer_page.warning_bfr_end == 1

    base.prefs.set("custom_warning_min", 45)
    pick(base, "5 min")
    assert not is_active(base)
    assert base.timer_page.warning_bfr_end == 5
    #* Its value is kept for next time
    pick(base, "Custom")
    assert box.text() == "45"

    base.prefs.reset_all_preferences()
    assert not is_active(base)
    assert box.text() == "1"


@pytest.mark.parametrize("typed, text, minutes", [
    ("", "1", 1), #* Left empty, it goes back to the minimum
    ("0", "1", 1),
    ("05", "5", 5),
    ("1439", "1439", 1439),
    ("1440", "144", 144), #* 24h: the last digit is refused
])
def test_custom_time_goes_from_1_minute_to_under_24h(qtbot, base, typed, text, minutes):
    base.prefs.set("custom_warning_min", 7)
    pick(base, "Custom")
    box = base.preferences_dialog.custom_warning_box
    box.lineEdit().selectAll()
    qtbot.keyClick(box, Qt.Key.Key_Backspace)
    qtbot.keyClicks(box, typed)
    qtbot.keyClick(box, Qt.Key.Key_Return)
    assert box.text() == text
    assert base.timer_page.warning_bfr_end == minutes


def test_arrows_and_scrolling_step_within_the_limits(qtbot, base):
    pick(base, "Custom")
    box = base.preferences_dialog.custom_warning_box
    seen = []
    for step in (lambda: scroll(box, 1), box.stepUp, lambda: scroll(box, -1), lambda: scroll(box, -1)):
        step()
        seen.append(base.timer_page.warning_bfr_end)
    assert seen == [2, 3, 2, 1]
    scroll(box, -1)
    assert box.text() == "1"

    box.lineEdit().selectAll()
    qtbot.keyClicks(box, "1438") #* Not saved yet, but it's where the arrows continue from
    scroll(box, 5)
    assert base.prefs.get("custom_warning_min") == 1439


def test_warns_at_the_custom_time(qtbot, base, monkeypatch):
    base.prefs.set("custom_warning_min", 1)
    base.prefs.set("warning_bfr_end", CUSTOM_WARNING)
    warned_at = []
    page = base.timer_page
    monkeypatch.setattr(page, "play_warning_notif", lambda: warned_at.append(page.time.toString()))
    monkeypatch.setattr(page.notif_sound, "wake_output", lambda: None)

    set_timer_fields(base, m="01", s="02")
    press_start_btn(qtbot, base)
    tick(base, 4)
    assert warned_at == ["00:01:00"]


#* The dialog would otherwise click its first button, opening the alarm sounds
def test_enter_in_a_field_only_saves_it(qtbot, base):
    dialog = base.preferences_dialog
    clicks = []
    dialog.change_alarm_btn.clicked.disconnect()
    dialog.change_alarm_btn.clicked.connect(lambda: clicks.append("alarm"))
    dialog.show()
    pick(base, "Custom")
    for field in (dialog.custom_warning_box, dialog.preset_time_labels[1]):
        field.setFocus()
        qtbot.keyClick(field, Qt.Key.Key_Return)
    assert clicks == [] and dialog.isVisible()
    #* Takes the focus off the field now: the next test's window would do it once this one is half gone, and crash
    dialog.close()


@pytest.mark.parametrize("finish", ["enter", "click away", "close"])
def test_finishing_the_number_ends_its_focus(qtbot, base, finish):
    dialog = base.preferences_dialog
    box = dialog.custom_warning_box
    pick(base, "Custom")
    dialog.show()
    dialog.activateWindow()
    box.setFocus()
    qtbot.waitUntil(box.hasFocus)
    box.lineEdit().selectAll()
    qtbot.keyClicks(box, "25")

    if finish == "enter":
        qtbot.keyClick(box, Qt.Key.Key_Return)
    elif finish == "click away":
        #* On an empty spot, which doesn't take the focus by itself
        qtbot.mouseClick(dialog, Qt.MouseButton.LeftButton, pos=QPoint(5, dialog.height() // 2))
    else:
        dialog.close()
    assert not box.hasFocus()
    assert base.prefs.get("custom_warning_min") == 25

    dialog.close()
    dialog.show()
    dialog.activateWindow()
    qtbot.waitUntil(dialog.isActiveWindow)
    assert not box.hasFocus()
    assert not box.lineEdit().hasSelectedText()
    dialog.close()


@pytest.mark.parametrize("before", [7, 1])
def test_erased_number_becomes_1_once_the_focus_leaves(qtbot, base, before):
    base.prefs.set("custom_warning_min", before)
    dialog = base.preferences_dialog
    box = dialog.custom_warning_box
    pick(base, "Custom")
    dialog.show()
    dialog.activateWindow()
    box.setFocus()
    qtbot.waitUntil(box.hasFocus)
    box.lineEdit().selectAll()
    qtbot.keyClick(box, Qt.Key.Key_Backspace)
    assert box.text() == ""

    box.clearFocus()
    assert box.text() == "1"
    assert base.prefs.get("custom_warning_min") == 1
    dialog.close()


def test_first_click_selects_the_number_and_the_next_places_the_cursor(qtbot, base):
    dialog = base.preferences_dialog
    box = dialog.custom_warning_box
    pick(base, "Custom")
    dialog.show()
    dialog.activateWindow()
    qtbot.waitUntil(dialog.isActiveWindow)
    if dialog.focusWidget():
        dialog.focusWidget().clearFocus()

    qtbot.mouseClick(box.lineEdit(), Qt.MouseButton.LeftButton)
    qtbot.keyClicks(box, "25")
    assert box.text() == "25"
    box.selectAll()
    qtbot.mouseClick(box.lineEdit(), Qt.MouseButton.LeftButton)
    assert not box.lineEdit().hasSelectedText()
    dialog.close()
