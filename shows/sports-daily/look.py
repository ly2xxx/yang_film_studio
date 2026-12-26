"""How Bounce Back looks: its colours, its letters in English and in Chinese, and Max himself.

Nothing on Max belongs to one sport, so he can carry any story.
"""
from __future__ import annotations

import functools
import math
import unicodedata

from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfbase.ttfonts import TTFont

from vdlc_shows.timing import CJK, tokens

TRUETYPE = "/usr/share/fonts/truetype/"
CHINESE = f"{TRUETYPE}wqy/wqy-zenhei.ttc"
FONTS = {"en": {"plain": f"{TRUETYPE}dejavu/DejaVuSans.ttf", "bold": f"{TRUETYPE}dejavu/DejaVuSans-Bold.ttf", "italic": f"{TRUETYPE}liberation/LiberationSans-Italic.ttf"},
         "zh": dict.fromkeys(("plain", "bold", "italic"), CHINESE)}
WORDS = {
    "en": {"brand": "BOUNCE BACK", "plate": "AI-generated · facts: {sites}", "final": "FINAL", "ha": ("HA", "HA!"), "bullet": "•  ",
           "happy": "happy", "excited": "excited", "shock": "shock", "deadpan": "deadpan"},
    "zh": {"brand": "触底反弹", "plate": "AI 生成 · 数据：{sites}", "final": "全场结束", "ha": ("哈", "哈哈！"), "bullet": "·  ",   # the Chinese font has no •
           "happy": "开心", "excited": "兴奋", "shock": "震惊", "deadpan": "冷面"},
}

INK, NAVY, CREAM, GOLD, YELLOW = (24, 22, 30), (14, 20, 40), (250, 244, 228), (246, 196, 72), (255, 214, 64)
ORANGE, TEAL, RED, SLATE = (236, 122, 44), (44, 168, 160), (214, 70, 70), (52, 60, 92)
SKIN, HAIR, SUIT, TROUSERS, SHOES, MOUTH, TONGUE = (246, 204, 164), (70, 44, 32), (36, 96, 120), (38, 38, 52), (24, 20, 22), (90, 26, 30), (226, 104, 110)
METAL, CABLE = (70, 70, 78), (30, 30, 34)

HEAD = 80   # his head's radius on the stage
# his free arm by mood, as (elbow, hand) from the centre of the head; it is the arm on the viewer's left
POSES = {
    "happy": ((-140, 160), (-160, 232)),
    "excited": ((-168, 118), (-218, 38)),
    "shock": ((-150, 40), (-128, -70)),
    "deadpan": ((-112, 182), (-108, 268)),
}
MIC_TALK = ((126, 178), (64, 96))
MIC_REST = ((124, 196), (86, 178))


# ---------------------------------------------------------------- letters

@functools.lru_cache(maxsize=None)
def font(size: int, language: str = "en", face: str = "bold") -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONTS[language][face], size)


@functools.lru_cache(maxsize=1)
def _letters() -> frozenset[int]:
    """The characters of the Chinese font, which lacks some European letters."""
    return frozenset(TTFont("letters", CHINESE, subfontIndex=0).face.charToGlyph)


def _plain(letter: str) -> str:
    """"š" as "s" and "•" as "·" when the Chinese font can't draw them. A letter with no plain form in it stays as it is."""
    bare = "·" if letter == "•" else "".join(one for one in unicodedata.normalize("NFKD", letter) if not unicodedata.combining(one))
    return letter if ord(letter) in _letters() or not bare or any(ord(one) not in _letters() for one in bare) else bare


def drawable(value, language: str):
    """A script as the pictures can show it, in letters its font has."""
    if language != "zh":
        return value
    if isinstance(value, str):
        return "".join(map(_plain, value))
    if isinstance(value, list):
        return [drawable(item, language) for item in value]
    return {key: drawable(item, language) for key, item in value.items()} if isinstance(value, dict) else value


def join(pieces: list[str], chinese: bool) -> str:
    return "".join(pieces).strip() if chinese else " ".join(pieces)


