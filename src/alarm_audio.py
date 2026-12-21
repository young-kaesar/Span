from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer, QSoundEffect
from config import ALARM_SOUNDS, PREVIEW_LOOP

#* On top of the "System Sounds" volume. At full volume this short sound is startling
NOTIFICATION_VOLUME = 0.5


class AlarmPlayer(QObject):
    """The alarm itself. Not a QSoundEffect: Linux plays those at the "System Sounds" volume,
    so the alarm would be nearly silent for anyone who keeps that low."""

    def __init__(self, sound_key: str):
        super().__init__()
        self.player = QMediaPlayer(self)
        self.output = QAudioOutput(self)
        self.player.setAudioOutput(self.output)
        self.set_sound(sound_key)


    def set_sound(self, key: str) -> None:
        path = ALARM_SOUNDS.get(key)
        self.player.stop()
        self.output.setMuted(path is None)
        if path is not None:
            self.player.setSource(QUrl.fromLocalFile(str(path)))


    def play_preview(self) -> None:
        self._play(PREVIEW_LOOP) #* 3


    def play_infinite_loop(self) -> None:
        self._play(QMediaPlayer.Loops.Infinite)


    def stop_playing(self) -> None:
        self.player.stop()


    def _play(self, loops: int) -> None:
        self.player.stop()
        if self.output.isMuted():
            return
        self.player.setLoops(loops)
        self.player.play()


class NotificationSound(QObject):
    """The short sound that comes with a notification. Follows the "System Sounds" volume,
    like any other app's notifications."""

    def __init__(self, sound_key: str):
        super().__init__()
        self.effect = QSoundEffect(self)
        self.effect.setSource(QUrl.fromLocalFile(str(ALARM_SOUNDS[sound_key])))
        self.effect.setVolume(NOTIFICATION_VOLUME)


    def play(self) -> None:
        self.effect.play()
