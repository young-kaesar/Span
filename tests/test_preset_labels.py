import pytest


@pytest.mark.parametrize(
    "typed, saved",
    [
        pytest.param("   Deep work   ", "Deep work", id="test1"),
        pytest.param("bro   ", "bro", id="test2"),
        pytest.param("two  words", "two  words", id="test3") #* Space inside stay
    ]
)
def test_committing_a_preset_label_strips_the_spaces(base, typed, saved):
    field = base.preferences_page.preset_time_labels[1]
    field.setText(typed)
    field.editingFinished.emit()
    assert field.text() == saved
    assert base.prefs.get("preset_label_01") == saved
    assert base.preferences_page.preset_buttons[1].text() == f"00:30:00\n{saved}"


def test_spaces_added_to_an_already_saved_label_are_still_removed_from_the_field(base):
    field = base.preferences_page.preset_time_labels[1]
    field.setText("Reading Session")
    field.editingFinished.emit()

    field.setText("Reading Session     ")
    field.editingFinished.emit()
    assert field.text() == "Reading Session"