"""Animate a Bounce Back episode as a stand-up set: script.json (+ voice) -> bounce-back-<date>.mp4.

    python shows/sports-daily/tools/animate.py shows/sports-daily/episodes/<date>

Max walks on to a comedy-club stage (brick wall, curtains, spotlight, mic stand, stool,
the audience in silhouette in front) and performs the episode line by line:
- his pose follows each line's mood (relaxed, a big gesture, hands up in shock, arms
  down for deadpan), his mouth moves while he speaks and he blinks;
- each segment opens on its hook in the yellow band and slides its screen card in
  (score, number or list) beside him;
- captions are burned in word by word (most short-form video is watched muted);
- on a laugh the audience bobs and "HA" floats up; sound cues show as captions.

Sound: when voice.py has voiced the episode (timing.json and voice/*.wav), every line is
timed to its real length, the mouth opens with the voice, and the soundtrack mixes Max's
voice with the room (sfx.py: applause on and off, a laugh, groan, gasp or sting on each
beat). Without a voice the video is silent and timed at about 2.6 words a second.
Needs Pillow, ffmpeg, and for sound numpy, scipy and soundfile.
"""
from __future__ import annotations

import argparse
import functools
import json
import math
import random
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import book  # noqa: E402  (drawing parts and timing shared with the script book)

W, H, FPS = 1280, 720, 24
LEAD, WALK_OFF, END_CARD = 1.4, 1.6, 3.0
INK, CREAM, SKIN, SUIT, GOLD = book.INK, book.CREAM, book.SKIN, book.SUIT, book.GOLD
YELLOW = (255, 214, 64)
BASE_X, HEAD_Y, HEAD_R = 420, 255, 80
K = HEAD_R / 128

# free-arm poses (elbow, hand), relative to the head centre; the arm on the viewer's left
POSES = {
    "happy": ((-140, 160), (-160, 232)),
    "excited": ((-168, 118), (-218, 38)),
    "shock": ((-150, 40), (-128, -70)),
    "deadpan": ((-112, 182), (-108, 268)),
}
MIC_TALK = ((126, 178), (64, 96))
MIC_REST = ((124, 196), (86, 178))
LAUGHS = ("laugh", "roar", "cheer", "applause", "groan")


@functools.lru_cache(maxsize=None)
def font(size: int, bold: bool = True, italic: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(book.FONT_ITALIC if italic else (book.FONT_BOLD if bold else book.FONT), size)


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(len(a)))


# ---------------------------------------------------------------- the stage

def stage() -> Image.Image:
    img = Image.new("RGB", (W, H), (96, 42, 34))
    d = ImageDraw.Draw(img)
    rnd = random.Random(5)
    for row, y in enumerate(range(0, 600, 34)):
        for x in range(-90 if row % 2 else -45, W, 90):
            c = rnd.randint(-12, 12)
            d.rectangle([x + 3, y + 3, x + 87, y + 31], fill=(128 + c, 56 + c // 2, 44 + c // 2))
    # light: a spotlight pool on the wall and darkness at the edges
    shade = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(shade)
    for i in range(60):
        k = i / 60
        rx, ry = 900 - 640 * k, 620 - 440 * k
        sd.ellipse([BASE_X - rx, 330 - ry, BASE_X + rx, 330 + ry], fill=int(200 * k))
    dark = Image.new("RGB", (W, H), (8, 6, 10))
    img = Image.composite(img, dark, shade.point(lambda v: min(255, 70 + v)))
    d = ImageDraw.Draw(img)
    # floor and stage edge
    d.rectangle([0, 590, W, H], fill=(58, 38, 28))
    for x in range(-40, W, 120):
        d.line([(x, 590), (x - 60, H)], fill=(44, 28, 20), width=3)
    pool = Image.new("L", (W, H), 0)
    ImageDraw.Draw(pool).ellipse([BASE_X - 260, 570, BASE_X + 260, 640], fill=90)
    img = Image.composite(Image.new("RGB", (W, H), (255, 226, 160)), img, pool)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 588, W, 594], fill=(150, 110, 70))
    # curtains and valance
    for x0, x1 in ((0, 96), (W - 96, W)):
        d.rectangle([x0, 0, x1, 600], fill=(130, 16, 28))
        for fx in range(x0 + 12, x1, 24):
            d.line([(fx, 0), (fx, 600)], fill=(96, 8, 18), width=6)
    d.rectangle([0, 0, W, 34], fill=(130, 16, 28))
    for fx in range(0, W, 40):
        d.chord([fx, 14, fx + 40, 54], start=0, end=180, fill=(130, 16, 28))
    # stool with a glass of water, and the mic stand
    d.rectangle([150, 470, 260, 486], fill=(40, 40, 46), outline=INK, width=3)
    for x in (160, 250):
        d.line([(x, 486), (x - 6 if x < 200 else x + 6, 592)], fill=(40, 40, 46), width=7)
    d.rectangle([196, 436, 218, 470], fill=(190, 220, 235), outline=INK, width=2)
    d.line([(600, 360), (600, 590)], fill=(30, 30, 34), width=7)
    d.ellipse([566, 582, 634, 598], fill=(30, 30, 34))
    d.rectangle([594, 352, 606, 366], fill=(30, 30, 34))
    return img


