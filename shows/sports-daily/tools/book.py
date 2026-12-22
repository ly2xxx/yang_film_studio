"""Build a Bounce Back episode's script book: script.json -> script.md, pictures and a PDF.

    python shows/sports-daily/tools/book.py shows/sports-daily/episodes/<date>

The PDF is the hand-over to whoever makes the video, in the style of the VDLC picture
book. It has:
- a title page;
- a host page (the host's look, expressions and voice);
- one page per segment: the picture, the screen graphic, and every line with its mood,
  stage direction, sound cue and timecode;
- a fact sheet: the final score and recap line of every game the script uses, from facts.json.

The timecodes assume about 2.6 spoken words a second (Chinese: about 4.2 characters a
second), plus a pause for each laugh or sound cue.

A script with "lang": "zh" gets a Chinese book: a Chinese font (WenQuanYi Zen Hei, the
fonts-wqy-zenhei package), lines wrapped between characters, and the book's own words in
Chinese. Its optional "adaptation" list (en, zh, why) becomes a page of adaptation notes.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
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
LATIN_FONTS = (FONT, FONT_BOLD, FONT_ITALIC)
CJK_FONT = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
CHARS_PER_SECOND = 4.2
CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
LATIN = "A-Za-zÀ-ÖØ-öø-ɏ"   # with the accented letters of European names
OPENING = "“‘（《「『([<"
CLOSING = "，。！？、；：”’）》」』…—,.!?;:)]>%"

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


ZH_BEATS = {"audience laughs": "观众笑", "big laugh": "全场爆笑", "crowd gasps": "全场倒吸一口凉气", "rimshot": "咚哒嚓",
            "cheers and applause": "欢呼和掌声", "applause": "掌声", "cheers": "欢呼", "groans": "一片哀嚎",
            "sad trombone": "悲伤长号", "air horn": "汽笛喇叭"}

TEXT = {
    "en": {
        "language": "English", "brand": "BOUNCE BACK", "plate": "AI-generated · facts: ESPN", "final": "FINAL",
        "ha": ("HA", "HA!"), "end_card": ["Stay on the couch.", "Comment below!", "New show every day"],
        "moods": MOODS, "mood_names": {m: m for m in MOODS},
        "beat": lambda beat: beat,
        "episode_line": "Episode {episode} · host: {host} · about {time}",
        "title_line": "Episode {episode} · host: {host} · about {time} · {segments} segments · English",
        "hook": "HOOK (on screen, first frame)", "screen": "SCREEN", "sfx": "SFX",
        "score": "FINAL: {away} {away_score}, {home} {home_score}", "note": " ({note})", "stat": "big number {big}: {label}",
        "list_sep": ("{title}: ", "; "),
        "footer": "{show} · {episode} · script book for video production",
        "how_to_read": ("How to read this book: one comic, one stand-up set. Each segment opens with its hook (the yellow band and the first line), so it can also be cut on its own into a vertical clip. "
                        "Each segment page shows a frame from the animation (Max on stage, the segment's card beside him, the captions), then every line in order. "
                        "Bold is spoken. The mood says which face to use. Italic lines in brackets are stage directions and sound cues. "),
        "timing_voiced": "Timecodes follow the voice track (Kokoro voice {voice}), so they match the animation.",
        "timing_estimate": "Timecodes are estimates at about 2.6 words a second; let the voice set the real timing.",
        "host_title": "The host: {host}",
        "notes": [
            ("Look", "A plain cartoon comic: big round head, dark quiff, a teal suit, white shirt, red tie, a hand mic. Nothing on him belongs to one sport (no jersey, no ball, no team colours), so he can carry any story. Keep the look simple; the jokes are the show. No league or team logos, no real person's likeness."),
            ("Set", "A comedy-club stage: brick wall, red curtains, one spotlight, a mic stand and a stool with a glass of water; the audience in silhouette along the bottom of the frame. Each story's card (score, number or list) slides in on the right."),
            ("Voice", "A stand-up comic and the world's biggest armchair fan: he has never finished a jog and has opinions about everyone who has. An original voice, not an impression of any real comedian."),
            ("Toolkit", "Observational setup, then the punchline; act-outs (he plays the game, the mirror, the sandwich counter); crowd work with the front row; the rule of three; deadpan tags; callbacks (the couch, the socks, the car park). A laugh about every ten seconds."),
            ("Every sport", "Each story gets one plain line first, so a viewer who doesn't follow that sport still gets it, then the joke. The jokes are about the numbers, the situation and himself, never mean about a player."),
            ("Faces", "happy: warm smile · excited: brows up, wide grin · shock: brows up, mouth wide open · deadpan: flat brows, straight mouth, dry delivery."),
        ],
        "note_indent": 34,
        "adaptation_title": "Adaptation notes", "adaptation_intro": "", "adaptation_cols": ("English", "Adapted", "Why"),
        "fact_sheet": "Fact sheet", "source": "Source: {source} (fetched {fetched}). {rule}",
        "fact_game": "[{league}] {away} {away_score} at {home} {home_score}", "facts_intro": "",
        "not_final": "Not final when written, left out: {names}.",
    },
    "zh": {
        "language": "中文（普通话）", "brand": "触底反弹", "plate": "AI 生成 · 数据：ESPN", "final": "全场结束",
        "ha": ("哈", "哈哈！"), "end_card": ["继续躺平看球", "评论区见！", "每天一期"],
        "moods": {"happy": "温暖的笑", "excited": "眉毛上扬，咧嘴大笑", "shock": "眉毛上扬，嘴张得老大", "deadpan": "眉毛放平，嘴角不动，冷冷地说"},
        "mood_names": {"happy": "开心", "excited": "兴奋", "shock": "震惊", "deadpan": "冷面"},
        "beat": lambda beat: ZH_BEATS.get(beat, beat),
        "episode_line": "本期：{episode} · 主持：{host} · 约 {time}",
        "title_line": "本期：{episode} · 主持：{host} · 约 {time} · {segments} 段 · 中文（普通话）",
        "hook": "钩子（屏幕上，第一帧）", "screen": "屏幕", "sfx": "音效",
        "score": "全场比分：{away} {away_score}，{home} {home_score}", "note": "（{note}）", "stat": "大数字 {big}：{label}",
        "list_sep": ("{title}：", "；"),
        "footer": "{show} · {episode} · 视频制作脚本本",
        "how_to_read": ("怎么读这本脚本：一个喜剧演员，一场脱口秀。每一段都以钩子开场（黄色横幅和第一句话），所以每段也可以单独剪成竖屏短视频。"
                        "每一段的页面先放一帧动画画面（麦克斯在台上，旁边是这一段的卡片，下面是字幕），然后按顺序列出每一句台词。"
                        "粗体是要说的话。情绪说明用哪种表情。括号里的斜体是舞台指示和音效。"),
        "timing_voiced": "时间码跟配音走（Kokoro 声音 {voice}），和动画对得上。",
        "timing_estimate": "时间码是估算的，按每秒约 4.2 个字算；实际节奏以配音为准。",
        "host_title": "主持人：{host}",
        "notes": [
            ("造型", "一个朴素的卡通喜剧演员：大圆脑袋，深色飞机头，青绿色西装，白衬衫，红领带，手持话筒。身上没有任何一项运动的标志（没有球衣、没有球、没有球队颜色），所以什么体育故事都能讲。造型越简单越好，笑点才是节目本身。不用联赛或球队的标志，不用任何真人的长相。"),
            ("舞台", "喜剧俱乐部的舞台：砖墙，红色幕布，一束追光，一个话筒架，一张放着一杯水的高脚凳；观众是画面底部的一排剪影。每个故事的卡片（比分、数字或列表）从右边滑进来。"),
            ("人设", "一个脱口秀演员，也是全世界最资深的沙发球迷：他一次步都没跑完过，却对每一个跑完的人都有意见。原创的声音，不模仿任何真实的喜剧演员。"),
            ("技巧", "先观察、铺垫，再抖包袱；现场表演（演比赛、演售货机、演门柱）；和前排观众互动；三段式；冷面补刀；前后呼应（沙发、健身房、躺平）。大约每十秒一个笑点。"),
            ("中文版", "这不是逐字翻译，是本地化改编：事实一个不改，笑点换成中国观众熟悉的东西（熬夜看球、外卖、催婚、办卡、平安夜送苹果、谐音梗）。数字、名字、比分都和英文版、和事实核对表一致。"),
            ("表情", "开心：温暖的笑 · 兴奋：眉毛上扬，咧嘴大笑 · 震惊：眉毛上扬，嘴张得老大 · 冷面：眉毛放平，嘴角不动，冷冷地说。"),
        ],
        "note_indent": 22,
        "adaptation_title": "改编说明（中文版的笑点是怎么来的）",
        "adaptation_intro": "英文版的每个笑点在中文里都重新找了落点：同一个事实，换成中国观众一听就懂的生活经验。左边是英文原句，中间是中文版，右边是为什么这么改。",
        "adaptation_cols": ("英文版", "中文版", "为什么"),
        "fact_sheet": "事实核对表", "source": "来源：{source}（获取时间 {fetched}）。{rule}",
        "fact_game": "[{league}] {away} {away_score}，客场对 {home} {home_score}",
        "facts_intro": "以下是 ESPN 的英文原文，没有翻译，方便逐条核对：中文台词里的每一个数字、名字和比分都能在这里找到。",
        "not_final": "写稿时还没结束、没有用到的比赛：{names}。",
    },
}
LANG = "en"


def T(key: str):
    return TEXT[LANG][key]


def set_language(lang: str | None) -> None:
    """Switch the book and the animation to a script's language: its words and its fonts."""
    global LANG, FONT, FONT_BOLD, FONT_ITALIC
    LANG = lang if lang in TEXT else "en"
    FONT, FONT_BOLD, FONT_ITALIC = (CJK_FONT,) * 3 if LANG == "zh" else LATIN_FONTS


