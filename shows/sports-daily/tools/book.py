"""Build a Bounce Back episode's script book: script.json -> script.md, pictures and a PDF.

    python shows/sports-daily/tools/book.py shows/sports-daily/episodes/<date>

The PDF is the hand-over to whoever makes the video, in the style of the VDLC picture
book. It has:
- a title page;
- a host page (the host's look, expressions and voice);
- one page per segment: the picture, the screen graphic, and every line with its mood,
  stage direction, sound cue and timecode;
- a fact sheet: the final score and recap line of every game the script uses, from facts.json.

The timecodes assume about 2.6 spoken words a second, plus a pause for each laugh or
sound cue.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

W, H = 1280, 720
WORDS_PER_SECOND = 2.6
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_ITALIC = "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf"

NAVY, NAVY_2, INK = (18, 26, 54), (30, 42, 84), (24, 22, 30)
ORANGE, ORANGE_DARK = (236, 122, 44), (190, 88, 26)
CREAM, GOLD, TEAL, RED = (250, 244, 228), (246, 196, 72), (44, 168, 160), (214, 70, 70)
SKIN, HAIR, SUIT = (246, 204, 164), (70, 44, 32), (36, 96, 120)

MOODS = {
    "happy": "warm smile",
    "excited": "brows up, wide grin",
    "shock": "brows up, mouth wide open",
    "deadpan": "flat brows, straight mouth, dry delivery",
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


# ---------------------------------------------------------------- timing

def beat_seconds(beat: str) -> float:
    """How long the room reacts before the next line."""
    b = beat.lower()
    if not b:
        return 0.0
    if any(w in b for w in ("big", "roar", "cheer", "applause")):
        return 2.2
    if "trombone" in b:
        return 1.9
    if any(w in b for w in ("laugh", "groan", "shout")):
        return 1.6
    return 1.2


def speech_seconds(line: dict) -> float:
    """The voiced length when the episode has been voiced (timing.json), else an estimate."""
    return line.get("speech") or len(line["text"].split()) / WORDS_PER_SECOND


def line_seconds(line: dict) -> float:
    return round(speech_seconds(line) + 0.35 + beat_seconds(line.get("beat", "")), 2)


def apply_timing(folder: Path, script: dict) -> dict | None:
    """Copy each line's voiced length from timing.json into the script, if there is one."""
    path = folder / "timing.json"
    if not path.exists():
        return None
    timing = json.loads(path.read_text(encoding="utf-8"))
    lines = [line for segment in script["segments"] for line in segment["lines"]]
    if len(lines) != len(timing["lines"]):
        raise SystemExit("timing.json does not match script.json: run voice.py again")
    for line, voiced in zip(lines, timing["lines"]):
        line["speech"], line["voice_file"], line["parts"] = voiced["speech"], voiced["file"], voiced.get("parts")
    script["voice"] = timing.get("voice")
    return timing


def timeline(script: dict) -> list[dict]:
    out, t = [], 0.0
    for segment in script["segments"]:
        for line in segment["lines"]:
            out.append({"segment": segment["name"], "line": line, "start": round(t, 1), "seconds": line_seconds(line)})
            t += out[-1]["seconds"]
        t += 0.4
    return out


def clock(seconds: float) -> str:
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def describe(g: dict) -> str:
    kind = g.get("type")
    if kind == "score":
        return f"FINAL: {g['away']['name']} {g['away']['score']}, {g['home']['name']} {g['home']['score']}" + (f" ({g['note']})" if g.get("note") else "")
    if kind == "stat":
        return f"big number {g['big']}: {g['label']}"
    if kind == "list":
        return f"{g['title']}: " + "; ".join(g["items"])
    return " / ".join(x for x in (g.get("title"), g.get("subtitle")) if x)


# ---------------------------------------------------------------- pictures

