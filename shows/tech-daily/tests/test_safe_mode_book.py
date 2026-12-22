"""Safe Mode's script book: script.md, the PDF, and the folders it refuses."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics

SHOW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHOW))
from safemode import book, look, timing  # noqa: E402
from safemode.__main__ import main  # noqa: E402

SCRIPT = {"title": "The Free Printer", "logline": "A printer wants a word.", "end_card": ["Would you print?", "Yes or no"], "segments": [
    {"name": "The printer", "hook": "It is free. Run.", "card": {"type": "stat", "title": "Printer", "big": "$0", "label": "until the ink", "button": "Oh no"},
     "lines": [{"text": "A printer is free this week.", "mood": "happy", "direction": "Taps the microphone.", "beat": "audience laughs"},
               {"text": "I have read what the ink costs.", "mood": "deadpan"}]},
    {"name": "The ink", "hook": "The ink has opinions", "card": {"type": "versus", "title": "Which one?", "left": {"name": "Printer", "value": "Free"},
                                                              "right": {"name": "Ink", "value": "Not"}},
     "lines": [{"text": "It asked me for a subscription!", "mood": "shock", "beat": "crowd gasps"}]}]}
FACTS = {"fetched": "2026-12-22T13:08Z", "rule": "Only these.", "story": {"title": "A printer"},
         "sources": [{"title": "Free printer needs ink", "url": "https://example.com/printer"}, {"title": "Ink prices", "url": "https://example.com/ink"}],
         "sections": [{"title": "Ars Technica: Free printer needs ink (2026-12-21)", "lines": ["The printer is free.", "The ink is not."]},
                      {"title": "TechCrunch: Ink prices (2026-12-20)", "lines": ["Ink costs more than perfume."]}]}
TIMES = {"lines": [{"speech": 4.0, "voice_file": f"{i}.wav", "parts": [{"words": words, "start": 0.0, "end": 4.0}]} for i, words in enumerate((6, 7, 6))]}


def episode(root: Path, script=SCRIPT, facts=FACTS, times=None) -> Path:
    """An episode's folder with these files. A str is written as it is, and None leaves the file out."""
    folder = root / "episode-1"
    folder.mkdir()
    for name, value in (("script", script), ("facts", facts), ("timing", times)):
        if value is not None:
            (folder / f"{name}.json").write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
    return folder


def files(folder: Path) -> set[str]:
    return {path.name for path in folder.iterdir()}


@pytest.fixture
def pages(monkeypatch) -> list[list[tuple]]:
    """What the PDF says: a list of (text, x, y, width) for every page."""
    out = [[]]

    def note(where):
        real = getattr(book.canvas.Canvas, where)

        def draw(self, x, y, text, *args, **more):
            width = pdfmetrics.stringWidth(text, self._fontname, self._fontsize)
            out[-1].append((text, x - width if where == "drawRightString" else x, y, width))
            return real(self, x, y, text, *args, **more)
        monkeypatch.setattr(book.canvas.Canvas, where, draw)
    real_page = book.canvas.Canvas.showPage
    monkeypatch.setattr(book.canvas.Canvas, "showPage", lambda self: (out.append([]), real_page(self)))
    note("drawString")
    note("drawRightString")
    return out


def said(page: list[tuple]) -> str:
    return " ".join(text for text, *_ in page)


def test_make_writes_only_md_and_pdf(tmp_path):
    folder = episode(tmp_path)
    out = book.make(folder)
    assert out == folder / "safe-mode-episode-1.pdf" and out.read_bytes().startswith(b"%PDF")
    assert files(folder) == {"script.json", "facts.json", "script.md", "safe-mode-episode-1.pdf"}
    assert json.loads((folder / "script.json").read_text(encoding="utf-8")) == SCRIPT