def plain(value, has):
    """A text, or a list or dict of them, in letters a font can draw: "Šeško •" as "Sesko ·".
    `has` holds the code points the font has. A letter with no plain form in it stays as it is."""
    if isinstance(value, dict):
        return {key: plain(item, has) for key, item in value.items()}
    if isinstance(value, list):
        return [plain(item, has) for item in value]
    if not isinstance(value, str):
        return value
    def letter(ch: str) -> str:
        bare = "·" if ch == "•" else "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
        return ch if ord(ch) in has or not bare or any(ord(c) not in has for c in bare) else bare
    return "".join(map(letter, value))


def drawable(value):
    """A script or its facts as the pictures and the PDF can show them. The Chinese font lacks some European letters."""
    return plain(value, TTFont("letters", CJK_FONT, subfontIndex=0).face.charToGlyph) if LANG == "zh" else value


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def tokens(text: str) -> list[str]:
    """The pieces a line may break between: words in English; in Chinese, each character (with its
    punctuation) and each run of Latin letters or digits, keeping a space that came before it."""
    if not CJK.search(text):
        return text.split()
    out, pending = [], ""
    for m in re.finditer(rf"[{LATIN}0-9][{LATIN}0-9'’.\-]*|\S", text):
        tok = m.group()
        if tok in OPENING:
            pending += tok
        elif out and tok[0] in CLOSING and not pending:
            out[-1] += tok
        else:
            space = " " if m.start() and text[m.start() - 1] == " " and out else ""
            out.append(space + pending + tok)
            pending = ""
    if pending:
        out.append(pending)
    return out