def wrap(draw, text: str, fnt, width: float) -> list[str]:
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=fnt) <= width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def host(img: Image.Image, cx: float, cy: float, r: float, mood: str, talking: bool) -> None:
    """The host: a plain cartoon person in a suit. Nothing about him belongs to one sport."""
    d = ImageDraw.Draw(img)
    k, w = r / 128, max(3, int(5 * r / 128))
    d.rounded_rectangle([cx - 190 * k, cy + 100 * k, cx + 190 * k, cy + 330 * k], radius=int(80 * k), fill=SUIT, outline=INK, width=w)
    d.polygon([(cx - 58 * k, cy + 100 * k), (cx + 58 * k, cy + 100 * k), (cx, cy + 206 * k)], fill=CREAM, outline=INK)
    d.polygon([(cx - 15 * k, cy + 112 * k), (cx + 15 * k, cy + 112 * k), (cx + 22 * k, cy + 186 * k), (cx, cy + 210 * k), (cx - 22 * k, cy + 186 * k)], fill=RED, outline=INK)
    d.rectangle([cx - 32 * k, cy + 84 * k, cx + 32 * k, cy + 110 * k], fill=SKIN, outline=INK, width=w)
    for ex in (-1, 1):
        d.ellipse([cx + ex * r - 22 * k, cy - 22 * k, cx + ex * r + 22 * k, cy + 26 * k], fill=SKIN, outline=INK, width=w)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SKIN, outline=INK, width=w)
    d.chord([cx - r - 2 * k, cy - r - 12 * k, cx + r + 2 * k, cy - r + 74 * k], start=180, end=360, fill=HAIR, outline=INK, width=w)
    d.ellipse([cx - 70 * k, cy - r - 44 * k, cx + 30 * k, cy - r + 22 * k], fill=HAIR, outline=INK, width=w)
    face(d, cx, cy + 12 * k, r, mood, talking)


def face(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, mood: str, talking: bool) -> None:
    k = r / 128
    def P(x, y): return (cx + x * k, cy + y * k)
    def box(x0, y0, x1, y1): return [*P(x0, y0), *P(x1, y1)]
    lift = -10 if mood in ("excited", "shock") else (6 if mood == "deadpan" else 0)
    for ex in (-42, 42):
        d.ellipse(box(ex - 24, -56, ex + 24, 2), fill=CREAM, outline=INK, width=max(3, int(5 * k)))
        d.ellipse(box(ex - 9 + 4, -36, ex + 9 + 4, -14), fill=INK)
    d.line([P(-66, -70 + lift), P(-22, -76 + lift - (4 if mood == "shock" else 0))], fill=INK, width=max(4, int(8 * k)))
    d.line([P(22, -76 + lift - (4 if mood == "shock" else 0)), P(66, -70 + lift)], fill=INK, width=max(4, int(8 * k)))
    if mood == "shock" or (talking and mood == "excited"):
        h = 46 if mood == "shock" else 34
        d.ellipse(box(-34, 18, 34, 18 + h), fill=(90, 26, 30), outline=INK, width=max(3, int(5 * k)))
        d.ellipse(box(-16, 10 + h, 16, 18 + h), fill=(226, 104, 110))
    elif mood == "deadpan":
        d.line([P(-30, 40), P(30, 40)], fill=INK, width=max(4, int(7 * k)))
    elif talking:
        d.chord(box(-36, 8, 36, 56), start=0, end=180, fill=(90, 26, 30), outline=INK, width=max(3, int(5 * k)))
    else:
        d.arc(box(-40, 6, 40, 58), start=20, end=160, fill=INK, width=max(4, int(7 * k)))


