"""Safe Mode's stage: an office basement on comedy night, and the show played on it, frame by frame.

It starts from docs/safe-mode/mockup.py, the approved drawing.
"""
from __future__ import annotations

import functools
import math
import random

from PIL import Image, ImageDraw

from . import look
from .look import AMBER, BLUE, CREAM, INK, PAPER, RACK, font

W, H = 1280, 720
SIGN = "Comedy night (booked as maintenance window)"
GREEN, RED, OFF = (120, 220, 150), (232, 70, 62), (90, 86, 96)
DARK = (24, 22, 34)
WINDOW = (734, 186, 1068, 446)             # the card's window on the monitor, frame included
BAND = (170, 14, 1110, 82)


# ---------------------------------------------------------------- the room

def _lamps() -> list[tuple[int, int, tuple[int, int, int]]]:
    """(x, y, colour) of the small lights on both racks."""
    pick = random.Random(4)
    return [(left + 20 + k * 12, 128 + unit * 52, pick.choice([AMBER, AMBER, GREEN, OFF])) for left in (14, 1130) for unit in range(9) for k in range(3)]


def _racks(d: ImageDraw.ImageDraw) -> None:
    for left in (14, 1130):
        d.rounded_rectangle([left, 96, left + 136, 592], 6, fill=RACK, outline=INK, width=4)
        for unit in range(9):
            y = 112 + unit * 52
            d.rectangle([left + 12, y, left + 124, y + 42], fill=(72, 70, 82), outline=INK, width=2)
            for k in range(4):
                d.line([(left + 58, y + 10 + k * 7), (left + 116, y + 10 + k * 7)], fill=(104, 102, 116), width=3)


def _sign(img: Image.Image) -> None:
    d = ImageDraw.Draw(img)
    d.polygon([(180, 176), (334, 168), (337, 262), (183, 268)], fill=CREAM, outline=INK)
    head, rest = SIGN.split(" (")
    d.text((196, 182), head, font=font(16), fill=INK)
    for i, line in enumerate(look.wrap(lambda text: d.textlength(text, font=font(15, False)), f"({rest}", 130)):
        d.text((196, 205 + i * 18), line, font=font(15, False), fill=INK)


@functools.lru_cache(maxsize=1)
def _room() -> Image.Image:
    pick = random.Random(4)
    img = Image.new("RGB", (W, H), look.WALL)
    d = ImageDraw.Draw(img)
    for row, y in enumerate(range(40, 600, 56)):   # painted blocks
        for x in range(-70 if row % 2 else 0, W, 140):
            shade = pick.randint(-5, 5)
            d.rectangle([x + 2, y + 2, x + 138, y + 54], fill=tuple(c + shade for c in look.WALL), outline=(112, 135, 126))
    d.rectangle([0, 0, W, 40], fill=(206, 206, 194))   # ceiling tiles and a strip light
    for x in range(0, W, 128):
        d.line([(x, 0), (x, 40)], fill=(170, 170, 160), width=2)
    d.rectangle([300, 10, 540, 30], fill=(255, 255, 240), outline=(150, 150, 140), width=2)
    d.rectangle([0, 590, W, H], fill=(96, 98, 108))
    for x in range(-600, W, 110):
        d.line([(x + 330, 590), (x, H)], fill=(80, 82, 92), width=2)
    d.rectangle([0, 586, W, 594], fill=(60, 60, 70))
    _racks(d)
    for colour, drop in ((look.ORANGE, 0), (look.SKY, 16), (look.PINK, 34)):   # network cables, hung as bunting
        points = [(150 + i * 980 / 60, 92 + drop + 34 * math.sin(i / 60 * math.pi * 4) ** 2) for i in range(61)]
        d.line(points, fill=INK, width=10, joint="curve")
        d.line(points, fill=colour, width=6, joint="curve")
    _sign(img)
    glow = Image.new("L", (W, H), 0)   # the spotlight on the wall, and a dim room around it
    g = ImageDraw.Draw(glow)
    for i in range(40):
        g.ellipse([i * 7, -70 + i * 7, 840 - i * 7, 730 - i * 7], fill=60 + int(i * 3.6))
    dim = Image.blend(img, Image.new("RGB", (W, H), (38, 40, 66)), 0.62)
    return Image.composite(img, dim, glow.point(lambda v: min(255, 30 + v)))


