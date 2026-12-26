"""Safe Mode's pictures: Norbert, his stage, the card, the hook, and the show frame by frame."""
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


def widest(kind: str, letter: str = "W") -> dict:
    """A card of this type with every text at its limit."""
    def longest(spec):
        if isinstance(spec, dict):
            return {key.rstrip("?"): longest(inner) for key, inner in spec.items()}
        return [letter * spec[2]] * spec[1] if isinstance(spec, tuple) else letter * spec
    return {"type": kind} | longest(checks.CARDS[kind])


def blank(value):
    """The same card with every text empty."""
    if isinstance(value, dict):
        return {key: item if key == "type" else blank(item) for key, item in value.items()}
    return [blank(item) for item in value] if isinstance(value, list) else " "


def drawn(paint, *args) -> Image.Image:
    img = Image.new("RGB", (stage.W, stage.H), look.CREAM)
    paint(img, *args)
    return img


def difference(a: Image.Image, b: Image.Image):
    return ImageChops.difference(a, b).getbbox()


def test_drawable_drops_missing_glyphs():
    assert look.drawable("Safe Mode 😀 中文 ok") == "Safe Mode ok"
    assert look.drawable("ＣＰＵ\nand a café…") == "CPU and a café…"
    assert look.drawable({"a": ["one 🎉", 2, None]}) == {"a": ["one", 2, None]}


def test_font_fit_reduces_size():
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    assert look.fit(draw, "W", 200, 32).size == 32
    smaller = look.fit(draw, "W" * 10, 200, 32)
    assert 14 < smaller.size < 32 and draw.textlength("W" * 10, font=smaller) <= 200
    assert look.fit(draw, "W" * 200, 200, 32).size == 14   # it never gets too small to read


@pytest.mark.parametrize("text", ["one two three four five six", "W" * 60, "a " + "W" * 30 + " b"])
def test_wrapped_lines_keep_every_letter_and_stay_in_the_width(text):
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    lines = look.wrap(lambda words: draw.textlength(words, font=look.font(20)), text, 150)
    assert "".join(lines).replace(" ", "") == text.replace(" ", "")
    assert all(draw.textlength(line, font=look.font(20)) <= 150 for line in lines)


def test_every_mood_has_its_own_pose():
    assert set(look.POSES) == set(scripts.MOODS)
    assert len(set(look.POSES.values())) == len(look.POSES)


@pytest.mark.parametrize("mood", sorted(scripts.MOODS))
def test_norbert_draws_inside_the_frame(mood):
    def at(**more):
        return drawn(lambda img: look.norbert(img, 430, 262, mood, **more))
    still = at()
    assert any(colour == look.VEST for _, colour in still.getcolors(1 << 20))
    left, top, right, bottom = difference(still, Image.new("RGB", still.size, look.CREAM))
    box = look.BOX   # nothing of him is cut off at the edge of his own picture
    assert left > 430 + box[0] and top > 262 + box[1] and right < 430 + box[2] and bottom < 262 + box[3]
    assert difference(still, at(talking=True)) and difference(still, at(blink=True)) and difference(still, at(walk=1.5))
    assert difference(still, at(mic=look.MIC_REST))


def test_background_has_size_sign_and_audience():
    img = stage.background()
    assert img.size == (1280, 720) and stage.SIGN == "Comedy night (booked as maintenance window)"
    crowd = img.crop((0, 600, 1280, 720))
    assert sum(n for n, colour in crowd.getcolors(1 << 20) if colour == stage.DARK) > 10_000
    assert difference(img, stage.background(laughing=1.0, t=0.1))   # they shake when they laugh


def test_rack_lights_take_the_state_they_are_given():
    x, y, _ = stage._lamps()[0]
    assert [stage.background(state).getpixel((x + 4, y + 4)) for state in ("on", "off", "red")] == [stage.AMBER, stage.OFF, stage.RED]


