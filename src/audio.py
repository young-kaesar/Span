from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtMultimedia import QSoundEffect, QMediaDevices
from .config import ALARM_SOUNDS, INFINITE_LOOP, PREVIEW_LOOP


class AlarmPlayer(QObject):
    def __init__(self, sound_key: str):
        super().__init__()
        self.effect = QSoundEffect(self)
        # self.effect.setAudioDevice(QMediaDevices.defaultAudioOutput())
        self.set_sound(sound_key)


    def set_sound(self, key: str) -> None:
        path = ALARM_SOUNDS.get(key)
        self.effect.stop()
        self.effect.setMuted(path is None)
        if path is not None:
            self.effect.setSource(QUrl.fromLocalFile(str(path)))


    def play_preview(self) -> None:
        self._play(PREVIEW_LOOP) #* 3


    def play_infinite_loop(self) -> None:
        self._play(INFINITE_LOOP)

    
    def play_once(self) -> None:
        self._play(loop=None)


    def stop_playing(self) -> None:
        self.effect.stop()


    def _play(self, loop: int | None) -> None:
        self.effect.stop()
        if self.effect.isMuted():
            return
        if loop:
            self.effect.setLoopCount(loop)
        self.effect.play()
