"""Safe Mode's sounds and Norbert's voice, with a made-up speaker in place of the model."""
from __future__ import annotations

import copy
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

SHOW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHOW))
from safemode import sfx, timing, voice, write  # noqa: E402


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


# ---------------------------------------------------------------- the words

@pytest.mark.parametrize("text, read", [
    ("It is $80.", "It is 80 dollars."), ("$1.5 billion", "1.5 billion dollars"), ("$3.99", "3 dollars 99"), ("£50m", "50 million pounds"),
    ("€20", "20 euros"), ("$1", "1 dollar"), ("$1.00", "1 dollar"), ("$1.05", "1 dollar 5"), ("$2,500", "2,500 dollars"), ("$80/year", "80 dollars a year"),
    ("£50m–£60m", "50 million pounds to 60 million pounds"), ("$5 billionaires", "5 dollars billionaires"),
    ("EVs and AWS and IPO", "E Vs and eigh W S and I P O"), ("LED, AR, SEC, FAQ, AGI", "L E D, eigh R, S E C, F eigh Q, eigh G I"), ("the SEC's EV", "the S E C's E V"),
    ("ZIP SaaS DDoS NVIDIA 24/7", "zip sass dee doss Nvidia 24 7"),
    ("2-3, 2–3, Wi-Fi, GPT-5, …", "2 to 3, 2 to 3, Wi-Fi, GPT-5, ..."), ("Well – yes — no", "Well, yes, no"), ("A 10-year plan", "A 10-year plan"),
    ("AI, API, GPU, US, IT, iOS, 4K and NOT you", "AI, API, GPU, US, IT, iOS, 4K and NOT you"), ("LEDGER, ARM, SECOND, Zip", "LEDGER, ARM, SECOND, Zip")])
def test_speakable_approved_forms(text, read):
    assert voice.speakable(text) == read


def test_a_line_is_cut_where_he_breathes():
    text = "He said “stop.” I did… not. Why?! It costs $3.99 now"
    assert voice.sentences(text) == ["He said “stop.”", "I did…", "not.", "Why?!", "It costs $3.99 now"]


def test_the_pace_follows_the_mood_and_the_direction():
    paces = [voice.speed({"mood": mood}) for mood in ("deadpan", "happy", "excited")]
    assert paces == sorted(paces) and len(set(paces)) == 3 and set(voice.SPEED) == write.MOODS
    assert voice.speed({"mood": "happy", "direction": "Slowly."}) < paces[1] < voice.speed({"mood": "happy", "direction": "Very fast."})


# ---------------------------------------------------------------- the recording

PILOT = json.loads((SHOW / "episodes" / "2026-12-22-pilot" / "script.json").read_text(encoding="utf-8"))


