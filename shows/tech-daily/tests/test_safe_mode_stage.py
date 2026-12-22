"""Safe Mode's pictures: Norbert, his stage, the card and the hook."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageDraw

SHOW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHOW))
from safemode import look, stage, write  # noqa: E402

LIMITS = write.CARD_LIMITS


def widest(kind: str, letter: str = "W") -> dict:
    """A card of this type with every text at its limit."""
    side = {key: letter * limit for key, limit in write.SIDE_LIMITS.items()}
    more = {"list": {"items": [letter * write.ITEM_LIMIT] * 4}, "versus": {"left": side, "right": side}}.get(kind, {})
    return {"type": kind, "button": letter * write.BUTTON_LIMIT} | {key: letter * limit for key, limit in LIMITS[kind].items()} | more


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
    assert set(look.POSES) == write.MOODS
    assert len(set(look.POSES.values())) == len(look.POSES)


@pytest.mark.parametrize("mood", sorted(write.MOODS))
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


@pytest.mark.parametrize("kind", sorted(LIMITS))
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


@pytest.mark.parametrize("text", ["A hook", "W" * write.HOOK_LIMIT, "WWWW " * 8])
def test_hook_band_draws_amber_strip(text):
    img = drawn(stage.hook_band, text)
    assert any(colour == look.AMBER for _, colour in img.crop((0, 0, 1280, 120)).getcolors(1 << 20))
    left, top, right, bottom = stage.BAND
    changed = difference(img, drawn(stage.hook_band, " "))
    assert changed[0] >= 262 and changed[2] <= right - 20 and top + 4 <= changed[1] and changed[3] <= bottom - 3


def test_host_sheet_shows_every_mood():
    sheet = look.host_sheet()
    assert sheet.size == (1280, 520)
    quarters = [sheet.crop((x, 0, x + 312, 480)) for x in (14, 326, 638, 950)]
    assert all(difference(a, b) for i, a in enumerate(quarters) for b in quarters[:i])
