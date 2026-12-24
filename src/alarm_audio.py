from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer, QSoundEffect
from config import ALARM_SOUNDS, NOTIFICATION_SOUND, PREVIEW_LOOP
from loop_player import LoopPlayer

#* On top of the "System Sounds" volume. At full volume this short sound is startling
NOTIFICATION_VOLUME = 0.5

#* How long before the notification to start waking the output up
WAKE_OUTPUT_SECS = 3
#* Since the last wake_output(), which comes a second before the sound. Long enough to cover it too
KEEP_AWAKE_MS = 3000


class AlarmPlayer(QObject):
    """The alarm itself. Not a QSoundEffect: Linux plays those at the "System Sounds" volume,
    so the alarm would be nearly silent for anyone who keeps that low."""

    def __init__(self, sound_key: str, prefs):
        super().__init__()
        self.prefs = prefs
        self.player = QMediaPlayer(self)
        self.output = QAudioOutput(self)
        self.player.setAudioOutput(self.output)
        self.apply_volume()
        self.set_sound(sound_key)

        #* QAudioOutput stays on the output it started with, even after headphones are plugged in
        self.devices = QMediaDevices(self)
        self.devices.audioOutputsChanged.connect(self.follow_default_device)

        self.prefs.changed_signal.connect(self.on_pref_changed)


    def on_pref_changed(self, key: str, _value) -> None:
        if key == "alarm_volume":
            self.apply_volume()


    def follow_default_device(self) -> None:
        self.output.setDevice(QMediaDevices.defaultAudioOutput())


    def apply_volume(self) -> None:
        self.output.setVolume(self.prefs.get(key="alarm_volume") / 100)


    def set_sound(self, key: str) -> None:
        path = ALARM_SOUNDS.get(key)
        self.player.stop()
        self.output.setMuted(path is None)
        if path is not None:
            self.player.setSource(QUrl.fromLocalFile(str(path)))


    def play_preview(self) -> None:
        self._play(PREVIEW_LOOP)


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

    def __init__(self):
        super().__init__()
        self.effect = QSoundEffect(self)
        self.effect.setSource(QUrl.fromLocalFile(str(NOTIFICATION_SOUND)))
        self.effect.setVolume(NOTIFICATION_VOLUME)
        self.waker = LoopPlayer(self)


    #* Outputs sleep after a few seconds of silence, and Bluetooth ones take a moment to wake up.
    #* This sound is so short that it would be over, or half over, by then
    def wake_output(self) -> None:
        self.waker.play_silence(KEEP_AWAKE_MS)


    def play(self) -> None:
        self.effect.play()
