from PyQt6.QtCore import QObject, QUrl, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from .config import BACKGROUND_SOUNDS


class BackgroundPlayer(QObject):
    def __init__(self, sound_key: str):
        super().__init__()
        self.player = QMediaPlayer(self)
        self.output = QAudioOutput(self)

        self.player.setAudioOutput(self.output)
        self.player.setLoops(QMediaPlayer.Loops.Infinite)

        self.set_sound(sound_key)

        self.fade_effect_start = QPropertyAnimation(self.output, b"volume")
        self.fade_effect_end = QPropertyAnimation(self.output, b"volume")
        

        self.timer = QTimer(self)
        self.timer.setInterval(1000)



    def set_sound(self, key: str) -> None:
        path = BACKGROUND_SOUNDS.get(key)
        self.player.stop()
        self.output.setMuted(path is None)
        if path is not None:
            self.player.setSource(QUrl.fromLocalFile(str(path)))


    def play_preview(self) -> None:
        self.player.stop()
        self.output.setVolume(0.0)

        self.timer.start()
        self.player.play()
        self.fade_effect_start.start()

        self.timer.singleShot(11000, self.fade_effect_end.start)
        self.timer.singleShot(15000, self.player.stop)
        self.timer.stop()

        self.output.setVolume(1.0)


    def set_fading_effects(self):
        self.fade_effect_start.setEasingCurve(QEasingCurve.Type.Linear)
        self.fade_effect_start.setDuration(4000)
        self.fade_effect_start.setStartValue(0.0)
        self.fade_effect_start.setEndValue(1.0)

        self.fade_effect_end.setEasingCurve(QEasingCurve.Type.Linear)
        self.fade_effect_end.setDuration(4000)
        self.fade_effect_end.setStartValue(1.0)
        self.fade_effect_end.setEndValue(0.1)