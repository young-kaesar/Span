from PyQt6.QtCore import QPoint, Qt


#* Far from the circle and the text, where a plain QRadioButton ignores clicks
def test_whole_row_picks_the_sound(qtbot, base):
    dialog = base.preferences_dialog.alarm_sound_dialog
    dialog.show()
    row = dialog.radio_buttons["alarm3"]
    assert row.chosen.value == 0.0

    qtbot.mouseClick(row, Qt.MouseButton.LeftButton, pos=QPoint(row.width() - 3, 3))
    assert row.isChecked()
    assert base.prefs.get(key="alarm_sound") == "alarm3"
    qtbot.waitUntil(lambda: row.chosen.value == 1.0)
