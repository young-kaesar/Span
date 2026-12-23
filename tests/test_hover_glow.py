from PyQt6.QtCore import QEvent
from PyQt6.QtWidgets import QApplication

from tests.conftest import set_timer_fields


def hover(button, entering=True):
    QApplication.sendEvent(button, QEvent(QEvent.Type.Enter if entering else QEvent.Type.Leave))


def test_start_button_glows_while_hovered_and_settles_back(qtbot, base):
    page = base.timer_page
    button, glow = page.start_and_pause_btn, page.start_and_pause_glow
    resting = button.iconSize()

    hover(button)
    qtbot.waitUntil(lambda: glow.level == 1.0)
    assert button.iconSize().width() > resting.width()

    hover(button, entering=False)
    qtbot.waitUntil(lambda: glow.level == 0.0)
    assert button.iconSize() == resting


def test_disabled_cancel_button_does_not_glow(qtbot, base):
    page = base.timer_page
    assert not page.cancel_btn.isEnabled()
    hover(page.cancel_btn)
    qtbot.wait(50)
    assert page.cancel_glow.level == 0.0


def test_cancel_button_drops_its_glow_once_disabled(qtbot, base):
    page = base.timer_page
    set_timer_fields(base, s="30")
    hover(page.cancel_btn)
    qtbot.waitUntil(lambda: page.cancel_glow.level > 0)

    set_timer_fields(base)  #* Cleared fields disable it
    assert page.cancel_glow.level == 0.0


def test_switch_brightens_while_hovered_but_not_when_disabled(qtbot, base):
    dialog = base.preferences_dialog
    switch = dialog.show_presets_switch
    hover(switch)
    qtbot.waitUntil(lambda: switch.hover.value == 1.0)
    hover(switch, entering=False)
    qtbot.waitUntil(lambda: switch.hover.value == 0.0)

    #* "Only play while the timer is running" is disabled while Background sound is "None"
    locked = dialog.play_only_when_timer_on
    assert not locked.isEnabled()
    hover(locked)
    qtbot.wait(50)
    assert locked.hover.value == 0.0
