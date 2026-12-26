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


OPENING = "an app named Strava wants a fee before the update has finished"   # twelve words


def valid_script():
    """Six segments of four lines of twelve words: 121 seconds without a laugh."""
    cards = [{"type": "title", "title": "Strava", "subtitle": "A summary"}, {"type": "stat", "title": "Strava", "big": "$80", "label": "a year", "button": "Oh no"},
             {"type": "list", "title": "Supplied", "items": ["The legs", "The rain"]},
             {"type": "versus", "title": "The man", "left": {"name": "Uses it", "value": "No"}, "right": {"name": "Built it", "value": "Yes"}}]
    line = {"text": "please keep your legs inside the chair until the update has finished", "mood": "deadpan"}
    script = {"title": "Your legs", "logline": "Ars Technica: Strava now costs $80 a year.", "end_card": ["The end"],
            "segments": [{"name": f"Part {'abcdef'[i]}", "hook": "A short hook", "card": copy.deepcopy(cards[i % 4]), "lines": [dict(line) for _ in range(4)]} for i in range(6)]}
    script["segments"][0]["lines"][0]["text"] = OPENING
    return script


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
    assert checks.SOURCES == tuple(site.name for site in sources.SITES) == ("Ars Technica", "TechCrunch", "TechCrunch AI", "Hacker News")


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


def told(*lines):
    return {"sections": [{"title": "Ars Technica: A Headline Nobody Said (2026-12-25)", "lines": list(lines)}]}


GOOGLE = "Ars Technica: A Google smoke alarm says it has expired."


def test_first_name_finds_google_from_banner_or_facts():
    facts = told("The alarm was a Google Nest Protect.")
    assert checks.first_name(GOOGLE.split(": ")[1], facts) == checks.first_name(GOOGLE, facts) == checks.first_name("Google says it has expired.", facts) == "Google"
    assert checks.first_name("Google says it has expired.", told("Google sold it.")) == ""   # a capital at the start of a sentence proves nothing


def test_first_name_ignores_sentence_starting_only_and_the():
    assert checks.first_name("Only one sensor wore out. The alarm must go.", told("Only one did. The rest works.")) == ""
    assert checks.first_name("Nobody buys it.", told("He said: “Nobody buys it.”", "Nobody does.")) == ""


@pytest.mark.parametrize("sentence, lines, name", [
    ("A writer has had Microsoft's $4,300 laptop for months.", ["Microsoft makes it."], "Microsoft"), ("A writer has had Microsoft’s laptop for months.", [], "Microsoft"),
    ("Google's alarm has expired.", ["The alarm was a Google Nest Protect."], "Google"), ("SpaceX caught a rocket.", ["On Monday SpaceX’s tower caught it."], "SpaceX")])
def test_first_name_drops_possessive_and_uses_facts_for_a_banner_first_word(sentence, lines, name):
    assert checks.first_name(sentence, told(*lines)) == name


@pytest.mark.parametrize("sentence, name", [
    ("A Google and Microsoft alarm has expired.", "Google"), ("On Thursday Google sold it.", "Google"), ("It broke on Christmas in May.", ""),   # days and months are nobody's name
    ("A US firm sells AI toys.", ""), ("A US-based firm sells an AI-powered PS5.", ""), ("A Google-owned firm sells it.", "Google"), ("The new GPT-5 is out.", "GPT-5"), ("A set by Norbert's legs.", ""), ("", ""), ("Two people did it.", "")])
def test_first_name_returns_first_banner_name_and_rejects_short_norbert_empty(sentence, name):
    assert checks.first_name(sentence, told()) == checks.first_name(sentence, {"sections": []}) == name


@pytest.mark.parametrize("mark", [". ", "! ", "? ", ": ", "… ", " “", " ‘", " '", ' "', " (", " ["])
def test_first_name_ignores_a_name_after_a_stopping_mark_or_quote(mark):
    assert checks.first_name(f"A smoke alarm{mark}Google says it expired.", told()) == ""


SENT_BACK = "Name Strava in one of the first two lines and say what happened in plain words."


def _opening(*texts):
    """The problems when the set opens with these lines and the facts know Strava by name."""
    def change(script):
        for line, text in zip(script["segments"][0]["lines"], texts):
            line["text"] = text
    known = valid_facts()
    known["sections"][0]["lines"] = ["An app called Strava now costs $80 a year."]
    return problems(change, known)


PLAIN = OPENING.replace("Strava", "somebody")


def test_problems_accepts_name_in_first_or_second_line_and_any_case():
    assert _opening(OPENING) == _opening(PLAIN, OPENING) == _opening(PLAIN, OPENING.replace("Strava", "STRAVA’s")) == _opening(OPENING.replace("Strava", "strava")) == []


def test_problems_refuses_when_name_is_only_in_third_line():
    assert _opening(PLAIN, PLAIN, OPENING) == _opening(OPENING.replace("Strava", "Stravaganza")) == [SENT_BACK]


def test_problems_checks_the_first_two_lines_across_segments():
    script, known = valid_script(), valid_facts()
    known["sections"][0]["lines"] = ["An app called Strava now costs $80 a year."]
    first, second = script["segments"][:2]
    first["lines"], second["lines"][0]["text"] = [{"text": PLAIN, "mood": "deadpan"}], OPENING
    assert checks.problems(script, known, "en") == []
    second["lines"][0]["text"], second["lines"][1]["text"] = PLAIN, OPENING
    assert checks.problems(script, known, "en") == [SENT_BACK]


