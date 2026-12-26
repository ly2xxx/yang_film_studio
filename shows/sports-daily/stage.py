"""Bounce Back's stage: a comedy club, and Max's set played on it, frame by frame."""
from __future__ import annotations

import functools
import math
import random

from PIL import Image, ImageDraw

from vdlc_shows import tall, timing, words
from vdlc_shows.timing import CJK, END_CARD, FPS, LEAD, WALK_OFF

from . import look, sources
from .look import CABLE, CREAM, GOLD, INK, WORDS, YELLOW, font

W, H = 1280, 720
SPOT = (420, 255)   # where the centre of his head is
SCREEN = (700, 120, 1230, 480)   # the segment's card
AROUND = (680, 100, 1250, 500)   # with its frame
CAPTIONS = (130, 610, 1150, 700)
CAPTION_SIZE, CAPTION_WIDTH = 30, 1000
HOOK_SECONDS = 3.0
LAUGHS = ("laugh", "roar", "cheer", "applause", "groan")
FACE, ZOOM = (300, 285), 2   # on the cover: the centre of his head, and how much larger he is
UPRIGHT, UPRIGHT_FACE = 3, 1115   # in a Short: how much larger he is, and how far down the centre of his head is
PITCH = (610, 60, 1235, 610)   # the cover's words, clear of the video's length in the corner
DARK, CURTAIN, FOLD = (10, 9, 14), (130, 16, 28), (96, 8, 18)

_language = "en"   # of the last Show: the engine asks for the host's sheet after the stills of the same episode


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _between(a, b, k: float):
    return tuple(p + (q - p) * k for p, q in zip(a, b))


# ---------------------------------------------------------------- the club

