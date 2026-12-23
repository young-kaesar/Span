import pytest

from main import MINIMIZE_DELAY_MS
from tests.conftest import press_start_btn, set_timer_fields


@pytest.fixture
def shown(qtbot, base):
    base.show()
    qtbot.waitExposed(base)
    return base


def turn_switch_on(base) -> None:
    base.preferences_dialog.minimize_on_start_switch.setChecked(True)


def start_and_pause(qtbot, base) -> None:
    set_timer_fields(base, m="10")
    press_start_btn(qtbot, base)
    press_start_btn(qtbot, base)
    assert not base.timer_page.timer.isActive()


def test_off_by_default(qtbot, shown):
    set_timer_fields(shown, m="10")
    press_start_btn(qtbot, shown)
    qtbot.wait(MINIMIZE_DELAY_MS + 50)
    assert shown.is_on_screen()


#* No tray involved: this minimizes the window, it never hides it
def test_minimizes_when_a_countdown_starts_and_returns_for_the_alarm(qtbot, shown):
    turn_switch_on(shown)
    shown.timer_page.preset_buttons[1].click()
    assert shown.is_on_screen() #* Not right away
    qtbot.waitUntil(lambda: not shown.is_on_screen(), timeout=2000)
    assert shown.isVisible() #* Minimized, not hidden

    shown.show_alarm_page()
    qtbot.waitUntil(shown.is_on_screen, timeout=2000)


def test_minimizes_when_resuming_from_a_pause(qtbot, shown):
    start_and_pause(qtbot, shown)
    turn_switch_on(shown)
    press_start_btn(qtbot, shown)
    qtbot.waitUntil(lambda: not shown.is_on_screen(), timeout=2000)


def test_pausing_during_the_delay_keeps_the_window(qtbot, shown):
    turn_switch_on(shown)
    start_and_pause(qtbot, shown)
    qtbot.wait(MINIMIZE_DELAY_MS + 50)
    assert shown.is_on_screen()
