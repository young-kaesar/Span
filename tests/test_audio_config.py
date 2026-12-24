from unittest.mock import Mock

from config import ALARM_SOUNDS, BACKGROUND_SOUNDS, NOTIFICATION_SOUND


def test_sound_files_exist():
    paths = [*ALARM_SOUNDS.values(), *BACKGROUND_SOUNDS.values(), NOTIFICATION_SOUND]
    assert [path.name for path in paths if not path.is_file()] == []


#* It used to stay on the output from launch, so it rang unheard once headphones were turned off
def test_alarm_follows_the_default_output(base):
    alarm = base.timer_page.alarm_sound
    alarm.output = Mock()
    alarm.devices.audioOutputsChanged.emit()
    alarm.output.setDevice.assert_called_once()
