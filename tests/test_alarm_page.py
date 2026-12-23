import re


def test_alarm_page_shows_up(base):
    assert base.stack.count() == 2 #* Timer and Alarm page; Preferences is a dialog
    assert base.stack.currentWidget() == base.timer_page
    base.timer_page.alarm_signal.emit()
    base.alarm_page.set_current_time()
    assert base.stack.currentWidget() == base.alarm_page
    assert re.match(r"^\d{2}:\d{2}$", base.alarm_page.current_time_value.text())
