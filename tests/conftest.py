import pytest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QStandardPaths, QSettings
from main import Base
from alarm_audio import AlarmPlayer
import helpers


@pytest.fixture
def settings_path(tmp_path):
    return str(tmp_path / "config.ini")


def make_base(qtbot, settings_path):
    base_window = Base(QSettings(settings_path, QSettings.Format.IniFormat))
    qtbot.addWidget(base_window)
    return base_window


@pytest.fixture
def base(qtbot, settings_path):
    return make_base(qtbot, settings_path)


@pytest.fixture(autouse=True, scope="session")
def isolate_app_data():
    QStandardPaths.setTestModeEnabled(True)


#* Same look as main(): sizes like the clock's come from the stylesheet's fonts
@pytest.fixture(autouse=True, scope="session")
def app_style(qapp):
    helpers.apply_app_look(qapp)


@pytest.fixture(autouse=True)
def reset_quit_policy():
    yield
    QApplication.setQuitOnLastWindowClosed(True)


#* Many tests let a countdown finish, which would ring the alarm out loud
@pytest.fixture(autouse=True)
def silent_alarm(monkeypatch):
    monkeypatch.setattr(AlarmPlayer, "_play", lambda self, loops: None)


@pytest.fixture
def with_tray(monkeypatch):
    monkeypatch.setattr(Base, "is_tray_available", staticmethod(lambda: True))

#> ――――――――――――――― Window Focus Helper ―――――――――――――――

#* Not isActiveWindow(): on Wayland it can already be True before the window gets the keyboard, or
#* while the previous one still has it. Keys sent in between go nowhere
def activate(qtbot, window):
    window.show()
    window.activateWindow()
    qtbot.waitUntil(lambda: QApplication.activeWindow() is window
                    and QApplication.focusWindow() is window.windowHandle(), timeout=1000)

#> ――――――――――――――― Timer Page Helpers ―――――――――――――――

def set_timer_fields(base_window, h="", m="", s=""):
    base_window.timer_page.hours_field.setText(h)
    base_window.timer_page.minutes_field.setText(m)
    base_window.timer_page.seconds_field.setText(s)


def get_timer_fields(base_window):
    return (base_window.timer_page.hours_field.text(),
           base_window.timer_page.minutes_field.text(),
           base_window.timer_page.seconds_field.text()
           )


#* The bot presses the start button of the actual app, which is programmed to start/resume the timer
def press_start_btn(qtbot, base_window):
    qtbot.mouseClick(base_window.timer_page.start_and_pause_btn, Qt.MouseButton.LeftButton)


def press_cancel_btn(qtbot, base_window):
    qtbot.mouseClick(base_window.timer_page.cancel_btn, Qt.MouseButton.LeftButton)


def tick(base_window, n=1):
    for _ in range(n):
        base_window.timer_page.update_display_time()

#> ――――――――――――――― Title Bar Helper ―――――――――――――――

def press_preferences_btn(qtbot, base_window):
    qtbot.mouseClick(base_window.title_bar.preferences_btn, Qt.MouseButton.LeftButton)

#> ――――――――――――――― Preferences Dialog Helpers ―――――――――――――――

def press_preferences_close_btn(qtbot, base_window):
    qtbot.mouseClick(base_window.preferences_dialog.custom_title_bar.close_btn,
                     Qt.MouseButton.LeftButton)


def turn_preset_switch_on(base):
    base.preferences_dialog.show_presets_switch.setChecked(True)