@functools.lru_cache(maxsize=1)
def _seats() -> tuple[tuple[float, float, float, float], ...]:
    """(x, y, size, phase) of every head in the audience, back row first."""
    pick, seats = random.Random(3), []
    for y, size, step in ((648, 19, 66), (684, 24, 82), (728, 31, 104)):
        for x in range(pick.randint(-20, 20), W + 40, step):
            seats.append((x + pick.randint(-8, 8), y + pick.randint(-3, 3), size * pick.uniform(0.9, 1.1), pick.uniform(0, 6.3)))
    return tuple(seats)


def background(lights: str = "", t: float = 0.0, laughing: float = 0.0) -> Image.Image:
    """The empty stage and its audience. lights: "" (each lamp by itself), "on", "off" or "red"; laughing shakes the audience."""
    img = _room().copy()
    d = ImageDraw.Draw(img)
    for n, (x, y, colour) in enumerate(_lamps()):
        if lights:
            colour = {"red": RED, "on": AMBER}.get(lights, OFF)
        elif (t * 0.7 + n * 0.37) % 5 < 0.25:   # now and then one goes out for a moment
            colour = OFF
        d.ellipse([x, y, x + 8, y + 8], fill=colour)
    for x, y, r, phase in _seats():
        y -= laughing * 7 * abs(math.sin(t * 13 + phase))
        d.ellipse([x - r * 1.9, y + r * 0.8, x + r * 1.9, y + r * 3.6], fill=DARK)
        d.ellipse([x - r, y - r, x + r, y + r], fill=DARK)
    return img


# ---------------------------------------------------------------- the card and the hook

def _button(d: ImageDraw.ImageDraw, text: str) -> None:
    right, bottom = WINDOW[2] - 14, WINDOW[3] - 12
    face = look.fit(d, text, 270, 17)
    left = right - max(108, d.textlength(text, font=face) + 32)
    d.rectangle([left, bottom - 32, right, bottom], fill=RACK, outline=INK, width=2)
    d.text(((left + right) / 2, bottom - 16), text, font=face, fill=INK, anchor="mm")


def _block(d: ImageDraw.ImageDraw, text: str, box, start: int, bold: bool = False, middle: bool = False) -> float:
    """The text as large as the box allows; gives the y below it."""
    left, top, right, bottom = box
    face, lines, step = look.fit_lines(d, text, right - left, bottom - top, start, bold=bold)
    for i, line in enumerate(lines):
        d.text(((left + right) / 2 if middle else left, top + step * (i + 0.5)), line, font=face, fill=INK, anchor="mm" if middle else "lm")
    return top + step * len(lines)


