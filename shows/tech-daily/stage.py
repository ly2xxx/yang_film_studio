"""Safe Mode's stage: an office basement on comedy night, and the show played on it, frame by frame.

It starts from docs/safe-mode/mockup.py, the approved drawing.
"""
from __future__ import annotations

import functools
import math
import random

from PIL import Image, ImageDraw

from vdlc_shows import tall, timing
from vdlc_shows.timing import END_CARD, LEAD, WALK_OFF

from . import checks, look
from .look import AMBER, BLUE, CREAM, INK, PAPER, RACK, font, host_sheet as host_sheet   # the engine asks the stage for it

W, H = 1280, 720
HOOK_SECONDS = 3.0
SPOT = (430, 262)                          # where the centre of his head is
SIGN = "Comedy night (booked as maintenance window)"
GREEN, RED, OFF = (120, 220, 150), (232, 70, 62), (90, 86, 96)
DARK = (24, 22, 34)
LAUGHS = ("laugh", "applause", "cheer")
WINDOW = (734, 186, 1068, 446)             # the card's window on the monitor, frame included
BAND = (170, 14, 1110, 82)
STORY_BAND = (170, 14, 1110, 96)
MONITOR = (680, 130, 1120, 612)            # the monitor and its trolley
CAPTIONS = (130, 610, 1150, 700)
CAPTION_SIZE = 30
FACE, ZOOM = (300, 300), 2                 # on the cover: the centre of his head, and how much larger he is
UPRIGHT, UPRIGHT_FACE = 3, 1145            # in a Short: how much larger he is, and how far down the centre of his head is
PITCH = (600, 60, 1235, 610)               # the cover's words, clear of the video's length in the corner


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _between(a, b, k: float):
    return tuple(p + (q - p) * k for p, q in zip(a, b))


def _shows(beat: str, words: tuple[str, ...]) -> bool:
    return any(word in beat.casefold() for word in words)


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


def card(img: Image.Image, card: dict, d=None) -> None:
    """The segment's card: a window on a beige monitor, on a trolley, to the right of Norbert. `d` draws it at another size."""
    d = d or ImageDraw.Draw(img)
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


def story_band(img: Image.Image, source: str, sentence: str) -> None:
    """The news in one sentence and where it comes from, where the hook was: for whoever joins late or loses the thread."""
    d = ImageDraw.Draw(img)
    left, top, right, bottom = STORY_BAND
    d.rounded_rectangle(STORY_BAND, 8, fill=CREAM, outline=INK, width=4)
    d.rounded_rectangle([left, top, left + 150, bottom], 8, fill=AMBER, outline=INK, width=4)
    d.text((left + 75, top + 28), "The story", font=font(22), fill=INK, anchor="mm")
    d.text((left + 75, top + 57), source, font=font(16, False), fill=INK, anchor="mm")
    face, lines, step = look.fit_lines(d, sentence, right - left - 190, 70, 25, bold=True)
    for i, line in enumerate(lines):
        d.text((left + 170, (top + bottom) / 2 + step * (i - (len(lines) - 1) / 2)), line, font=face, fill=INK, anchor="lm")


def _plate(img: Image.Image) -> None:
    """The show's name, where the hook was: for a script whose summary isn't made for the banner."""
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([170, 14, 334, 56], 8, fill=AMBER, outline=INK, width=3)
    d.text((252, 35), "Safe Mode", font=font(22), fill=INK, anchor="mm")


# ---------------------------------------------------------------- the show

def _rack_state(beat: str, t: float) -> str:
    """What the rack lights do on a sound: together on and off for a laugh, twice a second, and red for a groan."""
    if _shows(beat, ("groan", "trombone", "error")):
        return "red"
    return ("on" if int(t * 4) % 2 == 0 else "off") if _shows(beat, LAUGHS) else ""