def join(pieces: list[str], cjk: bool) -> str:
    return "".join(pieces).strip() if cjk else " ".join(pieces)


def wrap_with(measure, text: str, width: float) -> list[str]:
    cjk = bool(CJK.search(text))
    lines, current = [], []
    for tok in tokens(text):
        if not current or measure(join(current + [tok], cjk)) <= width:
            current.append(tok)
        else:
            lines.append(join(current, cjk))
            current = [tok.lstrip()]
    if current:
        lines.append(join(current, cjk))
    return lines


# ---------------------------------------------------------------- timing

# The sounds sfx.cue can make: a beat needs one of these words, or the room stays silent.
BEAT_WORDS: tuple[str, ...] = ("rimshot", "air horn", "trombone", "groan", "gasp", "shout", "cheer", "applause", "roar", "laugh")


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
    if line.get("speech"):
        return line["speech"]
    text = line["text"]
    if CJK.search(text):
        return len(CJK.findall(text)) / CHARS_PER_SECOND + len(re.findall(r"[A-Za-z0-9]+", text)) / WORDS_PER_SECOND
    return len(text.split()) / WORDS_PER_SECOND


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
    for index, segment in enumerate(script["segments"]):   # rows are found by index: two segments may share a name
        for line in segment["lines"]:
            out.append({"index": index, "segment": segment["name"], "line": line, "start": round(t, 1), "seconds": line_seconds(line)})
            t += out[-1]["seconds"]
        t += 0.4
    return out


