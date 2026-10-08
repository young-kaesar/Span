import pytest
from PyQt6.QtCore import Qt
from src.main import MainWindow, TimerApp, AlarmPage


@pytest.fixture
def main_window(qtbot):
    main_win = MainWindow()
    qtbot.addWidget(main_win)
    return main_win


@pytest.fixture
def window(qtbot):
    win = TimerApp()
    qtbot.addWidget(win)
    return win


def set_fields(win, h="", m="", s=""):
    win.hours_field.setText(h)
    win.minutes_field.setText(m)
    win.seconds_field.setText(s)


def get_fields(win):
    return (win.hours_field.text(), win.minutes_field.text(), win.seconds_field.text())


#* The bot presses the start button of the actual app, which is programmed to start/resume the timer
def press_start(qtbot, win):
    qtbot.mouseClick(win.start_and_pause_btn, Qt.MouseButton.LeftButton)


def press_cancel(qtbot, win):
    qtbot.mouseClick(win.cancel_btn, Qt.MouseButton.LeftButton)


def tick(win, n=1):
    for _ in range(n):
        win.update_display_time()