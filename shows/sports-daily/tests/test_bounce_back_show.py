"""The show's folder as the engine reads it: its settings, what the voice reads, its script books, its episodes and its README."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from vdlc_shows import aloud, book, check, settings

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
EPISODES = sorted(path for path in (FOLDER / "episodes").iterdir() if path.is_dir())
UNITED = FOLDER / "episodes" / "2026-12-22-man-united"
SHOW = settings.load(FOLDER)


@pytest.mark.parametrize("name", [path.name for path in EPISODES if path.name != "2026-12-22"])
def test_nothing_is_missing_and_the_episodes_pass(name):
    report = check.run(FOLDER, FOLDER / "episodes" / name)
    assert not report.failed and [row[1] for row in report.rows[:6]] == ["show.toml", "sources.py", "prompts.py", "checks.py", "stage.py", name]


def test_the_first_pilot_with_its_several_stories_is_refused():
    assert check.run(FOLDER, FOLDER / "episodes" / "2026-12-22").failed


def test_the_names_people_and_github_know_it_by():
    assert (SHOW.name, SHOW.host, SHOW.prefix, SHOW.languages) == ("Bounce Back", "Max", "bounce-back", ("en", "zh"))
    assert SHOW.voices == {"en": "am_puck", "zh": "zm_yunxi"} and SHOW.seconds == (120, 188) and SHOW.variable("LANGUAGE") == "BOUNCE_BACK_LANGUAGE"


@pytest.mark.parametrize("text, read", [
    ("VAR and the FA", "V eigh R and the F eigh"), ("She won the US Open", "She won the US Open"), ("MMA and NHL", "MMA and NHL"), ("the NCAA final", "the N C eigh eigh final"),
    ("WHAT A GAME", "what A game"), ("GIVE US A BREAK", "give us A break"), ("won 2–1", "won 2 to 1"), ("UFC's best", "U F C's best")])
def test_the_voice_reads_these_the_way_people_say_them(text, read):
    assert aloud.speakable(text, SHOW.aloud) == read


@pytest.mark.parametrize("text, read", [("争冠", "zheng1 guan4"), ("主场", "zhu2 chang3"), ("点球", "dian3 qiu2"), ("够不着", "gou4 bu5 zhao2"), ("老板", "lao2 ban3")])
def test_mandarin_words_are_read_as_spoken(text, read):
    assert " ".join(part for word in aloud.pinyin(text, SHOW.aloud["readings"]) for part in word) == read


@pytest.mark.parametrize("name, words", [
    ("2026-12-22-man-united", ("Nothing on him belongs to one sport", "How to read this book", "**HOOK (on screen, first frame):**", "FINAL: ", "**Max** (happy, 0:00)")),
    ("2026-12-22-man-united-zh", ("触底反弹 Bounce Back", "**麦克斯** (开心, 0:00)", "**钩子（屏幕上，第一帧）:", "改编说明", "全场比分：", "以下是新闻网站的英文原文"))])
def test_the_script_book_says_who_max_is(tmp_path, name, words):
    shutil.copytree(FOLDER / "episodes" / name, tmp_path / name)
    pdf, pages = book.make(SHOW, tmp_path / name)
    text, script = (tmp_path / name / "script.md").read_text(encoding="utf-8"), json.loads((tmp_path / name / "script.json").read_text(encoding="utf-8"))
    assert pdf.name == f"bounce-back-{name}.pdf" and pages >= len(script["segments"]) + 3 and 200_000 < pdf.stat().st_size < 8_000_000
    assert script["title"] in text and [one for one in words if one not in text] == []


@pytest.mark.parametrize("folder", EPISODES, ids=lambda path: path.name)
def test_every_episode_here_can_be_filmed_again(folder):
    script, recorded = (json.loads((folder / f"{name}.json").read_text(encoding="utf-8")) for name in ("script", "timing"))
    assert script["lang"] == ("zh" if folder.name.endswith("-zh") else "en") and script["end_card"]
    assert all({"name", "hook", "card", "lines"} == set(segment) for segment in script["segments"]) and all(line["voice_file"] for line in recorded["lines"])
    assert len(recorded["lines"]) == sum(len(segment["lines"]) for segment in script["segments"])


def test_the_show_names_no_other_show_and_the_old_code_is_gone():
    others = ["-".join(("tech", "daily")), "-".join(("safe", "mode"))]
    files = [path for path in FOLDER.rglob("*") if path.is_file() and "__pycache__" not in path.parts and "episodes" not in path.relative_to(FOLDER).parts]
    files += (ROOT / ".github" / "workflows").glob("bounce-back*.yml")
    assert len(files) > 12 and [path.name for path in files for other in others if other in path.read_text(encoding="utf-8", errors="ignore").lower()] == []
    assert not list(FOLDER.glob("tools/*.py")) and not list(FOLDER.glob("requirements*"))   # its packages are the engine's


def test_the_readme_names_every_setting_file_and_command():
    text, flow = (FOLDER / "README.md").read_text(encoding="utf-8"), (ROOT / ".github/workflows/bounce-back.yml").read_text(encoding="utf-8")
    names = set(re.findall(r"secrets\.(\w+)", flow)) | {"OLLAMA_HOST"} | {f"BOUNCE_BACK_{name}" for name in ("LANGUAGE", "MODEL", "VOICE", "VOICE_ZH")}
    assert len(names) == 13 and all(f"`{name}`" in text and name in flow for name in names)
    posting = (ROOT / ".github/workflows/bounce-back-youtube.yml").read_text(encoding="utf-8")
    assert all(f"`{name}`" in text for name in {*re.findall(r"secrets\.(\w+)", posting), "BOUNCE_BACK_YOUTUBE_CHANNEL", "/publish", "/publish public", "/publish short public", "/publish short refilm", "short = 45"})
    assert "bounce-back-topics" in text and "/pick 2 chinese" in text and all(f"`{path.name}`" in text for path in FOLDER.glob("*.*") if path.suffix in (".py", ".toml", ".sh"))
    assert all(f"python -m vdlc_shows {command} --show shows/sports-daily" in text for command in ("check", "find", "pick", "write", "voice", "film", "book"))
    assert all(word in text.lower() for word in (":team:", ":athlete:", ":news:", "seven days", ":before"))