def audience_seats() -> list[tuple[float, float, float, float]]:
    rnd, out = random.Random(3), []
    for y, r, step in ((648, 19, 66), (684, 24, 82), (728, 31, 104)):
        x = rnd.randint(-20, 20)
        while x < W + 40:
            out.append((x + rnd.randint(-8, 8), y + rnd.randint(-4, 4), r * rnd.uniform(0.9, 1.1), rnd.uniform(0, 6.3)))
            x += step
    return out


# ---------------------------------------------------------------- Max

def arm(d, shoulder, elbow, hand, sleeve=SUIT):
    d.line([shoulder, elbow, hand], fill=INK, width=30, joint="curve")
    d.line([shoulder, elbow, hand], fill=sleeve, width=22, joint="curve")
    d.ellipse([hand[0] - 14, hand[1] - 14, hand[0] + 14, hand[1] + 14], fill=SKIN, outline=INK, width=3)


def draw_max(img, cx, cy, mood, talking, free, mic, walk=0.0, blink=False):
    d = ImageDraw.Draw(img)
    P = lambda p: (cx + p[0], cy + p[1])
    step = 14 * math.sin(walk)
    for side, s in ((-1, step), (1, -step)):
        x0 = cx + side * 31
        d.rounded_rectangle([x0 - 19 + s, cy + 180, x0 + 19 + s, cy + 338], radius=8, fill=(38, 38, 52), outline=INK, width=3)
        d.ellipse([x0 - 26 + s + side * 6, cy + 326, x0 + 26 + s + side * 6, cy + 350], fill=(24, 20, 22))
    book.host(img, cx, cy, HEAD_R, mood, talking)
    if blink:
        fy = cy + 12 * K
        for ex in (-42, 42):
            d.ellipse([cx + (ex - 26) * K, fy - 58 * K, cx + (ex + 26) * K, fy + 4 * K], fill=SKIN)
            d.line([(cx + (ex - 22) * K, fy - 26 * K), (cx + (ex + 22) * K, fy - 26 * K)], fill=INK, width=3)
    arm(d, P((-96, 86)), P(free[0]), P(free[1]))
    hand = P(mic[1])
    head = (hand[0] - 14, hand[1] - 24)
    d.line([hand, head], fill=(30, 30, 34), width=10)
    d.ellipse([head[0] - 14, head[1] - 14, head[0] + 14, head[1] + 14], fill=(70, 70, 78), outline=INK, width=3)
    arm(d, P((96, 86)), P(mic[0]), hand)


# ---------------------------------------------------------------- the show