def test_problems_asks_nothing_when_banner_has_no_name():
    script, known = valid_script(), valid_facts()
    script["segments"][0]["lines"][0]["text"] = PLAIN
    assert checks.problems(script | {"logline": "Ars Technica: Only one sensor wore out."}, known, "en") == []


def test_problems_reports_the_smoke_alarm_episode():
    folder = FOLDER / "episodes" / "2026-12-25-your-smoke-alarm-expires"
    script, sheet = (json.loads((folder / f"{name}.json").read_text(encoding="utf-8")) for name in ("script", "facts"))
    assert scripts.check(SHOW, script | {"logline": GOOGLE}, sheet, "en")[0] == [SENT_BACK.replace("Strava", "Google")]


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

BEST = [{"part": 2, "from": 3, "to": 4}]   # the clip that the model gives for the Short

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

        def answer(prompt, *more):
            if prompt.startswith("Choose the best moments"):   # for the Short, once a set has passed
                return {"clips": BEST}
            asked.append(prompt)
            return copy.deepcopy(answers[len(asked) - 1])
        monkeypatch.setattr(llm, "chat_json", answer)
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
    script = valid_script()
    script["segments"][1]["lines"][3]["beat"] = "big laugh"
    code, asked, folder, made = desk(script | {"hashtags": ["Runkeeper", "Strava"]})   # only one of them is in the news
    assert code == 0 and len(asked) == 1 and sorted(path.name for path in folder.iterdir()) == ["check.json", "facts.json", "script.json"]
    assert json.loads((folder / "script.json").read_text()) == {"lang": "en"} | script | {"hashtags": ["Strava", "Comedy"], "short": BEST}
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
                  "a laugh about every ten seconds", "shows/tech-daily/episodes/2026-12-22-pilot/script.json", example["logline"], f'"title": "{prompts.CLEAR["title"]}"', "Vibe coders take on Strava", "At most two technical words"):
        assert words in prompt, words
    assert all(mood in prompt for mood in scripts.MOODS) and "THE PRODUCER ASKS" not in prompt
    noted = prompts.script(sheet | {"story": sheet["story"] | {"note": "focus on the price"}}, "en", None)
    assert noted.index("THE FACTS") < noted.index("THE PRODUCER ASKS") < noted.index("focus on the price", noted.index("THE PRODUCER ASKS")) < noted.index("AN EXAMPLE OF NORBERT")


def test_prompt_has_the_viewer_who_knows_nothing_part_after_facts():
    order = [prompts.RULES.index(f"\n{part}\n") for part in ("FACTS", "A VIEWER WHO KNOWS NOTHING", "SAFETY", "CRAFT")]
    part = " ".join(prompts.RULES[order[1]:order[2]].split())
    assert order == sorted(order)
    for words in ("hasn't read the article or its headline", "only the banner and what Norbert has said so far", "The first two lines of the set say who did what and why it matters",
                  "naming the company or the product", "A joke may end them", "real name before a funny one", "whose it is", '"a writer", "they": never to Norbert',
                  "a fact the viewer hasn't heard", "except in the callback", "read the set as that viewer, and rewrite every line"):
        assert words in part, words


def test_craft_has_the_two_plain_lines_sentence():
    assert "- The first two lines are plain, then a laugh about every ten seconds." in prompts.RULES and "The first line is plain" not in prompts.RULES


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


# ---------------------------------------------------------------- the title and the hashtags

def alarm(title, fetched="2026-12-27T00:00Z", pitch="Your smoke alarm expires", logline="Ars Technica: A writer's Google Nest Protect smoke alarm announced it was about to expire."):
    """What the show says of this title, for the story about a smoke alarm."""
    known = valid_facts() | {"fetched": fetched, "story": {"title": pitch}, "sections": [{"title": "Ars Technica: Goodbye (2026-12-25)", "lines": ["The Google alarm lasts ten years."]}]}
    script = valid_script() | {"title": title, "logline": logline}
    script["segments"][0]["lines"][0]["text"] = "Google says an alarm is about to expire"
    return checks.problems(script, known, "en")


@pytest.mark.parametrize("title", ["Your Smoke Alarm Has an Expiry Date", "Google's Alarm Retires", "This Smoke Detector Expires", "x" * 53 + " Google"])
def test_a_title_that_says_what_happened_is_fine(title):
    assert alarm(title) == []


def test_a_title_must_tell_the_story_to_people_who_have_not_heard_of_it():
    for joke in ("Best Before Beeping", "The Tiny Employee Retired"):
        assert alarm(joke) == ['title must say what happened, with the real name of the company, the product or the thing, such as "Your smoke alarm expires"']
    assert alarm("YOUR SMOKE ALARM EXPIRES") == ["title must not be in capitals"] and alarm("x" * 54 + " Google") == ["title has 61 letters; at most 60"]
    assert alarm("Best Before Beeping", fetched="2026-12-26T23:59Z") == []   # older ones stay


def test_the_prompt_asks_for_a_clear_title_and_the_example_follows_the_rules():
    assert f"at most {checks.TITLE} letters" in prompts.RULES and "video's cover" in prompts.RULES and '"hashtags" is a list' in prompts.RULES
    script, sheet = (json.loads((PILOT / f"{name}.json").read_text(encoding="utf-8")) for name in ("script", "facts"))
    sheet["fetched"] = "2026-12-27T00:00Z"
    assert scripts.check(SHOW, script | {"title": prompts.CLEAR["title"]}, sheet, "en")[0] == []
    assert scripts.hashtags(SHOW, prompts.CLEAR["hashtags"], sheet) == ["Strava", "YearInSport", "Comedy"]