def clock(seconds: float) -> str:
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def describe(g: dict) -> str:
    kind = g.get("type")
    if kind == "score":
        return T("score").format(away=g["away"]["name"], away_score=g["away"]["score"], home=g["home"]["name"], home_score=g["home"]["score"]) + \
            (T("note").format(note=g["note"]) if g.get("note") else "")
    if kind == "stat":
        return T("stat").format(big=g["big"], label=g["label"])
    if kind == "list":
        head, sep = T("list_sep")
        return head.format(title=g["title"]) + sep.join(g["items"])
    return " / ".join(x for x in (g.get("title"), g.get("subtitle")) if x)


# ---------------------------------------------------------------- pictures

def wrap(draw, text: str, fnt, width: float) -> list[str]:
    return wrap_with(lambda s: draw.textlength(s, font=fnt), text, width)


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


def _fit_font(draw: ImageDraw.ImageDraw, text: str, width: float, start: int = 32, bold: bool = True, step: int = 2) -> ImageFont.FreeTypeFont:
    """The largest font from `start` down that keeps the text inside the width."""
    size = start
    while size > step and draw.textlength(text, font=font(size, bold)) > width:
        size -= step
    return font(size, bold)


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
        centred(g.get("title", ""), y0 + 110, _fit_font(d, g.get("title", ""), x1 - x0 - 50, start=58, step=4), GOLD)
        for i, line in enumerate(wrap(d, g.get("subtitle", ""), font(28), x1 - x0 - 60)):
            centred(line, y0 + 200 + i * 38, font(28))
    elif kind == "score":
        centred(T("final"), y0 + 26, font(26, True), GOLD)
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
        small = 30
        while small > 14 and len(wrap(d, g["label"], font(small), x1 - x0 - 60)) > 3:   # three lines fit under the number
            small -= 2
        label = wrap(d, g["label"], font(small), x1 - x0 - 60)[:3]
        lift = 40 * max(0, len(label) - 2)
        centred(g["big"], y0 + 70 - lift, f, GOLD)
        for i, line in enumerate(label):
            centred(line, y0 + 250 - lift + i * 40, font(small))
    elif kind == "list":
        centred(g["title"], y0 + 24, _fit_font(d, g["title"], x1 - x0 - 50, start=32), GOLD)
        items = g["items"][:5]
        bullet, size = ("·  " if LANG == "zh" else "•  "), 30   # the Chinese font has no •
        while size > 14 and max(d.textlength(bullet + item, font=font(size)) for item in items) > x1 - x0 - 60:
            size -= 2
        step = min(62, (y1 - y0 - 86 - 18 - size * 1.2) / max(1, len(items) - 1))   # five large rows close up to stay on the card
        for i, item in enumerate(items):
            d.text((x0 + 30, y0 + 86 + i * step), bullet + item, font=font(size), fill=CREAM)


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
           T("episode_line").format(episode=script["episode"], host=script.get("host", "Max"), time=clock(total)) + f" · {T('language')}", "",
           script.get("logline", ""), ""]
    if script.get("facts_note"):
        out += [f"*{script['facts_note']}*", ""]
    for index, segment in enumerate(script["segments"]):
        seg = [r for r in rows if r["index"] == index]
        out += [f"## {segment['name']} ({clock(seg[0]['start'])})", ""]
        if segment.get("hook"):
            out += [f"**{T('hook')}:** {segment['hook']}", ""]
        if segment.get("graphic"):
            out += [f"*[{T('screen')}: {describe(segment['graphic'])}]*", ""]
        for r in seg:
            line = r["line"]
            if line.get("direction"):
                out += [f"*({line['direction']})*", ""]
            out += [f"**{script.get('host', 'Max').upper()}** ({T('mood_names').get(line.get('mood', 'happy'), line.get('mood', 'happy'))}): {line['text']}", ""]
            if line.get("beat"):
                out += [f"*[{T('sfx')}: {T('beat')(line['beat'])}]*", ""]
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------- PDF

