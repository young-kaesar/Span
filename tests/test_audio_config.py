from config import ALARM_SOUNDS, BACKGROUND_SOUNDS, NOTIFICATION_SOUND


def test_sound_files_exist():
    paths = [*ALARM_SOUNDS.values(), *BACKGROUND_SOUNDS.values(), NOTIFICATION_SOUND]
    assert [path.name for path in paths if not path.is_file()] == []
