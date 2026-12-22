"""Norbert's sets: the facts, the checks, the prompt and the write command, with made-up feeds and a replaced model."""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

import pytest

SHOW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHOW))
from safemode import facts, write  # noqa: E402


def item(key="ars:one", title="New title", source="Ars Technica", words=95, **more):
    """An item as `feeds.read` gives it."""
    return {"key": key, "source": source, "section": "AI", "title": title, "date": "2026-12-21T21:44:38+00:00",
            "url": f"https://example.com/{key[-3:]}", "text": [" ".join(["word"] * words)], "points": 0, "comments": 0} | more


def topic(*keys, **more):
    """A story as `pick` writes it."""
    return {"items": [1], "title": "A pitch", "why": "why", "angle": "angle", "hook": "hook", "joke": "joke",
            "sources": [{"key": key, "source": "Ars Technica", "section": "AI", "title": "Stale title", "date": "", "url": "https://example.com/stale",
                         "points": 0, "comments": 0} for key in keys or ("ars:one",)]} | more


# ---------------------------------------------------------------- facts

def test_collect_returns_shape_and_re_reads_items_by_key():
    got = facts.collect(topic("ars:one", "hn:two"), [item("hn:two", "Second", "Hacker News", text=[]), item(text=["A line.", "Another."]), item("ars:other")])
    assert set(got) == {"fetched", "rule", "story", "sources", "sections"}
    assert got["sources"] == [{"title": "New title", "url": "https://example.com/one"}, {"title": "Second", "url": "https://example.com/two"}]
    assert got["sections"] == [{"title": "Ars Technica: New title (2026-12-21)", "lines": ["A line.", "Another."]},
                               {"title": "Hacker News: Second (2026-12-21)", "lines": []}]


def test_collect_omits_and_reports_missing_key(capsys):
    got = facts.collect(topic("ars:gone", "ars:one"), [item()])
    assert "ars:gone" in capsys.readouterr().err
    assert [source["title"] for source in got["sources"]] == ["New title"] and len(got["sections"]) == 1


def test_collect_story_fields_and_optional_note():
    plain = facts.collect({"title": "Only a title", "sources": [{"key": "ars:one"}]}, [item()])
    assert plain["story"] == {"title": "Only a title", "why": "", "angle": "", "hook": "", "joke": ""}
    assert facts.collect(topic(note="focus on the price"), [item()])["story"]["note"] == "focus on the price"


def test_collect_rule_and_fetched():
    got = facts.collect(topic(), [item()])
    assert got["rule"] == facts.RULE == "Every number, name and claim in the script comes from the sections below."
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z", got["fetched"])


@pytest.mark.parametrize("sources", [None, "ars:one", ["ars:one"], [{"key": None}, {"key": ["ars:one"]}, {}]])
def test_collect_survives_a_damaged_pick(sources):
    assert facts.collect({"sources": sources}, [item()])["sections"] == []


def test_words_counts_only_what_the_feeds_say():
    assert facts.words(facts.collect(topic("ars:one", "ars:two", "ars:one"), [item(words=40), item("ars:two", words=50)])) == 90


# ---------------------------------------------------------------- the script's checks

def valid_facts():
    return {"fetched": "2026-12-22T13:08Z", "rule": facts.RULE, "story": {"title": "A pitch with 99 in it"}, "sources": [],
            "sections": [{"title": "Ars Technica: Strava asks $80 (2026-12-21)", "lines": ["Strava now costs $80 a year."]}]}


def valid_script():
    """Six segments of four lines of twelve words: 121 seconds without a laugh."""
    cards = [{"type": "title", "title": "Strava", "subtitle": "A summary"}, {"type": "stat", "title": "Strava", "big": "$80", "label": "a year", "button": "Oh no"},
             {"type": "list", "title": "Supplied", "items": ["The legs", "The rain"]},
             {"type": "versus", "title": "The man", "left": {"name": "Uses it", "value": "No"}, "right": {"name": "Built it", "value": "Yes"}}]
    line = {"text": "please keep your legs inside the chair until the update has finished", "mood": "deadpan"}
    return {"title": "Your legs", "logline": "A short set.", "end_card": ["The end"],
            "segments": [{"name": f"Part {'abcdef'[i]}", "hook": "A short hook", "card": copy.deepcopy(cards[i % 4]), "lines": [dict(line) for _ in range(4)]} for i in range(6)]}


def problems(change=None, known=None):
    """The problems after a change to the valid script."""
    script = valid_script()
    if change:
        change(script)
    return write.check(script, known or valid_facts())[0]


def put(*path, value):
    """A change that sets one field: put("segments", 0, "hook", value="...")."""
    def change(script):
        for step in path[:-1]:
            script = script[step]
        script[path[-1]] = value
    return change


def line(**fields):
    return lambda script: script["segments"][0]["lines"][0].update(fields)


def test_check_accepts_valid_script_without_problems():
    got, names = write.check(valid_script(), valid_facts())
    assert got == [] and isinstance(names, list)


def test_check_names_are_not_problems():
    script = valid_script()
    script["segments"][0]["lines"][0]["text"] = "Yes, Norbert’s own chair met Strava and Om Lahore before the update had finished"
    got, names = write.check(script, valid_facts())
    assert got == [] and "Norbert" in names and "Lahore" in names and "Strava" not in names and "Yes" not in names


def test_check_hook_and_end_card_limits():
    assert problems(put("segments", 0, "hook", value="H" + "o" * 39)) == []
    assert "41 letters" in problems(put("segments", 0, "hook", value="H" + "o" * 40))[0]
    assert "sentence case" in problems(put("segments", 0, "hook", value="PAY NOW"))[0]
    for end in ([], ["one", "two", "three", "four"], "The end", {"a": "b"}, [""], [5]):
        assert "end_card" in problems(put("end_card", value=end))[0], end