def test_title_host_segment_and_fact_sheet_content(tmp_path, pages):
    folder = episode(tmp_path)
    book.make(folder)
    text = (folder / "script.md").read_text(encoding="utf-8")
    title, host, first, second, proof = (said(page) for page in pages if page)
    rows = timing.timeline(SCRIPT)
    for shown in (text, title):
        assert all(part in shown for part in ("The Free Printer", "A printer wants a word.", "Norbert is an original character.", "Times are estimated."))
    assert "The host: Norbert" in host and "basement IT man" in host
    wanted = ("1. The printer", "It is free. Run.", "$0, until the ink", "Oh no", "A printer is free this week.", "Taps the microphone.", "[audience laughs]",
              "I have read what the ink costs.", timing.clock(rows[1]["start"]))
    assert all(part in first and part in text for part in wanted)
    assert "Norbert, happy" in first and "Norbert, deadpan" in first and "(happy, 0:00)" in text
    assert all(part in second and part in text for part in ("2. The ink", "Printer: Free / Ink: Not", "[crowd gasps]", "Would you print?"))
    for section, source in zip(FACTS["sections"], FACTS["sources"]):
        assert all(part in proof and part in text for part in (section["title"], source["url"], *section["lines"]))
    order = [text.index(part) for part in ("A printer wants a word.", "## The host", "## 1. The printer", "## 2. The ink", "## Fact sheet")]
    assert order == sorted(order)


def test_every_page_has_its_picture(tmp_path, monkeypatch):
    sizes = []
    monkeypatch.setattr(book.Pdf, "picture", lambda self, image, gap: sizes.append(image.size))
    book.make(episode(tmp_path))
    assert sizes == [(1280, 720), look.host_sheet().size, (1280, 720), (1280, 720)]   # the title, the host and each segment


def test_times_recorded_when_timing_matches(tmp_path, pages):
    folder = episode(tmp_path, times=TIMES)
    book.make(folder)
    text = (folder / "script.md").read_text(encoding="utf-8")
    for shown in (text, said(pages[0])):
        assert "Times are recorded." in shown and "Times are estimated." not in shown
    second = 4.0 + timing.BREATH + timing.beat_seconds("audience laughs")
    assert f"(deadpan, {timing.clock(second)})" in text


BAD = [({"script": None}, "script.json"), ({"script": "{not json"}, "script.json"), ({"script": {}}, "segments"), ({"script": {"segments": {}}}, "segments"),
       ({"script": "[1]"}, "script.json"), ({"script": {"segments": [{"name": "No card"}]}}, "shape"), ({"script": {"segments": ["text"]}}, "shape"),
       ({"facts": None}, "facts.json"), ({"facts": "{"}, "facts.json"), ({"facts": {"sources": []}}, "sections"),
       ({"facts": FACTS | {"sections": ["text"]}}, "shape"), ({"times": {"lines": TIMES["lines"][:2]}}, "timing.json"), ({"times": "{"}, "timing.json"), ({"times": [1, 2, 3]}, "shape")]


@pytest.mark.parametrize("change, message", BAD)
def test_a_bad_folder_is_refused_without_book_files(tmp_path, change, message):
    folder = episode(tmp_path, **change)
    before = files(folder)
    with pytest.raises(ValueError, match=message):
        book.make(folder)
    assert files(folder) == before


def test_a_refused_episode_keeps_its_last_book(tmp_path):
    folder = episode(tmp_path)
    out = book.make(folder)
    before = out.read_bytes(), (folder / "script.md").read_bytes()
    (folder / "script.json").write_text("{", encoding="utf-8")
    with pytest.raises(ValueError):
        book.make(folder)
    assert (out.read_bytes(), (folder / "script.md").read_bytes()) == before


def test_empty_segments_writes_title_host_and_facts_only(tmp_path, pages):
    folder = episode(tmp_path, script={"segments": []})
    assert book.make(folder).exists()
    text = (folder / "script.md").read_text(encoding="utf-8")
    assert "## The host" in text and "## Fact sheet" in text and "**Hook:**" not in text
    assert len([page for page in pages if page]) == 3


def test_long_segment_continues_at_line_boundary(tmp_path, pages):
    script = copy.deepcopy(SCRIPT)
    script["segments"][0]["lines"] = [{"text": f"Line {i} begins here, " + "goes on, " * 14 + f"and line {i} is over.", "mood": "happy", "direction": f"Act {i}.",
                                       "beat": "audience laughs"} for i in range(24)]
    folder = episode(tmp_path, script=script)
    book.make(folder)
    mine = [said(page) for page in pages if page and "1. The printer" in said(page)]
    assert len(mine) > 2 and all("1. The printer (continued)" in page for page in mine[1:])
    for i in range(24):   # what he acts out, the words and the sound are on one page
        assert sum(f"(Act {i}.)" in page and f"Line {i} begins" in page and f"line {i} is over." in page for page in mine) == 1
    assert sum(page.count("[audience laughs]") for page in mine) == 24


