"""Norbert's sets: the checks, the prompt, and the engine's write command with this show and a stand-in for the model."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from vdlc_shows import llm, scripts, settings, write
from vdlc_shows.__main__ import main

FOLDER = Path(__file__).resolve().parents[1]
PILOT = FOLDER / "episodes" / "2026-12-22-pilot"
SHOW = settings.load(FOLDER)
checks, prompts, sources = (SHOW.module(name) for name in ("checks", "prompts", "sources"))


def valid_facts():
    return {"fetched": "2026-12-22T13:08Z", "rule": write.RULE, "story": {"title": "A pitch with 99 in it"}, "sources": [],
            "sections": [{"title": "Ars Technica: Strava asks $80 (2026-12-21)", "lines": ["Strava now costs $80 a year."]}]}


def valid_script():
    """Six segments of four lines of twelve words: 121 seconds without a laugh."""
    cards = [{"type": "title", "title": "Strava", "subtitle": "A summary"}, {"type": "stat", "title": "Strava", "big": "$80", "label": "a year", "button": "Oh no"},
             {"type": "list", "title": "Supplied", "items": ["The legs", "The rain"]},
             {"type": "versus", "title": "The man", "left": {"name": "Uses it", "value": "No"}, "right": {"name": "Built it", "value": "Yes"}}]
    line = {"text": "please keep your legs inside the chair until the update has finished", "mood": "deadpan"}
    return {"title": "Your legs", "logline": "Ars Technica: Strava now costs $80 a year.", "end_card": ["The end"],
            "segments": [{"name": f"Part {'abcdef'[i]}", "hook": "A short hook", "card": copy.deepcopy(cards[i % 4]), "lines": [dict(line) for _ in range(4)]} for i in range(6)]}


def problems(change=None, known=None):
    """The problems after a change to the valid script."""
    script = valid_script()
    if change:
        change(script)
    return scripts.check(SHOW, script, known or valid_facts(), "en")[0]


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
    got, names = scripts.check(SHOW, valid_script(), valid_facts(), "en")
    assert got == [] and isinstance(names, list)


def test_check_names_are_not_problems():
    script = valid_script()
    script["segments"][0]["lines"][0]["text"] = "Yes, Norbert’s own chair met Strava and Om Lahore before the update had finished"
    got, names = scripts.check(SHOW, script, valid_facts(), "en")
    assert got == [] and "Lahore" in names and "Norbert" not in names and "Strava" not in names and "Yes" not in names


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


@pytest.mark.parametrize("phrase", ["Bazinga!", "Moss", "Sheldon’s chair", "The Big Bang Theory", "the IT Crowd", "That’s my spot.",
                                    "Have you tried turning it off, and on again?"])
def test_check_borrowed_phrases(phrase):
    text = f"{phrase} please keep your legs inside the chair until it has finished"
    assert any("BORROWED" in problem for problem in problems(line(text=text)))
    assert any("BORROWED" in problem for problem in problems(line(direction=phrase))), "nor in what he acts out"


def test_check_leaves_innocent_words_alone():
    assert problems(line(text="the mossy chair by the exit crowded me and my spot is not that one")) == []


def test_banner_accepts_120_letters_for_every_source():
    for source in checks.SOURCES:
        assert checks.banner(f"{source}: {'W' * 120}") == (source, "W" * 120)
    assert checks.banner("TechCrunch: W") == ("TechCrunch", "W") and checks.banner("TechCrunch: A phone: now smaller.") == ("TechCrunch", "A phone: now smaller.")


def test_banner_rejects_missing_source():
    assert checks.banner("W" * 120) is None and checks.banner("A short set.") is None


def test_banner_rejects_unknown_source():
    assert checks.banner("The Verge: A short set.") is None


def test_banner_rejects_121_letters():
    assert checks.banner(f"Ars Technica: {'W' * 121}") is None


def test_banner_rejects_empty_sentence():
    assert checks.banner("Ars Technica: ") is None


def test_banner_sources_match_feeds():
    assert checks.SOURCES == tuple(feed[0] for feed in sources.FEEDS[:3])


def _logline_problems(logline, known=None):
    return checks.problems(valid_script() | {"logline": logline}, known or valid_facts(), "en")


NO_SOURCE = "logline must start with one of the sources in the facts, then a colon and a space: Ars Technica"


def test_problems_names_allowed_sources_for_a_missing_source():
    assert _logline_problems("A short set.") == [NO_SOURCE]


def test_problems_asks_for_the_sentence_after_the_source():
    for logline in ("Ars Technica: ", "Ars Technica:   "):
        assert _logline_problems(logline) == ["logline has nothing after the source's name: write the story there in one plain sentence"]


def test_problems_names_allowed_sources_for_an_unknown_source():
    assert _logline_problems("The Verge: A short set.") == [NO_SOURCE]
    known = valid_facts()
    known["sections"] += [{"title": f"{name}: A story (2026-12-21)", "lines": []} for name in ("Hacker News", "Ars Technica")]
    assert _logline_problems("TechCrunch: A short set.", known) == [NO_SOURCE + ", Hacker News"] and _logline_problems("Hacker News: A short set.", known) == []


def test_problems_reports_a_121_letter_sentence_with_its_length():
    assert _logline_problems("Ars Technica: " + "W" * 121) == ["logline sentence is too long: 121 letters, but the banner allows at most 120"]


def test_problems_rejects_norbert_in_the_logline():
    for logline in ("Ars Technica: Norbert tries the Strava recap.", "Ars Technica: Norbert’s legs cost $80.", "Ars Technica: norbert pays $80.", "Ars Technica: NORBERT pays $80."):
        assert _logline_problems(logline) == ["logline must be only the news and must not contain Norbert"]


@pytest.mark.parametrize("number, field, value, found", [
    (0, "type", "quote", "type must be one of"), (0, "type", ["title"], "type must be one of"), (0, "title", "x" * 29, "at most 28"), (0, "subtitle", "x" * 81, "at most 80"),
    (0, "subtitle", None, "must be text"), (1, "title", "x" * 29, "at most 28"), (1, "big", "x" * 8, "at most 7"), (1, "label", "x" * 61, "at most 60"),
    (1, "button", "x" * 15, "at most 14"), (1, "button", None, "must be text"), (2, "title", "x" * 29, "at most 28"), (2, "items", ["one"], "2 to 4"),
    (2, "items", ["one"] * 5, "2 to 4"), (2, "items", ["one", "x" * 31], "at most 30"), (3, "title", "x" * 29, "at most 28"),
    (3, "left", {"name": "x" * 15, "value": "No"}, "at most 14"), (3, "right", {"name": "He", "value": "x" * 8}, "at most 7"), (3, "right", "Yes", "an object"),
])
def test_check_cards_and_button_limits(number, field, value, found):
    got = problems(put("segments", number, "card", field, value=value))
    assert len(got) == 1 and found in got[0] and f"segment {number + 1} card" in got[0]


# ---------------------------------------------------------------- the pilot, the prompt and the command

def item(words=95, title="Strava asks $80", key="ars:one"):
    return {"key": key, "source": "Ars Technica", "section": "AI", "title": title, "date": "2026-12-21T21:44:38+00:00", "url": "https://example.com/one",
            "text": [" ".join(["word"] * words)], "points": 0, "comments": 0}


@pytest.fixture
def desk(tmp_path, monkeypatch):
    """Runs the engine's `write` on a pick, with replaced news and model answers: the exit code, the prompts, the episode's folder and made.json."""
    monkeypatch.setattr(write, "WAIT", 0)

    def use(*answers, items=None, note=""):
        asked = []
        monkeypatch.setattr(sources, "read", lambda: [item()] if items is None else items)
        monkeypatch.setattr(llm, "chat_json", lambda prompt, *more: asked.append(prompt) or copy.deepcopy(answers[len(asked) - 1]))
        topic = {"title": "A pitch", "sources": [{"key": "ars:one", "section": "AI", "title": "Stale title"}]}
        pick, made = tmp_path / "topic.json", tmp_path / "made.json"
        pick.write_text(json.dumps({"episode": "2026-12-22-strava", "day": "2026-12-22", "number": 1, "languages": ["en"], "topic": topic} | ({"note": note} if note else {})))
        code = main(["write", "--show", str(FOLDER), "--pick", str(pick), "--root", str(tmp_path / "episodes"), "--made", str(made)])
        return code, asked, tmp_path / "episodes" / "2026-12-22-strava", json.loads(made.read_text())
    return use


def test_the_pilot_is_the_approved_one_and_passes():
    approved = FOLDER.parents[1] / "docs" / "safe-mode" / "pilot"
    for name in ("facts.json", "script.json"):
        assert (PILOT / name).read_bytes() == (approved / name).read_bytes(), name
    script, sheet = (json.loads((PILOT / f"{name}.json").read_text(encoding="utf-8")) for name in ("script", "facts"))
    assert scripts.check(SHOW, script, sheet, "en")[0] == [] and scripts.tidy(script, checks.CARDS) == script
    assert [folder.name for folder in PILOT.parent.glob("*pilot*")] == ["2026-12-22-pilot"]


def test_a_set_that_passes_becomes_an_episode_with_its_marker(desk):
    code, asked, folder, made = desk(valid_script())
    assert code == 0 and len(asked) == 1 and sorted(path.name for path in folder.iterdir()) == ["check.json", "facts.json", "script.json"]
    assert json.loads((folder / "script.json").read_text()) == {"lang": "en"} | valid_script()
    assert json.loads((folder / "facts.json").read_text())["sources"] == [{"title": "Strava asks $80", "url": "https://example.com/one"}]
    assert made["marker"] == "<!-- safe-mode-story 2026-12-22 ai ars:one -->"


def test_a_second_try_is_told_what_was_wrong(desk):
    code, asked, folder, _ = desk(valid_script() | {"logline": "Ars Technica: Bazinga, said the legs."}, valid_script())
    assert code == 0 and asked[1].startswith(asked[0]) and "BORROWED: 'bazinga'" in asked[1] and "BORROWED" not in asked[0]
    assert json.loads((folder / "check.json").read_text())["tries"] == 2


def test_a_story_with_little_news_is_never_written(desk, capsys):
    code, asked, folder, made = desk(items=[item(words=89)])
    assert code == 1 and asked == [] and not folder.exists() and made["failed"][0]["problems"] == ["not enough facts: 89 words, 90 needed"]
    assert desk(items=[item(key="ars:other")])[0] == 1 and "No longer in the feeds: `ars:one`" in capsys.readouterr().out


def test_the_prompt_has_the_rules_the_facts_the_note_and_the_example():
    sheet, example = (json.loads((PILOT / f"{name}.json").read_text(encoding="utf-8")) for name in ("facts", "script"))
    prompt = prompts.script(sheet, "en", None)
    for words in ("Norbert", "Safe for advertising", 'Hacker News is "someone online"', "yes/no question", "Never put numbers in his rules", 'comes from the "sections"',
                  "a laugh about every ten seconds", "shows/tech-daily/episodes/2026-12-22-pilot/script.json", example["title"], "Vibe coders take on Strava", "At most two technical words"):
        assert words in prompt, words
    assert all(mood in prompt for mood in scripts.MOODS) and "THE PRODUCER ASKS" not in prompt
    noted = prompts.script(sheet | {"story": sheet["story"] | {"note": "focus on the price"}}, "en", None)
    assert noted.index("THE FACTS") < noted.index("THE PRODUCER ASKS") < noted.index("focus on the price", noted.index("THE PRODUCER ASKS")) < noted.index("AN EXAMPLE OF NORBERT")


def test_the_prompt_says_the_lengths_that_the_checks_use():
    for kind, card in checks.CARDS.items():
        assert f'"type": "{kind}", "title": {card["title"]}' in prompts.RULES
    versus = checks.CARDS["versus"]["left"]
    for words in (f'"subtitle": {checks.CARDS["title"]["subtitle"]}', f'"big": {checks.CARDS["stat"]["big"]}, "label": {checks.CARDS["stat"]["label"]}', "2 to 4 texts of 30",
                  f'"name": {versus["name"]}, "value": {versus["value"]}', f"at most {checks.HOOK} letters", '"button" (14 letters)', f"{SHOW.seconds[0]} to {SHOW.seconds[1]} seconds"):
        assert words in prompts.RULES, words
    assert f"THE LOGLINE IS THE ON-SCREEN STORY BANNER: start it with the source's name exactly as the facts section title has it, then a colon and a space, then one plain sentence of at most {checks.BANNER} letters." in " ".join(prompts.RULES.split())


@pytest.mark.parametrize("card, words", [
    ({"type": "title", "title": "Strava", "subtitle": "A summary"}, "Strava. A summary"), ({"type": "stat", "title": "Strava", "big": "$80", "label": "a year", "button": "Oh no"}, "Strava. $80, a year [Oh no]"),
    ({"type": "list", "title": "Supplied", "items": ["The legs", "The rain"]}, "Supplied. The legs; The rain"),
    ({"type": "versus", "title": "The man", "left": {"name": "Uses it", "value": "No"}, "right": {"name": "Built it", "value": "Yes"}}, "The man. Uses it: No / Built it: Yes")])
def test_a_card_in_words_for_the_script_book(card, words):
    assert checks.describe(card, "en") == words
