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

def test_clock_stays_in_place_whether_presets_show_or_not(qtbot, base):
    base.show()
    qtbot.waitExposed(base)
    clock = base.timer_page.hours_field
    off_y = clock.mapTo(base, clock.rect().topLeft()).y()
    turn_preset_switch_on(base)
    qtbot.wait(50)
    on_y = clock.mapTo(base, clock.rect().topLeft()).y()
    assert off_y == on_y


def test_preset_fields_dim_like_other_inactive_options(base):
    dialog = base.preferences_dialog
    #* Presets are off by default
    assert dialog.preset_fields_dim.isEnabled()
    turn_preset_switch_on(base)
    assert not dialog.preset_fields_dim.isEnabled()
    #* One dim level for every option waiting on another one
    assert dialog.preset_fields_dim.opacity() == dialog.play_only_dim.opacity()