def _wall() -> Image.Image:
    """The brick wall in the spotlight, dark at the edges."""
    img, pick = Image.new("RGB", (W, H), (96, 42, 34)), random.Random(5)
    d = ImageDraw.Draw(img)
    for row, y in enumerate(range(0, 600, 34)):
        for x in range(-90 if row % 2 else -45, W, 90):
            c = pick.randint(-12, 12)
            d.rectangle([x + 3, y + 3, x + 87, y + 31], fill=(128 + c, 56 + c // 2, 44 + c // 2))
    light = Image.new("L", (W, H), 0)
    glow = ImageDraw.Draw(light)
    for i in range(60):
        k = i / 60
        rx, ry = 900 - 640 * k, 620 - 440 * k
        glow.ellipse([SPOT[0] - rx, 330 - ry, SPOT[0] + rx, 330 + ry], fill=int(200 * k))
    return Image.composite(img, Image.new("RGB", (W, H), (8, 6, 10)), light.point(lambda v: min(255, 70 + v)))


def _floor(img: Image.Image) -> Image.Image:
    d = ImageDraw.Draw(img)
    d.rectangle([0, 590, W, H], fill=(58, 38, 28))
    for x in range(-40, W, 120):
        d.line([(x, 590), (x - 60, H)], fill=(44, 28, 20), width=3)
    pool = Image.new("L", (W, H), 0)
    ImageDraw.Draw(pool).ellipse([SPOT[0] - 260, 570, SPOT[0] + 260, 640], fill=90)
    return Image.composite(Image.new("RGB", (W, H), (255, 226, 160)), img, pool)


@functools.lru_cache(maxsize=1)
def _club() -> Image.Image:
    """The empty stage: the wall, the floor, the curtains, a stool with a glass of water, and the mic stand."""
    img = _floor(_wall())
    d = ImageDraw.Draw(img)
    d.rectangle([0, 588, W, 594], fill=(150, 110, 70))
    for left, right in ((0, 96), (W - 96, W)):
        d.rectangle([left, 0, right, 600], fill=CURTAIN)
        for x in range(left + 12, right, 24):
            d.line([(x, 0), (x, 600)], fill=FOLD, width=6)
    d.rectangle([0, 0, W, 34], fill=CURTAIN)
    for x in range(0, W, 40):
        d.chord([x, 14, x + 40, 54], start=0, end=180, fill=CURTAIN)
    d.rectangle([150, 470, 260, 486], fill=(40, 40, 46), outline=INK, width=3)
    for x, foot in ((160, 154), (250, 256)):
        d.line([(x, 486), (foot, 592)], fill=(40, 40, 46), width=7)
    d.rectangle([196, 436, 218, 470], fill=(190, 220, 235), outline=INK, width=2)
    d.line([(600, 360), (600, 590)], fill=CABLE, width=7)
    d.ellipse([566, 582, 634, 598], fill=CABLE)
    d.rectangle([594, 352, 606, 366], fill=CABLE)
    return img


@functools.lru_cache(maxsize=1)
def _seats() -> tuple[tuple[float, float, float, float], ...]:
    """(x, y, size, phase) of every head in the audience, back row first."""
    pick, seats = random.Random(3), []
    for y, size, step in ((648, 19, 66), (684, 24, 82), (728, 31, 104)):
        for x in range(pick.randint(-20, 20), W + 40, step):
            seats.append((x + pick.randint(-8, 8), y + pick.randint(-4, 4), size * pick.uniform(0.9, 1.1), pick.uniform(0, 6.3)))
    return tuple(seats)


def _audience(d: ImageDraw.ImageDraw, t: float, laughing: float) -> None:
    for x, y, r, phase in _seats():
        y -= laughing * 7 * abs(math.sin(t * 13 + phase))
        d.ellipse([x - r * 1.9, y + r * 0.8, x + r * 1.9, y + r * 3.6], fill=DARK)
        d.ellipse([x - r, y - r, x + r, y + r], fill=DARK)


# ---------------------------------------------------------------- the card and the hook

def _score(d: ImageDraw.ImageDraw, card: dict, language: str, middle) -> None:
    left, top, right, _ = SCREEN
    middle(WORDS[language]["final"], top + 26, font(26, language), GOLD)
    away, home = card["away"], card["home"]
    for i, (team, other) in enumerate(((away, home), (home, away))):
        y, name, score = top + 90 + i * 100, team["name"].upper(), str(team["score"])
        d.rounded_rectangle([left + 30, y, right - 30, y + 82], radius=12, fill=look.TEAL if team["score"] > other["score"] else look.SLATE)
        face = look.fit(d, name, 300, 38, language)
        d.text((left + 56, y + 41 - face.size * 0.6), name, font=face, fill=CREAM)
        d.text((right - 56 - d.textlength(score, font=font(46, language)), y + 14), score, font=font(46, language), fill=CREAM)
    if card.get("note"):
        middle(card["note"], top + 312, look.fit(d, card["note"], right - left - 50, 28, language), GOLD)


def _stat(d: ImageDraw.ImageDraw, card: dict, language: str, middle) -> None:
    left, top, right, _ = SCREEN
    room, size = right - left - 60, 30
    def label(): return look.wrap(lambda text: d.textlength(text, font=font(size, language, "plain")), card["label"], room)
    while size > 14 and len(label()) > 3:   # three lines fit under the number
        size -= 2
    lines = label()[:3]
    lift = 40 * max(0, len(lines) - 2)
    middle(card["big"], top + 70 - lift, look.fit(d, card["big"], room, 150, language, step=8), GOLD)
    for i, line in enumerate(lines):
        middle(line, top + 250 - lift + i * 40, font(size, language, "plain"), CREAM)


def _list(d: ImageDraw.ImageDraw, card: dict, language: str, middle) -> None:
    left, top, right, bottom = SCREEN
    middle(card["title"], top + 24, look.fit(d, card["title"], right - left - 50, 32, language), GOLD)
    items, size = [WORDS[language]["bullet"] + item for item in card["items"]], 30
    while size > 14 and max(d.textlength(item, font=font(size, language, "plain")) for item in items) > right - left - 60:
        size -= 2
    step = min(62, (bottom - top - 104 - size * 1.2) / max(1, len(items) - 1))   # five large rows close up to stay on the card
    for i, item in enumerate(items):
        d.text((left + 30, top + 86 + i * step), item, font=font(size, language, "plain"), fill=CREAM)


def _title(d: ImageDraw.ImageDraw, card: dict, language: str, middle) -> None:
    left, top, right, _ = SCREEN
    middle(card["title"], top + 110, look.fit(d, card["title"], right - left - 50, 58, language, step=4), GOLD)
    small = font(28, language, "plain")
    for i, line in enumerate(look.wrap(lambda text: d.textlength(text, font=small), card.get("subtitle", ""), right - left - 60)):
        middle(line, top + 200 + i * 38, small, CREAM)


def draw_card(img: Image.Image, card: dict, language: str, d=None) -> None:
    """The segment's card: a screen to the right of Max. `d` draws it at another size."""
    d = d or ImageDraw.Draw(img)
    left, top, right, bottom = SCREEN
    d.rounded_rectangle([left - 10, top - 10, right + 10, bottom + 10], radius=22, fill=INK)
    d.rounded_rectangle([left, top, right, bottom], radius=16, fill=look.NAVY, outline=GOLD, width=4)

    def middle(text: str, y: float, face, fill) -> None:
        d.text(((left + right) / 2 - d.textlength(text, font=face) / 2, y), text, font=face, fill=fill)
    {"title": _title, "score": _score, "stat": _stat, "list": _list}[card["type"]](d, card, language, middle)


def hook_band(img: Image.Image, text: str, language: str) -> None:
    """The segment's hook: the big line that stops the scroll, across the top of the frame."""
    d = ImageDraw.Draw(img)
    face = look.fit(d, text, W - 120, 50, language)
    wide = d.textlength(text, font=face)
    d.rounded_rectangle([W / 2 - wide / 2 - 30, 18, W / 2 + wide / 2 + 30, 56 + face.size], radius=16, fill=YELLOW, outline=INK, width=5)
    d.text((W / 2 - wide / 2, 30), text, font=face, fill=INK)


# ---------------------------------------------------------------- the cover

def cover_number(card: dict) -> str:
    """The number of a card that says something by itself in a list of videos: a stat, or a score with the winner's goals first."""
    if card["type"] == "stat":
        return card["big"]
    return "–".join(str(goals) for goals in sorted((card["away"]["score"], card["home"]["score"]), reverse=True)) if card["type"] == "score" else ""


def draw_cover(number: str, hook: str, mood: str, language: str) -> Image.Image:
    """The picture that has to work on a phone, no larger than a stamp: his face, the number, and the hook in a few large words."""
    img = Image.blend(_club(), Image.new("RGB", (W, H), DARK), 0.35)
    figure = Image.new("RGBA", (W * 2, H * 2), (*INK, 0))   # at twice the size and scaled down, for smooth edges
    look.draw_max(figure, FACE[0] / ZOOM, FACE[1] / ZOOM, mood, talking=True, zoom=ZOOM * 2)
    figure = figure.resize((W, H), Image.Resampling.BOX)
    img.paste(figure, (0, 0), figure)
    d = ImageDraw.Draw(img)
    left, top, right, bottom = PITCH
    if number:
        face = look.fit(d, number, right - left, 250, language, step=4)
        box = d.textbbox((0, 0), number, font=face, stroke_width=10)
        d.text(((left + right - box[2] - box[0]) / 2, top - box[1]), number, font=face, fill=GOLD, stroke_width=10, stroke_fill=INK)
        top += box[3] - box[1] + 30
    face, lines, step = look.largest(d, hook, right - left - 60, bottom - top - 40, 130, language)
    high = step * len(lines) + 40
    top += (bottom - top - high) / 2 if not number else 0
    d.rounded_rectangle([left, top, right, top + high], radius=24, fill=YELLOW, outline=INK, width=8)
    for i, line in enumerate(lines):
        d.text(((left + right) / 2, top + 20 + step * (i + 0.5)), line, font=face, fill=INK, anchor="mm")
    return img


# ---------------------------------------------------------------- the show

def _word_times(row: dict) -> list[float]:
    """When each word begins: longer words take longer, inside each recorded part of the line."""
    pieces, out = row["words"], []
    for part in row["line"].get("parts") or [{"words": len(pieces), "start": 0.0, "end": row["speech"]}]:
        chunk = pieces[len(out):len(out) + part["words"]]
        total, before = sum(len(piece) + 2 for piece in chunk), 0
        for piece in chunk:
            out.append(row["start"] + part["start"] + (part["end"] - part["start"]) * before / total)
            before += len(piece) + 2
    return out + [row["start"] + row["speech"]] * (len(pieces) - len(out))


def _pages(pieces: list[str], language: str, chinese: bool) -> list[list[tuple[int, int]]]:
    """The caption's pages of at most two lines, each line as (first word, last word + 1)."""
    d, lines, start = ImageDraw.Draw(Image.new("L", (1, 1))), [], 0
    for i in range(1, len(pieces) + 1):
        if i == len(pieces) or d.textlength(look.join(pieces[start:i + 1], chinese), font=font(CAPTION_SIZE, language)) > CAPTION_WIDTH:
            lines.append((start, i))
            start = i
    return [lines[i:i + 2] for i in range(0, len(lines), 2)]


def _standing(t: float, row: dict | None, before: dict | None, speaking: bool):
    """How he stands and acts at his spot: (how far his head bobs, his mood, his free arm, the arm with the mic, whether he blinks)."""
    mood, bob = row["line"]["mood"] if row else "happy", 0.0
    target, source = look.POSES[mood], look.POSES[before["line"]["mood"] if before else "happy"]
    k = ease((t - row["start"]) / 0.3) if row else 1.0
    free = tuple(_between(source[i], target[i], k) for i in (0, 1))
    if speaking:
        bob = 3 * math.sin(t * 9)
        if mood == "excited":
            wave = 16 * math.sin(t * 6)
            free = (free[0], (free[1][0] + wave, free[1][1] - abs(wave)))
    return bob, mood, free, look.MIC_TALK if speaking or not row else look.MIC_REST, t % 3.7 < 0.13


class Show:
    """The whole set. frame(t) is the picture at t seconds; `mouth`, one bool a frame, opens his mouth with the recorded voice."""

    def __init__(self, script: dict):
        global _language
        self.language = _language = "zh" if script.get("lang") == "zh" else "en"
        self.plate = WORDS[self.language]["plate"].format(sites=sources.named(self.language, sources.sites_of(sources.facts_of(script))))
        self.script = script = look.drawable(script, self.language)
        self.rows = timing.timeline(script)
        for row in self.rows:
            text = row["line"]["text"]
            row |= {"start": row["start"] + LEAD, "speech": timing.speech_seconds(row["line"]), "beat": row["line"].get("beat") or "",
                    "words": timing.tokens(text), "chinese": bool(CJK.search(text))}
            row |= {"times": _word_times(row), "pages": _pages(row["words"], self.language, row["chinese"])}
        self.end = self.rows[-1]["start"] + self.rows[-1]["seconds"] if self.rows else LEAD
        self.duration = self.end + WALK_OFF + END_CARD
        self.mouth: list[bool] | None = None
        self.segments = []
        for index, segment in enumerate(script["segments"]):
            card, hook = (Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(2))
            draw_card(card, segment["card"], self.language)
            hook_band(hook, segment["hook"], self.language)
            start = next((row["start"] for row in self.rows if row["index"] == index), self.end)
            self.segments.append({"start": start, "card": card.crop(AROUND), "hook": hook.crop((0, 0, W, 120))})

    def frame(self, t: float) -> Image.Image:
        img = _club().copy()
        d = ImageDraw.Draw(img)
        begun = [row for row in self.rows if row["start"] <= t]
        row, before = begun[-1] if begun else None, begun[-2] if len(begun) > 1 else None
        speaking, leaving = bool(row) and t < row["start"] + row["speech"], t > self.end

        segment = next((one for one in reversed(self.segments) if one["start"] <= t + 0.01), None)
        if segment and t <= self.end + 0.5:
            away = 1 - ease((t - segment["start"]) / 0.35)
            img.paste(segment["card"], (AROUND[0] + int(640 * away), AROUND[1]), segment["card"])
        self._max(img, t, row, before, speaking)
        self._laugh(d, t, row, speaking)
        if segment and t - segment["start"] < HOOK_SECONDS and not leaving:
            img.paste(segment["hook"], (0, 0), segment["hook"])
        elif t > LEAD:
            self._plate(d)
        if row and not leaving:
            self._caption(img, row, t)
        if t > self.end + WALK_OFF:
            self._end_card(img, t - self.end - WALK_OFF)
        return img

    def _max(self, img: Image.Image, t: float, row: dict | None, before: dict | None, speaking: bool) -> None:
        (x, y), walk = SPOT, 0.0
        if t < LEAD:
            k = ease(t / (LEAD - 0.2))
            x, walk = -140 + (x + 140) * k, t * 9 if k < 1 else 0.0
        elif t > self.end:
            x, walk = x - (x + 200) * ease((t - self.end) / WALK_OFF), (t - self.end) * 9
        else:
            x += 6 * math.sin(t * 1.1)
        bob, mood, free, mic, blink = _standing(t, row, before, speaking)
        n = int(t * FPS)
        talking = speaking and (int(t * 8) % 2 == 0 if self.mouth is None else n < len(self.mouth) and bool(self.mouth[n]))
        look.draw_max(img, x, y + bob, mood, talking, free, mic, walk, blink)

    def _laugh(self, d: ImageDraw.ImageDraw, t: float, row: dict | None, speaking: bool) -> None:
        """The audience, bobbing on a laugh, with a few "HA" floating up."""
        laughing, since = 0.0, 0.0
        if t > self.end:
            laughing, since = 1.4, t - self.end
        elif row and not speaking and any(word in row["beat"] for word in LAUGHS):
            since = t - row["start"] - row["speech"]
            laughing = (1.6 if any(word in row["beat"] for word in ("big", "roar", "cheer", "applause")) else 1.0) * min(1.0, since / 0.15)
        _audience(d, t, laughing)
        if not laughing:
            return
        pick = random.Random(int(row["start"] * 10) if row else 1)
        for i in range(6):
            x, delay = pick.randint(140, 1140), pick.uniform(0, 0.5)
            age = since - delay
            if 0 < age < 1.0:
                d.text((x, 600 - age * 90), WORDS[self.language]["ha"][i % 2 == 0], font=font(28, self.language), fill=YELLOW, stroke_width=3, stroke_fill=INK)

    def _plate(self, d: ImageDraw.ImageDraw) -> None:
        """The show's name, where the hook was."""
        brand, face = WORDS[self.language]["brand"], font(22, self.language)
        d.rounded_rectangle([112, 44, max(316, 136 + d.textlength(brand, font=face)), 84], radius=10, fill=look.ORANGE, outline=INK, width=3)
        d.text((124, 51), brand, font=face, fill=CREAM)
        d.text((114, 90), self.plate, font=font(13, self.language, "plain"), fill=(230, 220, 210))

    def _caption(self, img: Image.Image, row: dict, t: float) -> None:
        """The words he says, yellow once he has said them; then the sound, once he has stopped."""
        d = ImageDraw.Draw(img)
        region = img.crop(CAPTIONS)
        img.paste(Image.blend(region, Image.new("RGB", region.size, (0, 0, 0)), 0.62), CAPTIONS[:2])
        if t >= row["start"] + row["speech"] + 0.1:
            if row["beat"]:
                laugh, shown = any(word in row["beat"] for word in LAUGHS), words.reaction(row["beat"], self.language)
                label, face = (f"( {shown} )", font(28, self.language, "italic")) if laugh else (f"♪ {shown}", font(28, self.language))
                d.text((W / 2 - d.textlength(label, font=face) / 2, 638), label, font=face, fill=(210, 210, 220))
            return
        said, pieces, chinese, face = sum(at <= t for at in row["times"]), row["words"], row["chinese"], font(CAPTION_SIZE, self.language)
        page = next((page for page in row["pages"] if page[-1][1] >= said), row["pages"][-1])
        for n, (first, last) in enumerate(page):
            x = W / 2 - d.textlength(look.join(pieces[first:last], chinese), font=face) / 2
            for i in range(first, last):
                piece = pieces[i].lstrip() if chinese and i == first else pieces[i]
                d.text((x, 618 + n * 38), piece, font=face, fill=YELLOW if i < said else CREAM)
                x += d.textlength(piece if chinese else piece + " ", font=face)

    def _end_card(self, img: Image.Image, age: float) -> None:
        """The last screen: the show's name and the script's question."""
        img.paste(Image.blend(img, Image.new("RGB", (W, H), (14, 18, 40)), min(0.92, age / 0.5)))
        if age < 0.3:
            return
        d = ImageDraw.Draw(img)
        rows = [(WORDS[self.language]["brand"], 96, 210, YELLOW)]
        rows += [(text, (40, 34, 26)[i], 340 + i * 80, CREAM if i < 2 else (170, 180, 210)) for i, text in enumerate(self.script["end_card"][:3])]
        for text, size, y, colour in rows:
            face = look.fit(d, text, W - 80, size, self.language)
            d.text((W / 2 - d.textlength(text, font=face) / 2, y), text, font=face, fill=colour)

    def stills(self) -> list[Image.Image]:
        """One frame a segment, for the script book: the hook up, the card in, and Max talking."""
        return [self.frame(segment["start"] + 1.2) for segment in self.segments]

    def cover(self) -> Image.Image:
        """What stands for the episode in a list of videos: the first segment's number and hook, and the liveliest face of its lines."""
        first = self.script["segments"][0]
        moods = [line["mood"] for line in first["lines"]]
        return draw_cover(cover_number(first["card"]), first["hook"], next((mood for mood in ("shock", "excited", "happy") if mood in moods), "deadpan"), self.language)


# ---------------------------------------------------------------- the Short

@functools.lru_cache(maxsize=80)
def _large_max(mood: str, talking: bool, free, mic, blink: bool) -> Image.Image:
    """Max in the middle of an upright picture, at twice the size and scaled down, for smooth edges. Kept, because he often looks the same."""
    big = Image.new("RGBA", (tall.W * 2, tall.H * 2), (*INK, 0))
    look.draw_max(big, tall.W / 2 / UPRIGHT, UPRIGHT_FACE / UPRIGHT, mood, talking, free, mic, 0.0, blink, zoom=UPRIGHT * 2)
    return big.resize((tall.W, tall.H), Image.Resampling.BOX)


class Short(tall.Short):
    """The best parts of a set, upright, for a phone. The engine chooses them and gives the times."""

    NAME, INK, CREAM, LIGHT, LAUGHS = "Bounce Back", INK, CREAM, YELLOW, LAUGHS

    def font(self, size: int, bold: bool = True):
        return font(size, "en", "bold" if bold else "plain")

    def room(self, t: float, beat: str, laughing: float) -> Image.Image:
        img = _club().copy()
        _audience(ImageDraw.Draw(img), t, laughing)
        return img

    def card(self, card: dict) -> Image.Image:
        zoom, (left, top, right, bottom) = 2.5, SCREEN
        layer = Image.new("RGBA", (int(W * zoom), int(H * zoom)), (*INK, 0))
        draw_card(layer, card, "en", tall.Zoomed(layer, zoom))
        return layer.crop(tuple(int(edge * zoom) for edge in (left - 10, top - 10, right + 10, bottom + 10)))

    def host(self, img: Image.Image, t: float, row: dict, before: dict | None, speaking: bool, talking: bool) -> None:
        bob, mood, free, mic, _ = _standing(t, row, before, speaking)
        blink = (t + 1) % 3.7 < 0.13   # not in the first picture: it is the one that people see while they scroll
        near = tuple(tuple(map(round, point)) for point in free)   # a pixel's difference is not worth a new drawing
        figure = _large_max(mood, talking, near, mic, blink)
        img.paste(figure, (round(13 * math.sin(t * 1.1)), round(bob * 2.2)), figure)


def host_sheet() -> Image.Image:
    return look.host_sheet(_language)