def test_check_timed_length():
    def every(text):
        def change(script):
            for segment in script["segments"]:
                for each in segment["lines"]:
                    each["text"] = text
        return change
    short, long = problems(every("please keep your legs inside the old chair")), problems(every("word " * 20))
    assert len(short) == len(long) == 1 and "120 to 185" in short[0] and "120 to 185" in long[0]


def test_check_segments_lines_moods():
    assert "segments must be a list of 6 to 9" in problems(lambda script: script["segments"].pop())[0]
    assert "segments must be a list of 6 to 9" in problems(lambda script: script["segments"].extend(valid_script()["segments"][:4]))[0]
    assert "segment 1 lines must be a list of 1 to 4" in problems(put("segments", 0, "lines", value=[]))[0]
    assert "segment 1 lines must be a list of 1 to 4" in problems(lambda script: script["segments"][0]["lines"].append({"text": "More.", "mood": "happy"}))[0]
    assert "segment 1 line 1 mood" in problems(line(mood="sad"))[0]


def test_check_beats_are_words_and_allowed():
    assert "words, not a number" in problems(line(beat=1))[0]
    assert "BEATS" in problems(line(beat="silly"))[0]
    assert not any("beat" in problem for problem in problems())
    for beat in write.BEATS:
        assert problems(line(beat=f"A big {beat.upper()}")) == [], beat


@pytest.mark.parametrize("phrase", ["Bazinga!", "Moss", "Sheldon’s chair", "The Big Bang Theory", "the IT Crowd", "That’s my spot.",
                                    "Have you tried turning it off, and on again?"])
def test_check_borrowed_phrases(phrase):
    text = f"{phrase} please keep your legs inside the chair until it has finished"
    assert any("BORROWED" in problem for problem in problems(line(text=text)))
    assert any("BORROWED" in problem for problem in problems(line(direction=phrase))), "nor in what he acts out"


def test_check_leaves_innocent_words_alone():
    assert problems(line(text="the mossy chair by the exit crowded me and my spot is not that one")) == []


@pytest.mark.parametrize("number, field, value, found", [
    (0, "type", "quote", "type must be one of"), (0, "type", ["title"], "type must be one of"), (0, "title", "x" * 29, "at most 28"), (0, "subtitle", "x" * 81, "at most 80"),
    (0, "subtitle", None, "must be text"), (1, "title", "x" * 29, "at most 28"), (1, "big", "x" * 8, "at most 7"), (1, "label", "x" * 61, "at most 60"),
    (1, "button", "x" * 15, "at most 14"), (1, "button", 5, "must be text"), (2, "title", "x" * 29, "at most 28"), (2, "items", ["one"], "2 to 4"),
    (2, "items", ["one"] * 5, "2 to 4"), (2, "items", ["one", "x" * 31], "at most 30"), (3, "title", "x" * 29, "at most 28"),
    (3, "left", {"name": "x" * 15, "value": "No"}, "at most 14"), (3, "right", {"name": "He", "value": "x" * 8}, "at most 7"), (3, "right", "Yes", "an object"),
])
def test_check_cards_and_button_limits(number, field, value, found):
    got = problems(put("segments", number, "card", field, value=value))
    assert len(got) == 1 and found in got[0] and f"segment {number + 1} card" in got[0]


@pytest.mark.parametrize("bad", ["text", 5, None, True, [], {}, [None], [5], {"a": 5}])
def test_check_wrong_types_do_not_raise(bad):
    places = [("title",), ("logline",), ("end_card",), ("segments",), ("segments", 0), ("segments", 0, "name"), ("segments", 0, "hook"), ("segments", 0, "card"),
              ("segments", 0, "card", "title"), ("segments", 0, "lines"), ("segments", 0, "lines", 0), ("segments", 0, "lines", 0, "text"),
              ("segments", 0, "lines", 0, "mood"), ("segments", 0, "lines", 0, "beat"), ("segments", 0, "lines", 0, "direction"),
              ("segments", 2, "card", "items"), ("segments", 3, "card", "left")]
    text = {("title",), ("logline",), ("segments", 0, "name"), ("segments", 0, "hook"), ("segments", 0, "card", "title"), ("segments", 0, "lines", 0, "text"),
            ("segments", 0, "lines", 0, "direction")}
    for place in places:
        assert problems(put(*place, value=bad)) or bad == "text" and place in text, place
    assert write.check(bad, valid_facts())[0]
    assert isinstance(write.check(valid_script(), {"sections": bad})[0], list) and isinstance(write.check(valid_script(), bad)[0], list)


def test_check_numbers_use_sections_only_and_free_zero_to_three():
    text = "80 or 99 and 0 1 2 3 of your legs stay inside the chair"
    assert problems(line(text=text)) == ["segment 1 line 1 text: number 99 is not in the facts"]
    for place in (("title",), ("logline",), ("end_card", 0), ("segments", 0, "hook"), ("segments", 0, "card", "subtitle"), ("segments", 1, "card", "button"),
                  ("segments", 2, "card", "items", 1), ("segments", 3, "card", "left", "name")):
        assert [problem for problem in problems(put(*place, value="Press 43")) if "number 43 is not in the facts" in problem], place


def test_the_day_of_an_item_is_no_source_for_its_parts():
    got = problems(line(text="in 2026 all 21 legs stay inside the chair until it has finished"))
    assert got == ["segment 1 line 1 text: number 21 is not in the facts"]