@pytest.mark.parametrize("kind", sorted(checks.CARDS))
@pytest.mark.parametrize("letter", ["W", "W ", "g"])
def test_card_at_limits_keeps_ink_inside_frame(kind, letter, monkeypatch):
    card = widest(kind)
    if letter != "W":   # the same length in short words, and in letters that hang below the line
        text = (letter * 80)[:80]
        card = {key: ([text[:len(item)] for item in value] if isinstance(value, list) else
                      {name: text[:len(side)] for name, side in value.items()} if isinstance(value, dict) else
                      value if key == "type" else text[:len(value)]) for key, value in card.items()}
    whole, real = [], look.fit_lines

    def lines(draw, text, *args, **more):
        out = real(draw, text, *args, **more)
        whole.append((text, "".join(out[1])))
        return out
    monkeypatch.setattr(look, "fit_lines", lines)
    img = drawn(stage.card, card)
    assert all(text.replace(" ", "") == shown.replace(" ", "") for text, shown in whole) and whole   # no text is cut

    # the card without its texts, with the title bar and the button as large, differs only inside the window's own frame
    left, top, right, bottom = stage.WINDOW
    outside = [(0, 0, 1280, top + 3), (0, bottom - 2, 1280, 720), (0, 0, left + 3, 720), (right - 2, 0, 1280, 720)]
    empty = drawn(stage.card, blank(card))
    assert difference(img, empty) and not [part for part in outside if difference(img.crop(part), empty.crop(part))]


def test_versus_sides_stay_off_the_line_between_them():
    img = drawn(stage.card, widest("versus"))
    middle = (stage.WINDOW[0] + stage.WINDOW[2]) // 2
    column = {img.getpixel((x, y)) for x in (middle - 5, middle + 5) for y in range(300, 390)}
    assert column == {stage.PAPER}


def test_card_shows_its_own_texts_and_button():
    card = {"type": "stat", "title": "Strava", "big": "$80", "label": "a year", "button": "Oh no"}
    assert difference(drawn(stage.card, card), drawn(stage.card, card | {"big": "$90"}))
    assert difference(drawn(stage.card, card), drawn(stage.card, {key: value for key, value in card.items() if key != "button"}))


@pytest.mark.parametrize("text", ["A hook", "W" * checks.HOOK, "WWWW " * 8])
def test_hook_band_draws_amber_strip(text):
    img = drawn(stage.hook_band, text)
    assert any(colour == look.AMBER for _, colour in img.crop((0, 0, 1280, 120)).getcolors(1 << 20))
    left, top, right, bottom = stage.BAND
    changed = difference(img, drawn(stage.hook_band, " "))
    assert changed[0] >= 262 and changed[2] <= right - 20 and top + 4 <= changed[1] and changed[3] <= bottom - 3


def test_story_band_draws_cream_strip_amber_block_and_text(monkeypatch):
    texts, sizes, write, face = [], [], ImageDraw.ImageDraw.text, look.font
    monkeypatch.setattr(ImageDraw.ImageDraw, "text", lambda d, xy, text, *args, **more: (texts.append((xy, text, more["font"].size, more["fill"])), write(d, xy, text, *args, **more))[1])
    for place in (stage, look):
        monkeypatch.setattr(place, "font", lambda size, bold=True: (sizes.append((size, bold)), face(size, bold))[1])
    img = drawn(stage.story_band, "Ars Technica", "Strava asks $80.")
    left, top, right, _ = stage.STORY_BAND
    assert img.getpixel((left + 10, top + 40)) == look.AMBER and img.getpixel((left + 300, top + 10)) == look.CREAM and img.getpixel((left + 300, top + 2)) == look.INK
    (title, source, sentence) = texts
    assert title[1:] == ("The story", 22, look.INK) and source[1:] == ("Ars Technica", 16, look.INK) and title[0][1] < source[0][1] and title[0][0] == source[0][0] == left + 75
    assert sentence[1:] == ("Strava asks $80.", 25, look.INK) and sentence[0][0] == left + 170
    assert (22, True) in sizes and (16, False) in sizes and (25, True) in sizes


ORDINARY = ("Strava users in Mumbai can share their yearly recap without paying the eighty dollar fee. " * 2)[:120]


@pytest.mark.parametrize("sentence", ["W" * 120, "WWWW " * 24, ORDINARY])
def test_120_letter_sentences_stay_inside_the_story_strip(sentence, monkeypatch):
    assert len(sentence) == checks.BANNER
    seen, real = [], look.fit_lines
    monkeypatch.setattr(look, "fit_lines", lambda *args, **more: (seen.append((args, more, real(*args, **more))), seen[-1][2])[1])
    img, empty = drawn(stage.story_band, "Ars Technica", sentence), drawn(stage.story_band, "Ars Technica", " ")
    (_, text, width, height, start), more, (face, lines, step) = seen[0]
    left, top, right, bottom = stage.STORY_BAND
    assert (text, height, start, more) == (sentence, 70, 25, {"bold": True}) and left + 170 + width == right - 20
    assert "".join(lines).replace(" ", "") == sentence.replace(" ", "")   # no text is cut
    assert all(face.getlength(line) <= width for line in lines) and step * len(lines) <= 70
    changed = difference(img, empty)   # and so is the ink
    assert left + 160 < changed[0] and changed[2] <= right - 10 and top + 4 <= changed[1] and changed[3] <= bottom - 3


