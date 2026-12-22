from unittest.mock import Mock

import pytest
from PyQt6.QtCore import QPoint, QSize, Qt
from PyQt6.QtGui import QGuiApplication

from main import DEFAULT_SIZE, GEOMETRY_KEY, SHADOW_ROOM_KEY
from pages.timer_page import PRESETS_OFF_LIFT
from tests.conftest import make_base
from tests.test_time_entry import ink_bounds


#* Without the room for the shadow, on desktops where the window has one
def body_size(base):
    return base.shadow.body().size()


def test_first_launch_opens_at_default_size(base):
    assert body_size(base) == DEFAULT_SIZE
    #* The default is roomier than the minimum, not the minimum itself
    assert base.width() > base.minimumWidth()
    assert base.height() > base.minimumHeight()


def test_default_size_respects_preset_buttons_width(qtbot, settings_path):
    first = make_base(qtbot, settings_path)
    first.prefs.set("show_presets", True)
    first.settings.sync()

    second = make_base(qtbot, settings_path)
    assert second.width() >= second.minimumSizeHint().width()


def test_switching_presets_on_keeps_the_default_size(qtbot, base):
    base.show()
    qtbot.waitExposed(base)
    base.prefs.set("show_presets", True)
    #* Off again once the presets have faded in, and by then the window has made room for them
    qtbot.waitUntil(lambda: not base.timer_page.presets_opacity.isEnabled(), timeout=1000)
    assert body_size(base) == DEFAULT_SIZE


def test_resized_window_reopens_at_the_same_size(qtbot, settings_path):
    first_opening = make_base(qtbot, settings_path)
    first_opening.resize(500, 470)
    first_opening.save_window_geometry()
    first_opening.settings.sync()

    second_opening = make_base(qtbot, settings_path)
    assert second_opening.size() == QSize(500, 470)


def test_reset_to_default_resizes_now_and_on_next_launch(qtbot, settings_path):
    base = make_base(qtbot, settings_path)
    base.prefs.set("show_presets", True)
    base.show()
    qtbot.waitExposed(base)
    base.resize(600, 520)
    qtbot.waitUntil(lambda: base.size() == QSize(600, 520))
    base.save_window_geometry()

    #* Presets are still fading out at this point, their width must not keep the window wider
    base.prefs.reset_all_preferences()
    qtbot.waitUntil(lambda: body_size(base) == DEFAULT_SIZE)
    assert not base.settings.contains(GEOMETRY_KEY)
    base.settings.sync()

    assert body_size(make_base(qtbot, settings_path)) == DEFAULT_SIZE


def test_size_saved_without_a_shadow_keeps_the_body_as_big(qtbot, settings_path, monkeypatch):
    before = make_base(qtbot, settings_path)
    before.resize(500, 470)
    before.save_window_geometry()
    before.settings.setValue(SHADOW_ROOM_KEY, 0) #* As if all of it had been the body
    before.settings.sync()

    monkeypatch.setattr("window_shadow.find_set_margins", lambda: Mock())
    after = make_base(qtbot, settings_path)
    assert after.shadow.room > 0
    assert body_size(after) == QSize(500, 470)


def test_unreadable_saved_size_falls_back_to_default(qtbot, settings_path):
    first_opening = make_base(qtbot, settings_path)
    first_opening.settings.setValue(GEOMETRY_KEY, "garbage")
    first_opening.settings.sync()

    second_opening = make_base(qtbot, settings_path)
    assert body_size(second_opening) == DEFAULT_SIZE


def test_minimum_window_is_square_without_presets(base):
    minimum = base.minimumSizeHint()
    assert minimum.width() == minimum.height()


def test_reset_confirmed_closes_preferences_and_centers_window(qtbot, base):
    base.show()
    qtbot.waitExposed(base)
    base.move(0, 0)
    base.preferences_dialog.open()
    confirmation = base.preferences_dialog.reset_preferences_dialog
    confirmation.open()

    qtbot.mouseClick(confirmation.yes_btn, Qt.MouseButton.LeftButton)

    assert not confirmation.isVisible() and not base.preferences_dialog.isVisible()
    assert base.isVisible()
    #* Wayland leaves the placement to the compositor, so there's no position to check
    if QGuiApplication.platformName() != "wayland":
        assert base.frameGeometry().center() == base.screen().availableGeometry().center()


@pytest.mark.parametrize("presets", (False, True))
@pytest.mark.parametrize("height", (380, 700))
def test_clock_digits_sit_in_the_middle_of_the_window(qtbot, base, presets, height):
    base.prefs.set("show_presets", presets)
    base.show()
    qtbot.waitExposed(base)
    base.resize(base.width(), height + 2 * base.shadow.room)
    qtbot.waitUntil(lambda: body_size(base).height() == height)
    page = base.timer_page
    page.seconds_field.clearFocus() #* The text cursor would count as ink

    left, top, _, bottom = ink_bounds(page.hours_field)
    *_, right, _ = ink_bounds(page.seconds_field)
    hours_at = page.hours_field.mapTo(base, QPoint(0, 0))
    seconds_at = page.seconds_field.mapTo(base, QPoint(0, 0))
    #* Pixel spans: the last row/column is included, hence the + 1
    #* Without presets, a little above the middle (see PRESETS_OFF_LIFT)
    middle = base.height() / 2 - (0 if presets else PRESETS_OFF_LIFT)
    assert (hours_at.y() + top + hours_at.y() + bottom + 1) / 2 == pytest.approx(middle, abs=0.5)
    assert (hours_at.x() + left + seconds_at.x() + right + 1) / 2 == pytest.approx(base.width() / 2, abs=0.5)