def _word_times(row: dict) -> list[tuple[float, float]]:
    """When each word begins and ends: longer words take longer, inside each recorded part of the line."""
    words, out = row["words"], []
    for part in row["line"].get("parts") or [{"words": len(words), "start": 0.0, "end": row["speech"]}]:
        chunk = words[len(out):len(out) + part["words"]]
        total, before, first = sum(len(word) + 2 for word in chunk), 0, row["start"] + part["start"]
        for word in chunk:
            after = before + len(word) + 2
            out.append(tuple(first + (part["end"] - part["start"]) * at / total for at in (before, after)))
            before = after
    end = row["start"] + row["speech"]
    return out + [(end, end)] * (len(words) - len(out))


def _pages(words: list[str]) -> list[list[tuple[int, int]]]:
    """The caption's pages of at most two lines, each line as (first word, last word + 1)."""
    d, lines, start = ImageDraw.Draw(Image.new("L", (1, 1))), [], 0
    room = CAPTIONS[2] - CAPTIONS[0] - 40
    for i in range(1, len(words) + 1):
        if i == len(words) or d.textlength(" ".join(words[start:i + 1]), font=font(CAPTION_SIZE)) > room:
            lines.append((start, i))
            start = i
    return [lines[i:i + 2] for i in range(0, len(lines), 2)]


def _caption_state(row: dict, t: float) -> tuple[list[list[tuple[str, bool]]], str | None]:
    """The caption at t: its lines as (word, already said), or no lines and the line's sound once he has stopped talking."""
    if t > row["start"] + row["speech"] + 0.1:
        return [], row["beat"] or None
    begun = sum(start <= t for start, _ in row["times"])
    page = next((page for page in row["pages"] if page[-1][1] >= begun), [])
    return [[(row["words"][i], row["times"][i][1] <= t) for i in range(first, last)] for first, last in page], None


def draw_cover(number: str, hook: str, mood: str) -> Image.Image:
    """The picture that has to work on a phone, no larger than a stamp: his face, the number, and the hook in a few large words."""
    img = Image.blend(_room(), Image.new("RGB", (W, H), DARK), 0.35)
    look.norbert(img, *FACE, mood, talking=True, zoom=ZOOM)
    d = ImageDraw.Draw(img)
    left, top, right, bottom = PITCH
    if number:
        face = look.fit(d, number, right - left - 20, 250)
        box = d.textbbox((0, 0), number, font=face, stroke_width=10)
        d.text(((left + right - box[2] - box[0]) / 2, top - box[1]), number, font=face, fill=AMBER, stroke_width=10, stroke_fill=INK)
        top += box[3] - box[1] + 30
    widest = look.fit(d, max(hook.split(), key=len, default=""), right - left - 60, 120)   # no word is broken
    face, lines, step = look.fit_lines(d, hook, right - left - 60, bottom - top - 40, widest.size, bold=True)
    high = step * len(lines) + 40
    top += (bottom - top - high) / 2 if not number else 0
    d.rounded_rectangle([left, top, right, top + high], 16, fill=CREAM, outline=INK, width=8)
    for i, line in enumerate(lines):
        d.text(((left + right) / 2, top + 20 + step * (i + 0.5)), line, font=face, fill=INK, anchor="mm")
    return img


def _standing(t: float, row: dict | None, before: dict | None, speaking: bool):
    """How he stands and acts at his spot: (how far his head bobs, his mood, his free arm, the arm with the mic, whether he blinks)."""
    mood, bob = row["line"]["mood"] if row else "happy", 0.0
    target, source = look.POSES[mood], look.POSES[before["line"]["mood"] if before else "happy"]
    k = ease((t - row["start"]) / 0.3) if row else 1.0
    free = tuple(_between(source[i], target[i], k) for i in (0, 1))
    if speaking:
        bob = 3 * math.sin(t * 9)
        if mood == "excited":
            free = (free[0], (free[1][0] + 10 * math.sin(t * 6), free[1][1] - 6 * abs(math.sin(t * 6))))
    return bob, mood, free, look.MIC_TALK if speaking or not row else look.MIC_REST, t % 3.7 < 0.13


