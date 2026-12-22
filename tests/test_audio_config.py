import pytest
from config import ALARM_SOUNDS, BACKGROUND_SOUNDS, NOTIFICATION_SOUND
from PyQt6.QtCore import QUrl


@pytest.mark.parametrize("label, path", ALARM_SOUNDS.items(), ids=list(ALARM_SOUNDS))
def test_default_alarm_files_exists(label, path):
    assert path.exists()
    assert path.is_file()


def test_background_files_exist():
    assert [path.name for path in BACKGROUND_SOUNDS.values() if not path.is_file()] == []


def test_notification_file_exists():
    assert NOTIFICATION_SOUND.is_file()


@pytest.mark.parametrize("label, path", ALARM_SOUNDS.items(), ids=list(ALARM_SOUNDS))
def test_alarm_file_is_wav(label, path):
    assert path.suffix == ".wav"


# def test_select_alarm_sound_changes_source(window):
#     #* Assigning the second alarm audio 
#     label, path = list(ALARM_SOUNDS.items())[1]
#     window.alarm_sound_options.setCurrentText(label)
#     assert window.alarm_sound.source() == QUrl.fromLocalFile(str(path))
