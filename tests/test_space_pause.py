from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget

from tests.conftest import set_timer_fields, press_start_btn, press_cancel_btn


def activate(qtbot, window):
    window.show()
    window.activateWindow()
    qtbot.waitUntil(window.isActiveWindow, timeout=1000)


def press_space(qtbot, base):
    #* Sent to the focused time field, where it goes through Qt's shortcut handling like a real key
    qtbot.keyClick(base.timer_page.seconds_field, Qt.Key.Key_Space)


def test_space_pauses_and_resumes(qtbot, base):
    activate(qtbot, base)
    set_timer_fields(base, s="30")
    press_start_btn(qtbot, base)
    assert base.timer_page.timer.isActive()

    press_space(qtbot, base)
    assert not base.timer_page.timer.isActive()
    assert base.timer_page.time.isValid() #* Paused, not cleared

    press_space(qtbot, base)
    assert base.timer_page.timer.isActive()


def test_space_does_nothing_without_a_countdown(qtbot, base):
    activate(qtbot, base)
    set_timer_fields(base, s="30") #* Typed but not started
    press_space(qtbot, base)
    assert not base.timer_page.timer.isActive()
    assert not base.timer_page.time.isValid()


def test_space_does_nothing_when_another_window_is_active(qtbot, base):
    activate(qtbot, base)
    set_timer_fields(base, s="30")
    press_start_btn(qtbot, base)

    other_window = QWidget()
    qtbot.addWidget(other_window)
    activate(qtbot, other_window)
    assert not base.isActiveWindow()

    press_space(qtbot, base)
    assert base.timer_page.timer.isActive()


def test_space_does_not_type_into_the_fields(qtbot, base):
    activate(qtbot, base)
    press_space(qtbot, base)
    assert base.timer_page.seconds_field.text() == ""


def test_clicking_buttons_leaves_focus_in_the_time_fields(qtbot, base):
    #* Otherwise Space would "click" the last clicked button instead of pausing
    activate(qtbot, base)
    set_timer_fields(base, s="30")
    press_start_btn(qtbot, base)
    press_cancel_btn(qtbot, base)
    assert any(field.hasFocus() for field in base.timer_page.digits_fields)
    for btn in (base.title_bar.preferences_btn, base.title_bar.minimize_btn, base.title_bar.maximize_btn, base.title_bar.close_btn,
                base.timer_page.start_and_pause_btn, base.timer_page.cancel_btn):
        assert btn.focusPolicy() == Qt.FocusPolicy.NoFocus
