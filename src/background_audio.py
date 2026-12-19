from PyQt6.QtCore import QObject, QUrl, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from config import BACKGROUND_SOUNDS

PREVIEW_FADE_MS = 4000
PREVIEW_FADE_OUT_AT_MS = 11000
PREVIEW_STOP_AT_MS = 15000

DUCK_FACTOR = 0.2

class BackgroundPlayer(QObject):
    def __init__(self, sound_key: str, prefs):
        super().__init__()
        self.prefs = prefs
        self.player = QMediaPlayer(self)
        self.output = QAudioOutput(self)

        self.player.setAudioOutput(self.output)
        self.player.setLoops(QMediaPlayer.Loops.Infinite)

        self.fade_effect_start = QPropertyAnimation(self.output, b"volume", self)
        self.fade_effect_end = QPropertyAnimation(self.output, b"volume", self)
        self.set_fading_effects()        

        self.preview_fade_out_timer = QTimer(self)
        self.preview_fade_out_timer.setSingleShot(True)
        self.preview_fade_out_timer.timeout.connect(self.fade_effect_end.start)

        self.preview_stop_timer = QTimer(self)
        self.preview_stop_timer.setSingleShot(True)
        self.preview_stop_timer.timeout.connect(self.stop_preview)

        self.set_sound(sound_key)

        self.prefs.changed_signal.connect(self.on_pref_changed)


    def on_pref_changed(self, key: str, _value) -> None:
        if key == "user_volume":
            self.apply_user_volume()


    def set_sound(self, key: str) -> None:
        path = BACKGROUND_SOUNDS.get(key)
        self.stop_preview()
        self.output.setMuted(path is None)
        if path is not None:
            self.player.setSource(QUrl.fromLocalFile(str(path)))
            self.output.setVolume(self.user_volume())


    def user_volume(self) -> float:
        return self.prefs.get(key="user_volume") / 100


    def apply_user_volume(self) -> None:
        self.fade_effect_start.stop()
        self.fade_effect_end.stop()
        self.set_fading_effects()
        self.output.setVolume(self.user_volume())


    def duck(self) -> None:
        self.output.setVolume(self.user_volume() * DUCK_FACTOR)


    def restore_volume(self) -> None:
        self.output.setVolume(self.user_volume())


    def play_preview(self) -> None:
        self.stop_preview()
        if self.output.isMuted():
            return

        self.set_fading_effects()
        self.output.setVolume(0.0)
        self.player.play()
        self.fade_effect_start.start()

        self.preview_fade_out_timer.start(PREVIEW_FADE_OUT_AT_MS)
        self.preview_stop_timer.start(PREVIEW_STOP_AT_MS)


    def stop_preview(self) -> None:
        self.preview_fade_out_timer.stop()
        self.preview_stop_timer.stop()
        self.fade_effect_start.stop()
        self.fade_effect_end.stop()
        self.player.stop()


    def set_fading_effects(self) -> None:
        self.fade_effect_start.setEasingCurve(QEasingCurve.Type.Linear)
        self.fade_effect_start.setDuration(PREVIEW_FADE_MS)
        self.fade_effect_start.setStartValue(0.0)
        self.fade_effect_start.setEndValue(self.user_volume())

        self.fade_effect_end.setEasingCurve(QEasingCurve.Type.Linear)
        self.fade_effect_end.setDuration(PREVIEW_FADE_MS)
        self.fade_effect_end.setStartValue(self.user_volume())
        self.fade_effect_end.setEndValue(self.user_volume() * DUCK_FACTOR)