class Show:
    def __init__(self, script: dict):
        self.script = script
        book.set_language(script.get("lang"))
        font.cache_clear()
        self.rows = book.timeline(script)
        for r in self.rows:
            r["start"] += LEAD
            r["cjk"] = bool(book.CJK.search(r["line"]["text"]))
            words = book.tokens(r["line"]["text"])
            r["speech"] = book.speech_seconds(r["line"])
            spans = r["line"].get("parts") or [{"words": len(words), "start": 0.0, "end": r["speech"]}]
            r["word_at"], i = [], 0
            for span in spans:
                chunk = words[i:i + span["words"]]
                weights = [len(w) + 2 for w in chunk]
                total, acc = sum(weights), 0
                for w in weights:
                    r["word_at"].append(r["start"] + span["start"] + (span["end"] - span["start"]) * acc / total)
                    acc += w
                i += span["words"]
            r["word_at"] += [r["start"] + r["speech"]] * (len(words) - len(r["word_at"]))
        self.end = self.rows[-1]["start"] + self.rows[-1]["seconds"]
        self.duration = self.end + WALK_OFF + END_CARD
        self.base = stage()
        self.audio, self.mouth = None, None
        self.seats = audience_seats()
        self.segments = []
        for index, segment in enumerate(script["segments"]):
            rows = [r for r in self.rows if r["index"] == index]
            card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            book.screen(card, segment.get("graphic", {}))
            hook = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            if segment.get("hook"):
                book.hook_band(hook, segment["hook"])
            self.segments.append({"start": rows[0]["start"], "card": card.crop((680, 100, 1250, 500)), "hook": hook.crop((0, 0, W, 120))})
        scratch = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        for r in self.rows:
            r["pages"] = self.paginate(scratch, book.tokens(r["line"]["text"]), r["cjk"])

    @staticmethod
    def paginate(d, words, cjk=False, width=1000):
        lines, cur, start = [], [], 0
        for i, w in enumerate(words):
            if cur and d.textlength(book.join(words[start:i + 1], cjk), font=font(30)) > width:
                lines.append((start, i))
                start = i
            cur.append(w)
        lines.append((start, len(words)))
        return [lines[i:i + 2] for i in range(0, len(lines), 2)]

    def row_at(self, t):
        current, previous = None, None
        for r in self.rows:
            if r["start"] <= t:
                previous, current = current, r
        return current, previous

    def frame(self, t: float) -> Image.Image:
        img = self.base.copy()
        d = ImageDraw.Draw(img)
        row, prev = self.row_at(t)
        # where Max is: walking on, on his spot, walking off
        walk = 0.0
        if t < LEAD:
            k = ease(t / (LEAD - 0.2))
            cx, walk = -140 + (BASE_X + 140) * k, t * 9 if k < 1 else 0.0
        elif t > self.end:
            k = ease((t - self.end) / WALK_OFF)
            cx, walk = BASE_X - (BASE_X + 200) * k, (t - self.end) * 9
        else:
            cx = BASE_X + 6 * math.sin(t * 1.1)
        mood = row["line"].get("mood", "happy") if row else "happy"
        speaking = bool(row) and row["start"] <= t < row["start"] + row["speech"]
        talking = speaking and (self.mouth[int(t * FPS)] if self.mouth is not None else int(t * 8) % 2 == 0)
        cy = HEAD_Y + (3 * math.sin(t * 9) if speaking else 0)
        target = POSES.get(mood, POSES["happy"])
        source = POSES.get(prev["line"].get("mood", "happy"), target) if prev else POSES["happy"]
        k = ease((t - row["start"]) / 0.3) if row else 1.0
        free = (lerp(source[0], target[0], k), lerp(source[1], target[1], k))
        if mood == "excited" and speaking:
            wave = 16 * math.sin(t * 6)
            free = (free[0], (free[1][0] + wave, free[1][1] - abs(wave)))
        mic = MIC_TALK if (speaking or not row) else MIC_REST
        blink = (t % 3.7) < 0.13
        # the segment's screen card slides in beside him
        seg = None
        for s in self.segments:
            if s["start"] <= t + 0.01:
                seg = s
        if seg and t <= self.end + 0.5:
            slide = 1 - ease((t - seg["start"]) / 0.35)
            img.paste(seg["card"], (680 + int(640 * slide), 100), seg["card"])
        draw_max(img, cx, cy, mood, talking, free, mic, walk, blink)
        # the audience, bobbing on a laugh
        laughing = 0.0
        beat = row["line"].get("beat", "") if row else ""
        if row and t >= row["start"] + row["speech"] and any(w in beat for w in LAUGHS):
            laughing = (1.6 if "big" in beat or "roar" in beat or "cheer" in beat or "applause" in beat else 1.0) * min(1.0, (t - row["start"] - row["speech"]) / 0.15)
        if t > self.end:
            laughing = 1.4
        for x, y, r, ph in self.seats:
            by = y - laughing * 7 * abs(math.sin(t * 13 + ph))
            d.ellipse([x - r * 1.9, by + r * 0.8, x + r * 1.9, by + r * 3.6], fill=(10, 9, 14))
            d.ellipse([x - r, by - r, x + r, by + r], fill=(10, 9, 14))
        if laughing:
            rnd = random.Random(int(row["start"] * 10) if row else 1)
            since = t - (row["start"] + row["speech"] if t <= self.end else self.end)
            for i in range(6):
                x, delay = rnd.randint(140, 1140), rnd.uniform(0, 0.5)
                age = since - delay
                if 0 < age < 1.0:
                    d.text((x, 600 - age * 90), book.T("ha")[i % 2 == 0], font=font(28), fill=YELLOW, stroke_width=3, stroke_fill=INK)
        # the hook band for the first seconds of a segment, else the show's corner plate
        if seg and t - seg["start"] < 3.0 and t <= self.end:
            img.paste(seg["hook"], (0, 0), seg["hook"])
        elif t > LEAD:
            brand = book.T("brand")
            d.rounded_rectangle([112, 44, max(316, 136 + d.textlength(brand, font=font(22))), 84], radius=10, fill=book.ORANGE, outline=INK, width=3)
            d.text((124, 51), brand, font=font(22), fill=CREAM)
            d.text((114, 90), book.T("plate"), font=font(13, bold=False), fill=(230, 220, 210))
        self.captions(img, t, row)
        if t > self.end + WALK_OFF:
            self.end_card(img, t - self.end - WALK_OFF)
        return img

    def captions(self, img, t, row):
        if not row or t > self.end:
            return
        d = ImageDraw.Draw(img)
        box = (130, 610, 1150, 700)
        region = img.crop(box)
        img.paste(Image.blend(region, Image.new("RGB", region.size, (0, 0, 0)), 0.62), box[:2])
        if t < row["start"] + row["speech"] + 0.1:
            spoken = sum(1 for at in row["word_at"] if at <= t)
            words, cjk = book.tokens(row["line"]["text"]), row["cjk"]
            page = next((p for p in row["pages"] if p[-1][1] >= spoken), row["pages"][-1])
            for n, (a, b) in enumerate(page):
                line = words[a:b]
                x = W / 2 - d.textlength(book.join(line, cjk), font=font(30)) / 2
                for i, w in enumerate(line, a):
                    piece = (w.lstrip() if i == a else w) if cjk else w
                    d.text((x, 618 + n * 38), piece, font=font(30), fill=(YELLOW if i < spoken else CREAM))
                    x += d.textlength(piece if cjk else w + " ", font=font(30))
        elif row["line"].get("beat"):
            beat = row["line"]["beat"]
            shown = book.T("beat")(beat)
            label = f"( {shown} )" if any(w in beat for w in LAUGHS) else f"♪ {shown}"
            f = font(28, bold=False, italic=True) if label.startswith("(") else font(28)
            d.text((W / 2 - d.textlength(label, font=f) / 2, 638), label, font=f, fill=(210, 210, 220))

    def end_card(self, img, age):
        layer = Image.new("RGB", (W, H), (14, 18, 40))
        img.paste(Image.blend(img, layer, min(0.92, age / 0.5)))
        d = ImageDraw.Draw(img)
        if age < 0.3:
            return
        lines = self.script.get("end_card") or book.T("end_card")
        rows = [(book.T("brand"), 96, 210, YELLOW)] + [(text, (40, 34, 26)[min(i, 2)], 340 + i * 80, CREAM if i < 2 else (170, 180, 210)) for i, text in enumerate(lines[:3])]
        for text, size, y, fill in rows:
            f = font(size)
            d.text((W / 2 - d.textlength(text, font=f) / 2, y), text, font=f, fill=fill)

    def stills(self) -> list[Image.Image]:
        return [self.frame(s["start"] + 1.2) for s in self.segments]

    def mix(self, folder: Path) -> Path:
        """The sound: Max's voice on each line, the room on each beat, applause on and off."""
        import numpy as np
        import soundfile as sf
        import sfx
        rate = sfx.RATE
        n = int(self.duration * rate) + rate
        voice, room = np.zeros(n, np.float32), np.zeros(n, np.float32)

        def put(track, at, x):
            i = int(at * rate)
            x = x[: max(0, n - i)]
            track[i:i + len(x)] += x

        put(room, 0.0, sfx.applause(LEAD + 1.2, 240, 11))
        for r in self.rows:
            line = r["line"]
            samples, sr = sf.read(folder / line["voice_file"], dtype="float32")
            if sr != rate:
                raise SystemExit(f"{line['voice_file']}: expected {rate} Hz")
            put(voice, r["start"], samples)
            if line.get("beat"):
                sound = sfx.cue(line["beat"], book.beat_seconds(line["beat"]))
                if sound is not None:
                    put(room, r["start"] + r["speech"] + 0.08, sound)
        put(room, self.end - 0.3, sfx.cheer(WALK_OFF + END_CARD, 12) * np.linspace(1, 0, int((WALK_OFF + END_CARD) * rate)) ** 0.5)
        out = voice * 0.9 + room * 1.05 + sfx.room_tone(n / rate)[:n]
        out = (out / max(1.0, float(np.abs(out).max()) / 0.95))[: int(self.duration * rate)]
        path = folder / "voice" / "mix.wav"
        sf.write(path, out, rate)
        # the mouth opens with the voice: loudness per frame, with a little hysteresis
        hop = rate // FPS
        frames = len(voice) // hop
        level = np.sqrt(np.mean(voice[: frames * hop].reshape(frames, hop) ** 2, axis=1))
        open_ = level > 0.25 * np.percentile(level[level > 0.001], 75)
        self.mouth = open_ & ~(np.roll(open_, 1) & np.roll(open_, 2) & (np.arange(frames) % 5 == 0))
        self.mouth = np.concatenate([self.mouth, np.zeros(int(self.duration * FPS) + 2, bool)])
        self.audio = path
        return path

    def render(self, out: Path) -> None:
        sound = ["-i", str(self.audio), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "160k"] if self.audio else []
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *sound,
               "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-shortest", str(out)]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for n in range(int(self.duration * FPS)):
            ff.stdin.write(self.frame(n / FPS).tobytes())
        ff.stdin.close()
        if ff.wait():
            raise SystemExit("ffmpeg failed")


def host_sheet() -> Image.Image:
    """Max in his four poses and faces, for the script book's host page."""
    img = Image.new("RGB", (1600, 640), CREAM)
    d = ImageDraw.Draw(img)
    for i, mood in enumerate(POSES):
        draw_max(img, 220 + i * 390, 160, mood, False, POSES[mood], MIC_TALK if mood != "deadpan" else MIC_REST)
        f = font(40)
        label = book.T("mood_names")[mood]
        d.text((220 + i * 390 - d.textlength(label, font=f) / 2, 560), label, font=f, fill=INK)
    return img


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("episode", help="episode folder with script.json")
    parser.add_argument("--still", type=float, help="write one frame at this second (PNG) instead of the video")
    args = parser.parse_args(argv)
    folder = Path(args.episode)
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    voiced = book.apply_timing(folder, script)
    book.set_language(script.get("lang"))
    show = Show(book.drawable(script))
    if voiced and args.still is None:
        show.mix(folder)
    if args.still is not None:
        out = folder / f"still-{args.still:g}.png"
        show.frame(args.still).save(out)
    else:
        out = folder / f"bounce-back-{script['episode']}.mp4"
        show.render(out)
    print(f"{out}: {book.clock(show.duration)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