def screen(img: Image.Image, g: dict) -> None:
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 700, 120, 1230, 480
    d.rounded_rectangle([x0 - 10, y0 - 10, x1 + 10, y1 + 10], radius=22, fill=INK)
    d.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=(14, 20, 40), outline=GOLD, width=4)
    cx = (x0 + x1) / 2

    def centred(text, y, fnt, fill=CREAM):
        d.text((cx - d.textlength(text, font=fnt) / 2, y), text, font=fnt, fill=fill)

    kind = g.get("type", "title")
    if kind == "title":
        f = font(58, True)
        while d.textlength(g.get("title", ""), font=f) > x1 - x0 - 50:
            f = font(f.size - 4, True)
        centred(g.get("title", ""), y0 + 110, f, GOLD)
        for i, line in enumerate(wrap(d, g.get("subtitle", ""), font(28), x1 - x0 - 60)):
            centred(line, y0 + 200 + i * 38, font(28))
    elif kind == "score":
        centred("FINAL", y0 + 26, font(26, True), GOLD)
        away, home = g["away"], g["home"]
        for i, (team, win) in enumerate(((away, away["score"] > home["score"]), (home, home["score"] > away["score"]))):
            y = y0 + 90 + i * 100
            d.rounded_rectangle([x0 + 30, y, x1 - 30, y + 82], radius=12, fill=(TEAL if win else (52, 60, 92)))
            name_font = font(38, True)
            while d.textlength(team["name"].upper(), font=name_font) > 300:
                name_font = font(name_font.size - 2, True)
            d.text((x0 + 56, y + 41 - name_font.size * 0.6), team["name"].upper(), font=name_font, fill=CREAM)
            s = str(team["score"])
            d.text((x1 - 56 - d.textlength(s, font=font(46, True)), y + 14), s, font=font(46, True), fill=CREAM)
        if g.get("note"):
            f = font(28, True)
            while d.textlength(g["note"], font=f) > x1 - x0 - 50:
                f = font(f.size - 2, True)
            centred(g["note"], y0 + 312, f, GOLD)
    elif kind == "stat":
        f = font(150, True)
        while d.textlength(g["big"], font=f) > x1 - x0 - 60:
            f = font(f.size - 8, True)
        label = wrap(d, g["label"], font(30), x1 - x0 - 60)[:3]
        lift = 40 * max(0, len(label) - 2)
        centred(g["big"], y0 + 70 - lift, f, GOLD)
        for i, line in enumerate(label):
            centred(line, y0 + 250 - lift + i * 40, font(30))
    elif kind == "list":
        centred(g["title"], y0 + 24, font(32, True), GOLD)
        size = 30
        while size > 16 and max(d.textlength("•  " + item, font=font(size)) for item in g["items"][:5]) > x1 - x0 - 60:
            size -= 2
        for i, item in enumerate(g["items"][:5]):
            d.text((x0 + 30, y0 + 86 + i * 62), "•  " + item, font=font(size), fill=CREAM)


def hook_band(img: Image.Image, text: str) -> None:
    """The segment's hook: the big line that stops the scroll, across the top of the frame."""
    d = ImageDraw.Draw(img)
    f = font(50, True)
    while d.textlength(text, font=f) > W - 120:
        f = font(f.size - 2, True)
    w = d.textlength(text, font=f)
    d.rounded_rectangle([W / 2 - w / 2 - 30, 18, W / 2 + w / 2 + 30, 34 + f.size + 22], radius=16, fill=(255, 214, 64), outline=INK, width=5)
    d.text((W / 2 - w / 2, 30), text, font=f, fill=INK)


# ---------------------------------------------------------------- script.md

def markdown(script: dict, facts: dict | None) -> str:
    rows = timeline(script)
    total = rows[-1]["start"] + rows[-1]["seconds"]
    out = [f"# {script['show']}: {script['title']}", "",
           f"Episode {script['episode']} · host: {script.get('host', 'Max')} · about {clock(total)} · English", "",
           script.get("logline", ""), ""]
    if script.get("facts_note"):
        out += [f"*{script['facts_note']}*", ""]
    for segment in script["segments"]:
        seg = [r for r in rows if r["segment"] == segment["name"]]
        out += [f"## {segment['name']} ({clock(seg[0]['start'])})", ""]
        if segment.get("hook"):
            out += [f"**HOOK (on screen, first frame):** {segment['hook']}", ""]
        if segment.get("graphic"):
            out += [f"*[SCREEN: {describe(segment['graphic'])}]*", ""]
        for r in seg:
            line = r["line"]
            if line.get("direction"):
                out += [f"*({line['direction']})*", ""]
            out += [f"**{script.get('host', 'Max').upper()}** ({line.get('mood', 'happy')}): {line['text']}", ""]
            if line.get("beat"):
                out += [f"*[SFX: {line['beat']}]*", ""]
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------- PDF

