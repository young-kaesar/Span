from PyQt6.QtCore import QSettings, Qt

from tests.conftest import make_base


def play_only(base):
    dialog = base.preferences_dialog
    return dialog.play_only_when_timer_on, dialog.play_only_dim


def assert_locked(base) -> None:
    switch, dim = play_only(base)
    assert not switch.isEnabled()
    assert dim.isEnabled()


def assert_available(base) -> None:
    switch, dim = play_only(base)
    assert switch.isEnabled()
    assert not dim.isEnabled()


def test_dimmed_and_locked_without_background_noise(base):
    #* "None" is the default background noise
    assert_locked(base)
    #* Still shows its value: on by default
    assert play_only(base)[0].isChecked()


def test_picking_a_background_noise_brings_it_back(base):
    base.prefs.set("background_noise", "background1")
    assert_available(base)
    base.prefs.set("background_noise", "None")
    assert_locked(base)


def test_clicking_it_while_locked_changes_nothing(qtbot, base):
    switch, _dim = play_only(base)
    qtbot.mouseClick(switch, Qt.MouseButton.LeftButton)
    assert switch.isChecked()
    assert base.prefs.get("play_only_when_timer_on") is True


def test_its_value_is_kept_while_locked(base):
    base.prefs.set("background_noise", "background1")
    play_only(base)[0].setChecked(False)
    base.prefs.set("background_noise", "None")
    assert_locked(base)
    assert not play_only(base)[0].isChecked()
    assert base.prefs.get("play_only_when_timer_on") is False


def test_reset_to_default_locks_it_again(base):
    base.prefs.set("background_noise", "background1")
    base.prefs.reset_all_preferences()
    assert_locked(base)


def test_a_saved_background_noise_opens_it_available(qtbot, settings_path):
    saved = QSettings(settings_path, QSettings.Format.IniFormat)
    saved.setValue("background_noise", "background3")
    saved.sync()
    assert_available(make_base(qtbot, settings_path))
