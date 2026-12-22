import pytest
from PyQt6.QtCore import QPoint, Qt

import dialogs
from config import APP_VERSION, REPO_URL

from tests.conftest import press_preferences_btn, press_preferences_close_btn, turn_preset_switch_on


def test_pref_btn_opens_preferences_dialog(qtbot, base):
    base.show()
    assert not base.preferences_dialog.isVisible()
    press_preferences_btn(qtbot, base)
    assert base.preferences_dialog.isVisible()
    #* It's a dialog over the timer page, not a page of its own
    assert base.stack.currentWidget() == base.timer_page


def test_close_btn_closes_preferences_dialog(qtbot, base):
    base.show()
    press_preferences_btn(qtbot, base)
    assert base.preferences_dialog.isVisible()

    press_preferences_close_btn(qtbot, base)
    assert not base.preferences_dialog.isVisible()
    assert base.stack.currentWidget() == base.timer_page


def test_show_preferences_switch(qtbot, base):
    base.show()
    press_preferences_btn(qtbot, base)
    turn_preset_switch_on(base)
    assert base.preferences_dialog.show_presets_switch.isChecked()


def test_show_preferences_switch_fields_read_only_dynamically(qtbot, base):
    press_preferences_btn(qtbot, base)
    turn_preset_switch_on(base)
    for n in (1, 2, 3):
        assert not base.preferences_dialog.preset_time_fields[n].isReadOnly()
        assert not base.preferences_dialog.preset_time_labels[n].isReadOnly()

    base.preferences_dialog.show_presets_switch.setChecked(False)
    for n in (1, 2, 3):
            assert base.preferences_dialog.preset_time_fields[n].isReadOnly()
            assert base.preferences_dialog.preset_time_labels[n].isReadOnly()


def test_preset_btns_display_and_disappear_dynamically(base):
    #* Timer page's container that is a widget, not a layout
    container = base.timer_page.preset_buttons_container
    assert container.isHidden()
    turn_preset_switch_on(base)
    assert not container.isHidden()
    base.preferences_dialog.show_presets_switch.setChecked(False)
    assert container.isHidden()

def test_preset_fields_dim_like_other_inactive_options(base):
    dialog = base.preferences_dialog
    #* Presets are off by default
    assert dialog.preset_fields_dim.isEnabled()
    turn_preset_switch_on(base)
    assert not dialog.preset_fields_dim.isEnabled()
    #* One dim level for every option waiting on another one
    assert dialog.preset_fields_dim.opacity() == dialog.play_only_dim.opacity()


def test_volume_icon_follows_the_volume_bar(base):
    dialog = base.preferences_dialog.background_sound_dialog
    for volume, icon in [(0, "volume_off"), (1, "volume_on_low"), (33, "volume_on_low"), (34, "volume_on_normal"),
                         (66, "volume_on_normal"), (67, "volume_on_high"), (100, "volume_on_high")]:
        dialog.volume_slider.setValue(volume)
        assert dialog.volume_btn.icon().cacheKey() == dialog.volume_icons[icon].cacheKey(), volume


def test_volume_icon_click_mutes_then_restores_the_volume(base):
    dialog = base.preferences_dialog.background_sound_dialog
    dialog.volume_slider.setValue(70)
    dialog.volume_btn.click()
    assert dialog.volume_slider.value() == 0
    assert base.prefs.get(key="user_volume") == 0

    dialog.volume_btn.click()
    assert dialog.volume_slider.value() == 70
    assert base.prefs.get(key="user_volume") == 70


def test_unmuting_after_dragging_to_zero_restores_the_volume_from_before_the_drag(base):
    dialog = base.preferences_dialog.background_sound_dialog
    dialog.volume_slider.setValue(40)
    dialog.volume_slider.setSliderDown(True)
    dialog.volume_slider.setValue(0)
    dialog.volume_slider.setSliderDown(False)

    dialog.volume_btn.click()
    assert dialog.volume_slider.value() == 40


def test_volume_slider_jumps_to_the_click_and_drags_from_there(qtbot, base):
    dialog = base.preferences_dialog.background_sound_dialog
    dialog.show()
    slider = dialog.volume_slider
    left = Qt.MouseButton.LeftButton
    slider.setValue(80)

    #* At the top edge: above the line and the handle
    qtbot.mousePress(slider, left, pos=QPoint(slider.width() // 4, 0))
    assert base.prefs.get(key="user_volume") == pytest.approx(24, abs=2)
    qtbot.mouseMove(slider, QPoint(slider.width() // 2, 0))
    assert slider.value() == pytest.approx(50, abs=1)
    qtbot.mouseRelease(slider, left, pos=QPoint(slider.width() // 2, 0))

    qtbot.mouseClick(slider, left, pos=QPoint(0, slider.height() // 2))
    assert slider.value() == 0
    dialog.volume_btn.click()
    assert slider.value() == pytest.approx(50, abs=1)


def test_alarm_volume_starts_normal_and_follows_its_own_slider(base):
    dialog = base.preferences_dialog.alarm_sound_dialog
    alarm_outputs = (base.timer_page.alarm_sound.output, dialog.player.output)
    assert dialog.volume_slider.value() == 50
    assert [output.volume() for output in alarm_outputs] == pytest.approx([0.5, 0.5])

    #* Both the real alarm and the dialog's preview follow it; the background sound doesn't
    dialog.volume_slider.setValue(80)
    assert [output.volume() for output in alarm_outputs] == pytest.approx([0.8, 0.8])
    assert base.prefs.get(key="user_volume") == 50

    base.prefs.reset_all_preferences()
    assert dialog.volume_slider.value() == 50


def test_about_dialog_shows_the_version_and_links_to_the_repo(qtbot, base, monkeypatch):
    opened = []
    monkeypatch.setattr(dialogs.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()))
    base.show()
    press_preferences_btn(qtbot, base)
    dialog = base.preferences_dialog
    qtbot.mouseClick(dialog.about_btn, Qt.MouseButton.LeftButton)
    assert dialog.about_dialog.isVisible()
    assert APP_VERSION in dialog.about_dialog.version_lbl.text()
    qtbot.mouseClick(dialog.about_dialog.github_btn, Qt.MouseButton.LeftButton)
    assert opened == [REPO_URL]
