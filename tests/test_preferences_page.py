from tests.conftest import press_preferences_btn, press_back_btn, turn_preset_switch_on


def test_pref_btn_takes_to_pref_page(qtbot, base):
    assert base.stack.currentWidget() == base.timer_page
    press_preferences_btn(qtbot, base)
    assert base.stack.currentWidget() == base.preferences_page


def test_back_btn_on_pref_page_goes_back(qtbot, base):
    press_preferences_btn(qtbot, base)
    assert base.stack.currentWidget() == base.preferences_page

    press_back_btn(qtbot, base)
    assert base.stack.currentWidget() == base.timer_page
    

def test_show_preferences_switch(qtbot, base):
    press_preferences_btn(qtbot, base)
    assert base.stack.currentWidget() == base.preferences_page
    turn_preset_switch_on(base)
    assert base.preferences_page.show_presets_switch.isChecked()


def test_show_preferences_switch_fields_read_only_dynamically(qtbot, base):
    press_preferences_btn(qtbot, base)
    turn_preset_switch_on(base)
    for n in (1, 2, 3):
        assert not base.preferences_page.preset_time_fields[n].isReadOnly()
        assert not base.preferences_page.preset_time_labels[n].isReadOnly()

    base.preferences_page.show_presets_switch.setChecked(False)
    for n in (1, 2, 3):
            assert base.preferences_page.preset_time_fields[n].isReadOnly()
            assert base.preferences_page.preset_time_labels[n].isReadOnly()


def test_preset_btns_display_and_disappear_dynamically(base):
    #* Timer page's container that is a widget, not a layout
    container = base.timer_page.preset_buttons_container
    assert container.isHidden()
    turn_preset_switch_on(base)
    assert not container.isHidden()
    base.preferences_page.show_presets_switch.setChecked(False)
    assert container.isHidden()