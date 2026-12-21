import pytest
from PyQt6.QtMultimedia import QMediaPlayer

import background_audio
from config import BACKGROUND_SOUNDS
from tests.conftest import make_base, set_timer_fields, press_start_btn, tick

State = QMediaPlayer.PlaybackState


class SilentPlayer:
    """Stands in for QMediaPlayer, so nothing is heard"""
    Loops, PlaybackState = QMediaPlayer.Loops, State

    def __init__(self, _parent):
        self.state, self.source = State.StoppedState, None

    def setAudioOutput(self, _output): pass
    def setLoops(self, _loops): pass
    def setSource(self, url): self.source = url.toLocalFile()
    def playbackState(self): return self.state
    def play(self): self.state = State.PlayingState
    def pause(self): self.state = State.PausedState
    def stop(self): self.state = State.StoppedState


@pytest.fixture
def base(qtbot, settings_path, monkeypatch):
    monkeypatch.setattr(background_audio, "QMediaPlayer", SilentPlayer)
    window = make_base(qtbot, settings_path)
    window.prefs.set("background_noise", "background1")
    return window


def volume(base) -> float:
    return pytest.approx(base.timer_page.background_noise.output.volume(), abs=0.001)


#* Jumps to a point of the running fade instead of waiting for it
def fade_until(base, part: float) -> None:
    fade = base.timer_page.background_noise.fade
    fade.setCurrentTime(round(fade.duration() * part))


def start_playing(qtbot, base, seconds="50") -> None:
    set_timer_fields(base, s=seconds)
    press_start_btn(qtbot, base)
    assert volume(base) == 0
    fade_until(base, 1)
    assert volume(base) == 0.5


def test_fades_out_when_the_time_is_up(qtbot, base):
    player = base.timer_page.background_noise.player
    start_playing(qtbot, base, seconds="1")
    tick(base)
    #* Still sounding under the alarm, on its way out
    fade_until(base, 0.5)
    assert volume(base) == 0.25
    assert player.state == State.PlayingState
    fade_until(base, 1)
    assert player.state == State.PausedState


def test_resuming_mid_fade_out_rises_from_there(qtbot, base):
    start_playing(qtbot, base)
    press_start_btn(qtbot, base)
    fade_until(base, 0.5)
    press_start_btn(qtbot, base)
    assert volume(base) == 0.25
    fade_until(base, 1)
    assert volume(base) == 0.5
    assert base.timer_page.background_noise.player.state == State.PlayingState


def test_low_while_the_alarm_dialog_is_open(qtbot, base):
    start_playing(qtbot, base)
    dialog = base.preferences_dialog.alarm_sound_dialog
    dialog.open()
    assert volume(base) == 0.5
    fade_until(base, 1)
    assert volume(base) == 0.1

    #* The "ending soon" notification also lowers it. Ending first, it doesn't bring it back up
    base.timer_page.background_noise.duck("warning")
    base.timer_page.on_warning_over()
    fade_until(base, 1)
    assert volume(base) == 0.1

    dialog.close()
    fade_until(base, 1)
    assert volume(base) == 0.5


def test_closing_the_alarm_dialog_does_not_start_the_sound(base):
    dialog = base.preferences_dialog.alarm_sound_dialog
    dialog.open()
    dialog.close()
    assert base.timer_page.background_noise.player.state == State.StoppedState


def test_a_new_sound_waits_for_the_old_one_to_fade_out(qtbot, base):
    player = base.timer_page.background_noise.player
    start_playing(qtbot, base)
    base.prefs.set("background_noise", "background2")
    assert player.source == str(BACKGROUND_SOUNDS["background1"])
    base.timer_page.play_background_noise_if_wanted()
    fade_until(base, 1)
    assert player.source == str(BACKGROUND_SOUNDS["background2"])
    assert player.state == State.PlayingState
    fade_until(base, 1)
    assert volume(base) == 0.5