class Pdf:
    def __init__(self, path: Path):
        pdfmetrics.registerFont(TTFont("Sans", FONT))
        pdfmetrics.registerFont(TTFont("Sans-Bold", FONT_BOLD))
        pdfmetrics.registerFont(TTFont("Sans-Italic", FONT_ITALIC))
        self.c = canvas.Canvas(str(path), pagesize=A4)
        self.w, self.h = A4
        self.margin = 18 * mm

    def para(self, text: str, x: float, y: float, width: float, size: float = 10.5, face: str = "Sans", leading: float | None = None, colour=(0, 0, 0)) -> float:
        """Draw wrapped text from its top line at y; return the y below it."""
        leading = leading or size * 1.38
        self.c.setFont(face, size)
        self.c.setFillColorRGB(*colour)
        words, line = text.split(), ""
        for word in words:
            trial = f"{line} {word}".strip()
            if pdfmetrics.stringWidth(trial, face, size) <= width:
                line = trial
            else:
                self.c.drawString(x, y, line)
                y -= leading
                line = word
        if line:
            self.c.drawString(x, y, line)
            y -= leading
        return y

    def image(self, path: Path, x: float, y_top: float, width: float) -> float:
        with Image.open(path) as im:
            iw, ih = im.size
        height = width * ih / iw
        self.c.drawImage(str(path), x, y_top - height, width, height)
        return y_top - height

    def footer(self, text: str) -> None:
        self.c.setFont("Sans", 8)
        self.c.setFillColorRGB(0.45, 0.45, 0.45)
        self.c.drawString(self.margin, 10 * mm, text)

    def page(self) -> None:
        self.c.showPage()