@pytest.mark.parametrize("source", checks.SOURCES)
def test_the_source_stays_in_the_amber(source):
    changed = difference(drawn(stage.story_band, source, "A story."), drawn(stage.story_band, " ", "A story."))
    left, top, _, bottom = stage.STORY_BAND
    assert left + 6 <= changed[0] and changed[2] <= left + 144 and top + 40 < changed[1] and changed[3] <= bottom - 4


def test_host_sheet_shows_every_mood():
    sheet = stage.host_sheet()
    assert sheet.size == (1280, 520)
    quarters = [sheet.crop((x, 0, x + 312, 480)) for x in (14, 326, 638, 950)]
    assert all(difference(a, b) for i, a in enumerate(quarters) for b in quarters[:i])


# ---------------------------------------------------------------- the show

PILOT = json.loads((FOLDER / "episodes" / "2026-12-22-pilot" / "script.json").read_text(encoding="utf-8"))


def small(*moods: str, beat: str = "audience laughs") -> dict:
    """A script with one segment of one line for each mood."""
    return {"title": "T", "logline": "L", "end_card": ["Would you?"], "segments": [
        {"name": f"Part {i}", "hook": f"Hook {i}", "card": {"type": "stat", "title": "T", "big": str(i), "label": "L", "button": "B"},
         "lines": [{"text": "Hello there users. " * 3, "mood": mood} | ({"beat": beat} if beat else {})]} for i, mood in enumerate(moods or ("happy",), 1)]}


@pytest.fixture
def host(monkeypatch) -> list[dict]:
    """How Norbert was drawn, instead of drawing him."""
    calls = []
    monkeypatch.setattr(look, "norbert", lambda img, **how: calls.append(how))
    return calls


def test_frame_size_and_fps():
    show = stage.Show(small())
    assert timing.FPS == 24
    assert [show.frame(t).size for t in (0, show.rows[0]["start"] + 1, show.end + 0.5, show.duration)] == [(1280, 720)] * 4


def test_the_show_starts_after_the_walk_on_and_ends_after_the_end_card():
    show, plain = stage.Show(PILOT), timing.timeline(PILOT)
    assert [row["start"] for row in show.rows] == pytest.approx([row["start"] + 1.4 for row in plain])
    assert [row["speech"] for row in show.rows] == pytest.approx([timing.speech_seconds(row["line"]) for row in plain])
    assert show.end == pytest.approx(plain[-1]["start"] + plain[-1]["seconds"] + 1.4) and show.duration == pytest.approx(show.end + 1.6 + 3.0)


@pytest.mark.parametrize("mood", sorted(scripts.MOODS))
def test_norbert_position_mood_and_free_pose(host, mood):
    show = stage.Show(small(mood))
    show.frame(show.rows[0]["start"] + show.rows[0]["speech"] + 0.2)
    assert host[0]["mood"] == mood and host[0]["free"] == look.POSES[mood] and host[0]["mic"] == look.MIC_REST
    for t in range(20):   # he sways and nods while he talks, and stays on his spot
        show.frame(show.rows[0]["start"] + t / 10)
    assert all(abs(how["cx"] - 430) <= 6 and abs(how["cy"] - 262) <= 4 for how in host)


def test_his_arm_moves_to_the_next_mood(host):
    show = stage.Show(small("happy", "shock"))
    start = show.rows[1]["start"]
    for t in (start, start + 0.15, start + 0.4):
        show.frame(t)
    first, half, last = (how["free"][1][1] for how in host)
    assert first == look.POSES["happy"][1][1] > half > last == look.POSES["shock"][1][1]


