import re
from unittest.mock import Mock
from PyQt6.QtCore import QTime
from PyQt6.QtMultimedia import QSoundEffect
from tests.conftest import set_fields, get_fields, press_start, tick


def test_alarm_page_shows_up(main_window):
    assert main_window.stack.count() == 2
    assert main_window.stack.currentWidget() == main_window.timer_page
    main_window.timer_page.alarm_signal.emit()
    main_window.alarm_page.set_current_time()
    assert main_window.stack.currentWidget() == main_window.alarm_page
    assert re.match(r"^\d{2}:\d{2}$", main_window.alarm_page.current_time_value.text())
    

def test_alarm_sound_plays_on_end(qtbot, window):
    window.alarm_sound.play = Mock()

    set_fields(window, s="01")
    press_start(qtbot, window)
    assert window.timer.isActive()
    tick(window)
    assert get_fields(window) == ("", "", "")
    assert window.time == QTime()

    window.alarm_sound.play.assert_called_once()


def test_alarm_sound_loads(qtbot, window):
    qtbot.waitUntil(
        lambda: window.alarm_sound.status() == QSoundEffect.Status.Ready,
        timeout=3000,
    )