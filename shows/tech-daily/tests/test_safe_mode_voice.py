"""Safe Mode's sounds and Norbert's voice, with a made-up speaker in place of the model."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

SHOW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHOW))
from safemode import sfx, timing, write  # noqa: E402


# ---------------------------------------------------------------- the sounds

@pytest.mark.parametrize("samples", [0, 1, 137, 24001])
def test_room_tone_exact_samples_and_rate(samples):
    assert sfx.RATE == 24000 and sfx.room_tone(samples).shape == (samples,)


@pytest.mark.parametrize("beat", [*write.BEATS, "audience laughs", "big laugh", "crowd gasps", "groans, then laughs", "A sad Trombone"])
def test_cue_covers_every_write_beat_and_named_cues(beat):
    sound = sfx.cue(beat, timing.beat_seconds(beat))
    assert sound.dtype == np.float32 and sound.ndim == 1 and np.isfinite(sound).all()
    assert 0.2 < np.abs(sound).max() < 1 and 0.5 < len(sound) / sfx.RATE < 3


def test_a_beat_sounds_the_same_every_time():
    assert np.array_equal(sfx.cue("crowd gasps", 1.2), sfx.cue("crowd gasps", 1.2)) and np.array_equal(sfx.cue("groans", 1.6), sfx.cue("groans", 1.6))


def test_a_beat_without_a_sound_is_silent():
    assert sfx.cue("not a cue", 1.0) is None


def test_different_beats_sound_different():
    sounds = [sfx.cue(beat, 1.2) for beat in write.BEATS if beat not in ("applause", "cheer")]   # those two are one sound
    assert all(len(a) != len(b) or not np.allclose(a, b) for i, a in enumerate(sounds) for b in sounds[:i])


def _pitch(sound: np.ndarray) -> float:
    """The loudest frequency."""
    return float(np.fft.rfftfreq(len(sound), 1 / sfx.RATE)[np.abs(np.fft.rfft(sound)).argmax()])


def test_error_chime_and_dial_up_are_nonempty():
    chime, modem = sfx.error_chime(), sfx.dial_up()
    assert _pitch(chime[:int(0.18 * sfx.RATE)]) > _pitch(chime[int(0.45 * sfx.RATE):])   # two notes, falling
    assert len(modem) > sfx.RATE and np.isfinite(modem).all() and np.abs(modem).max() > 0.1


def test_a_big_laugh_is_louder():
    assert np.abs(sfx.cue("big laugh", 2.2)).max() > np.abs(sfx.cue("audience laughs", 1.6)).max()
