"""How Safe Mode looks: its colours and letters, and Norbert himself.

He starts from docs/safe-mode/mockup.py, the approved drawing, at twice the size and scaled down, for smooth edges.
"""
from __future__ import annotations

import functools
import math
import unicodedata

from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfbase.ttfonts import TTFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

INK, CREAM = (33, 26, 38), (250, 244, 228)
WALL, RACK, RACK_DARK = (126, 150, 140), (214, 201, 172), (150, 138, 112)
ORANGE, SKY, PINK = (240, 127, 46), (84, 150, 214), (222, 96, 140)   # the three cables
BLUE, AMBER, PAPER = (47, 93, 168), (246, 186, 56), (236, 233, 224)
SKIN, HAIR, SHIRT, VEST, ZIGZAG, TROUSERS = (246, 208, 178), (178, 84, 42), (190, 212, 232), (122, 46, 77), (170, 92, 122), (92, 74, 58)
MOUTH, LENS, METAL = (90, 26, 30), (236, 246, 250), (84, 84, 96)

# his arms, as (elbow, hand) from the centre of the head: the free one by mood, and the one with the microphone
POSES = {
    "happy": ((-104, 150), (-70, 196)),
    "excited": ((-126, 112), (-132, 20)),
    "shock": ((-112, 40), (-74, -40)),
    "deadpan": ((-92, 150), (-94, 222)),
}
MIC_TALK = ((108, 160), (56, 92))
MIC_REST = ((106, 166), (66, 142))
SCALE = 2
BOX = (-180, -136, 160, 352)   # everything he may reach, from the centre of the head


# ---------------------------------------------------------------- letters

@functools.lru_cache(maxsize=None)
def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


@functools.lru_cache(maxsize=1)
def _letters() -> frozenset[int]:
    """The characters both fonts can draw, without their few crude emoji and the marks that ask for one."""
    both = set(TTFont("look", FONT).face.charToGlyph) & set(TTFont("look-bold", FONT_BOLD).face.charToGlyph)
    return frozenset(code for code in both if code < 0x1F000 and not 0xFE00 <= code <= 0xFE0F)


def _plain(text: str) -> str:
    kept = []
    for letter in text:
        if letter.isspace():
            kept.append(" ")
        elif ord(letter) in _letters() and unicodedata.category(letter)[0] != "C":
            kept.append(letter)
        else:   # a full-width or styled letter has a plain form; an emoji has none
            kept += [part for part in unicodedata.normalize("NFKD", letter) if part.isascii() and part.isprintable()]
    return " ".join("".join(kept).split())


def drawable(value):
    """The same script or fact sheet with the letters the fonts lack taken out of every text, so none shows as a box."""
    if isinstance(value, str):
        return _plain(value)
    if isinstance(value, list):
        return [drawable(item) for item in value]
    return {key: drawable(item) for key, item in value.items()} if isinstance(value, dict) else value


def fit(draw: ImageDraw.ImageDraw, text: str, width: float, start: int, least: int = 14, bold: bool = True) -> ImageFont.FreeTypeFont:
    """The largest font from start down to least that keeps the text on one line of this width."""
    size = start
    while size > least and draw.textlength(text, font=font(size, bold)) > width:
        size -= 1
    return font(size, bold)


def wrap(measure, text: str, width: float) -> list[str]:
    """The text in lines of at most this width. A word that is wider than a line is broken."""
    lines, current = [], ""
    for word in text.split():
        while measure(word) > width and len(word) > 1:
            room = f"{current} " if current else ""
            cut = next((n for n in range(len(word) - 1, 0, -1) if measure(room + word[:n]) <= width), 0 if room else 1)
            if cut:
                lines.append(room + word[:cut])
                word = word[cut:]
            else:
                lines.append(current)
            current = ""
        joined = f"{current} {word}" if current else word
        if current and measure(joined) > width:
            lines.append(current)
            joined = word
        current = joined
    return lines + ([current] if current else [])


