"""Build a Bounce Back episode's script book: script.json -> script.md, pictures and a PDF.

    python shows/nba-daily/tools/book.py shows/nba-daily/episodes/<date>

The PDF is the hand-over to whoever makes the video, in the style of the VDLC picture
book. It has:
- a title page;
- a host page (Bounce's look, expressions and voice);
- one page per segment: the picture, the screen graphic, and every line with its mood,
  stage direction, sound cue and timecode;
- a fact sheet with each game's final score and recap line from facts.json.

The timecodes assume about 2.6 spoken words a second, plus a pause for each laugh or
sound cue.
"""
from __future__ import annotations

import argparse
import json
import math
import random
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

MOODS = {
    "happy": "warm smile",
    "excited": "brows up, wide grin",
    "shock": "brows up, mouth wide open",
    "deadpan": "flat brows, straight mouth, dry delivery",
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


# ---------------------------------------------------------------- timing

def line_seconds(line: dict) -> float:
    return round(len(line["text"].split()) / WORDS_PER_SECOND + 0.5 + (0.9 if line.get("beat") else 0.0), 1)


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


def studio() -> Image.Image:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(NAVY[i] * (1 - k) + NAVY_2[i] * k) for i in range(3)))
    rnd, x = random.Random(7), 0
    while x < W:
        w, h = rnd.randint(50, 110), rnd.randint(80, 220)
        d.rectangle([x, 470 - h, x + w - 6, 470], fill=(38, 52, 100))
        for wy in range(470 - h + 14, 460, 26):
            for wx in range(x + 10, x + w - 16, 22):
                if rnd.random() < 0.45:
                    d.rectangle([wx, wy, wx + 8, wy + 10], fill=(96, 110, 160))
        x += w
    d.rectangle([0, 470, W, H], fill=(22, 30, 62))
    d.ellipse([170, 600, 640, 680], fill=(40, 54, 104))
    return img