def test_walk_on_standing_and_walk_off(host):
    show = stage.Show(small())
    for t in (0.0, 0.2, show.rows[0]["start"] + 0.2, show.end + 0.1, show.end + 1.5):
        show.frame(t)
    assert [how["walk"] > 0 for how in host] == [True, True, False, True, True]
    assert host[0]["cx"] < -100 and host[2]["walk"] == 0.0 and host[4]["cx"] < 0   # in from the left, and out again


def test_blinks_true_and_false(host):
    show = stage.Show(small())
    for n in range(int(5 * timing.FPS)):
        show.frame(n / timing.FPS)
    assert 0 < sum(how["blink"] for how in host) < len(host) / 5


def test_talking_during_speech_and_beat(host):
    show = stage.Show(small())
    row = show.rows[0]
    show.frame(row["start"] + 0.1)
    show.frame(row["start"] + row["speech"] + 0.5)
    assert [how["talking"] for how in host] == [True, False]
    host.clear()
    for n in range(24):
        show.frame(row["start"] + n / 24)
    assert {how["talking"] for how in host} == {True, False}   # the mouth opens and shuts


def test_a_recorded_voice_moves_the_mouth(host):
    show = stage.Show(small())
    show.mouth = [False] * 40 + [True]
    for n in (39, 40, 41):   # past the end of the list he is quiet
        show.frame((n + 0.5) / timing.FPS)
    assert [how["talking"] for how in host] == [False, True, False]


def test_hook_band_then_safe_mode_plate(monkeypatch):
    seen = []
    monkeypatch.setattr(stage, "hook_band", lambda img, text: seen.append(text))
    monkeypatch.setattr(stage, "_plate", lambda img: seen.append("plate"))
    show = stage.Show(small("happy", "excited"))
    for start in (show.segments[0]["start"], show.segments[1]["start"]):
        show.frame(start + 1.0)
        show.frame(start + 3.0)
    assert seen == ["Hook 1", "plate", "Hook 2", "plate"]


def tops(monkeypatch) -> list:
    """What is drawn at the top of the screen, in order: ("hook", its text), (the source, the sentence) or "plate"."""
    seen = []
    monkeypatch.setattr(stage, "hook_band", lambda img, text: seen.append(("hook", text)))
    monkeypatch.setattr(stage, "story_band", lambda img, source, sentence: seen.append((source, sentence)))
    monkeypatch.setattr(stage, "_plate", lambda img: seen.append("plate"))
    return seen


def test_frame_draws_story_band_after_hook_in_every_segment(monkeypatch):
    seen, script, story = tops(monkeypatch), small("happy", "excited"), ("Ars Technica", "Strava now costs $80 a year.")
    show = stage.Show(script | {"logline": ": ".join(story)})
    show.frame(0.5)   # walking on: nothing is at the top yet
    for segment in show.segments:
        show.frame(segment["start"] + 1.0)
        show.frame(segment["start"] + 3.0)
    assert seen == [("hook", "Hook 1"), story, ("hook", "Hook 2"), story]
    assert len(show.stills()) == 2 and "plate" not in seen


@pytest.mark.parametrize("logline", ["A long old logline that names Norbert and has no source.", None])
def test_old_or_missing_logline_draws_the_plate(logline, monkeypatch):
    seen, script = tops(monkeypatch), small("happy")
    script["logline"] = logline
    if logline is None:
        del script["logline"]
    show = stage.Show(script)
    show.frame(show.segments[0]["start"] + 3.0)
    assert seen == ["plate"]


def test_pilot_draws_the_story_band_after_the_hook(monkeypatch):
    pilot = json.loads((Path(__file__).parents[1] / "episodes/2026-12-22-pilot/script.json").read_text(encoding="utf-8"))
    seen, show = tops(monkeypatch), stage.Show(pilot)
    show.frame(show.segments[0]["start"] + 3.0)
    assert seen == [("Ars Technica", "Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.")]


def test_card_slides_in(monkeypatch):
    cards, real = [], stage.card
    monkeypatch.setattr(stage, "card", lambda img, card: (cards.append(card), real(img, card)))
    monkeypatch.setattr(look, "norbert", lambda img, **how: None)
    script = small()
    show = stage.Show(script)
    assert cards == [script["segments"][0]["card"]]
    region = (700, 200, 1120, 500)

    def left_edge(t):
        return difference(show.frame(t).crop(region), stage.background("", t).crop(region))
    start = show.segments[0]["start"]
    first, later, settled = (left_edge(start + after) for after in (0.01, 0.2, 0.7))
    assert first is None and later[0] > settled[0] == 0   # off the picture, coming in, in place