class Show:
    """The whole set. frame(t) is the picture at t seconds; `mouth`, one bool a frame, opens his mouth with the recorded voice."""

    def __init__(self, script: dict):
        self.script = script = look.drawable(script)
        self.rows = timing.timeline(script)
        for row in self.rows:
            row |= {"start": row["start"] + LEAD, "speech": timing.speech_seconds(row["line"]), "beat": row["line"].get("beat") or "",
                    "words": timing.tokens(row["line"]["text"])}
            row |= {"times": _word_times(row), "pages": _pages(row["words"])}
        self.end = self.rows[-1]["start"] + self.rows[-1]["seconds"] if self.rows else LEAD
        self.duration = self.end + WALK_OFF + END_CARD
        self.mouth: list[bool] | None = None
        self.banner = checks.banner(script.get("logline") or "")
        self.segments = []
        for index, segment in enumerate(script["segments"]):
            layer = Image.new("RGBA", (W, H), (*INK, 0))
            card(layer, segment["card"])
            start = next((row["start"] for row in self.rows if row["index"] == index), self.end)
            self.segments.append({"start": start, "hook": segment["hook"], "card": layer.crop(MONITOR)})

    def frame(self, t: float) -> Image.Image:
        begun = [row for row in self.rows if row["start"] <= t]
        row, before = begun[-1] if begun else None, begun[-2] if len(begun) > 1 else None
        speaking = bool(row) and t < row["start"] + row["speech"]
        leaving = t > self.end
        beat = "applause" if leaving else row["beat"] if row and not speaking else ""
        laughing = 0.0 if not _shows(beat, LAUGHS) else 1.5 if leaving or timing.beat_seconds(beat) > 2 else 1.0
        img = background(_rack_state(beat, t), t, laughing)

        segment = next((s for s in reversed(self.segments) if s["start"] <= t + 0.01), None)
        if segment and t <= self.end + 0.5:
            away = 1 - ease((t - segment["start"]) / 0.4)
            img.paste(segment["card"], (MONITOR[0] + int(620 * away), MONITOR[1]), segment["card"])
        self._host(img, t, row, before, speaking)
        if segment and t - segment["start"] < HOOK_SECONDS and not leaving:
            hook_band(img, segment["hook"])
        elif t > LEAD and self.banner:
            story_band(img, *self.banner)
        elif t > LEAD:
            _plate(img)
        if row and not leaving:
            self._caption(img, row, t)
        if t > self.end + WALK_OFF:
            self._end_card(img, t - self.end - WALK_OFF)
        return img

    def _host(self, img: Image.Image, t: float, row: dict | None, before: dict | None, speaking: bool) -> None:
        x, y = SPOT
        walk = 0.0
        if t < LEAD - 0.2:
            x, walk = -180 + (x + 180) * ease(t / (LEAD - 0.2)), 0.01 + t * 9
        elif t > self.end:
            x, walk = x - (x + 180) * ease((t - self.end) / WALK_OFF), (t - self.end) * 9
        else:
            x += 5 * math.sin(t * 1.1)
        bob, mood, free, mic, blink = _standing(t, row, before, speaking)
        n = int(t * timing.FPS)
        talking = speaking and (int(t * 8) % 2 == 0 if self.mouth is None else n < len(self.mouth) and bool(self.mouth[n]))
        look.norbert(img, cx=x, cy=y + bob, mood=mood, talking=talking, free=free, mic=mic, walk=walk, blink=blink)

    @staticmethod
    def _caption(img: Image.Image, row: dict, t: float) -> None:
        d = ImageDraw.Draw(img)
        d.rectangle(CAPTIONS, fill=DARK)
        middle, face = (CAPTIONS[1] + CAPTIONS[3]) / 2, font(CAPTION_SIZE)
        lines, beat = _caption_state(row, t)
        if beat:
            d.text((W / 2, middle), f"({beat})", font=font(26, False), fill=(200, 198, 210), anchor="mm")
        for n, line in enumerate(lines):
            x = W / 2 - d.textlength(" ".join(word for word, _ in line), font=face) / 2
            for word, said in line:
                d.text((x, middle + 38 * (n - (len(lines) - 1) / 2)), word, font=face, fill=AMBER if said else CREAM, anchor="lm")
                x += d.textlength(word + " ", font=face)

    def _end_card(self, img: Image.Image, age: float) -> None:
        """The last screen: the show's name and the script's question, on window blue."""
        img.paste(Image.blend(img, Image.new("RGB", (W, H), BLUE), min(1.0, age / 0.4)))
        if age < 0.25:
            return
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([440, 150, 840, 240], 8, fill=AMBER, outline=INK, width=4)
        d.text((W / 2, 195), "Safe Mode", font=font(56), fill=INK, anchor="mm")
        y = 330
        for i, text in enumerate(self.script["end_card"]):
            face, lines, step = look.fit_lines(d, text, W - 200, 110, 42 if i == 0 else 32, bold=i == 0)
            for line in lines:
                d.text((W / 2, y), line, font=face, fill=CREAM, anchor="mm")
                y += step
            y += 24

    def stills(self) -> list[Image.Image]:
        """One frame a segment, for the script book: the hook up, the card in, and Norbert talking."""
        return [self.frame(segment["start"] + 1.25) for segment in self.segments]

    def cover(self) -> Image.Image:
        """What stands for the episode in a list of videos: the first segment's number and hook, and the liveliest face of its lines."""
        first = self.script["segments"][0]
        moods = [line["mood"] for line in first["lines"]]
        return draw_cover(first["card"].get("big", ""), first["hook"], next((mood for mood in ("shock", "excited", "deadpan") if mood in moods), "happy"))


