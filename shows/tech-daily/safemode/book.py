"""The script book of an episode: script.md, and a PDF with pictures of the show for whoever films it."""
from __future__ import annotations

import io
import json
from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from . import look, stage, timing

SHOW, HOST = "Safe Mode", "Norbert"
ORIGINAL = "Norbert is an original character. He is not based on any real person, comedian or other show's character."
ESTIMATED = "Times are estimated."
RECORDED = "Times are recorded."
SOURCES = "Every number, name and claim about the story comes from the fact sheet at the end. The rest is Norbert's own."
NOTES = (
    ("Who he is", "An anxious, literal, over-formal basement IT man. He corrects everyone and has a house rule for everything. "
                  "He reads the terms and conditions, calls the audience \"users\", and fears chairs, small talk and updates."),
    ("How he plays", "He is never cruel, and the joke is mostly on him. He believes every word he says, and never laughs at his own jokes."),
    ("Moods", "Happy: a hand on his hip. Excited: one finger up. Shock: a hand to his hair. Deadpan: arm down, eyes half closed, and a pause."),
    ("The stage", "An office basement borrowed for the night. The window on the monitor shows the card. The rack lights blink on a laugh and turn red on a groan."),
    ("Colours", "Wall #7E968C, racks #D6C9AC, cables #F07F2E, #5496D6 and #DE608C, window blue #2F5DA8, amber #F6BA38, ink #211A26, cream #FAF4E4."),
)
MORE = " (continued)"
GREY, LIGHT, BLUE = (0.3, 0.3, 0.3), (0.45, 0.45, 0.45), (0.18, 0.36, 0.66)


def describe(card: dict) -> str:
    """The card in words."""
    kind, title = card["type"], card["title"]
    said = {"title": lambda: card["subtitle"], "stat": lambda: f"{card['big']}, {card['label']}", "list": lambda: "; ".join(card["items"]),
            "versus": lambda: " / ".join(f"{card[side]['name']}: {card[side]['value']}" for side in ("left", "right"))}[kind]()
    return f"{title}. {said}" + (f" [{card['button']}]" if card.get("button") else "")


def _span(rows: list[dict]) -> str:
    return f"{timing.clock(rows[0]['start'])} to {timing.clock(rows[-1]['start'] + rows[-1]['seconds'])}" if rows else ""


def _about(episode: str, script: dict, rows: list[dict], recorded: bool) -> str:
    seconds = rows[-1]["start"] + rows[-1]["seconds"] if rows else 0
    return f"Episode {episode}. About {timing.clock(seconds)}, in {len(script['segments'])} segments. {RECORDED if recorded else ESTIMATED}"


def _proof(facts: dict) -> list[tuple[str, str, list[str]]]:
    """(name, address, lines) of every source."""
    sources = facts["sources"] + [{}] * len(facts["sections"])
    return [(section.get("title") or source.get("title", ""), source.get("url", ""), section.get("lines", []))
            for section, source in zip(facts["sections"], sources)]


def _read_at(facts: dict) -> str:
    return f"Read from the feeds at {facts['fetched']}." if facts.get("fetched") else ""


def markdown(episode: str, script: dict, facts: dict, recorded: bool) -> str:
    rows = timing.timeline(script)
    out = [f"# {SHOW}: {script['title']}", script["logline"], _about(episode, script, rows, recorded), SOURCES, ORIGINAL, f"## The host: {HOST}"]
    out += [f"**{label}.** {text}" for label, text in NOTES]
    for index, segment in enumerate(script["segments"]):
        mine = [row for row in rows if row["index"] == index]
        out += [f"## {index + 1}. {segment['name']} ({_span(mine)})", f"**Hook:** {segment['hook']}", f"*Card: {describe(segment['card'])}*"]
        for row in mine:
            line = row["line"]
            out += [f"*({line['direction']})*"] if line.get("direction") else []
            out += [f"**{HOST}** ({line['mood']}, {timing.clock(row['start'])}): {line['text']}"]
            out += [f"*[{line['beat']}]*"] if line.get("beat") else []
    out += ["## End card", *script["end_card"], "## Fact sheet", _read_at(facts)]
    for name, url, lines in _proof(facts):
        out += [f"**{name}**", f"<{url}>" if url else "", *(f"- {line}" for line in lines)]
    return "\n\n".join(part for part in out if part) + "\n"