def test_caption_state_lights_words_and_beat():
    show = stage.Show(small())
    row = show.rows[0]
    lines, beat = stage._caption_state(row, row["start"] + 0.05)
    assert not any(said for line in lines for _, said in line) and 0 < len(lines) <= 2 and beat is None and stage.CAPTION_SIZE == 30
    lines, _ = stage._caption_state(row, row["start"] + row["speech"] / 2)
    said = [said for line in lines for _, said in line]
    assert said == sorted(said, reverse=True) and True in said and False in said
    lines, _ = stage._caption_state(row, row["start"] + row["speech"])
    assert lines and all(said for line in lines for _, said in line)
    assert stage._caption_state(row, row["start"] + row["speech"] + 0.5) == ([], "audience laughs")


def test_caption_without_beat_has_no_sound():
    row = stage.Show(small(beat="")).rows[0]
    assert stage._caption_state(row, row["start"] + row["speech"] + 0.2) == ([], None)


def test_every_word_of_the_pilot_is_on_screen_while_it_is_said():
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    room = stage.CAPTIONS[2] - stage.CAPTIONS[0]
    for row in stage.Show(PILOT).rows:
        for i, (start, end) in enumerate(row["times"]):
            lines, _ = stage._caption_state(row, (start + end) / 2)
            shown = [word for line in lines for word in line]
            assert (row["words"][i], False) in shown and len(lines) <= 2
            assert all(draw.textlength(" ".join(word for word, _ in line), font=look.font(30)) < room for line in lines)


def test_recorded_parts_time_the_words():
    script = small()
    line = script["segments"][0]["lines"][0] | {"text": "one two three four", "speech": 5.0,
                                               "parts": [{"words": 2, "start": 0.5, "end": 1.0}, {"words": 2, "start": 3.0, "end": 5.0}]}
    script["segments"][0]["lines"] = [line]
    row = stage.Show(script).rows[0]
    times = [(round(a - row["start"], 2), round(b - row["start"], 2)) for a, b in row["times"]]
    assert times[0][0] == 0.5 and times[1][1] == 1.0 and times[2][0] == 3.0 and times[3][1] == 5.0
    line["parts"] = line["parts"][:1]   # a word the parts leave out still shows
    assert len(stage.Show(script).rows[0]["times"]) == 4


def test_background_is_called_and_audience_is_drawn(monkeypatch):
    calls, real = [], stage.background
    monkeypatch.setattr(stage, "background", lambda *args: (calls.append(args), real(*args))[1])
    img = stage.Show(small()).frame(0)
    assert len(calls) == 1
    assert sum(n for n, colour in img.crop((0, 600, 1280, 720)).getcolors(1 << 20) if colour == stage.DARK) > 10_000


def test_rack_lights_laugh_and_groan(monkeypatch):
    assert [stage._rack_state("audience laughs", t) for t in (0.0, 0.25, 0.5)] == ["on", "off", "on"]
    assert {stage._rack_state(beat, 0.0) for beat in ("groans", "sad trombone", "error chime")} == {"red"}
    assert stage._rack_state("crowd gasps", 0.0) == stage._rack_state("", 0.0) == ""
    calls, real = [], stage.background
    monkeypatch.setattr(stage, "background", lambda *args: (calls.append(args), real(*args))[1])
    for beat in ("audience laughs", "audience groans"):
        show = stage.Show(small(beat=beat))
        row = show.rows[0]
        show.frame(row["start"] + 0.5)
        show.frame(row["start"] + row["speech"] + 0.5)
    (calm, _, still), (blinking, _, shaking), (_, _, _), (red, _, sorry) = calls
    assert calm == "" and still == 0.0 and blinking in ("on", "off") and shaking == 1.0 and red == "red" and sorry == 0.0


def test_the_end_card_shows_the_question():
    show, other = stage.Show(small()), small()
    other["end_card"] = ["Something else?"]
    last = show.duration - 0.1
    assert difference(show.frame(last), stage.Show(other).frame(last))
    assert show.frame(last).getpixel((20, 20)) == look.BLUE


def test_stills_returns_one_image_per_segment_and_empty_list():
    stills = stage.Show(small("happy", "deadpan")).stills()
    assert [img.size for img in stills] == [(1280, 720)] * 2 and difference(*stills)
    assert stage.Show({"segments": []}).stills() == []