class Pdf:
    def __init__(self, path: Path):
        for name, file in (("Sans", FONT), ("Sans-Bold", FONT_BOLD), ("Sans-Italic", FONT_ITALIC)):
            pdfmetrics.registerFont(TTFont(name, file, subfontIndex=0) if file.endswith(".ttc") else TTFont(name, file))
        self.c = canvas.Canvas(str(path), pagesize=A4)
        self.w, self.h = A4
        self.margin = 18 * mm

    def para(self, text: str, x: float, y: float, width: float, size: float = 10.5, face: str = "Sans", leading: float | None = None, colour=(0, 0, 0)) -> float:
        """Draw wrapped text from its top line at y; return the y below it."""
        leading = leading or size * 1.38
        self.c.setFont(face, size)
        self.c.setFillColorRGB(*colour)
        for line in wrap_with(lambda s: pdfmetrics.stringWidth(s, face, size), text, width):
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


def segment_heading(pdf: Pdf, name: str, span: str) -> float:
    """A segment's name and times across the top of a page; return the y of the heading."""
    y = pdf.h - 22 * mm
    pdf.c.setFont("Sans-Bold", 16)
    pdf.c.setFillColorRGB(0, 0, 0)
    pdf.c.drawString(pdf.margin, y, name)
    pdf.c.setFont("Sans", 10)
    pdf.c.drawRightString(pdf.w - pdf.margin, y, span)
    return y


def line_height(line: dict, width: float) -> float:
    """How far down the page one line of the script goes, with its direction and its sound."""
    def text(words: str, size: float, face: str) -> float:
        return size * 1.38 * len(wrap_with(lambda s: pdfmetrics.stringWidth(s, face, size), words, width))
    height = 2 * mm + 5.2 * mm + text(line["text"], 11, "Sans-Bold")
    if line.get("direction"):
        height += 2 * mm + text(f"({line['direction']})", 9.5, "Sans-Italic")
    if line.get("beat"):
        height += text(f"[{T('sfx')}: {T('beat')(line['beat'])}]", 9.5, "Sans-Italic")
    return height


