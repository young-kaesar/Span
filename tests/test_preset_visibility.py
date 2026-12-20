import pytest

from pages.timer_page import PRESETS_OFF_LIFT

from tests.conftest import (
    set_timer_fields, press_start_btn, press_cancel_btn, tick, turn_preset_switch_on
)


def presets_shown(base) -> bool:
    return not base.timer_page.preset_buttons_container.isHidden()


@pytest.fixture
def with_presets(base):
    turn_preset_switch_on(base)
    assert presets_shown(base)
    return base


def test_presets_hide_when_a_typed_time_starts(qtbot, with_presets):
    set_timer_fields(with_presets, m="10")
    press_start_btn(qtbot, with_presets)
    assert not presets_shown(with_presets)


def test_presets_hide_when_a_preset_starts(with_presets):
    with_presets.timer_page.preset_buttons[1].click()
    assert with_presets.timer_page.timer.isActive()
    assert not presets_shown(with_presets)


def test_presets_stay_hidden_while_paused(qtbot, with_presets):
    set_timer_fields(with_presets, m="10")
    press_start_btn(qtbot, with_presets)
    press_start_btn(qtbot, with_presets)
    assert not with_presets.timer_page.timer.isActive()
    assert not presets_shown(with_presets)


def test_presets_come_back_when_cleared(qtbot, with_presets):
    set_timer_fields(with_presets, m="10")
    press_start_btn(qtbot, with_presets)
    press_start_btn(qtbot, with_presets)
    press_cancel_btn(qtbot, with_presets)
    assert presets_shown(with_presets)


def test_presets_come_back_when_the_countdown_finishes(qtbot, with_presets):
    set_timer_fields(with_presets, s="2")
    press_start_btn(qtbot, with_presets)
    tick(with_presets)
    assert not presets_shown(with_presets)
    tick(with_presets)
    assert presets_shown(with_presets)


def test_repeating_a_finished_session_hides_them_again(qtbot, with_presets):
    set_timer_fields(with_presets, s="1")
    press_start_btn(qtbot, with_presets)
    tick(with_presets)
    with_presets.repeat_timer()
    #* The alarm brought the window on screen, so this time they fade out
    qtbot.waitUntil(lambda: not presets_shown(with_presets), timeout=1000)


def test_clearing_does_not_show_presets_that_are_switched_off(qtbot, base):
    set_timer_fields(base, m="10")
    press_start_btn(qtbot, base)
    press_cancel_btn(qtbot, base)
    assert not presets_shown(base)


def test_switching_presets_on_mid_countdown_waits_for_it_to_end(qtbot, base):
    set_timer_fields(base, m="10")
    press_start_btn(qtbot, base)
    turn_preset_switch_on(base)
    assert not presets_shown(base)
    press_cancel_btn(qtbot, base)
    assert presets_shown(base)


def test_clock_and_window_stay_put_when_presets_hide(qtbot, with_presets):
    with_presets.show()
    qtbot.waitExposed(with_presets)
    #* Switching presets on widens the window to fit them; measure once it has
    qtbot.waitUntil(lambda: with_presets.width() >= with_presets.minimumSizeHint().width(), timeout=1000)
    clock = with_presets.timer_page.hours_field
    before = (clock.mapTo(with_presets, clock.rect().topLeft()), with_presets.minimumSizeHint())

    set_timer_fields(with_presets, m="10")
    press_start_btn(qtbot, with_presets)
    qtbot.wait(50)
    assert (clock.mapTo(with_presets, clock.rect().topLeft()), with_presets.minimumSizeHint()) == before


#> ――――――――――――――― Fading (only on screen; off screen it's instant) ―――――――――――――――

@pytest.fixture
def shown_with_presets(qtbot, with_presets):
    with_presets.show()
    qtbot.waitExposed(with_presets)
    return with_presets


def opacity(base) -> float:
    return base.timer_page.presets_opacity.opacity()


def test_presets_fade_out_when_a_timer_starts(qtbot, shown_with_presets):
    base = shown_with_presets
    set_timer_fields(base, m="10")
    press_start_btn(qtbot, base)
    #* Still there at first, on its way out
    assert presets_shown(base)
    qtbot.waitUntil(lambda: 0 < opacity(base) < 1, timeout=1000)
    qtbot.waitUntil(lambda: not presets_shown(base), timeout=1000)


def test_presets_fade_back_in_when_cleared(qtbot, shown_with_presets):
    base = shown_with_presets
    set_timer_fields(base, m="10")
    press_start_btn(qtbot, base)
    qtbot.waitUntil(lambda: not presets_shown(base), timeout=1000)

    press_cancel_btn(qtbot, base)
    assert presets_shown(base)
    assert opacity(base) < 1
    qtbot.waitUntil(lambda: opacity(base) == 1, timeout=1000)
    assert opacity(base) == 1
    #* At rest the effect is off, so the buttons render directly
    assert not base.timer_page.presets_opacity.isEnabled()


def test_cancelling_mid_fade_out_turns_it_around(qtbot, shown_with_presets):
    base = shown_with_presets
    set_timer_fields(base, m="10")
    press_start_btn(qtbot, base)
    qtbot.waitUntil(lambda: 0 < opacity(base) < 1, timeout=1000)
    press_cancel_btn(qtbot, base)
    qtbot.wait(400)
    assert presets_shown(base)
    assert opacity(base) == 1


def test_switching_presets_off_fades_them_then_frees_their_width(qtbot, shown_with_presets):
    base = shown_with_presets
    button = base.timer_page.preset_buttons[1]
    clock_y = base.timer_page.hours_field.y()
    base.preferences_dialog.show_presets_switch.setChecked(False)
    assert presets_shown(base) and button.isVisible()
    #* The clock waits for the fade before lifting
    assert base.timer_page.hours_field.y() == clock_y
    qtbot.waitUntil(lambda: not presets_shown(base), timeout=1000)
    assert button.isHidden()
    qtbot.waitUntil(lambda: base.timer_page.hours_field.y() == clock_y - PRESETS_OFF_LIFT)


def test_switching_presets_on_lowers_the_clock_back(qtbot, base):
    base.show()
    qtbot.waitExposed(base)
    clock_y = base.timer_page.hours_field.y()
    turn_preset_switch_on(base)
    qtbot.waitUntil(lambda: base.timer_page.hours_field.y() == clock_y + PRESETS_OFF_LIFT)
