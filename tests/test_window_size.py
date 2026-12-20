from PyQt6.QtCore import QSize

from main import DEFAULT_SIZE, GEOMETRY_KEY
from tests.conftest import make_base


def test_first_launch_opens_at_default_size(base):
    assert base.size() == DEFAULT_SIZE
    #* The default is roomier than the minimum, not the minimum itself
    assert base.width() > base.minimumWidth()
    assert base.height() > base.minimumHeight()


def test_default_size_respects_preset_buttons_width(qtbot, settings_path):
    first = make_base(qtbot, settings_path)
    first.prefs.set("show_presets", True)
    first.settings.sync()

    second = make_base(qtbot, settings_path)
    assert second.width() >= second.minimumSizeHint().width()


def test_resized_window_reopens_at_the_same_size(qtbot, settings_path):
    first_opening = make_base(qtbot, settings_path)
    first_opening.resize(500, 470)
    first_opening.save_window_geometry()
    first_opening.settings.sync()

    second_opening = make_base(qtbot, settings_path)
    assert second_opening.size() == QSize(500, 470)


def test_reset_to_default_keeps_the_saved_size(qtbot, settings_path):
    base = make_base(qtbot, settings_path)
    base.resize(500, 470)
    base.save_window_geometry()
    base.prefs.reset_all_preferences()
    assert base.settings.contains(GEOMETRY_KEY)


def test_unreadable_saved_size_falls_back_to_default(qtbot, settings_path):
    first_opening = make_base(qtbot, settings_path)
    first_opening.settings.setValue(GEOMETRY_KEY, "garbage")
    first_opening.settings.sync()

    second_opening = make_base(qtbot, settings_path)
    assert second_opening.size() == DEFAULT_SIZE


def test_minimum_window_is_square_without_presets(base):
    minimum = base.minimumSizeHint()
    assert minimum.width() == minimum.height()