class Pdf:
    """A4 pages written from the top down. `y` is where the next thing goes; a full page is followed by a new one."""

    def __init__(self, footer: str):
        pdfmetrics.registerFont(TTFont("Look", look.FONT))
        pdfmetrics.registerFont(TTFont("Look-Bold", look.FONT_BOLD))
        self.file = io.BytesIO()
        self.canvas = canvas.Canvas(self.file, pagesize=A4)
        self.canvas.setTitle(footer)
        self.footer, self.heading = footer, None
        self.margin, self.low = 18 * mm, 18 * mm
        self.width, self.y = A4[0] - 2 * self.margin, A4[1] - 22 * mm

    @staticmethod
    def lines(text: str, size: float, bold: bool, width: float) -> list[str]:
        return look.wrap(lambda words: pdfmetrics.stringWidth(words, "Look-Bold" if bold else "Look", size), text, width)

    def height(self, text: str, size: float = 10, bold: bool = False, indent: float = 0) -> float:
        return len(self.lines(text, size, bold, self.width - indent)) * size * 1.38

    def text(self, text: str, size: float = 10, bold: bool = False, colour=(0, 0, 0), indent: float = 0, gap: float = 0) -> None:
        """Wrapped text, after a gap. It goes on to a new page when this one is full."""
        self.y -= gap
        for line in self.lines(text, size, bold, self.width - indent):
            if self.y - size * 1.38 < self.low:
                self.page()
            self.canvas.setFont("Look-Bold" if bold else "Look", size)
            self.canvas.setFillColorRGB(*colour)
            self.y -= size * 1.38
            self.canvas.drawString(self.margin + indent, self.y + size * 0.3, line)

    def picture(self, image: Image.Image, gap: float) -> None:
        saved = io.BytesIO()
        image.convert("RGB").save(saved, "JPEG", quality=88)
        height = self.width * image.height / image.width
        self.y -= gap + height
        self.canvas.drawImage(ImageReader(saved), self.margin, self.y, self.width, height)

    def title(self, text: str, right: str = "") -> None:
        """A page's heading, repeated when its text goes on to another page."""
        self.heading = (text, right)
        self.canvas.setFont("Look", 10)
        self.canvas.setFillColorRGB(*LIGHT)
        self.canvas.drawRightString(self.margin + self.width, self.y, right)
        room = self.width - pdfmetrics.stringWidth(right, "Look", 10) - 6 * mm
        size = 17
        while size > 9 and pdfmetrics.stringWidth(text, "Look-Bold", size) > room:
            size -= 0.5
        self.canvas.setFont("Look-Bold", size)
        self.canvas.setFillColorRGB(0, 0, 0)
        for line in self.lines(text, size, True, room):
            self.canvas.drawString(self.margin, self.y, line)
            self.y -= size * 1.3
        self.y += size * 0.5

    def end(self) -> None:
        self.canvas.setFont("Look", 8)
        self.canvas.setFillColorRGB(*LIGHT)
        self.canvas.drawString(self.margin, 10 * mm, self.footer)
        self.canvas.drawRightString(self.margin + self.width, 10 * mm, str(self.canvas.getPageNumber()))
        self.canvas.showPage()
        self.y = A4[1] - 22 * mm

    def page(self) -> None:
        """Go on at the top of a new page, under the same heading."""
        self.end()
        if self.heading:
            text, right = self.heading
            self.title(text if text.endswith(MORE) else text + MORE, right)


def _line(pdf: Pdf, row: dict) -> None:
    """One line of the set, kept together: what he acts out, his mood, the words and the sound."""
    line, indent = row["line"], 16 * mm
    direction = f"({line['direction']})" if line.get("direction") else ""
    beat = f"[{line['beat']}]" if line.get("beat") else ""
    parts = ((direction, 9.5, False), (HOST, 9, False), (line["text"], 11, True), (beat, 9.5, False))
    need = 5 * mm + sum(pdf.height(text, size, bold, indent) for text, size, bold in parts)
    if pdf.y - need < pdf.low:
        pdf.page()
    pdf.y -= 3 * mm
    if direction:
        pdf.text(direction, 9.5, colour=GREY, indent=indent)
    pdf.canvas.setFont("Look", 9)
    pdf.canvas.setFillColorRGB(*LIGHT)
    pdf.canvas.drawString(pdf.margin, pdf.y - 9 * 1.08, timing.clock(row["start"]))
    pdf.text(f"{HOST}, {line['mood']}", 9, colour=LIGHT, indent=indent)
    pdf.text(line["text"], 11, bold=True, indent=indent)
    if beat:
        pdf.text(beat, 9.5, colour=GREY, indent=indent)


