"""An episode after its script: the sound mix, the video, the film and report commands."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

SHOW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHOW))
from safemode import sfx, stage, timing, video, voice  # noqa: E402

SCRIPT = {"title": "The Free Printer", "logline": "A printer wants a word.", "end_card": ["Would you print?"], "segments": [
    {"name": "The printer", "hook": "It is free. Run.", "card": {"type": "stat", "title": "Printer", "big": "$0", "label": "until the ink", "button": "Oh no"},
     "lines": [{"text": "A printer is free.", "mood": "happy", "direction": "Taps the microphone.", "beat": "rimshot"}, {"text": "I read the ink's terms.", "mood": "deadpan"}]}]}


def speaker(text: str, pace: float):
    """In place of the model: a loud half second, a quiet one, and a loud one."""
    loud, quiet = np.full(sfx.RATE // 2, 0.4, np.float32), np.full(sfx.RATE // 2, 0.02, np.float32)
    return np.concatenate([loud, quiet, loud]), sfx.RATE


def recorded(folder: Path) -> stage.Show:
    voice.record(folder, SCRIPT, speak=speaker)
    return stage.Show(timing.apply_timing(folder, json.loads(json.dumps(SCRIPT))))


def loudness(sound: np.ndarray, start: float, end: float) -> float:
    return float(np.sqrt(np.mean(sound[round(start * sfx.RATE):round(end * sfx.RATE)] ** 2)))


# ---------------------------------------------------------------- the sound and the picture

def test_mix_has_exact_samples_and_mouth_from_voice(tmp_path):
    show = recorded(tmp_path)
    sound = video.mix(show, tmp_path)
    assert len(sound) == round(show.duration * 24000) and sound.dtype == np.float32 and np.abs(sound).max() < 1
    assert len(show.mouth) == round(show.duration * 24)

    def opened(start, end):
        frames = show.mouth[round(start * 24):round(end * 24)]
        return sum(frames) / len(frames)
    for row in show.rows:
        at = row["start"]
        assert opened(at + 0.05, at + 0.45) > 0.6 and opened(at + 1.05, at + 1.45) > 0.6   # shut now and then, even in a long sound
        assert opened(at + 0.6, at + 0.9) == 0 and opened(at + row["speech"] + 0.1, at + row["speech"] + 0.3) == 0
    assert not any(show.mouth[:round(stage.LEAD * 24) - 1]) and not any(show.mouth[round(show.end * 24):])   # the applause isn't him


def test_mix_puts_the_sounds_where_they_belong(tmp_path):
    show = recorded(tmp_path)
    sound = video.mix(show, tmp_path)
    first, second = show.rows
    after = first["start"] + first["speech"]
    assert loudness(sound, 0.3, 1.2) > 0.05                                             # applause as he walks on
    assert loudness(sound, second["start"] + 0.05, second["start"] + 0.45) > 0.3        # his voice
    assert loudness(sound, after + 0.1, after + 0.6) > 0.05                              # the rimshot, after the line
    assert loudness(sound, second["start"] + second["speech"] + 0.02, show.end - 0.32) < 0.03   # a line without a beat ends quietly
    assert loudness(sound, show.end, show.end + 1.5) > 0.05                              # applause as he leaves


def test_loud_sound_is_rounded_off_and_never_clips():
    sound = video._loud(np.linspace(-3, 3, 6001, dtype=np.float32))
    assert np.abs(sound).max() <= 0.7 + 1e-6 and (np.diff(sound) >= -1e-6).all()   # still rising all the way
    assert np.allclose(video._loud(np.array([0.1, -0.1])), [0.2, -0.2])


def test_a_silent_recording_keeps_the_mouth_shut():
    assert video._mouth(np.zeros(24000, np.float32), 24) == [False] * 24


@pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg is not here")
def test_render_two_seconds_when_ffmpeg_present(tmp_path):
    show = recorded(tmp_path)
    out = tmp_path / "clip.mp4"
    video.render(show, video.mix(show, tmp_path), out, stop=2)
    asked = ["ffprobe", "-v", "error", "-count_frames", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,nb_read_frames:format=duration", "-of", "json"]
    found = json.loads(subprocess.run([*asked, str(out)], check=True, capture_output=True, text=True).stdout)
    picture, sound = (next(stream for stream in found["streams"] if stream["codec_type"] == kind) for kind in ("video", "audio"))
    assert (picture["codec_name"], picture["width"], picture["height"], picture["r_frame_rate"], picture["nb_read_frames"]) == ("h264", 1280, 720, "24/1", "48")
    assert sound["codec_name"] == "aac" and float(found["format"]["duration"]) == pytest.approx(2, abs=0.1)


def test_a_failing_ffmpeg_is_an_error(tmp_path, monkeypatch):
    fake = tmp_path / "bin" / "ffmpeg"
    fake.parent.mkdir()
    fake.write_text("#!/bin/sh\ncat > /dev/null\necho 'no such codec' >&2\nexit 3\n", encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(fake.parent), prepend=":")
    show = recorded(tmp_path)
    with pytest.raises(RuntimeError, match="no such codec"):
        video.render(show, np.zeros(sfx.RATE, np.float32), tmp_path / "clip.mp4", stop=0.1)


def test_film_needs_a_recording(tmp_path):
    with pytest.raises(ValueError, match="record the voice first"):
        video.film(tmp_path, SCRIPT)


def test_film_names_the_video_after_the_folder(tmp_path, monkeypatch):
    folder = tmp_path / "episode-1"
    folder.mkdir()
    recorded(folder)
    monkeypatch.setattr(video, "render", lambda show, sound, out: out.write_bytes(b"film"))
    assert video.film(folder, json.loads(json.dumps(SCRIPT))) == folder / "safe-mode-episode-1.mp4"
    monkeypatch.setattr(sf, "read", lambda *args, **more: (np.zeros(10, np.float32), 8000))
    with pytest.raises(ValueError, match="8000"):
        video.film(folder, json.loads(json.dumps(SCRIPT)))
