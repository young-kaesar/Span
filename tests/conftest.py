import pytest
from PyQt6.QtCore import Qt, QStandardPaths
from src.main import Base


@pytest.fixture
def base(qtbot):
    base_window = Base()
    qtbot.addWidget(base_window)
    return base_window


@pytest.fixture(autouse=True, scope="session")
def isolate_app_data():
    QStandardPaths.setTestModeEnabled(True)

#> ----- Timer Page Helpers -----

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

#> ----- Title Bar Helper -----

def press_preferences_btn(qtbot, base_window):
    qtbot.mouseClick(base_window.title_bar.preferences_btn, Qt.MouseButton.LeftButton)

#> ----- Preferences Page Title Bar Helper -----

def press_back_btn(qtbot, base_window):
    qtbot.mouseClick(base_window.preferences_page.preferences_title_bar.back_btn,
                     Qt.MouseButton.LeftButton)