def ball(img: Image.Image, cx: int, cy: int, r: int) -> None:
    """The basketball body, its seams clipped to the circle."""
    layer = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=ORANGE)
    s = max(3, r // 26)
    ld.arc([-r - 20, 4, r // 2 + 10, 2 * r - 4], start=-62, end=62, fill=INK, width=s)
    ld.arc([3 * r // 2 - 10, 4, 3 * r + 20, 2 * r - 4], start=118, end=242, fill=INK, width=s)
    ld.arc([12, -r, 2 * r - 12, r // 3], start=20, end=160, fill=INK, width=s)
    mask = Image.new("L", (2 * r, 2 * r), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
    img.paste(layer, (cx - r, cy - r), mask)
    ImageDraw.Draw(img).ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=max(4, r // 18))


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


def bow_tie(d: ImageDraw.ImageDraw, cx: int, by: int, k: float = 1.0) -> None:
    d.polygon([(cx - 52 * k, by - 22 * k), (cx - 6 * k, by), (cx - 52 * k, by + 22 * k)], fill=RED, outline=INK)
    d.polygon([(cx + 52 * k, by - 22 * k), (cx + 6 * k, by), (cx + 52 * k, by + 22 * k)], fill=RED, outline=INK)
    d.ellipse([cx - 12 * k, by - 12 * k, cx + 12 * k, by + 12 * k], fill=RED, outline=INK, width=3)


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
        centred(g["big"], y0 + 70, f, GOLD)
        for i, line in enumerate(wrap(d, g["label"], font(30), x1 - x0 - 60)[:3]):
            centred(line, y0 + 250 + i * 40, font(30))
    elif kind == "list":
        centred(g["title"], y0 + 24, font(32, True), GOLD)
        for i, item in enumerate(g["items"][:5]):
            d.text((x0 + 40, y0 + 86 + i * 62), "•  " + item, font=font(30), fill=CREAM)


def desk(d: ImageDraw.ImageDraw) -> None:
    d.rounded_rectangle([140, 470, 640, 650], radius=18, fill=(122, 70, 40), outline=INK, width=6)
    d.rectangle([140, 470, 640, 500], fill=(150, 92, 54), outline=INK, width=6)
    d.rounded_rectangle([225, 520, 555, 590], radius=12, fill=ORANGE, outline=INK, width=5)
    f = font(36, True)
    d.text((390 - d.textlength("BOUNCE BACK", font=f) / 2, 533), "BOUNCE BACK", font=f, fill=CREAM)


def hook_band(img: Image.Image, text: str) -> None:
    """The segment's hook: the big line that stops the scroll, across the top of the frame."""
    d = ImageDraw.Draw(img)
    f = font(50, True)
    while d.textlength(text, font=f) > W - 120:
        f = font(f.size - 2, True)
    w = d.textlength(text, font=f)
    d.rounded_rectangle([W / 2 - w / 2 - 30, 18, W / 2 + w / 2 + 30, 34 + f.size + 22], radius=16, fill=(255, 214, 64), outline=INK, width=5)
    d.text((W / 2 - w / 2, 30), text, font=f, fill=INK)


def segment_picture(segment: dict) -> Image.Image:
    img = studio()
    screen(img, segment.get("graphic", {}))
    if segment.get("hook"):
        hook_band(img, segment["hook"])
    first = segment["lines"][0]
    mood = first.get("mood", "happy")
    d = ImageDraw.Draw(img)
    cx, cy, r = 390, 318, 128
    d.line([(cx + 96, cy + 70), (cx + 150, cy + 128)], fill=INK, width=16)
    d.line([(cx + 96, cy + 70), (cx + 150, cy + 128)], fill=ORANGE_DARK, width=9)
    d.rounded_rectangle([cx + 128, cy + 96, cx + 196, cy + 150], radius=6, fill=CREAM, outline=INK, width=4)
    ball(img, cx, cy, r)
    face(d, cx, cy, r, mood, talking=True)
    bow_tie(d, cx, cy + r - 6)
    desk(d)
    return img


def host_sheet() -> Image.Image:
    """Bounce in his four expressions, for the host page."""
    img = Image.new("RGB", (1600, 520), CREAM)
    d = ImageDraw.Draw(img)
    for i, mood in enumerate(MOODS):
        cx, cy, r = 200 + i * 400, 220, 140
        ball(img, cx, cy, r)
        face(d, cx, cy, r, mood, talking=False)
        bow_tie(d, cx, cy + r - 6, 1.05)
        f = font(40, True)
        d.text((cx - d.textlength(mood, font=f) / 2, 440), mood, font=f, fill=INK)
    return img


# ---------------------------------------------------------------- script.md

def markdown(script: dict, facts: dict | None) -> str:
    rows = timeline(script)
    total = rows[-1]["start"] + rows[-1]["seconds"]
    out = [f"# {script['show']}: {script['title']}", "",
           f"Episode {script['episode']} · host: Bounce · about {clock(total)} · English", "",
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
            out += [f"**BOUNCE** ({line.get('mood', 'happy')}): {line['text']}", ""]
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
    y = pdf.para(f"Episode {script['episode']} · host: Bounce · about {clock(total)} · {len(script['segments'])} segments · English", m, y - 4 * mm, width, 11)
    y = pdf.para(script.get("logline", ""), m, y - 6 * mm, width, 12)
    y = pdf.image(pictures[0], m, y - 8 * mm, width)
    y = pdf.para(script.get("facts_note", ""), m, y - 8 * mm, width, 9.5, "Sans-Italic")
    y = pdf.para("How to read this book: one host, one monologue. Each segment opens with its hook (the yellow band and the first line), so it can also be cut on its own into a vertical clip. "
                 "Each segment page shows the shot (Bounce at the desk, the studio screen behind him), then every line in order. "
                 "Bold is spoken. The mood says which face to use. Italic lines in brackets are stage directions and sound cues. "
                 "Timecodes are estimates at about 2.6 words a second; let the voice set the real timing.", m, y - 4 * mm, width, 9.5)
    pdf.footer(foot)
    pdf.page()

    # host page
    y = pdf.h - 30 * mm
    c.setFont("Sans-Bold", 22)
    c.drawString(m, y, "The host: Bounce")
    y = pdf.image(sheet, m, y - 8 * mm, width)
    notes = [
        ("Look", "A basketball with a cartoon face: orange (#EC7A2C), dark ink seams and outline, cream eyes, a red bow tie. No arms except one small arm holding cue cards at the desk. No league or team logos anywhere."),
        ("Set", "Navy studio with a city skyline behind; a wooden desk with an orange BOUNCE BACK plate; a screen on the right for scores and numbers (gold frame)."),
        ("Voice", "A late-night stand-up comic who happens to be a basketball. Confident, a bit vain, a bit sorry for himself. Setup, pause, punchline; then straight on to the next joke. A laugh about every ten seconds."),
        ("Comedy rules", "Joke about the numbers, the night and himself, never mean about a player. Absurd comparisons (a Roomba with a jump shot), callbacks to earlier jokes, and he groans at his own worst pun."),
        ("Running gags", "Being a ball (dribbled, slapped on the floor, losing air, 'pray for my valve'); his agent; his producer reading the comments for him; 'Stay inflated' as the sign-off."),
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
            c.drawString(m + 16 * mm, y - 2 * mm, f"BOUNCE ({line.get('mood', 'happy')}):")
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
        for g in facts["games"]:
            a, h = g["away"], g["home"]
            line = f"{a['name']} {a['score']} at {h['name']} {h['score']}"
            y = pdf.para(line, m, y - 4 * mm, width, 10.5, "Sans-Bold")
            leaders = "; ".join(f"{t['short']}: {t['leaders']['rating']['player']} {t['leaders']['rating']['value']}" for t in (a, h) if t["leaders"].get("rating"))
            if leaders:
                y = pdf.para(leaders, m + 4 * mm, y, width - 4 * mm, 9)
            if g.get("recap"):
                y = pdf.para(g["recap"], m + 4 * mm, y, width - 4 * mm, 9, "Sans-Italic", colour=(0.25, 0.25, 0.25))
        if facts.get("not_final"):
            names = ", ".join(f"{g['away']['short']} at {g['home']['short']}" for g in facts["not_final"])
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
    (folder / "script.md").write_text(markdown(script, facts), encoding="utf-8")
    pics = folder / "pictures"
    pics.mkdir(exist_ok=True)
    pictures = []
    for i, segment in enumerate(script["segments"], 1):
        path = pics / f"{i:02}.png"
        segment_picture(segment).save(path)
        pictures.append(path)
    sheet = pics / "host.png"
    host_sheet().save(sheet)
    out = build_pdf(folder, script, facts, pictures, sheet)
    rows = timeline(script)
    print(f"{out}: {len(script['segments'])} segments, {len(rows)} lines, about {clock(rows[-1]['start'] + rows[-1]['seconds'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