def wrap(measure, text: str, width: float) -> list[str]:
    """The text in lines of at most this width: between words, or between Chinese characters."""
    chinese, lines, current = bool(CJK.search(text)), [], []
    for piece in tokens(text):
        if current and measure(join([*current, piece], chinese)) > width:
            lines.append(join(current, chinese))
            current = [piece.lstrip()]
        else:
            current.append(piece)
    return lines + ([join(current, chinese)] if current else [])


def fit(draw: ImageDraw.ImageDraw, text: str, width: float, start: int, language: str, step: int = 2) -> ImageFont.FreeTypeFont:
    """The largest bold font from start down that keeps the text on one line of this width."""
    size = start
    while size > step and draw.textlength(text, font=font(size, language)) > width:
        size -= step
    return font(size, language)


def largest(draw: ImageDraw.ImageDraw, text: str, width: float, height: float, start: int, language: str, least: int = 30):
    """(font, lines, step): the largest bold font from start down whose wrapped lines stay inside the width and the height."""
    for size in range(start, least - 1, -2):
        face, step = font(size, language), round(size * 1.15)
        lines = wrap(lambda words, face=face: draw.textlength(words, font=face), text, width)
        if len(lines) * step <= height and max(draw.textlength(line, font=face) for line in lines) <= width:
            break
    return face, lines, step


# ---------------------------------------------------------------- Max

class Larger:
    """An ImageDraw that draws everything larger: the positions, the lines' widths and the round corners."""

    def __init__(self, img: Image.Image, zoom: int):
        self.draw, self.zoom = ImageDraw.Draw(img), zoom

    def _scaled(self, value):
        return [self._scaled(one) for one in value] if isinstance(value, list) else tuple(self._scaled(one) for one in value) if isinstance(value, tuple) else value * self.zoom

    def __getattr__(self, shape: str):
        return lambda where, **more: getattr(self.draw, shape)(self._scaled(where), **{key: value * self.zoom if key in ("width", "radius") else value for key, value in more.items()})


def _face(d: ImageDraw.ImageDraw, x: float, y: float, k: float, mood: str, talking: bool) -> None:
    def at(*points): return [(x + px * k, y + py * k) for px, py in points]
    thick, brow = max(3, int(5 * k)), max(4, int(8 * k))
    lift, raised = {"excited": -10, "shock": -10, "deadpan": 6}.get(mood, 0), 4 if mood == "shock" else 0
    for eye in (-42, 42):
        d.ellipse(at((eye - 24, -56), (eye + 24, 2)), fill=CREAM, outline=INK, width=thick)
        d.ellipse(at((eye - 5, -36), (eye + 13, -14)), fill=INK)
    d.line(at((-66, -70 + lift), (-22, -76 + lift - raised)), fill=INK, width=brow)
    d.line(at((22, -76 + lift - raised), (66, -70 + lift)), fill=INK, width=brow)
    if talking and mood in ("excited", "shock"):
        tall = 46 if mood == "shock" else 34
        d.ellipse(at((-34, 18), (34, 18 + tall)), fill=MOUTH, outline=INK, width=thick)
        d.ellipse(at((-16, 10 + tall), (16, 18 + tall)), fill=TONGUE)
    elif mood == "shock":   # a small round mouth until he speaks
        d.ellipse(at((-15, 24), (15, 54)), fill=MOUTH, outline=INK, width=thick)
    elif talking and mood == "deadpan":
        d.chord(at((-26, 20), (26, 58)), start=0, end=180, fill=MOUTH, outline=INK, width=thick)
    elif mood == "deadpan":
        d.line(at((-30, 40), (30, 40)), fill=INK, width=max(4, int(7 * k)))
    elif talking:
        d.chord(at((-36, 8), (36, 56)), start=0, end=180, fill=MOUTH, outline=INK, width=thick)
    else:
        d.arc(at((-40, 6), (40, 58)), start=20, end=160, fill=INK, width=max(4, int(7 * k)))


