from array import array

from PyQt6.QtCore import QObject, QIODevice, QTimer, QUrl, pyqtProperty
from PyQt6.QtMultimedia import QAudioDecoder, QAudioFormat, QAudioSink, QMediaDevices

SAMPLE_RATE = 48000
CHANNELS = 2
FRAME_BYTES = CHANNELS * 4 #* 4: a float

#* How far ahead the sound is prepared. Longer survives a busier window, but volume changes are heard later
BUFFER_MS = 150
#* Every volume change is spread over this long, so not even an instant one clicks
RAMP_FRAMES = SAMPLE_RATE * 30 // 1000
#* After going silent. Long enough for what was already prepared to be heard
OUTPUT_OFF_AFTER_MS = 1000


def audio_format() -> QAudioFormat:
    audio = QAudioFormat()
    audio.setSampleRate(SAMPLE_RATE)
    #* Not setChannelCount(): it leaves the two channels unlabeled instead of left and right
    audio.setChannelConfig(QAudioFormat.ChannelConfig.ChannelConfigStereo)
    audio.setSampleFormat(QAudioFormat.SampleFormat.Float)
    return audio


class SoundFile(QObject):
    """A whole sound in memory. Its samples stay empty until it's decoded, which takes a moment"""

    def __init__(self, path):
        super().__init__()
        self.path = path
        self.samples = array("f")
        self.decoded = bytearray()
        self.decoder = None


    def load(self) -> None:
        if self.decoder is not None:
            return
        self.decoder = QAudioDecoder(self)
        self.decoder.setAudioFormat(audio_format())
        self.decoder.setSource(QUrl.fromLocalFile(str(self.path)))
        self.decoder.bufferReady.connect(self.on_buffer_ready)
        self.decoder.finished.connect(self.on_finished)
        self.decoder.start()


    def on_buffer_ready(self) -> None:
        buffer = self.decoder.read()
        data = buffer.constData()
        data.setsize(buffer.byteCount())
        self.decoded += data.asstring()


    def on_finished(self) -> None:
        self.samples.frombytes(self.decoded)
        self.decoded.clear()


class Track:
    """A sound and how far into it the playback is"""

    def __init__(self, sound: SoundFile):
        self.sound = sound
        self.position = 0


    #* Up to "count" samples. Fewer when it reaches the end, where it goes back to the beginning
    def take(self, count: int) -> array:
        part = self.sound.samples[self.position:self.position + count]
        self.position = (self.position + len(part)) % len(self.sound.samples)
        return part


class LoopStream(QIODevice):
    """What the audio output reads from. The volume moves a little on every sample: Qt's own volume
    moves in steps, and each one is a click that sounds without high frequencies can't hide."""

    def __init__(self, parent: QObject):
        super().__init__(parent)
        self.volume = 1.0
        #* Changing it is always safe: the current track goes silent before the other one comes in
        self.wanted: Track | None = None
        self.start_from_silence()
        self.open(QIODevice.OpenModeFlag.ReadOnly | QIODevice.OpenModeFlag.Unbuffered)


    def start_from_silence(self) -> None:
        self.current: Track | None = None
        self.gain = 0.0
        self.target = 0.0
        self.ramp_left = 0


    def isSequential(self) -> bool:
        return True


    def bytesAvailable(self) -> int:
        return SAMPLE_RATE * FRAME_BYTES #* Endless


    def readData(self, max_bytes: int) -> bytes:
        return self.render(max_bytes // FRAME_BYTES).tobytes()


    def writeData(self, _data) -> int:
        return -1


    def render(self, frames: int) -> array:
        count = frames * CHANNELS
        out = array("f")
        while len(out) < count:
            out += self.next_part(count - len(out))
        return out


    def next_part(self, count: int) -> array:
        if self.current is not self.wanted and self.gain == 0:
            self.current = self.wanted
        if self.current is None or not self.current.sound.samples:
            return array("f", bytes(count * 4))

        target = self.volume if self.current is self.wanted else 0.0
        if target != self.target:
            self.target = target
            self.ramp_left = RAMP_FRAMES
        if self.ramp_left:
            return self.ramp(self.current.take(min(count, self.ramp_left * CHANNELS)))
        gain = self.gain
        return array("f", [sample * gain for sample in self.current.take(count)])


    def ramp(self, part: array) -> array:
        gain = self.gain
        step = (self.target - gain) / self.ramp_left
        for i in range(0, len(part), CHANNELS):
            gain += step
            for channel in range(CHANNELS):
                part[i + channel] *= gain
        self.ramp_left -= len(part) // CHANNELS
        self.gain = gain if self.ramp_left else self.target
        return part


class LoopPlayer(QObject):
    """Plays a sound over and over, without a click when it starts, stops, or changes volume"""

    def __init__(self, parent: QObject):
        super().__init__(parent)
        self.stream = LoopStream(self)
        self.track: Track | None = None
        self.playing = False
        self.sink: QAudioSink | None = None
        self.device_id = None

        self.devices = QMediaDevices(self)
        self.devices.audioOutputsChanged.connect(self.follow_default_device)

        self.output_off_timer = QTimer(self)
        self.output_off_timer.setSingleShot(True)
        self.output_off_timer.timeout.connect(self.close_output)


    def set_source(self, path) -> None:
        self.stop()
        self.track = None if path is None else Track(SoundFile(path))


    def play(self) -> None:
        if self.track is None:
            return
        self.playing = True
        self.track.sound.load()
        self.stream.wanted = self.track
        self.output_off_timer.stop()
        if self.sink is None:
            self.open_output()


    #* Keeps the output on without a sound. Calling it again extends it
    def play_silence(self, duration_ms: int) -> None:
        if self.playing:
            return
        if self.sink is None:
            self.open_output()
        self.output_off_timer.start(duration_ms)


    #* play() carries on from here
    def pause(self) -> None:
        self.playing = False
        self.stream.wanted = None
        if self.sink is not None:
            self.output_off_timer.start(OUTPUT_OFF_AFTER_MS)


    #* play() starts over
    def stop(self) -> None:
        self.pause()
        if self.track is not None:
            self.track = Track(self.track.sound)

    #> ――――――――――――――― VOLUME ―――――――――――――――

    def get_volume(self) -> float:
        return self.stream.volume


    def set_volume(self, volume: float) -> None:
        self.stream.volume = volume


    volume = pyqtProperty(float, get_volume, set_volume)

    #> ――――――――――――――― OUTPUT ―――――――――――――――

    def open_output(self) -> None:
        device = QMediaDevices.defaultAudioOutput()
        if device.isNull():
            return
        self.sink = QAudioSink(device, audio_format(), self)
        self.sink.setBufferSize(SAMPLE_RATE * FRAME_BYTES * BUFFER_MS // 1000)
        self.sink.start(self.stream)
        self.device_id = device.id()


    #* Silent at once, unlike stop()
    def close_output(self) -> None:
        if self.sink is not None:
            self.sink.stop()
            self.sink.deleteLater()
            self.sink = None
            self.stream.start_from_silence()


    #* Such as when headphones are plugged in
    def follow_default_device(self) -> None:
        if self.sink is not None and self.device_id != QMediaDevices.defaultAudioOutput().id():
            self.close_output()
        if self.playing and self.sink is None:
            self.open_output()