def card(img: Image.Image, card: dict) -> None:
    """The segment's card: a window on a beige monitor, on a trolley, to the right of Norbert."""
    d = ImageDraw.Draw(img)
    d.rectangle([880, 500, 1000, 566], fill=look.RACK_DARK, outline=INK, width=4)
    d.rectangle([760, 562, 1100, 582], fill=look.METAL, outline=INK, width=4)
    for x in (790, 1070):
        d.ellipse([x - 14, 578, x + 14, 606], fill=INK)
    d.rounded_rectangle([690, 140, 1112, 506], 22, fill=RACK, outline=INK, width=5)
    d.rounded_rectangle([714, 162, 1088, 470], 12, fill=(58, 110, 150), outline=INK, width=4)
    d.ellipse([1060, 480, 1072, 492], fill=AMBER, outline=INK)

    left, top, right, bottom = WINDOW
    kind, title = card.get("type"), card.get("title", "")
    bar = "Safe Mode" if kind == "title" else title   # a title card has its title in the window itself
    face, lines, step = look.fit_lines(d, bar, right - left - 48, 40, 17, bold=True)
    below = top + max(34, step * len(lines) + 6)
    d.rectangle([left, top, right, bottom], fill=PAPER, outline=INK, width=3)
    d.rectangle([left, top, right, below], fill=BLUE, outline=INK, width=3)
    for i, line in enumerate(lines):
        d.text((left + 12, (top + below) / 2 + step * (i - (len(lines) - 1) / 2)), line, font=face, fill=CREAM, anchor="lm")
    x, y = right - 28, top + 6
    d.rectangle([x, y, x + 22, y + 22], fill=RACK, outline=INK, width=2)
    d.line([(x + 6, y + 6), (x + 16, y + 16)], fill=INK, width=3)
    d.line([(x + 16, y + 6), (x + 6, y + 16)], fill=INK, width=3)

    button = card.get("button")
    if button:
        _button(d, button)
    inner = (left + 22, below + 10, right - 22, bottom - (50 if button else 14))
    room = inner[3] - inner[1]
    if kind == "title":
        end = _block(d, title, (inner[0], inner[1], inner[2], inner[1] + room * 0.45), 44, bold=True)
        _block(d, card.get("subtitle", ""), (inner[0], end + 8, inner[2], inner[3]), 20)
    elif kind == "stat":
        face = look.fit(d, card.get("big", ""), inner[2] - inner[0], 72)
        d.text((inner[0], inner[1] + room * 0.27), card.get("big", ""), font=face, fill=INK, anchor="lm")
        _block(d, card.get("label", ""), (inner[0], inner[1] + room * 0.55, inner[2], inner[3]), 19)
    elif kind == "list":
        items = card.get("items", [])
        each = min(48, room / max(1, len(items)))
        for i, item in enumerate(items):
            y = inner[1] + i * each
            d.rectangle([inner[0], y + 5, inner[0] + 16, y + 21], fill=CREAM, outline=INK, width=2)   # a ticked box
            d.line([(inner[0] + 3, y + 13), (inner[0] + 7, y + 17), (inner[0] + 14, y + 8)], fill=BLUE, width=3)
            _block(d, item, (inner[0] + 26, y, inner[2], y + each), 20)
    elif kind == "versus":
        middle = (left + right) / 2
        d.line([(middle, inner[1] + 6), (middle, inner[3] - 4)], fill=look.RACK_DARK, width=2)
        for side, (a, b) in (("left", (inner[0] - 8, middle - 8)), ("right", (middle + 8, inner[2] + 8))):
            each = card.get(side, {})
            _block(d, each.get("name", ""), (a, inner[1] + 6, b, inner[1] + 46), 18, middle=True)
            face = look.fit(d, each.get("value", ""), b - a, 52)
            d.text(((a + b) / 2, inner[1] + 46 + (room - 46) / 2), each.get("value", ""), font=face, fill=INK, anchor="mm")


def hook_band(img: Image.Image, text: str) -> None:
    """The segment's hook, on an amber warning strip across the top."""
    d = ImageDraw.Draw(img)
    left, top, right, bottom = BAND
    d.rounded_rectangle([left, top, right, bottom], 8, fill=AMBER, outline=INK, width=4)
    d.polygon([(210, 24), (238, 72), (182, 72)], fill=CREAM, outline=INK, width=2)
    d.text((210, 53), "!", font=font(30), fill=INK, anchor="mm")
    room = right - 24 - 262
    face, lines, step = look.fit_lines(d, text, room, 58, look.fit(d, text, room, 34, 24).size, bold=True)
    for i, line in enumerate(lines):
        d.text((262, (top + bottom) / 2 + step * (i - (len(lines) - 1) / 2)), line, font=face, fill=INK, anchor="lm")


def _plate(img: Image.Image) -> None:
    """The show's name, where the hook was."""
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([170, 14, 334, 56], 8, fill=AMBER, outline=INK, width=3)
    d.text((252, 35), "Safe Mode", font=font(22), fill=INK, anchor="mm")
