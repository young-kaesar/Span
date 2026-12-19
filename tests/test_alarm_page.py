import re
from unittest.mock import Mock
from PyQt6.QtCore import QTime
from PyQt6.QtMultimedia import QSoundEffect
from tests.conftest import set_timer_fields, get_timer_fields, press_start_btn, tick


def test_alarm_page_shows_up(base):
    assert base.stack.count() == 2 #* Timer and Alarm page; Preferences is a dialog
    assert base.stack.currentWidget() == base.timer_page
    base.timer_page.alarm_signal.emit()
    base.alarm_page.set_current_time()
    assert base.stack.currentWidget() == base.alarm_page
    assert re.match(r"^\d{2}:\d{2}$", base.alarm_page.current_time_value.text())
    

# def test_alarm_sound_plays_on_end(qtbot, window):
#     window.alarm_sound.play = Mock()

#     set_timer_fields(window, s="01")
#     press_start_btn(qtbot, window)
#     assert window.timer.isActive()
#     tick(window)
#     assert get_timer_fields(window) == ("", "", "")
#     assert window.time == QTime()

#     window.alarm_sound.play.assert_called_once()


# def test_alarm_sound_loads(qtbot, window):
#     qtbot.waitUntil(
#         lambda: window.alarm_sound.status() == QSoundEffect.Status.Ready,
#         timeout=3000,
#     )