# ---------------------------------------------------------------- the Short

class Short(tall.Short):
    """The best parts of a set, upright, for a phone. The engine chooses them and gives the times."""

    NAME, INK, CREAM, LIGHT, SCREEN = "Safe Mode", INK, CREAM, AMBER, BLUE

    def __init__(self, script: dict):
        super().__init__(look.drawable(script))
        self.banner = checks.banner(self.script.get("logline") or "")

    def font(self, size: int, bold: bool = True):
        return font(size, bold)

    def room(self, t: float, beat: str, laughing: float) -> Image.Image:
        return background(_rack_state(beat, t), t, laughing)

    def card(self, segment_card: dict) -> Image.Image:
        """Only the window: the monitor around it has no room here."""
        zoom, (left, top, right, bottom) = 2.5, WINDOW
        layer = Image.new("RGBA", (int(W * zoom), int(H * zoom)), (*INK, 0))
        card(layer, segment_card, tall.Zoomed(layer, zoom))
        return layer.crop(tuple(int(edge * zoom) for edge in (left - 2, top - 2, right + 2, bottom + 2)))

    def host(self, img: Image.Image, t: float, row: dict, before: dict | None, speaking: bool, talking: bool) -> None:
        bob, mood, free, mic, _ = _standing(t, row, before, speaking)
        blink = (t + 1) % 3.7 < 0.13   # not in the first picture: it is the one that people see while they scroll
        look.norbert(img, cx=tall.W // 2 + round(11 * math.sin(t * 1.1)), cy=UPRIGHT_FACE + round(bob * 2.2), mood=mood, talking=talking, free=free, mic=mic, blink=blink, zoom=UPRIGHT)

    def headline(self, d: ImageDraw.ImageDraw) -> None:
        """The story's banner, as in the show: the news in one sentence, and where it comes from."""
        if not self.banner:
            return super().headline(d)
        (left, top, right, bottom), (source, sentence) = tall.BAND, self.banner
        d.rounded_rectangle(tall.BAND, 14, fill=CREAM, outline=INK, width=7)
        d.rounded_rectangle([left, top, right, top + 46], 14, fill=AMBER, outline=INK, width=7)
        d.text(((left + right) / 2, top + 24), f"The story, from {source}", font=font(26), fill=INK, anchor="mm")
        return self.block(d, sentence, (left + 20, top + 52, right - 20, bottom - 18), 44, INK)
