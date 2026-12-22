from array import array

import pytest

from loop_player import CHANNELS, RAMP_FRAMES, LoopStream, SoundFile, Track


def make_track(samples) -> Track:
    sound = SoundFile("unused")
    sound.samples.extend(samples)
    return Track(sound)


@pytest.fixture
def stream(qapp):
    return LoopStream(None)


#* Constant sounds, so any difference between two samples comes from the volume
def test_no_volume_change_is_abrupt(stream):
    loud, louder = make_track([0.5] * 1000), make_track([1.0] * 1000)
    out = array("f")
    for wanted, volume in [(loud, 1.0), (loud, 0.2), (louder, 1.0), (None, 1.0)]:
        stream.wanted, stream.volume = wanted, volume
        #* Not a multiple of the ramp, like the output's own requests
        for _ in range(8):
            out += stream.render(500)
        assert out[-1] == pytest.approx(wanted.sound.samples[0] * volume if wanted else 0)

    jumps = [abs(after - before) for before, after in zip(out, out[CHANNELS:])]
    assert max(jumps) < 1.01 / RAMP_FRAMES


def test_loops_and_resumes_where_it_was(stream):
    track = make_track(array("f", range(10)))
    stream.wanted, stream.gain, stream.target, stream.current = track, 1.0, 1.0, track
    assert list(stream.render(6)) == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 1]

    stream.wanted = None
    stream.render(RAMP_FRAMES + 10)
    paused_at = track.position
    stream.wanted = track
    stream.render(1)
    assert track.position == (paused_at + CHANNELS) % 10
