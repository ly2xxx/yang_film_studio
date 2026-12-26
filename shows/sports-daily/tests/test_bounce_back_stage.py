"""Bounce Back's pictures: Max, the club, the cards in both languages, the captions, and the show frame by frame."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

from vdlc_shows import scripts, settings, short, tall, timing

FOLDER = Path(__file__).resolve().parents[1]
SHOW = settings.load(FOLDER)
look, stage, checks = (SHOW.module(name) for name in ("look", "stage", "checks"))
INNER = (stage.SCREEN[0] + 4, stage.SCREEN[1] + 4, stage.SCREEN[2] - 4, stage.SCREEN[3] - 4)


def load(name):
    return json.loads((FOLDER / "episodes" / name / "script.json").read_text(encoding="utf-8"))


SETS = {"en": load("2026-12-22-man-united"), "zh": load("2026-12-22-man-united-zh")}


def small(*moods, language="en", text="", **line):
    """A script with one segment of one line for each mood."""
    text = text or ("Hello there couch people. " * 3 if language == "en" else "大家好，沙发上的朋友们。" * 3)
    return {"title": "T", "lang": language, "logline": "L", "end_card": ["Will you?"], "segments": [
        {"name": f"Part {i}", "hook": f"HOOK {i}", "card": {"type": "stat", "big": str(i), "label": "L"}, "lines": [{"text": text, "mood": mood, "beat": "audience laughs"} | line]}
        for i, mood in enumerate(moods or ("happy",), 1)]}


def picture(paint, *args) -> Image.Image:
    img = Image.new("RGB", (stage.W, stage.H), look.CREAM)
    paint(img, *args)
    return img


def difference(a, b):
    return ImageChops.difference(a, b).getbbox()


@pytest.fixture
def host(monkeypatch):
    """How Max was drawn, instead of drawing him."""
    calls, names = [], ("x", "y", "mood", "talking", "free", "mic", "walk", "blink")
    monkeypatch.setattr(look, "draw_max", lambda img, *how: calls.append(dict(zip(names, how))))
    return calls


# ---------------------------------------------------------------- letters

def test_letters_the_chinese_font_lacks_are_drawn_plain():
    assert look.drawable({"a": ["Šeško • 曼联", 2], "b": "B费"}, "zh") == {"a": ["Sesko · 曼联", 2], "b": "B费"}
    assert look.drawable("Šeško • 曼联", "en") == "Šeško • 曼联"


@pytest.mark.parametrize("language", ["en", "zh"])
def test_the_lists_bullet_is_one_the_font_has(language):
    empty = look.font(40, language).getmask("\uffff").getbbox(), bytes(look.font(40, language).getmask("\uffff"))
    bullet = look.WORDS[language]["bullet"].strip()
    assert (look.font(40, language).getmask(bullet).getbbox(), bytes(look.font(40, language).getmask(bullet))) != empty


@pytest.mark.parametrize("text", ["one two three four five six", "曼联输球了，圣诞节垫底，球迷很难过。"])
def test_wrapped_lines_keep_every_letter_and_stay_in_the_width(text):
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    measure = lambda words: draw.textlength(words, font=look.font(20, "zh"))
    lines = look.wrap(measure, text, 150)
    assert len(lines) > 1 and "".join(lines).replace(" ", "") == text.replace(" ", "") and all(measure(line) <= 150 for line in lines)
    assert look.wrap(measure, "", 150) == []


# ---------------------------------------------------------------- Max

def test_every_mood_has_its_own_pose():
    assert set(look.POSES) == set(scripts.MOODS) and len(set(look.POSES.values())) == len(look.POSES)


@pytest.mark.parametrize("mood", sorted(scripts.MOODS))
def test_max_draws_whole_and_moves(mood):
    def at(**more):
        return picture(lambda img: look.draw_max(img, *stage.SPOT, mood, **more))
    still = at()
    left, top, right, bottom = difference(still, picture(lambda img: None))
    assert left > 100 and top > 120 and right < stage.AROUND[0] and bottom < stage.CAPTIONS[1] + 5   # clear of the hook, the card and the captions
    assert difference(still, at(blink=True)) and difference(still, at(walk=1.5)) and difference(still, at(mic=look.MIC_REST))
    moved = difference(still, at(talking=True))   # in every mood the mouth opens and shuts with the voice, and nothing else changes
    x, y = stage.SPOT
    assert moved and x - 60 < moved[0] and moved[2] < x + 60 and y < moved[1] and moved[3] < y + look.HEAD


def test_the_host_sheet_has_four_moods_in_the_language_of_the_last_show():
    sheets = {}
    for language in ("en", "zh"):
        stage.Show(small(language=language))
        sheets[language] = stage.host_sheet()
        quarters = [sheets[language].crop((x, 0, x + 380, 540)) for x in (30, 420, 810, 1200)]
        assert all(difference(a, b) for i, a in enumerate(quarters) for b in quarters[:i])
    assert difference(sheets["en"], sheets["zh"])[1] >= 540   # only the words below him


# ---------------------------------------------------------------- the card and the hook

def widest(kind, language):
    """A card with every text at its limit, in capitals or in Chinese characters, which count as two."""
    words = "MANCHESTER UNITED LOST AGAIN AT HOME AND CRIED UNTIL THE FOOD CAME AND THE GAME WAS OVER"

    def longest(spec):
        if isinstance(spec, dict):
            return {key.rstrip("?"): longest(inner) for key, inner in spec.items()}
        if spec is int:
            return 188
        if isinstance(spec, tuple):
            return [longest(spec[2])] * spec[1]
        return words[:spec].strip() if language == "en" else "曼" * (spec // 2)
    return {"type": kind} | longest(checks.CARDS[kind]) | ({"big": "WWWWWWWW"} if kind == "stat" and language == "en" else {})


@pytest.mark.parametrize("language", ["en", "zh"])
@pytest.mark.parametrize("kind", sorted(checks.CARDS))
def test_the_longest_texts_stay_on_the_card(kind, language, monkeypatch):
    card, texts = widest(kind, language), []
    real = ImageDraw.ImageDraw.text

    def text(self, at, words, *args, **more):
        if words.strip():
            texts.append((words, self.textbbox(at, words, font=more["font"])))
        return real(self, at, words, *args, **more)
    monkeypatch.setattr(ImageDraw.ImageDraw, "text", text)
    picture(stage.draw_card, card, language)
    left, top, right, bottom = INNER
    assert texts and [(words, box) for words, box in texts if box[0] < left or box[1] < top or box[2] > right or box[3] > bottom] == []
    whole = "".join(words for words, _ in texts).replace(" ", "")
    for value in [card.get(key, "") for key in ("title", "subtitle", "label", "big", "note")] + card.get("items", []) + ([card["away"]["name"], str(card["home"]["score"])] if kind == "score" else []):   # nothing is cut
        assert value.replace(" ", "").upper() in whole.upper(), value


def test_the_winner_of_a_score_is_marked():
    def card(away, home):
        return picture(stage.draw_card, {"type": "score", "away": {"name": "A", "score": away}, "home": {"name": "B", "score": home}}, "en")
    x, first, second = stage.SCREEN[0] + 40, stage.SCREEN[1] + 120, stage.SCREEN[1] + 220
    assert [card(2, 3).getpixel((x, y)) for y in (first, second)] == [look.SLATE, look.TEAL] and [card(1, 1).getpixel((x, y)) for y in (first, second)] == [look.SLATE, look.SLATE]


@pytest.mark.parametrize("text, language", [("H", "en"), ("W" * checks.HOOK, "en"), ("曼" * (checks.HOOK // 2), "zh")])
def test_the_hook_is_one_line_inside_the_frame(text, language):
    img = picture(stage.hook_band, text, language)
    left, top, right, bottom = difference(img, picture(lambda img: None))
    assert 0 < left and right < stage.W and top >= 15 and bottom < stage.AROUND[1] + 10 and any(colour == look.YELLOW for _, colour in img.getcolors(1 << 20))


# ---------------------------------------------------------------- the show

@pytest.mark.parametrize("language", ["en", "zh"])
def test_the_times_are_the_scripts_with_the_walk_on_and_the_end_card(language):
    show, plain = stage.Show(SETS[language]), timing.timeline(SETS[language])
    assert [row["start"] for row in show.rows] == pytest.approx([row["start"] + timing.LEAD for row in plain])
    assert show.end == pytest.approx(plain[-1]["start"] + plain[-1]["seconds"] + timing.LEAD) and show.duration == pytest.approx(show.end + timing.WALK_OFF + timing.END_CARD)
    assert [show.frame(t).size for t in (0, 10, show.end + 0.5, show.duration)] == [(1280, 720)] * 4


def test_a_script_is_not_changed():
    script = small(language="zh", text="Šeško 进球了")
    before = copy.deepcopy(script)
    assert "".join(stage.Show(script).rows[0]["words"]) == "Sesko 进球了" and script == before


def test_he_walks_on_stands_and_walks_off(host):
    show = stage.Show(small())
    for t in (0.0, 0.2, show.rows[0]["start"] + 0.2, show.end + 0.1, show.end + 1.5):
        show.frame(t)
    assert [how["walk"] > 0 for how in host] == [False, True, False, True, True] and host[0]["x"] < -100 and abs(host[2]["x"] - stage.SPOT[0]) <= 6 and host[4]["x"] < 0


def test_his_arm_moves_to_the_next_mood_and_waves_when_excited(host):
    show = stage.Show(small("happy", "shock", "excited"))
    second, third = show.rows[1]["start"], show.rows[2]["start"]
    for t in (second, second + 0.15, second + 0.4, third + 0.5, third + 0.7):
        show.frame(t)
    heights = [how["free"][1][1] for how in host]
    assert heights[0] == look.POSES["happy"][1][1] > heights[1] > heights[2] == look.POSES["shock"][1][1] and host[3]["free"] != host[4]["free"]


def test_he_talks_with_the_voice_and_is_quiet_after_the_line(host):
    show = stage.Show(small())
    row = show.rows[0]
    show.frame(row["start"] + row["speech"] + 0.5)
    assert host[0]["talking"] is False and host[0]["mic"] == look.MIC_REST
    for n in range(24):
        show.frame(row["start"] + n / 24)
    assert {how["talking"] for how in host[1:]} == {True, False} and host[1]["mic"] == look.MIC_TALK   # without a recording it opens and shuts
    host.clear()
    show.mouth = [False] * 40 + [True]
    for n in (39, 40, 41):   # past the end of the list he is quiet
        show.frame((n + 0.5) / timing.FPS)
    assert [how["talking"] for how in host] == [False, True, False]


def test_he_blinks_now_and_then(host):
    show = stage.Show(small())
    for n in range(int(5 * timing.FPS)):
        show.frame(n / timing.FPS)
    assert 0 < sum(how["blink"] for how in host) < len(host) / 10


def test_the_hook_comes_first_then_the_shows_name(host, monkeypatch):
    show, plates = stage.Show(small("happy", "excited")), []
    monkeypatch.setattr(stage.Show, "_plate", lambda self, d: plates.append(1))
    for segment in show.segments:
        plates.clear()
        early, late = show.frame(segment["start"] + 1.0), show.frame(segment["start"] + stage.HOOK_SECONDS + 0.1)
        assert plates == [1] and early.getpixel((stage.W // 2 - 70, 30)) == look.YELLOW != late.getpixel((stage.W // 2 - 70, 30))


def test_the_card_slides_in(host):
    show = stage.Show(small())
    start, region = show.segments[0]["start"], (700, 140, 1180, 470)
    left_edge = lambda t: difference(show.frame(t).crop(region), stage._club().crop(region))
    assert left_edge(start) is None and left_edge(start + 0.2)[0] > left_edge(start + 0.6)[0] == 0


def test_two_segments_of_one_name_have_their_own_card():
    script = small("happy", "excited")
    script["segments"][1]["name"] = script["segments"][0]["name"]
    show = stage.Show(script)
    assert show.segments[0]["start"] == show.rows[0]["start"] < show.segments[1]["start"] == show.rows[1]["start"]


@pytest.mark.parametrize("language", ["en", "zh"])
def test_every_word_is_on_a_page_of_two_lines_and_lights_up_in_order(language):
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    for row in stage.Show(SETS[language]).rows:
        spans = [line for page in row["pages"] for line in page]
        assert spans[0][0] == 0 and spans[-1][1] == len(row["words"]) and all(a[1] == b[0] for a, b in zip(spans, spans[1:])) and all(len(page) <= 2 for page in row["pages"])
        assert all(draw.textlength(look.join(row["words"][a:b], row["chinese"]), font=look.font(stage.CAPTION_SIZE, language)) <= stage.CAPTION_WIDTH for a, b in spans)
        assert row["times"] == sorted(row["times"]) and row["times"][0] >= row["start"] and row["times"][-1] <= row["start"] + row["speech"] + 1e-6


def test_the_recorded_parts_time_the_words():
    row = stage.Show(small(text="one two three four", speech=5.0, parts=[{"words": 2, "start": 0.5, "end": 1.0}, {"words": 1, "start": 3.0, "end": 5.0}])).rows[0]
    assert [round(at - row["start"], 2) for at in row["times"]] == [0.5, 0.75, 3.0, 5.0]   # a word the parts leave out still shows


def captioned(show, t, colour):
    return sum(n for n, found in show.frame(t).crop(stage.CAPTIONS).getcolors(1 << 20) if found == colour)


@pytest.mark.parametrize("language", ["en", "zh"])
def test_captions_turn_yellow_then_the_sound_shows(host, language):
    show = stage.Show(small(language=language))
    row = show.rows[0]
    yellow = [captioned(show, row["start"] + row["speech"] * part, look.YELLOW) for part in (0.1, 0.5, 0.99)]
    assert yellow[0] < yellow[1] < yellow[2] and captioned(show, row["start"] + 0.01, look.CREAM) > 100
    assert captioned(show, row["start"] + row["speech"] + 0.3, (210, 210, 220)) > 50 and captioned(show, row["start"] + row["speech"] + 0.3, look.CREAM) == 0
    silent = stage.Show(small(language=language, beat=""))
    assert captioned(silent, row["start"] + row["speech"] + 0.3, (210, 210, 220)) == 0


@pytest.mark.parametrize("language", ["en", "zh"])
def test_a_long_line_is_shown_page_by_page(language, monkeypatch):
    show = stage.Show(small(language=language, text="one two three four five six " * 12 if language == "en" else "大家好，沙发上的朋友们。" * 12))
    row, drawn, real = show.rows[0], [], ImageDraw.ImageDraw.text
    assert len(row["pages"]) > 1
    monkeypatch.setattr(ImageDraw.ImageDraw, "text", lambda self, at, words, **more: drawn.append((words.strip(), more["fill"])) or real(self, at, words, **more))
    for (first, last) in ((page[0][0], page[-1][1]) for page in row["pages"]):   # as the page's last word is said, all of that page and only that page is there
        drawn.clear()
        show._caption(Image.new("RGB", (stage.W, stage.H), look.CREAM), row, row["times"][last - 1])
        assert [words for words, _ in drawn] == [words.strip() for words in row["words"][first:last]] and {fill for _, fill in drawn} == {look.YELLOW}


def test_the_words_stand_on_a_dark_band():
    img = Image.new("RGB", (stage.W, stage.H), look.CREAM)
    show = stage.Show(small())
    show._caption(img, show.rows[0], show.rows[0]["start"])
    assert sum(img.getpixel((stage.CAPTIONS[0] + 3, stage.CAPTIONS[1] + 3))) < sum(look.CREAM) / 2


def test_the_audience_moves_when_it_laughs(host):
    laughing, quiet = stage.Show(small()), stage.Show(small(beat="rimshot"))
    t = laughing.rows[0]["start"] + laughing.rows[0]["speech"] + 0.6
    crowd = (0, 480, 1280, 608)
    assert difference(laughing.frame(t).crop(crowd), quiet.frame(t).crop(crowd)) and not difference(quiet.frame(t).crop(crowd), quiet.frame(t + 0.1).crop(crowd))


@pytest.mark.parametrize("language", ["en", "zh"])
def test_the_end_card_shows_the_shows_name_and_the_question(language):
    script = small(language=language)
    show, last = stage.Show(script), stage.Show(script).duration - 0.1
    other = stage.Show(script | {"end_card": ["Something else entirely?"]})
    changed = difference(show.frame(last), other.frame(last))
    assert changed[1] > 330 and any(colour == look.YELLOW for _, colour in show.frame(last).crop((0, 190, 1280, 330)).getcolors(1 << 20))


def test_there_is_a_still_for_each_segment():
    show = stage.Show(small("happy", "deadpan"))
    stills = show.stills()
    assert [img.size for img in stills] == [(1280, 720)] * 2 and difference(*stills) and difference(stills[0], show.frame(show.segments[0]["start"] + 1.2)) is None
    assert stage.Show({"segments": [], "end_card": []}).stills() == []


# ---------------------------------------------------------------- the cover

def test_a_card_gives_the_cover_its_number():
    score = {"type": "score", "away": {"name": "A", "score": 0}, "home": {"name": "B", "score": 2}}
    assert [stage.cover_number(card) for card in ({"type": "stat", "big": "1 in 9", "label": "L"}, score, {"type": "title", "title": "T"}, {"type": "list", "title": "T", "items": ["a"]})] == ["1 in 9", "2–0", "", ""]


def test_the_cover_has_the_first_segments_words_and_the_liveliest_face(monkeypatch):
    drawn, real = [], stage.draw_cover
    monkeypatch.setattr(stage, "draw_cover", lambda *how: (drawn.append(how), real(*how))[1])
    script = small("deadpan")
    script["segments"][0]["lines"] += [{"text": "Oh.", "mood": "happy"}, {"text": "No!", "mood": "shock"}]
    picture = stage.Show(script).cover()
    assert picture.size == (stage.W, stage.H) and picture.mode == "RGB" and drawn == [("1", "HOOK 1", "shock", "en")]
    stage.Show(small("deadpan", language="zh")).cover()
    assert drawn[1] == ("1", "HOOK 1", "deadpan", "zh")


@pytest.mark.parametrize("language", ["en", "zh"])
@pytest.mark.parametrize("number", ["", "2–0", "W" * checks.BIG])
def test_the_covers_words_stay_clear_of_the_corner_and_of_max(language, number):
    left, top, right, bottom = stage.PITCH
    hook = "十个人的球队赢了切尔西三分到手" if language == "zh" else "TEN MEN BEAT ELEVEN AT CHELSEA NOW"
    empty, full = (stage.draw_cover(*words, "happy", language) for words in (("", "."), (number, hook)))
    box = difference(empty, full)
    assert box[0] >= left - 12 and box[1] >= top - 12 and box[2] <= right + 12 and box[3] <= bottom + 12


def test_max_is_the_same_only_larger_on_a_cover():
    one, two = Image.new("RGB", (400, 400), look.CREAM), Image.new("RGB", (800, 800), look.CREAM)
    look.draw_max(one, 200, 150)
    look.draw_max(two, 200, 150, zoom=2)
    small_box, large_box = difference(one, Image.new("RGB", one.size, look.CREAM)), difference(two, Image.new("RGB", two.size, look.CREAM))
    assert all(abs(2 * a - b) <= 4 for a, b in zip(small_box, large_box))

# ---------------------------------------------------------------- the Short

@pytest.fixture(scope="module")
def upright():
    """The stage of a Short with two parts of a finished set, the third first."""
    script = SETS["en"] | {"short": [{"part": 3, "from": 1, "to": 2}, {"part": 5, "from": 1, "to": 2}]}
    return stage.Short(short.cut(SHOW, script))


def test_a_short_is_upright_and_short_enough(upright):
    assert SHOW.short == 45 and upright.frame(0).size == (1080, 1920) and upright.duration <= 45
    assert [segment["name"] for segment in upright.script["segments"]] == [SETS["en"]["segments"][n]["name"] for n in (2, 4)]


@pytest.mark.parametrize("kind", sorted(checks.CARDS))
def test_a_shorts_card_is_the_shows_own_only_larger(upright, kind):
    card = widest(kind, "en")
    edges = (stage.SCREEN[0] - 10, stage.SCREEN[1] - 10, stage.SCREEN[2] + 10, stage.SCREEN[3] + 10)
    wide, large = picture(stage.draw_card, card, "en").crop(edges), upright.card(card)
    assert large.width == pytest.approx(2.5 * wide.width, abs=2) and large.height > tall.CARD[1] - tall.CARD[0]   # it is made smaller, so it stays sharp
    soft = [img.filter(ImageFilter.GaussianBlur(5)) for img in (wide, large.convert("RGB").resize(wide.size, Image.Resampling.BOX))]   # not letter by letter: small ones are spaced by whole pixels
    assert ImageStat.Stat(ImageChops.difference(*soft).convert("L")).mean[0] < 4 and large.width * (tall.CARD[1] - tall.CARD[0]) / large.height < tall.W - 200


@pytest.mark.parametrize("mood", sorted(scripts.MOODS))
def test_he_stands_large_and_leaves_the_card_free(upright, mood):
    row, empty = {"start": 0.0, "line": {"mood": mood}}, Image.new("RGB", (tall.W, tall.H), look.CREAM)
    for t in (0.5, 1.2, 5.76, 6.4):   # his head goes up and down while he speaks
        img = empty.copy()
        upright.host(img, t, row, None, True, True)
        head = (330, 0, 750, tall.H)   # between his hands, which may be higher
        top = difference(img.crop(head), empty.crop(head))[1]
        assert tall.CARD[1] - 8 < top < tall.CARD[1] + 80


def test_the_first_picture_of_a_short_has_open_eyes(upright, monkeypatch):
    seen, real = [], stage._large_max
    monkeypatch.setattr(stage, "_large_max", lambda *how, **more: (seen.append(how[-1]), real(*how, **more))[1])
    row = {"start": 0.0, "line": {"mood": "happy"}}
    for t in (0.0, 2.75):
        upright.host(Image.new("RGB", (tall.W, tall.H)), t, row, None, True, True)
    assert seen == [False, True]


def test_a_shorts_mouth_follows_the_voice(upright, monkeypatch):
    t, box = upright.rows[0]["start"] + 1.0, (0, tall.CARD[1] + 80, tall.W, tall.CAPTIONS[0])
    monkeypatch.setattr(upright, "mouth", [True] * 2000)
    spoken = upright.frame(t).crop(box)
    monkeypatch.setattr(upright, "mouth", [False] * 2000)
    assert difference(spoken, upright.frame(t).crop(box))