def _bust(d: ImageDraw.ImageDraw, x: float, y: float, mood: str, talking: bool) -> None:
    """His suit, shirt and tie, his head and his quiff."""
    k = HEAD / 128
    def at(*points): return [(x + px * k, y + py * k) for px, py in points]
    thick = max(3, int(5 * k))
    d.rounded_rectangle(at((-190, 100), (190, 330)), radius=int(80 * k), fill=SUIT, outline=INK, width=thick)
    d.polygon(at((-58, 100), (58, 100), (0, 206)), fill=CREAM, outline=INK)
    d.polygon(at((-15, 112), (15, 112), (22, 186), (0, 210), (-22, 186)), fill=RED, outline=INK)
    d.rectangle(at((-32, 84), (32, 110)), fill=SKIN, outline=INK, width=thick)
    for ear in (-128, 128):
        d.ellipse(at((ear - 22, -22), (ear + 22, 26)), fill=SKIN, outline=INK, width=thick)
    d.ellipse(at((-128, -128), (128, 128)), fill=SKIN, outline=INK, width=thick)
    d.chord(at((-130, -140), (130, -54)), start=180, end=360, fill=HAIR, outline=INK, width=thick)
    d.ellipse(at((-70, -172), (30, -106)), fill=HAIR, outline=INK, width=thick)
    _face(d, x, y + 12 * k, k, mood, talking)


def _arm(d: ImageDraw.ImageDraw, *points: tuple[float, float]) -> None:
    d.line(points, fill=INK, width=30, joint="curve")
    d.line(points, fill=SUIT, width=22, joint="curve")
    x, y = points[-1]
    d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=SKIN, outline=INK, width=3)


def draw_max(img: Image.Image, x: float, y: float, mood: str = "happy", talking: bool = False, free=None, mic=MIC_TALK, walk: float = 0.0, blink: bool = False, zoom: int = 1) -> None:
    """Draw him with the centre of his head at (x, y). free and mic are (elbow, hand) from there; walk moves his legs. On a cover all of it is larger."""
    d, k = ImageDraw.Draw(img) if zoom == 1 else Larger(img, zoom), HEAD / 128
    def at(point): return x + point[0], y + point[1]
    free, step = free or POSES[mood], 14 * math.sin(walk)
    for side, move in ((-1, step), (1, -step)):
        left = x + side * 31 + move
        d.rounded_rectangle([left - 19, y + 180, left + 19, y + 338], radius=8, fill=TROUSERS, outline=INK, width=3)
        d.ellipse([left - 26 + side * 6, y + 326, left + 26 + side * 6, y + 350], fill=SHOES)
    _bust(d, x, y, mood, talking)
    if blink:
        lid = y + 12 * k
        for eye in (-42, 42):
            d.ellipse([x + (eye - 26) * k, lid - 58 * k, x + (eye + 26) * k, lid + 4 * k], fill=SKIN)
            d.line([(x + (eye - 22) * k, lid - 26 * k), (x + (eye + 22) * k, lid - 26 * k)], fill=INK, width=3)
    _arm(d, at((-96, 86)), at(free[0]), at(free[1]))
    hand = at(mic[1])
    top = (hand[0] - 14, hand[1] - 24)
    d.line([hand, top], fill=CABLE, width=10)
    d.ellipse([top[0] - 14, top[1] - 14, top[0] + 14, top[1] + 14], fill=METAL, outline=INK, width=3)
    _arm(d, at((96, 86)), at(mic[0]), hand)


def host_sheet(language: str) -> Image.Image:
    """Max in his four moods, for the script book."""
    sheet = Image.new("RGB", (1600, 640), CREAM)
    d = ImageDraw.Draw(sheet)
    for i, mood in enumerate(POSES):
        x, label = 220 + i * 390, WORDS[language][mood]
        draw_max(sheet, x, 160, mood, talking=mood == "shock", mic=MIC_REST if mood == "deadpan" else MIC_TALK)
        d.text((x - d.textlength(label, font=font(40, language)) / 2, 560), label, font=font(40, language), fill=INK)
    return sheet
