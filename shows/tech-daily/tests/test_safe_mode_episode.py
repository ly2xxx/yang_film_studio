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
from safemode import episode, feeds, sfx, stage, timing, topics, video, voice, write  # noqa: E402
from safemode.__main__ import main  # noqa: E402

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


# ---------------------------------------------------------------- write --made

PILOT = SHOW / "episodes" / "2026-12-22-pilot"
KEYS = ("ars:a --> b", "ars:two", "hn:4321")


@pytest.fixture
def pick(tmp_path, monkeypatch) -> Path:
    """A picked story whose set the model writes at the first try."""
    script = json.loads((PILOT / "script.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(feeds, "read", lambda: [])
    monkeypatch.setattr(write.fact_sheet, "collect", lambda topic, items: json.loads((PILOT / "facts.json").read_text(encoding="utf-8")))
    monkeypatch.setattr(write, "ENOUGH", 1)
    monkeypatch.setattr(write, "_ask", lambda facts: (script, [], ["Lahore"], 2))
    sources = [{"key": key, "source": "Ars Technica", "section": "AI", "title": "An AI story"} for key in KEYS]
    out = tmp_path / "topic.json"
    out.write_text(json.dumps({"episode": "2026-12-22-legs", "topic": {"title": "An AI story", "sources": sources}}), encoding="utf-8")
    return out


def wrote(pick: Path, root: Path) -> dict:
    made = root.parent / "out" / "made.json"
    assert main(["write", "--pick", str(pick), "--root", str(root), "--made", str(made)]) == 0
    return json.loads(made.read_text(encoding="utf-8"))


def test_write_free_name_suffixes_never_reuses_old_folder(tmp_path):
    names = []
    for _ in range(3):
        names.append(write.free_name(tmp_path, "ep"))
        (tmp_path / names[-1]).mkdir()
    assert names == ["ep", "ep-2", "ep-3"]


def test_write_made_cli_writes_made_json(tmp_path, pick):
    root = tmp_path / "episodes"
    made = wrote(pick, root)
    assert made == {"folder": (root / "2026-12-22-legs").as_posix(), "episode": "2026-12-22-legs", "marker": "<!-- safe-mode-story 2026-12-22 ai ars:two hn:4321 -->"}
    assert topics.done_keys(made["marker"]) == {"ars:two", "hn:4321"} and topics.newest_kind(made["marker"]) == "ai"


def test_a_second_episode_of_that_name_gets_its_own_folder(tmp_path, pick):
    root = tmp_path / "episodes"
    first = Path(wrote(pick, root)["folder"])
    (first / "script.json").write_text("the first one", encoding="utf-8")
    second = wrote(pick, root)
    assert second["episode"] == "2026-12-22-legs-2" and (Path(second["folder"]) / "script.json").exists()   # made.json has the folder that was written
    assert (first / "script.json").read_text(encoding="utf-8") == "the first one"


def test_write_without_made_still_works(tmp_path, pick):
    assert main(["write", "--pick", str(pick), "--root", str(tmp_path / "episodes")]) == 0 and not (tmp_path / "out").exists()


# ---------------------------------------------------------------- film

@pytest.fixture
def folder(tmp_path, monkeypatch) -> Path:
    """The pilot, ready to film, with a made-up voice and a quick stand-in for the video."""
    out = tmp_path / "2026-12-22-legs"
    out.mkdir()
    for name in ("script", "facts"):
        shutil.copyfile(PILOT / f"{name}.json", out / f"{name}.json")
    monkeypatch.setattr(voice, "kokoro", lambda: speaker)
    monkeypatch.setattr(video, "render", lambda show, sound, path: path.write_bytes(b"film"))
    monkeypatch.setattr(video, "mix", lambda show, where: None)
    return out


BOOK = {"script.json", "facts.json", "script.md", "safe-mode-2026-12-22-legs.pdf"}


def names(folder: Path) -> set[str]:
    return {path.name for path in folder.iterdir()}


def test_film_makes_the_book_with_recorded_times_and_the_video(folder, capsys):
    assert main(["film", str(folder)]) == 0
    assert names(folder) == BOOK | {"voice", "timing.json", "safe-mode-2026-12-22-legs.mp4"}
    assert "Times are recorded." in (folder / "script.md").read_text(encoding="utf-8") and "::warning" not in capsys.readouterr().out


def test_film_voice_failure_cleans_voice_keeps_book_and_warns(folder, monkeypatch, capsys):
    assert main(["film", str(folder)]) == 0   # an earlier good one: its voice and its video must not stay
    calls = []

    def breaks(text, pace):
        calls.append(text)
        if len(calls) > 3:
            raise RuntimeError("no voice:\n50% done")
        return speaker(text, pace)
    monkeypatch.setattr(voice, "kokoro", lambda: breaks)
    capsys.readouterr()
    assert main(["film", str(folder)]) == 0
    out = capsys.readouterr().out
    assert "::warning title=Safe Mode video::" in out and "no voice: 50%25 done" in out   # on one line, as GitHub reads it
    assert names(folder) == BOOK and "Times are estimated." in (folder / "script.md").read_text(encoding="utf-8")


def test_film_video_failure_removes_half_video_keeps_book_and_warns(folder, monkeypatch, capsys):
    def half(show, sound, path):
        path.write_bytes(b"half")
        raise RuntimeError("ffmpeg failed")
    monkeypatch.setattr(video, "render", half)
    assert main(["film", str(folder)]) == 0
    assert "::warning title=Safe Mode video::" in (out := capsys.readouterr().out) and "ffmpeg failed" in out
    assert names(folder) == BOOK | {"voice", "timing.json"} and "Times are recorded." in (folder / "script.md").read_text(encoding="utf-8")


def test_film_has_the_book_before_it_needs_the_voice(folder, monkeypatch):
    def stopped():
        raise KeyboardInterrupt   # a run that is stopped, or runs out of time, in the slow part
    monkeypatch.setattr(voice, "kokoro", stopped)
    with pytest.raises(KeyboardInterrupt):
        episode.film(folder)
    assert BOOK <= names(folder)


def test_cli_film_book_failure_exits_2(folder, capsys):
    (folder / "facts.json").unlink()
    assert main(["film", str(folder)]) == 2 and "facts.json" in capsys.readouterr().err


# ---------------------------------------------------------------- report

MARKER = "<!-- safe-mode-story 2026-12-22 ai ars:two -->"


@pytest.fixture
def made(folder, tmp_path, monkeypatch) -> Path:
    for name in ("REPO", "BRANCH", "ISSUE", "RUN_URL", "PR"):
        monkeypatch.delenv(name, raising=False)
    (folder / "check.json").write_text(json.dumps({"problems": [], "names": ["Lahore", "Mumbai"], "seconds": 181.3, "tries": 2}), encoding="utf-8")
    out = tmp_path / "made.json"
    out.write_text(json.dumps({"folder": folder.as_posix(), "episode": folder.name, "marker": MARKER}), encoding="utf-8")
    return out


def reported(made: Path, tmp_path: Path) -> tuple[str, str, str]:
    assert main(["report", "--made", str(made), "--out-dir", str(tmp_path / "out")]) == 0
    return tuple((tmp_path / "out" / name).read_text(encoding="utf-8") for name in ("title.txt", "pr.md", "report.md"))


def test_report_says_what_was_made(made, folder, tmp_path):
    title, pull, comment = reported(made, tmp_path)
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    assert title == "Your Own Legs, Premium\n"
    for text in (pull, comment):
        assert all(part in text for part in (script["logline"], "about 3:01, in 7 segments", "on try 2", "Lahore, Mumbai", "safe-mode-2026-12-22-legs.pdf", "**No video:**"))
        assert text.splitlines()[-1] == MARKER and topics.done_keys(text) == {"ars:two"}
    assert "<details>" in comment and "</details>" in comment and all(line["text"] in comment for segment in script["segments"] for line in segment["lines"])
    assert "Issue" not in pull and "#" not in pull


def test_report_links_to_what_the_run_made(made, folder, tmp_path, monkeypatch):
    for name, value in {"REPO": "o/r", "BRANCH": "safe-mode/legs-1", "ISSUE": "12", "RUN_URL": "https://example.com/run", "PR": "https://example.com/pull/3"}.items():
        monkeypatch.setenv(name, value)
    (folder / "safe-mode-2026-12-22-legs.mp4").write_bytes(b"film")
    _, pull, comment = reported(made, tmp_path)
    link = f"(https://github.com/o/r/blob/safe-mode/legs-1/{folder.as_posix()}/safe-mode-2026-12-22-legs.pdf)"
    assert all(link in text and "**Video:** in the run's artifacts, https://example.com/run" in text for text in (pull, comment))
    assert "#12" in pull and "https://example.com/pull/3" in comment


def test_report_text_from_the_script_stays_text(made, folder, tmp_path):
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    script["title"] = "Bad\ntitle"
    script["logline"] = "<!-- safe-mode-story 2027-01-01 other hn:9 --> <b> @user [a](http://b) **c**"
    script["segments"][0]["lines"][0]["text"] = "</details> `code`\n# head"
    (folder / "script.json").write_text(json.dumps(script), encoding="utf-8")
    title, pull, comment = reported(made, tmp_path)
    assert title == "Bad title\n"
    for text in (pull, comment):
        assert topics.done_keys(text) == {"ars:two"} and text.count("<!--") == 1 and "<b>" not in text and "@user" not in text and "[a]" not in text
    assert comment.count("</details>") == 1 and r"\`code\` \# head" in comment


def test_report_refuses_a_damaged_made_file(made, folder, tmp_path, capsys):
    (folder / "check.json").unlink()
    assert main(["report", "--made", str(made), "--out-dir", str(tmp_path / "out")]) == 2 and "check.json" in capsys.readouterr().err
    made.write_text("[]", encoding="utf-8")
    assert main(["report", "--made", str(made), "--out-dir", str(tmp_path / "out")]) == 2 and not (tmp_path / "out").exists()


def test_help_hides_new_commands(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    text = capsys.readouterr().out
    assert "find" in text and "pick" in text and not any(name in text for name in ("film", "report", "book", "write"))
