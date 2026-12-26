"""The show's folder as the engine reads it: its settings, what the voice reads, its script book, and its README."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from vdlc_shows import aloud, book, check, settings

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
PILOT = FOLDER / "episodes" / "2026-12-22-pilot"
SHOW = settings.load(FOLDER)


def test_nothing_is_missing_and_the_pilot_passes():
    report = check.run(FOLDER, PILOT)
    assert not report.failed and [row[1] for row in report.rows[:6]] == ["show.toml", "sources.py", "prompts.py", "checks.py", "stage.py", PILOT.name]


def test_the_names_people_and_github_know_it_by():
    assert (SHOW.name, SHOW.host, SHOW.prefix, SHOW.languages) == ("Safe Mode", "Norbert", "safe-mode", ("en",))
    assert SHOW.voices == {"en": "bm_daniel"} and SHOW.seconds == (120, 185) and SHOW.variable("MODEL") == "SAFE_MODE_MODEL"


@pytest.mark.parametrize("text, read", [
    ("An EV with an LED", "An E V with an L E D"), ("SaaS for DDoS, by NVIDIA", "sass for dee doss, by Nvidia"), ("A ZIP file, 24/7", "A zip file, 24 7"),
    ("Two FAQs about AGI", "Two F eigh Qs about eigh G I"), ("The seconds of a CEO", "The seconds of a CEO")])
def test_the_voice_reads_these_the_way_people_say_them(text, read):
    assert aloud.speakable(text, SHOW.aloud) == read


def test_the_script_book_says_who_norbert_is(tmp_path):
    folder = tmp_path / PILOT.name
    shutil.copytree(PILOT, folder)
    pdf, pages = book.make(SHOW, folder)
    script, text = json.loads((PILOT / "script.json").read_text(encoding="utf-8")), (folder / "script.md").read_text(encoding="utf-8")
    assert pdf.name == "safe-mode-2026-12-22-pilot.pdf" and pages == len(script["segments"]) + 3 and 200_000 < pdf.stat().st_size < 5_000_000
    for words in ("Norbert is an original character", "Every number, name and claim about the story comes from the fact sheet", "How he plays", "#7E968C", script["title"],
                  SHOW.module("checks").describe(script["segments"][0]["card"], "en")):
        assert words in text, words


def test_the_show_names_no_other_show():
    others = ["-".join(("sports", "daily")), "-".join(("bounce", "back"))]
    files = [path for path in FOLDER.rglob("*") if path.is_file() and "__pycache__" not in path.parts and "episodes" not in path.relative_to(FOLDER).parts]
    files += (ROOT / ".github" / "workflows").glob("safe-mode*.yml")
    assert len(files) > 12
    assert [path.name for path in files for other in others if other in path.read_text(encoding="utf-8", errors="ignore").lower()] == []


def test_the_readmes_name_every_setting_and_command():
    text, flow = (FOLDER / "README.md").read_text(encoding="utf-8"), (ROOT / ".github/workflows/safe-mode.yml").read_text(encoding="utf-8")
    names = set(re.findall(r"secrets\.(\w+)", flow)) | {"SAFE_MODE_MODEL", "SAFE_MODE_VOICE", "OLLAMA_HOST"}
    assert len(names) == 11 and all(f"`{name}`" in text for name in names) and all(name in flow for name in names)
    posting = (ROOT / ".github/workflows/safe-mode-youtube.yml").read_text(encoding="utf-8")
    assert all(f"`{name}`" in text for name in {*re.findall(r"secrets\.(\w+)", posting), "SAFE_MODE_YOUTUBE_CHANNEL", "/publish", "/publish public", "/publish short public", "/publish short refilm", "short = 45"})
    assert "safe-mode-topics" in text and "/pick 2" in text and all(f"`{path.name}`" in text for path in FOLDER.glob("*.*") if path.suffix in (".py", ".toml", ".sh"))
    assert all(f"python -m vdlc_shows {command} --show shows/tech-daily" in text for command in ("check", "find", "pick", "write", "voice", "film", "book"))
    assert (ROOT / "README.md").read_text(encoding="utf-8").count("Safe Mode") == 1