def build_pdf(folder: Path, script: dict, facts: dict | None, pictures: list[Path], sheet: Path) -> Path:
    out = folder / f"bounce-back-{script['episode']}.pdf"
    pdf = Pdf(out)
    c, m, width = pdf.c, pdf.margin, A4[0] - 2 * pdf.margin
    rows = timeline(script)
    total = rows[-1]["start"] + rows[-1]["seconds"]
    foot = f"{script['show']} · {script['episode']} · script book for video production"

    # title page
    y = pdf.h - 40 * mm
    c.setFont("Sans-Bold", 30)
    c.drawString(m, y, script["show"])
    y = pdf.para(script["title"], m, y - 14 * mm, width, 18, "Sans-Bold")
    name = script.get("host", "Max")
    y = pdf.para(f"Episode {script['episode']} · host: {name} · about {clock(total)} · {len(script['segments'])} segments · English", m, y - 4 * mm, width, 11)
    y = pdf.para(script.get("logline", ""), m, y - 6 * mm, width, 12)
    y = pdf.image(pictures[0], m, y - 8 * mm, width)
    y = pdf.para(script.get("facts_note", ""), m, y - 8 * mm, width, 9.5, "Sans-Italic")
    y = pdf.para("How to read this book: one comic, one stand-up set. Each segment opens with its hook (the yellow band and the first line), so it can also be cut on its own into a vertical clip. "
                 "Each segment page shows a frame from the animation (Max on stage, the segment's card beside him, the captions), then every line in order. "
                 "Bold is spoken. The mood says which face to use. Italic lines in brackets are stage directions and sound cues. "
                 + (f"Timecodes follow the voice track (Kokoro voice {script['voice']}), so they match the animation." if script.get("voice")
                    else "Timecodes are estimates at about 2.6 words a second; let the voice set the real timing."), m, y - 4 * mm, width, 9.5)
    pdf.footer(foot)
    pdf.page()

    # host page
    y = pdf.h - 30 * mm
    c.setFont("Sans-Bold", 22)
    c.drawString(m, y, f"The host: {name}")
    y = pdf.image(sheet, m, y - 8 * mm, width)
    notes = [
        ("Look", "A plain cartoon comic: big round head, dark quiff, a teal suit, white shirt, red tie, a hand mic. Nothing on him belongs to one sport (no jersey, no ball, no team colours), so he can carry any story. Keep the look simple; the jokes are the show. No league or team logos, no real person's likeness."),
        ("Set", "A comedy-club stage: brick wall, red curtains, one spotlight, a mic stand and a stool with a glass of water; the audience in silhouette along the bottom of the frame. Each story's card (score, number or list) slides in on the right."),
        ("Voice", "A stand-up comic and the world's biggest armchair fan: he has never finished a jog and has opinions about everyone who has. An original voice, not an impression of any real comedian."),
        ("Toolkit", "Observational setup, then the punchline; act-outs (he plays the game, the mirror, the sandwich counter); crowd work with the front row; the rule of three; deadpan tags; callbacks (the couch, the socks, the car park). A laugh about every ten seconds."),
        ("Every sport", "Each story gets one plain line first, so a viewer who doesn't follow that sport still gets it, then the joke. The jokes are about the numbers, the situation and himself, never mean about a player."),
        ("Faces", "happy: warm smile · excited: brows up, wide grin · shock: brows up, mouth wide open · deadpan: flat brows, straight mouth, dry delivery."),
    ]
    for label, text in notes:
        c.setFont("Sans-Bold", 11)
        c.setFillColorRGB(0, 0, 0)
        c.drawString(m, y - 9 * mm, label)
        y = pdf.para(text, m + 34 * mm, y - 9 * mm, width - 34 * mm, 10.5)
    pdf.footer(foot)
    pdf.page()

    # segment pages
    for i, (segment, picture) in enumerate(zip(script["segments"], pictures), 1):
        seg = [r for r in rows if r["segment"] == segment["name"]]
        y = pdf.h - 22 * mm
        c.setFont("Sans-Bold", 16)
        c.setFillColorRGB(0, 0, 0)
        c.drawString(m, y, f"{i}. {segment['name']}")
        c.setFont("Sans", 10)
        span = f"{clock(seg[0]['start'])}–{clock(seg[-1]['start'] + seg[-1]['seconds'])}"
        c.drawRightString(pdf.w - m, y, span)
        y = pdf.image(picture, m, y - 6 * mm, width)
        if segment.get("hook"):
            y = pdf.para(f"HOOK (on screen, first frame): {segment['hook']}", m, y - 7 * mm, width, 11, "Sans-Bold", colour=(0.6, 0.3, 0.0))
            y += 4 * mm
        if segment.get("graphic"):
            y = pdf.para(f"[SCREEN: {describe(segment['graphic'])}]", m, y - 7 * mm, width, 9.5, "Sans-Italic", colour=(0.25, 0.25, 0.45))
        y -= 3 * mm
        for r in seg:
            line = r["line"]
            if line.get("direction"):
                y = pdf.para(f"({line['direction']})", m + 16 * mm, y - 2 * mm, width - 16 * mm, 9.5, "Sans-Italic", colour=(0.3, 0.3, 0.3))
            c.setFont("Sans", 8.5)
            c.setFillColorRGB(0.45, 0.45, 0.45)
            c.drawString(m, y - 2 * mm, clock(r["start"]))
            c.setFont("Sans-Bold", 10.5)
            c.setFillColorRGB(0, 0, 0)
            c.drawString(m + 16 * mm, y - 2 * mm, f"{name.upper()} ({line.get('mood', 'happy')}):")
            y = pdf.para(line["text"], m + 16 * mm, y - 2 * mm - 5.2 * mm, width - 16 * mm, 11, "Sans-Bold")
            if line.get("beat"):
                y = pdf.para(f"[SFX: {line['beat']}]", m + 16 * mm, y, width - 16 * mm, 9.5, "Sans-Italic", colour=(0.3, 0.3, 0.3))
            y -= 2 * mm
        pdf.footer(foot)
        pdf.page()

    # fact sheet
    if facts:
        y = pdf.h - 25 * mm
        c.setFont("Sans-Bold", 18)
        c.drawString(m, y, "Fact sheet")
        y = pdf.para(f"Source: {facts['source']} (fetched {facts.get('fetched', '')}). {facts.get('rule', '')}", m, y - 8 * mm, width, 8.5, colour=(0.3, 0.3, 0.3))
        used = {i for segment in script["segments"] for i in segment.get("games", [])}
        for g in [g for g in facts["games"] if g["id"] in used] or facts["games"]:
            if y < 40 * mm:
                pdf.footer(foot)
                pdf.page()
                y = pdf.h - 20 * mm
            a, h = g["away"], g["home"]
            line = f"[{g.get('league', '')}] {a['name']} {a['score']} at {h['name']} {h['score']}" + (f" ({g['status']})" if g.get("status", "Final") not in ("Final", "FT") else "")
            y = pdf.para(line, m, y - 4 * mm, width, 10.5, "Sans-Bold")
            top = lambda t: t["leaders"].get("rating") or t["leaders"].get("points")
            leaders = "; ".join(f"{t['short']}: {top(t)['player']} {top(t)['value']}" for t in (a, h) if top(t))
            if leaders:
                y = pdf.para(leaders, m + 4 * mm, y, width - 4 * mm, 9)
            if g.get("recap_title"):
                y = pdf.para(g["recap_title"], m + 4 * mm, y, width - 4 * mm, 9, "Sans-Bold", colour=(0.25, 0.25, 0.25))
            if g.get("recap"):
                y = pdf.para(g["recap"], m + 4 * mm, y, width - 4 * mm, 9, "Sans-Italic", colour=(0.25, 0.25, 0.25))
        for section in facts.get("sections", []):
            if y < 50 * mm:
                pdf.footer(foot)
                pdf.page()
                y = pdf.h - 20 * mm
            y = pdf.para(section["title"], m, y - 5 * mm, width, 10.5, "Sans-Bold")
            for line in section["lines"]:
                if y < 22 * mm:
                    pdf.footer(foot)
                    pdf.page()
                    y = pdf.h - 20 * mm
                y = pdf.para(line, m + 4 * mm, y, width - 4 * mm, 8.5, colour=(0.2, 0.2, 0.2))
        if facts.get("not_final"):
            names = ", ".join(f"{g['away']['short']} at {g['home']['short']} ({g.get('league', '')})" for g in facts["not_final"])
            y = pdf.para(f"Not final when written, left out: {names}.", m, y - 4 * mm, width, 9.5, "Sans-Italic")
        pdf.footer(foot)
        pdf.page()
    c.save()
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("episode", help="episode folder with script.json (and facts.json)")
    args = parser.parse_args(argv)
    folder = Path(args.episode)
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    facts_path = folder / "facts.json"
    facts = json.loads(facts_path.read_text(encoding="utf-8")) if facts_path.exists() else None
    apply_timing(folder, script)
    (folder / "script.md").write_text(markdown(script, facts), encoding="utf-8")
    pics = folder / "pictures"
    pics.mkdir(exist_ok=True)
    pictures = []
    import animate  # the book's pictures are frames from the animation
    for i, still in enumerate(animate.Show(script).stills(), 1):
        path = pics / f"{i:02}.png"
        still.save(path)
        pictures.append(path)
    sheet = pics / "host.png"
    animate.host_sheet().save(sheet)
    out = build_pdf(folder, script, facts, pictures, sheet)
    rows = timeline(script)
    print(f"{out}: {len(script['segments'])} segments, {len(rows)} lines, about {clock(rows[-1]['start'] + rows[-1]['seconds'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
