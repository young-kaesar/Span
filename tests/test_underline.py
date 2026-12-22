import pytest
from PyQt6.QtCore import Qt

from config import CUSTOM_WARNING
from underline import Underline


@pytest.fixture
def dialog(qtbot, base):
    base.prefs.set("show_presets", True)
    base.prefs.set("warning_bfr_end", CUSTOM_WARNING)
    dialog = base.preferences_dialog
    dialog.show()
    dialog.activateWindow()
    qtbot.waitUntil(dialog.isActiveWindow)
    yield dialog
    dialog.close()


#* Each one's field, and the part of it that gets the focus
FIELDS = {
    "preset time": lambda d: (d.preset_time_fields[1], d.preset_time_fields[1].slots[2]),
    "preset label": lambda d: (d.preset_time_labels[1], d.preset_time_labels[1]),
    "custom time": lambda d: (d.custom_warning_box, d.custom_warning_box),
}


@pytest.mark.parametrize("name", FIELDS)
def test_underline_fades_in_and_out_with_the_focus(qtbot, dialog, name):
    field, part = FIELDS[name](dialog)
    lit = field.findChild(Underline).lit
    seen = []
    lit.valueChanged.connect(seen.append)

    part.setFocus()
    qtbot.waitUntil(lambda: lit.value == 1.0)
    part.clearFocus()
    qtbot.waitUntil(lambda: lit.value == 0.0)
    assert any(0 < value < 1 for value in seen)


def test_underline_stays_lit_between_the_slots_of_a_time(qtbot, dialog):
    field = dialog.preset_time_fields[1]
    field.slots[2].setFocus()
    qtbot.waitUntil(lambda: field.underline.lit.value == 1.0)
    seen = []
    field.underline.lit.valueChanged.connect(seen.append)
    qtbot.keyClick(field.slots[2], Qt.Key.Key_Left)
    assert field.slots[1].hasFocus()
    qtbot.wait(30)
    assert set(seen) <= {1.0}


def test_read_only_field_does_not_light_up(qtbot, base, dialog):
    base.prefs.set("show_presets", False)
    label = dialog.preset_time_labels[1]
    label.setFocus()
    assert label.hasFocus()
    qtbot.wait(30)
    assert label.findChild(Underline).lit.value == 0.0