def test_nothing_runs_off_a_page(tmp_path, pages):
    script, facts = copy.deepcopy(SCRIPT), copy.deepcopy(FACTS)
    script["title"] = script["segments"][0]["name"] = "W" * 90
    script["segments"][0]["lines"][0] |= {"text": "W" * 400, "direction": "W" * 200}
    facts["sources"][0]["url"] = "https://example.com/" + "w" * 300
    facts["sections"][0]["lines"] = ["word " * 60] * 60
    book.make(episode(tmp_path, script=script, facts=facts))
    margin = 18 * book.mm
    everything = [part for page in pages for part in page]
    assert len(pages) > 8 and all(x >= margin - 0.1 and x + width <= A4[0] - margin + 0.1 for _, x, _, width in everything)
    assert all(9 * book.mm < y < A4[1] - 15 * book.mm for _, _, y, _ in everything)
    for page in pages:   # no two texts on one line of a page overlap
        for i, (_, x, y, width) in enumerate(page):
            assert not [other for other in page[:i] if abs(other[2] - y) < 2 and x < other[1] + other[3] and other[1] < x + width]


def test_letters_the_fonts_lack_are_left_out(tmp_path, pages):
    script = copy.deepcopy(SCRIPT)
    script["segments"][0]["lines"][0]["text"] = "Free 🎉 ink 中文 tonight."
    folder = episode(tmp_path, script=script)
    book.make(folder)
    assert "Free ink tonight." in said(pages[2]) and "Free ink tonight." in (folder / "script.md").read_text(encoding="utf-8")


def test_the_pilot_makes_a_book(tmp_path, pages):
    pilot = SHOW / "episodes" / "2026-12-22-pilot"
    script, facts = (json.loads((pilot / f"{name}.json").read_text(encoding="utf-8")) for name in ("script", "facts"))
    out = book.make(episode(tmp_path, script=script, facts=facts))
    assert len([page for page in pages if page]) == len(script["segments"]) + 3 and 200_000 < out.stat().st_size < 5_000_000


# ---------------------------------------------------------------- the command

def test_help_still_lists_only_find_and_pick(capsys):
    with pytest.raises(SystemExit) as stop:
        main(["--help"])
    text = capsys.readouterr().out
    assert stop.value.code == 0 and "find" in text and "pick" in text and "book" not in text and "write" not in text


def test_book_command_writes_and_returns_zero(tmp_path, capsys):
    folder = episode(tmp_path)
    assert main(["book", str(folder)]) == 0
    assert files(folder) == {"script.json", "facts.json", "script.md", "safe-mode-episode-1.pdf"}
    assert "safe-mode-episode-1.pdf" in capsys.readouterr().out


def test_book_command_names_the_book_after_the_folder_from_inside_it(tmp_path, monkeypatch):
    monkeypatch.chdir(episode(tmp_path))
    assert main(["book", "."]) == 0 and Path("safe-mode-episode-1.pdf").exists()


@pytest.mark.parametrize("change, message", BAD)
def test_book_command_refuses_bad_folders_with_status_two(tmp_path, capsys, change, message):
    folder = episode(tmp_path, **change)
    before = files(folder)
    assert main(["book", str(folder)]) == 2 and main(["book", str(tmp_path / "nowhere")]) == 2
    assert message in capsys.readouterr().err and files(folder) == before


def test_book_command_overwrites_existing_book(tmp_path):
    folder = episode(tmp_path)
    for name in ("script.md", "safe-mode-episode-1.pdf"):
        (folder / name).write_bytes(b"old")
    assert main(["book", str(folder)]) == 0
    assert (folder / "script.md").read_bytes() != b"old" and (folder / "safe-mode-episode-1.pdf").read_bytes().startswith(b"%PDF")
    assert files(folder) == {"script.json", "facts.json", "script.md", "safe-mode-episode-1.pdf"}