class Speaker:
    """In place of the model: a quarter of a second of sound a word, between two silences."""

    def __init__(self, rate: int = sfx.RATE):
        self.rate, self.heard = rate, []

    def __call__(self, text: str, pace: float):
        self.heard.append((text, pace))
        silence = np.zeros(self.rate // 2, np.float32)
        return np.concatenate([silence, np.full(self.rate // 4 * len(text.split()), 0.3, np.float32), silence]), self.rate


def one(text: str, **more) -> dict:
    return {"segments": [{"name": "One", "lines": [{"text": text, "mood": "happy"} | more]}]}


def test_record_writes_one_wav_per_line_and_timing_matches_script(tmp_path):
    script, before = PILOT, copy.deepcopy(PILOT)
    voice.record(tmp_path, script, speak=Speaker())
    rows, lines = timing.timeline(script), json.loads((tmp_path / "timing.json").read_text(encoding="utf-8"))["lines"]
    assert script == before and len(lines) == len(rows)
    counts = [len(segment["lines"]) for segment in script["segments"]]
    assert [line["voice_file"] for line in lines] == [f"voice/{s:02}-{n:02}.wav" for s, count in enumerate(counts, 1) for n in range(1, count + 1)]
    assert {path.name for path in (tmp_path / "voice").iterdir()} == {line["voice_file"][6:] for line in lines}
    for row, line in zip(rows, lines):
        samples, rate = sf.read(tmp_path / line["voice_file"])
        assert rate == 24000 and samples.ndim == 1 and line["speech"] == pytest.approx(len(samples) / rate, abs=0.001)
        assert sum(part["words"] for part in line["parts"]) == len(timing.tokens(row["line"]["text"]))
        times = [time for part in line["parts"] for time in (part["start"], part["end"])]
        assert times == sorted(times) and times[0] == 0 and times[-1] == pytest.approx(line["speech"], abs=0.002)
    voiced = timing.apply_timing(tmp_path, copy.deepcopy(script))
    assert [row["line"]["speech"] for row in timing.timeline(voiced)] == [line["speech"] for line in lines]


def test_he_breathes_between_sentences(tmp_path):
    voice.record(tmp_path, one("One two. Three… four"), speak=Speaker())
    first, second, third = json.loads((tmp_path / "timing.json").read_text(encoding="utf-8"))["lines"][0]["parts"]
    assert first["end"] == pytest.approx(0.5 + 0.08, abs=0.01)   # the silence round a sentence is cut to a moment
    assert second["start"] - first["end"] == pytest.approx(voice.PAUSE["."], abs=0.01)
    assert third["start"] - second["end"] == pytest.approx(voice.PAUSE["…"], abs=0.01)


def test_record_uses_script_words_for_parts(tmp_path):
    speaker, script = Speaker(), one("It is $1.5 billion for an EV.", mood="deadpan")
    voice.record(tmp_path, script, speak=speaker)
    assert speaker.heard == [("It is 1.5 billion dollars for an E V.", voice.SPEED["deadpan"])]
    assert json.loads((tmp_path / "timing.json").read_text(encoding="utf-8"))["lines"][0]["parts"][0]["words"] == len(timing.tokens("It is $1.5 billion for an EV."))


def test_a_new_recording_replaces_the_last_one(tmp_path):
    voice.record(tmp_path, PILOT, speak=Speaker())
    voice.record(tmp_path, one("Short."), speak=Speaker())
    assert [path.name for path in (tmp_path / "voice").iterdir()] == ["01-01.wav"]
    with pytest.raises(ValueError, match="22050"):
        voice.record(tmp_path, one("Wrong."), speak=Speaker(22050))
    assert not (tmp_path / "timing.json").exists()   # never the times of another recording


def test_record_uses_default_or_env_voice(tmp_path, monkeypatch):
    asked = []

    class Kokoro:
        def __init__(self, *files):
            asked.append([Path(file).name for file in files])

        def create(self, text, voice, speed, lang):
            asked.append((voice, lang))
            return Speaker()(text, speed)
    monkeypatch.setitem(sys.modules, "kokoro_onnx", type("Module", (), {"Kokoro": Kokoro}))
    monkeypatch.setattr(voice, "models", lambda: tmp_path)
    for name in (None, "am_onyx", " "):
        monkeypatch.delenv("SAFE_MODE_VOICE", raising=False)
        if name:
            monkeypatch.setenv("SAFE_MODE_VOICE", name)
        voice.record(tmp_path, one("Hello."))
    assert asked[0] == ["kokoro-v1.0.onnx", "voices-v1.0.bin"] and [ask for ask in asked if isinstance(ask, tuple)] == [
        ("bm_daniel", "en-gb"), ("am_onyx", "en-gb"), ("bm_daniel", "en-gb")]


def test_model_files_are_checked(tmp_path, monkeypatch):
    fetched = []

    def urlopen(url, timeout):
        fetched.append(url.rsplit("/", 1)[1])
        return io.BytesIO(b"good" if len(fetched) != 3 else b"bad")
    monkeypatch.setenv("SAFE_MODE_MODELS", str(tmp_path / "models"))
    monkeypatch.setattr(voice, "SHA256", {"a.onnx": hashlib.sha256(b"good").hexdigest()})
    monkeypatch.setattr(voice.urllib.request, "urlopen", urlopen)
    target = tmp_path / "models" / "a.onnx"
    assert voice.models() == tmp_path / "models" and target.read_bytes() == b"good"
    voice.models()
    assert fetched == ["a.onnx"]   # only once
    target.write_bytes(b"damaged")
    voice.models()
    assert len(fetched) == 2 and target.read_bytes() == b"good"
    target.write_bytes(b"damaged")
    with pytest.raises(RuntimeError, match="SHA-256"):
        voice.models()
    assert not list((tmp_path / "models").glob("*.part"))
