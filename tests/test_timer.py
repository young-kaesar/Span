import pytest
from PyQt6.QtGui import QValidator
from tests.conftest import set_fields, get_fields, press_start


@pytest.mark.parametrize(
    "h, m, s",
    [
        pytest.param("", "", "", id="all_empty"),
        pytest.param("00", "", "", id="hours_zeros_others_empty"),
        pytest.param("", "0", "", id="minutes_zero_others_empty"),
        pytest.param("00", "00", "00", id="all_zeros"),
    ]
)
def test_zero_or_empty_fails_to_start(qtbot, window, h, m, s):
    set_fields(window, h, m, s)
    press_start(qtbot, window)
    assert not window.timer.isActive()


@pytest.mark.parametrize(
    "txt_input, state",
    [
        pytest.param("3", QValidator.State.Acceptable, id="3_valid"),
        pytest.param("23", QValidator.State.Acceptable, id="23_valid"),
        pytest.param("24", QValidator.State.Invalid, id="24_invalid"),
        pytest.param("a", QValidator.State.Invalid, id="not_number_invalid"),
    ]
)
def test_hours_validator(window, txt_input, state):
    assert window.hours_field.validator().validate(txt_input, len(txt_input))[0] == state


@pytest.mark.parametrize(
    "start, expected",
    [
        pytest.param(("01", "00", "00"), ("00", "59", "59"), id="1h_to_59min59sec"),
        pytest.param(("00", "01", "00"), ("00", "00", "59"), id="1min_to_59sec"),
        pytest.param(("10", "00", "00"), ("09", "59", "59"), id="10h_to_9h59min59sec"),        
    ]
)
def test_tick(qtbot, window, start, expected):
    set_fields(window, *start)
    press_start(qtbot, window)
    #* Updates the digits fields using the real app's method
    window.update_display_time()
    assert get_fields(window) == expected