def fit_lines(draw: ImageDraw.ImageDraw, text: str, width: float, height: float, start: int, least: int = 14, bold: bool = False):
    """(font, lines, step): the largest font whose wrapped lines stay inside the width and the height."""
    for size in range(start, least - 1, -1):
        face, step = font(size, bold), round(size * 1.3)
        lines = wrap(lambda words, face=face: draw.textlength(words, font=face), text, width)
        if len(lines) * step <= height:
            break
    return face, lines[:max(1, int(height // step))], step


# ---------------------------------------------------------------- Norbert

class Pen:
    """An ImageDraw that takes positions from the centre of the head, and draws them larger."""

    def __init__(self, image: Image.Image, x: float, y: float, scale: float):
        self.draw, self.x, self.y, self.scale = ImageDraw.Draw(image), x, y, scale

    def at(self, points) -> list[tuple[float, float]]:
        return [((self.x + x) * self.scale, (self.y + y) * self.scale) for x, y in points]

    def box(self, box) -> list[tuple[float, float]]:
        return self.at((box[:2], box[2:]))

    def line(self, points, fill, width):
        points, width = self.at(points), round(width * self.scale)
        self.draw.line(points, fill=fill, width=width, joint="curve")
        for x, y in (points[0], points[-1]):   # round ends
            r = width / 2 - 0.5
            self.draw.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def shape(self, kind: str, where, fill, width=0, **more):
        where = self.at(where) if kind == "polygon" else self.box(where)
        if "radius" in more:
            more["radius"] *= self.scale
        getattr(self.draw, kind)(where, fill=fill, **({"outline": INK, "width": round(width * self.scale)} if width else {}), **more)


def _legs(pen: Pen, walk: float) -> None:
    step = 12 * math.sin(walk)
    for side, move in ((-1, step), (1, -step)):
        x = side * 24 + move
        pen.shape("rounded_rectangle", (x - 16, 180, x + 16, 334), TROUSERS, 3, radius=6)
        pen.shape("ellipse", (x - 23 + side * 6, 322, x + 23 + side * 6, 346), INK)


def _body(pen: Pen) -> None:
    pen.shape("rounded_rectangle", (-86, 70, 86, 212), SHIRT, 4, radius=38)
    pen.shape("rounded_rectangle", (-64, 74, 64, 212), VEST, 4, radius=20)
    for row in range(3):
        pen.line([(-56 + i * 11.2, 124 + row * 24 + (8 if i % 2 else 0)) for i in range(11)], AMBER if row == 1 else ZIGZAG, 5)
    pen.shape("polygon", [(-30, 72), (30, 72), (0, 108)], SHIRT, 2)
    pen.line([(-26, 78), (1, 148), (26, 78)], ORANGE, 6)
    pen.shape("ellipse", (-4, 79, 4, 87), INK)   # the top button, done up
    pen.shape("rounded_rectangle", (-20, 146, 22, 186), CREAM, 3, radius=4)
    pen.shape("ellipse", (-13, 152, 1, 166), SKIN, 1)
    pen.line([(6, 157), (15, 157)], INK, 2)
    pen.line([(-11, 175), (13, 175)], INK, 2)


def _head(pen: Pen, mood: str, talking: bool, blink: bool) -> None:
    pen.shape("rectangle", (-18, 52, 18, 78), SKIN, 4)
    for side in (-1, 1):
        pen.shape("ellipse", (side * 62 - 14, -10, side * 62 + 14, 20), SKIN, 4)
    pen.shape("rounded_rectangle", (-62, -84, 62, 66), SKIN, 4, radius=52)
    pen.line([(30, -103), (42, -122), (50, -114)], INK, 11)   # the hair that won't lie down
    pen.line([(30, -103), (42, -122), (50, -114)], HAIR, 6)
    pen.shape("polygon", [(-66, -28), (-68, -70), (-44, -102), (30, -106), (62, -82), (66, -28), (54, -52), (6, -62), (-34, -76), (-54, -52)], HAIR, 2.5)
    pen.line([(-34, -76), (-40, -101)], INK, 3)
    lift = {"shock": -9, "excited": -6, "deadpan": 5}.get(mood, 0)
    for side in (-1, 1):
        x = side * 29
        pen.shape("rounded_rectangle", (x - 26, -34, x + 26, 12), LENS, 6, radius=8)
        if blink:
            pen.shape("rectangle", (x - 20, -28, x + 20, 6), SKIN)
            pen.line([(x - 14, -8), (x + 14, -8)], INK, 3)
        else:
            eye = 7 if mood == "shock" else 6
            pen.shape("ellipse", (x - eye + 2, -14 - eye, x + eye + 2, -14 + eye), INK)
            if mood == "deadpan":
                pen.shape("rectangle", (x - 20, -28, x + 20, -15), SKIN)
                pen.line([(x - 19, -14), (x + 19, -14)], INK, 2)
        pen.line([(x - 18, -46 + lift - (4 * side if mood == "happy" else 0)), (x + 18, -46 + lift)], HAIR, 7)
    pen.line([(-3, -14), (3, -14)], INK, 6)
    pen.draw.arc(pen.box((-8, 10, 8, 24)), 20, 170, fill=INK, width=round(3 * pen.scale))
    if mood == "shock":
        pen.shape("ellipse", (-12, 28, 12, 56) if talking else (-9, 34, 9, 52), MOUTH, 3)
    elif talking:
        pen.shape("chord", (-24, 20, 24, 56) if mood != "deadpan" else (-18, 28, 18, 52), MOUTH, 3, start=0, end=180)
        pen.shape("rectangle", (-10, 40, 10, 45), CREAM)
    elif mood == "deadpan":
        pen.line([(-17, 42), (15, 42)], INK, 5)
    else:
        pen.line([(-20, 38), (-8, 44), (10, 44), (22, 36)], INK, 4)


def _arm(pen: Pen, shoulder, elbow, hand, finger: bool = False) -> None:
    pen.line([shoulder, elbow, hand], INK, 28)
    pen.line([shoulder, elbow, hand], SHIRT, 20)
    x, y = hand
    if finger:
        pen.line([(x, y - 8), (x, y - 31)], INK, 13)
        pen.line([(x, y - 8), (x, y - 31)], SKIN, 7)
    pen.shape("ellipse", (x - 13, y - 13, x + 13, y + 13), SKIN, 3)


def norbert(img: Image.Image, cx: float, cy: float, mood: str = "happy", talking: bool = False, free=None, mic=MIC_TALK,
            walk: float = 0.0, blink: bool = False, zoom: int = 1) -> None:
    """Draw him with the centre of his head at (cx, cy). free and mic are (elbow, hand) from there; walk moves his legs. On a cover he is larger."""
    free = free or POSES[mood]
    left, top, right, bottom = BOX
    whole_x, whole_y = math.floor(cx), math.floor(cy)
    scale = SCALE * zoom
    layer = Image.new("RGBA", ((right - left) * scale, (bottom - top) * scale), (*INK, 0))
    pen = Pen(layer, cx - whole_x - left, cy - whole_y - top, scale)
    _legs(pen, walk)
    _body(pen)
    _head(pen, mood, talking, blink)
    _arm(pen, (-74, 88), *free, finger=mood == "excited")
    x, y = mic[1]
    pen.line([(x, y), (x - 14, y - 24)], INK, 10)
    pen.shape("ellipse", (x - 28, y - 40, x - 2, y - 14), METAL, 3)
    _arm(pen, (74, 88), *mic)
    layer = layer.resize(((right - left) * zoom, (bottom - top) * zoom), Image.Resampling.BOX)
    img.paste(layer, (whole_x + left * zoom, whole_y + top * zoom), layer)


def host_sheet() -> Image.Image:
    """Norbert in his four moods, for the script book."""
    sheet = Image.new("RGB", (1280, 520), CREAM)
    draw = ImageDraw.Draw(sheet)
    for i, mood in enumerate(POSES):
        x = 170 + i * 312
        norbert(sheet, x, 140, mood, talking=mood in ("excited", "shock"))
        draw.text((x, 502), mood, font=font(26), fill=INK, anchor="mm")
    return sheet
