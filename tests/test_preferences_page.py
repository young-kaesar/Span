from tests.conftest import press_preferences_btn, press_back_btn


def test_pref_btn_takes_to_pref_page(qtbot, base):
    assert base.stack.currentWidget() == base.timer_page
    press_preferences_btn(qtbot, base)
    assert base.stack.currentWidget() == base.preferences_page


def test_back_btn_on_pref_page_goes_back(qtbot, base):
    press_preferences_btn(qtbot, base)
    assert base.stack.currentWidget() == base.preferences_page

    press_back_btn(qtbot, base)
    assert base.stack.currentWidget() == base.timer_page
    