def _pdf(episode: str, script: dict, facts: dict, recorded: bool) -> bytes:
    pictures = stage.Show(script).stills()
    pdf = Pdf(f"{SHOW}, {episode}")
    rows = timing.timeline(script)

    pdf.text(SHOW, 32, bold=True, gap=8 * mm)
    pdf.text(script["title"], 19, bold=True, gap=3 * mm)
    pdf.text(script["logline"], 12, gap=3 * mm)
    if pictures:
        pdf.picture(pictures[0], 6 * mm)
    for text, gap in ((_about(episode, script, rows, recorded), 6), (SOURCES, 2), (ORIGINAL, 2)):
        pdf.text(text, gap=gap * mm)
    pdf.end()

    pdf.title(f"The host: {HOST}")
    pdf.picture(look.host_sheet(), 2 * mm)
    for label, text in NOTES:
        pdf.text(label, 11, bold=True, gap=4 * mm)
        pdf.text(text, gap=1 * mm)
    pdf.end()

    for index, (segment, picture) in enumerate(zip(script["segments"], pictures)):
        mine = [row for row in rows if row["index"] == index]
        pdf.title(f"{index + 1}. {segment['name']}", _span(mine))
        pdf.picture(picture, 2 * mm)
        pdf.text(f"Hook: {segment['hook']}", 11, bold=True, colour=(0.6, 0.3, 0.0), gap=3 * mm)
        pdf.text(f"Card: {describe(segment['card'])}", 9.5, colour=BLUE, gap=1 * mm)
        for row in mine:
            _line(pdf, row)
        if index == len(pictures) - 1:
            pdf.text("End card: " + " / ".join(script["end_card"]), 9.5, colour=BLUE, gap=4 * mm)
        pdf.end()

    pdf.title("Fact sheet")
    pdf.text(_read_at(facts), 9, colour=GREY, gap=2 * mm)
    for name, url, lines in _proof(facts):
        if pdf.y < pdf.low + 30 * mm:   # a source's name stays with its first lines
            pdf.page()
        pdf.text(name, 11, bold=True, gap=5 * mm)
        pdf.text(url, 8.5, colour=BLUE, gap=1 * mm)
        for line in lines:
            pdf.text(line, 9.5, gap=1.5 * mm)
    pdf.end()
    pdf.canvas.save()
    return pdf.file.getvalue()


def _read(folder: Path, name: str, *lists: str) -> dict:
    try:
        value = json.loads((folder / name).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"no readable {name} in {folder}: {error}") from error
    if not isinstance(value, dict) or not all(isinstance(value.get(key), list) for key in lists):
        raise ValueError(f"no readable {name} in {folder}: it needs {' and '.join(lists)}")
    return value


def make(folder: Path) -> Path:
    """Write the episode's script.md and PDF in its folder, from its script, its facts and its recorded times; gives the PDF's path."""
    folder = Path(folder).resolve()
    script, facts = _read(folder, "script.json", "segments"), _read(folder, "facts.json", "sources", "sections")
    try:   # all of it before a file is written, so a refused episode keeps its last book
        recorded = timing.apply_timing(folder, script) is not None
        script, facts = look.drawable({"title": "", "logline": "", "end_card": []} | script), look.drawable(facts)
        episode = look.drawable(folder.name)
        text, pdf = markdown(episode, script, facts, recorded), _pdf(episode, script, facts, recorded)
    except (AttributeError, IndexError, KeyError, TypeError, json.JSONDecodeError) as error:
        raise ValueError(f"script.json, facts.json or timing.json in {folder} is not in the book's shape: {type(error).__name__} {error}") from error
    (folder / "script.md").write_text(text, encoding="utf-8")
    out = folder / f"safe-mode-{folder.name}.pdf"
    out.write_bytes(pdf)
    return out
