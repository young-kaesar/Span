from unittest.mock import Mock

from PyQt6.QtCore import QEvent
from PyQt6.QtWidgets import QApplication

from tests.conftest import make_base


def test_switch_shows_and_hides_it_between_minimize_and_close(qtbot, base, settings_path):
    bar = base.title_bar
    base.show()
    #* Off by default
    assert not bar.maximize_btn.isVisible()

    base.preferences_dialog.show_maximize_btn_switch.setChecked(True)
    base.layout().activate()
    bar.layout().activate()
    assert bar.maximize_btn.isVisible()
    assert bar.minimize_btn.x() < bar.maximize_btn.x() < bar.close_btn.x()

    #* Remembered on the next launch
    assert not make_base(qtbot, settings_path).title_bar.maximize_btn.isHidden()

    base.preferences_dialog.show_maximize_btn_switch.setChecked(False)
    assert not bar.maximize_btn.isVisible()


def test_clicking_it_maximizes_then_restores(qtbot, base):
    base.show()
    qtbot.waitExposed(base)
    base.title_bar.maximize_btn.click()
    qtbot.waitUntil(base.isMaximized, timeout=2000)
    base.title_bar.maximize_btn.click()
    qtbot.waitUntil(lambda: not base.isMaximized(), timeout=2000)


def test_alarm_page_hides_it_with_the_other_buttons(base):
    base.prefs.set("show_maximize_btn", True)
    base.show_alarm_page()
    assert base.title_bar.maximize_btn.isHidden()
    #* Preferences can still be open on top when the alarm rings
    base.prefs.set("show_maximize_btn", False)
    base.prefs.set("show_maximize_btn", True)
    assert base.title_bar.maximize_btn.isHidden()
    base.stop_timer_alarm()
    assert not base.title_bar.maximize_btn.isHidden()


def test_switching_it_off_restores_a_maximized_window(qtbot, base):
    switch = base.preferences_dialog.show_maximize_btn_switch
    switch.setChecked(True)
    base.show()
    qtbot.waitExposed(base)
    base.title_bar.maximize_btn.click()
    qtbot.waitUntil(base.isMaximized, timeout=2000)
    switch.setChecked(False)
    qtbot.waitUntil(lambda: not base.isMaximized(), timeout=2000)


def test_corners_are_painted_again_when_the_window_state_changes(base):
    #* Otherwise dragging it out of maximized leaves the corners square
    base.update = Mock()
    QApplication.sendEvent(base, QEvent(QEvent.Type.WindowStateChange))
    base.update.assert_called()
