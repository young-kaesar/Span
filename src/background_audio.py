from enum import Enum, auto

from PyQt6.QtCore import QObject, QUrl, QTimer, QPropertyAnimation
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from config import BACKGROUND_SOUNDS

#* For anything that turns the sound on, off, down or back up
QUICK_FADE_MS = 500

PREVIEW_FADE_MS = 4000
PREVIEW_FADE_OUT_AT_MS = 11000
PREVIEW_STOP_AT_MS = 15000

DUCK_FACTOR = 0.2


class Mode(Enum):
    STOPPED = auto()
    PAUSED = auto()
    PLAYING = auto()
    PREVIEW = auto()


class BackgroundPlayer(QObject):
    """Never starts or ends abruptly. play(), pause(), stop() and set_sound() only say what is wanted;
    whatever is playing fades out first, and then settle() makes it happen."""

    def __init__(self, sound_key: str, prefs):
        super().__init__()
        self.prefs = prefs
        self.player = QMediaPlayer(self)
        self.output = QAudioOutput(self)

        self.player.setAudioOutput(self.output)
        self.player.setLoops(QMediaPlayer.Loops.Infinite)

        self.mode = Mode.STOPPED
        self.path = None
        self.loaded_path = None
        #* Who wants it low right now. It only comes back up once nobody does
        self.duck_reasons: set[str] = set()

        self.turning_off = False
        self.fade = QPropertyAnimation(self.output, b"volume", self)
        self.fade.finished.connect(self.on_fade_finished)

        self.preview_fade_out_timer = QTimer(self)
        self.preview_fade_out_timer.setSingleShot(True)
        self.preview_fade_out_timer.timeout.connect(self.fade_preview_out)

        self.preview_stop_timer = QTimer(self)
        self.preview_stop_timer.setSingleShot(True)
        self.preview_stop_timer.timeout.connect(self.stop)

        self.set_sound(sound_key)

        self.prefs.changed_signal.connect(self.on_pref_changed)

    #> ――――――――――――――― WHAT IS WANTED ―――――――――――――――

    #* Leaves it stopped: the caller decides whether the new sound should play
    def set_sound(self, key: str) -> None:
        self.path = BACKGROUND_SOUNDS.get(key)
        self.change_mode(Mode.STOPPED)


    def play(self) -> None:
        if self.path is not None:
            self.change_mode(Mode.PLAYING)


    def pause(self) -> None:
        if self.mode is Mode.PLAYING:
            self.change_mode(Mode.PAUSED)


    def stop(self) -> None:
        self.change_mode(Mode.STOPPED)


    def play_preview(self) -> None:
        if self.path is not None:
            self.change_mode(Mode.PREVIEW)

    #> ――――――――――――――― MAKING IT HAPPEN ―――――――――――――――

    def change_mode(self, mode: Mode) -> None:
        self.mode = mode
        self.preview_fade_out_timer.stop()
        self.preview_stop_timer.stop()

        carries_on = mode is Mode.PLAYING and self.path == self.loaded_path
        if self.is_audible() and not carries_on:
            if not self.turning_off:
                self.turning_off = True
                self.fade_to(0.0)
            return
        self.settle()


    def settle(self) -> None:
        self.turning_off = False
        self.fade.stop()
        if self.path != self.loaded_path:
            self.player.stop()
            self.loaded_path = self.path
            if self.path is not None:
                self.player.setSource(QUrl.fromLocalFile(str(self.path)))

        if self.mode is Mode.STOPPED:
            self.player.stop()
        elif self.mode is Mode.PAUSED:
            self.player.pause()
        elif self.mode is Mode.PLAYING:
            self.fade_in(QUICK_FADE_MS)
        elif self.mode is Mode.PREVIEW:
            self.player.stop() #* Always from the beginning
            self.fade_in(PREVIEW_FADE_MS)
            self.preview_fade_out_timer.start(PREVIEW_FADE_OUT_AT_MS)
            self.preview_stop_timer.start(PREVIEW_STOP_AT_MS)


    def is_playing(self) -> bool:
        return self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState


    def is_audible(self) -> bool:
        return self.is_playing() and self.output.volume() > 0

    #> ――――――――――――――― VOLUME ―――――――――――――――

    #* From wherever the volume is, so turning it back on mid fade-out simply rises again
    def fade_in(self, duration_ms: int) -> None:
        if not self.is_playing():
            self.output.setVolume(0.0)
            self.player.play()
        self.fade_to(self.level(), duration_ms)


    def fade_to(self, volume: float, duration_ms: int = QUICK_FADE_MS) -> None:
        self.fade.stop()
        self.fade.setDuration(duration_ms)
        self.fade.setStartValue(self.output.volume())
        self.fade.setEndValue(volume)
        self.fade.start()


    def on_fade_finished(self) -> None:
        if self.turning_off:
            self.settle()


    def fade_preview_out(self) -> None:
        self.fade_to(self.level() * DUCK_FACTOR, PREVIEW_FADE_MS)


    #* The volume it should have while on
    def level(self) -> float:
        volume = self.prefs.get(key="user_volume") / 100
        return volume * DUCK_FACTOR if self.duck_reasons else volume


    def is_on(self) -> bool:
        return self.mode in (Mode.PLAYING, Mode.PREVIEW) and not self.turning_off


    #* Right away instead of fading, so it keeps up with the slider being dragged
    def on_pref_changed(self, key: str, _value) -> None:
        if key == "user_volume" and self.is_on():
            self.fade.stop()
            self.output.setVolume(self.level())


    def duck(self, reason: str) -> None:
        self.duck_reasons.add(reason)
        if self.is_on():
            self.fade_to(self.level())


    def unduck(self, reason: str) -> None:
        self.duck_reasons.discard(reason)
        if self.is_on():
            self.fade_to(self.level())