def test_a_script_is_not_changed_and_loses_its_emoji_on_screen():
    script = small()
    script["segments"][0]["lines"][0]["text"] = "One 🎉 two 中 three"
    before = copy.deepcopy(script)
    assert stage.Show(script).rows[0]["words"] == ["One", "two", "three"] and script == before


def test_the_cover_has_the_first_segments_words_and_the_liveliest_face(monkeypatch):
    shown, real = [], stage.draw_cover
    monkeypatch.setattr(stage, "draw_cover", lambda *how: (shown.append(how), real(*how))[1])
    script = small("happy", "shock")
    script["segments"][0] |= {"hook": "It costs a lot", "card": {"type": "stat", "title": "T", "big": "$80", "label": "L"}}
    picture = stage.Show(script).cover()
    assert picture.size == (stage.W, stage.H) and picture.mode == "RGB" and shown[0][:2] == ("$80", "It costs a lot")
    script["segments"][0] |= {"card": {"type": "title", "title": "T", "subtitle": "S"}, "lines": [{"text": "a", "mood": mood} for mood in ("happy", "deadpan", "excited")]}
    stage.Show(script).cover()
    assert shown[1] == ("", "It costs a lot", "excited")


@pytest.mark.parametrize("number", ["", "$4,300", "W" * checks.CARDS["stat"]["big"]])
@pytest.mark.parametrize("hook", ["Hundreds of papers looked made up today", "Unbelievable!", "W" * checks.HOOK])
def test_the_covers_words_stay_clear_of_the_corner_and_of_norbert(number, hook):
    left, top, right, bottom = stage.PITCH
    box = difference(stage.draw_cover("", " ", "happy"), stage.draw_cover(number, hook, "happy"))
    assert box[0] >= left - 12 and box[1] >= top - 12 and box[2] <= right + 12 and box[3] <= bottom + 12


def test_no_word_is_broken_on_a_cover(monkeypatch):
    lines, real = [], look.fit_lines
    monkeypatch.setattr(look, "fit_lines", lambda *how, **more: (found := real(*how, **more), lines.append(found[1]))[0])
    stage.draw_cover("$120", "Chopsticks caught it", "happy")
    stage.draw_cover("", "Unbelievable!", "happy")
    assert " ".join(lines[0]) == "Chopsticks caught it" and lines[1] == ["Unbelievable!"]

# ---------------------------------------------------------------- the Short

@pytest.fixture(scope="module")
def upright():
    """The stage of a Short with two parts of a finished set, the third first."""
    script = PILOT | {"short": [{"part": 3, "from": 1, "to": 2}, {"part": 6, "from": 1, "to": 3}]}
    return stage.Short(short.cut(SHOW, script))


def test_a_short_is_upright_and_short_enough(upright):
    assert SHOW.short == 45 and upright.frame(0).size == (1080, 1920) and upright.duration <= 45
    assert [segment["name"] for segment in upright.script["segments"]] == [PILOT["segments"][n]["name"] for n in (2, 5)]


@pytest.mark.parametrize("kind", sorted(checks.CARDS))
def test_a_shorts_card_is_the_shows_own_only_larger(upright, kind):
    card = widest(kind)
    edges = (stage.WINDOW[0] - 2, stage.WINDOW[1] - 2, stage.WINDOW[2] + 2, stage.WINDOW[3] + 2)
    wide, large = drawn(stage.card, card).crop(edges), upright.card(card)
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
    seen, real = [], look.norbert
    monkeypatch.setattr(look, "norbert", lambda *how, **more: (seen.append(more["blink"]), real(*how, **more))[1])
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


def test_the_storys_banner_stays_at_the_top_of_a_short(upright):
    left, top, right, _ = tall.BAND
    corner, paper = (left + 20, top + 24), (left + 20, top + 80)   # beside the letters: the strip, and the ground under the sentence
    for t in (0.0, upright.starts[0] + 5, upright.starts[1] + tall.HOOK_SECONDS + 0.5):
        assert upright.frame(t).getpixel(corner) == look.AMBER and upright.frame(t).getpixel(paper) == look.CREAM
    plain = stage.Short(upright.script | {"logline": "No source here"})
    assert plain.frame(1).getpixel(paper) == look.AMBER   # an older set without one has its title there
