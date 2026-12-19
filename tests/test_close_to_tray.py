from unittest.mock import Mock

from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

from main import Base
from tests.conftest import make_base


def try_to_close(base) -> QCloseEvent:
    event = QCloseEvent()
    base.closeEvent(event)
    return event


def turn_switch_on(base) -> None:
    base.preferences_dialog.close_to_tray_switch.setChecked(True)


def tray_action(base, text: str):
    return next(action for action in base.tray_menu.actions() if action.text() == text)


def test_switch_saves_the_preference(base):
    assert base.prefs.get(key="close_to_tray") is False
    turn_switch_on(base)
    assert base.prefs.get(key="close_to_tray") is True


def test_default_is_off_really_closes(base):
    base.show()
    assert not base.tray_icon.isVisible()
    assert QApplication.quitOnLastWindowClosed()
    assert try_to_close(base).isAccepted()


def test_close_hides_to_tray_when_enabled(with_tray, base):
    base.show()
    turn_switch_on(base)
    assert base.tray_icon.isVisible()
    assert not QApplication.quitOnLastWindowClosed()
    event = try_to_close(base)
    assert not event.isAccepted()
    assert base.isHidden()


def test_turning_switch_off_again_restores_normal_close(with_tray, base):
    turn_switch_on(base)
    base.preferences_dialog.close_to_tray_switch.setChecked(False)
    assert not base.tray_icon.isVisible()
    assert QApplication.quitOnLastWindowClosed()
    assert try_to_close(base).isAccepted()


def test_preference_stays_on_a_restart(with_tray, qtbot, settings_path):
    first_opening = make_base(qtbot, settings_path)
    turn_switch_on(first_opening)
    first_opening.settings.sync()

    second_opening = make_base(qtbot, settings_path)
    assert second_opening.preferences_dialog.close_to_tray_switch.isChecked()
    assert second_opening.tray_icon.isVisible()
    assert not try_to_close(second_opening).isAccepted()


def test_no_system_tray_on_a_desktop_closes_app_normally(qtbot, settings_path, monkeypatch):
    default = QSettings(settings_path, QSettings.Format.IniFormat)
    #* Let's say the user set the switch on in computer X
    default.setValue("close_to_tray", True)
    default.sync()
    #* But then, with the same settings from computer X, opening the app
    #* on computer Y that doesn't have a system tray icon, should return False
    monkeypatch.setattr(Base, "is_tray_available", staticmethod(lambda: False))

    base = make_base(qtbot, settings_path)
    assert not base.tray_icon.isVisible()
    assert QApplication.quitOnLastWindowClosed()
    assert try_to_close(base).isAccepted()
    assert not base.preferences_dialog.close_to_tray_switch.isEnabled()


def test_left_clicking_tray_icon_toggles_the_window(with_tray, base):
    turn_switch_on(base)
    base.show()
    base.on_tray_activated(QSystemTrayIcon.ActivationReason.Trigger)
    assert base.isHidden()
    base.on_tray_activated(QSystemTrayIcon.ActivationReason.Trigger)
    assert base.isVisible()


def test_tray_menu_show_option_brings_the_window_back(with_tray, base):
    turn_switch_on(base)
    base.show()
    try_to_close(base)
    assert base.isHidden()
    show_action = tray_action(base, "Show")
    show_action.trigger()
    assert base.isVisible()


def test_tray_menu_quit_option_removes_icon_and_quits_app(with_tray, base, monkeypatch):
    quit_mock = Mock()
    monkeypatch.setattr(QApplication, "quit", quit_mock)
    turn_switch_on(base)
    quit_action = tray_action(base, "Quit")
    quit_action.trigger()
    quit_mock.assert_called_once()
    assert not base.tray_icon.isVisible()


def test_alarm_page_brings_hidden_window_back(with_tray, base):
    turn_switch_on(base)
    base.show()
    try_to_close(base)
    assert base.isHidden()
    base.timer_page.alarm_signal.emit()
    assert base.isVisible()
    assert base.stack.currentWidget() == base.alarm_page