def build_pdf(folder: Path, script: dict, facts: dict | None, pictures: list[Path], sheet: Path) -> Path:
    out = folder / f"bounce-back-{script['episode']}.pdf"
    pdf = Pdf(out)
    c, m, width = pdf.c, pdf.margin, A4[0] - 2 * pdf.margin
    rows = timeline(script)
    total = rows[-1]["start"] + rows[-1]["seconds"]
    foot = T("footer").format(show=script["show"], episode=script["episode"])

    # title page
    y = pdf.h - 40 * mm
    c.setFont("Sans-Bold", 30)
    c.drawString(m, y, script["show"])
    y = pdf.para(script["title"], m, y - 14 * mm, width, 18, "Sans-Bold")
    name = script.get("host", "Max")
    y = pdf.para(T("title_line").format(episode=script["episode"], host=name, time=clock(total), segments=len(script["segments"])), m, y - 4 * mm, width, 11)
    y = pdf.para(script.get("logline", ""), m, y - 6 * mm, width, 12)
    y = pdf.image(pictures[0], m, y - 8 * mm, width)
    y = pdf.para(script.get("facts_note", ""), m, y - 8 * mm, width, 9.5, "Sans-Italic")
    y = pdf.para(T("how_to_read") + (T("timing_voiced").format(voice=script["voice"]) if script.get("voice") else T("timing_estimate")), m, y - 4 * mm, width, 9.5)
    pdf.footer(foot)
    pdf.page()

    # host page
    y = pdf.h - 30 * mm
    c.setFont("Sans-Bold", 22)
    c.drawString(m, y, T("host_title").format(host=name))
    y = pdf.image(sheet, m, y - 8 * mm, width)
    notes = T("notes")
    indent = T("note_indent") * mm
    for label, text in notes:
        if label == "中文版" and not script.get("adapted_from"):   # written in Chinese from the start: no English version to compare
            continue
        c.setFont("Sans-Bold", 11)
        c.setFillColorRGB(0, 0, 0)
        c.drawString(m, y - 9 * mm, label)
        y = pdf.para(text, m + indent, y - 9 * mm, width - indent, 10.5)
    pdf.footer(foot)
    pdf.page()

    # adaptation notes (a version adapted from another language)
    if script.get("adaptation"):
        y = pdf.h - 25 * mm
        c.setFont("Sans-Bold", 18)
        c.setFillColorRGB(0, 0, 0)
        c.drawString(m, y, T("adaptation_title"))
        y = pdf.para(T("adaptation_intro"), m, y - 8 * mm, width, 9.5, colour=(0.3, 0.3, 0.3)) - 2 * mm
        cols = (0, 0.36, 0.68)
        widths = (0.34, 0.30, 0.32)
        c.setFont("Sans-Bold", 10)
        for (frac, head) in zip(cols, T("adaptation_cols")):
            c.drawString(m + frac * width, y, head)
        y -= 6 * mm
        for item in script["adaptation"]:
            heights = []
            cells = (item.get("en", ""), item.get("zh", ""), item.get("why", ""))
            faces = ("Sans-Italic", "Sans-Bold", "Sans")
            need = max(len(wrap_with(lambda s, f=f: pdfmetrics.stringWidth(s, f, 9), text, w * width)) for text, f, w in zip(cells, faces, widths)) * 9 * 1.38
            if y - need < 22 * mm:
                pdf.footer(foot)
                pdf.page()
                y = pdf.h - 20 * mm
            for frac, w, text, f in zip(cols, widths, cells, faces):
                heights.append(pdf.para(text, m + frac * width, y, w * width, 9, f, colour=(0.15, 0.15, 0.15) if f != "Sans-Italic" else (0.35, 0.35, 0.35)))
            rule = min(heights) + 2 * mm   # just under the row's last line
            c.setStrokeColorRGB(0.85, 0.85, 0.85)
            c.line(m, rule, m + width, rule)
            y = rule - 5 * mm
        pdf.footer(foot)
        pdf.page()

    # segment pages
    for i, (segment, picture) in enumerate(zip(script["segments"], pictures), 1):
        seg = [r for r in rows if r["index"] == i - 1]
        span = f"{clock(seg[0]['start'])}–{clock(seg[-1]['start'] + seg[-1]['seconds'])}"
        y = segment_heading(pdf, f"{i}. {segment['name']}", span)
        y = pdf.image(picture, m, y - 6 * mm, width)
        if segment.get("hook"):
            y = pdf.para(f"{T('hook')}: {segment['hook']}", m, y - 7 * mm, width, 11, "Sans-Bold", colour=(0.6, 0.3, 0.0))
            y += 4 * mm
        if segment.get("graphic"):
            y = pdf.para(f"[{T('screen')}: {describe(segment['graphic'])}]", m, y - 7 * mm, width, 9.5, "Sans-Italic", colour=(0.25, 0.25, 0.45))
        y -= 3 * mm
        for r in seg:
            line = r["line"]
            if y - line_height(line, width - 16 * mm) < 16 * mm:
                pdf.footer(foot)
                pdf.page()
                y = segment_heading(pdf, f"{i}. {segment['name']}", span) - 8 * mm
            if line.get("direction"):
                y = pdf.para(f"({line['direction']})", m + 16 * mm, y - 2 * mm, width - 16 * mm, 9.5, "Sans-Italic", colour=(0.3, 0.3, 0.3))
            c.setFont("Sans", 8.5)
            c.setFillColorRGB(0.45, 0.45, 0.45)
            c.drawString(m, y - 2 * mm, clock(r["start"]))
            c.setFont("Sans-Bold", 10.5)
            c.setFillColorRGB(0, 0, 0)
            c.drawString(m + 16 * mm, y - 2 * mm, f"{name.upper()} ({T('mood_names').get(line.get('mood', 'happy'), line.get('mood', 'happy'))}):")
            y = pdf.para(line["text"], m + 16 * mm, y - 2 * mm - 5.2 * mm, width - 16 * mm, 11, "Sans-Bold")
            if line.get("beat"):
                y = pdf.para(f"[{T('sfx')}: {T('beat')(line['beat'])}]", m + 16 * mm, y, width - 16 * mm, 9.5, "Sans-Italic", colour=(0.3, 0.3, 0.3))
            y -= 2 * mm
        pdf.footer(foot)
        pdf.page()

    # fact sheet
    if facts:
        y = pdf.h - 25 * mm
        c.setFont("Sans-Bold", 18)
        c.drawString(m, y, T("fact_sheet"))
        y = pdf.para(T("source").format(source=facts["source"], fetched=facts.get("fetched", ""), rule=facts.get("rule", "")), m, y - 8 * mm, width, 8.5, colour=(0.3, 0.3, 0.3))
        if T("facts_intro"):
            y = pdf.para(T("facts_intro"), m, y - 1 * mm, width, 9, colour=(0.3, 0.3, 0.3))
        used = {i for segment in script["segments"] for i in segment.get("games", [])}
        for g in [g for g in facts["games"] if g["id"] in used] or facts["games"]:
            if y < 40 * mm:
                pdf.footer(foot)
                pdf.page()
                y = pdf.h - 20 * mm
            a, h = g["away"], g["home"]
            line = T("fact_game").format(league=g.get("league", ""), away=a["name"], away_score=a["score"], home=h["name"], home_score=h["score"]) + \
                (f" ({g['status']})" if g.get("status", "Final") not in ("Final", "FT") else "")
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
            y = pdf.para(T("not_final").format(names=names), m, y - 4 * mm, width, 9.5, "Sans-Italic")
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
    set_language(script.get("lang"))
    facts_path = folder / "facts.json"
    facts = json.loads(facts_path.read_text(encoding="utf-8")) if facts_path.exists() else None
    apply_timing(folder, script)
    (folder / "script.md").write_text(markdown(script, facts), encoding="utf-8")
    script, facts = drawable(script), drawable(facts)   # after script.md, which keeps the names' own letters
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
