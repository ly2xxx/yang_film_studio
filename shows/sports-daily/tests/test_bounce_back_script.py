"""Max's sets: the checks, the prompts in both languages, and the engine's write command with this show and a stand-in for the model."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from vdlc_shows import llm, scripts, settings, write
from vdlc_shows.__main__ import main

FOLDER = Path(__file__).resolve().parents[1]
SHOW = settings.load(FOLDER)
checks, prompts, sources = (SHOW.module(name) for name in ("checks", "prompts", "sources"))
EXAMPLE = {language: FOLDER / "episodes" / name for language, name in prompts.EXAMPLES.items()}


def load(language, name="script"):
    return json.loads((EXAMPLE[language] / f"{name}.json").read_text(encoding="utf-8"))


def problems(change=None, language="en", facts=None):
    """The problems after a change to the finished set."""
    script = load(language)
    if change:
        change(script)
    return scripts.check(SHOW, script, facts or load(language, "facts"), language)[0]


def card(**value):
    """A change that gives segment 2 this card."""
    return lambda script: script["segments"][1].update(card=value)


def line(text, segment=0):
    return lambda script: script["segments"][segment]["lines"][0].update(text=text)


# ---------------------------------------------------------------- the checks

@pytest.mark.parametrize("language", ["en", "zh"])
def test_the_finished_sets_pass_their_own_facts(language):
    assert problems(language=language) == []


def test_an_invented_number_is_a_problem_wherever_it_is():
    assert any("57" in found for found in problems(line("Fifty-seven titles!")))
    assert any("987" in found for found in problems(lambda script: script.update(logline="United lose their 987th game in a row")))
    pitched = load("en", "facts") | {"story": {"joke": "57 titles"}}   # the model wrote the pitch: it proves nothing
    assert any("57" in found for found in problems(line("Fifty-seven titles!"), facts=pitched))
    score = card(type="score", away={"name": "A", "score": 77}, home={"name": "B", "score": 3})
    assert any("77" in found for found in problems(score))


def test_the_jogging_gag_is_used_once_at_most():
    def jog(*segments):
        def change(script):
            for n in segments:
                script["segments"][n]["lines"][0]["text"] = "I never finished a jog. " * (n + 1)
        return [found for found in problems(change) if "jogging gag" in found]
    assert jog(0) == [] and len(jog(0, 1)) == 1 and "segment 1 line 1" in jog(0, 1)[0]
    ran = [f"segment {n + 1} line 1" for n in range(2)]
    script = load("zh")
    for n in range(2):
        script["segments"][n]["lines"][0]["text"] = "我一次步都没跑完。"
    assert any("jogging gag" in found and all(where in found for where in ran) for found in checks.problems(script, {}, "zh"))
    script = load("en") | {"logline": "He jogs"}
    assert checks.problems(script, {}, "en") == []   # nobody hears the logline


@pytest.mark.parametrize("value, found", [
    ({"type": "stat", "big": "20th", "label": "x" * 75}, None), ({"type": "stat", "big": "20th", "label": "x" * 76}, "at most 75"), ({"type": "stat", "big": "x" * 8, "label": "x"}, None),
    ({"type": "stat", "big": "i" * 9, "label": "x"}, "at most 8 characters"), ({"type": "stat", "big": "x" * 11, "label": "x"}, "at most 10"),
    ({"type": "list", "title": "x" * 30, "items": ["x" * 46] * 5}, None), ({"type": "list", "title": "x" * 31, "items": ["x"]}, "at most 30"),
    ({"type": "list", "title": "x", "items": ["x" * 47]}, "at most 46"), ({"type": "list", "title": "x", "items": ["x"] * 6}, "1 to 5"), ({"type": "list", "title": "x", "items": []}, "1 to 5"),
    ({"type": "title", "title": "x" * 44, "subtitle": "x" * 60}, None), ({"type": "title", "title": "x" * 45}, "at most 44"), ({"type": "title", "title": "x", "subtitle": "x" * 61}, "at most 60"),
    ({"type": "score", "away": {"name": "A", "score": 2}, "home": {"name": "B", "score": 3}, "note": "x" * 70}, None),
    ({"type": "score", "away": {"name": "A", "score": 2}, "home": {"name": "B", "score": 3}, "note": "x" * 71}, "at most 70"),
    ({"type": "score", "away": {"name": "A", "score": "2"}, "home": {"name": "B", "score": 3}}, "whole number"), ({"type": "score", "away": "A 2", "home": {"name": "B", "score": 3}}, "an object"),
    ({"type": "chart"}, "type must be one of")])
def test_the_limits_of_each_card(value, found):
    got = [one for one in problems(card(**value)) if "segment 2 card" in one]
    assert (got == [] if found is None else len(got) == 1 and found in got[0]), got


def test_a_chinese_character_counts_as_two_letters():
    big = lambda text: [one for one in problems(card(type="stat", big=text, label="说明"), "zh") if "segment 2 card" in one]
    assert big("倒数第一名") == [] and "at most 10" in big("倒数第一名次")[0]


def test_a_hook_is_at_most_34_letters_or_17_chinese_characters():
    def hook(text):
        return lambda script: script["segments"][0].update(hook=text)
    assert problems(hook("H" * 34)) == [] == problems(hook("曼" * 17), "zh")
    assert "34" in problems(hook("H" * 35))[0] and "34" in problems(hook("曼" * 18), "zh")[0]


def test_a_chinese_set_is_in_chinese_with_names_from_the_facts():
    found = problems(line("The last time was 1936.", 1), "zh") + problems(lambda script: script["names"].append({"en": "Lionel Messi", "zh": "梅西"}), "zh")
    assert any("segment 2 line 1" in one and "Chinese" in one for one in found) and any("Lionel Messi" in one for one in found)


def test_a_chinese_set_without_names_is_refused():
    assert any("names" in found for found in problems(lambda script: script.pop("names"), "zh"))


@pytest.mark.parametrize("value, english, chinese", [
    ({"type": "title", "title": "T", "subtitle": "S"}, "T / S", "T / S"), ({"type": "title", "title": "T"}, "T", "T"),
    ({"type": "stat", "big": "20th", "label": "of 20"}, "big number 20th: of 20", "大数字 20th：of 20"), ({"type": "list", "title": "T", "items": ["a", "b"]}, "T: a; b", "T：a；b"),
    ({"type": "score", "away": {"name": "A", "score": 2}, "home": {"name": "B", "score": 3}, "note": "n"}, "FINAL: A 2, B 3 (n)", "全场比分：A 2，B 3（n）"),
    ({"type": "score", "away": {"name": "A", "score": 0}, "home": {"name": "B", "score": 0}}, "FINAL: A 0, B 0", "全场比分：A 0，B 0")])
def test_a_card_in_words_for_the_script_book(value, english, chinese):
    assert (checks.describe(value, "en"), checks.describe(value, "zh")) == (english, chinese)


# ---------------------------------------------------------------- the prompts

@pytest.mark.parametrize("text, turns", [
    ("That's not a stat; that's an antique.", 1), ("That's not a run of form. That's a cry for help.", 1), ("The net is not a net; it's a suggestion.", 1),
    ("This isn’t a plan, it’s a group chat.", 1), ("He is not a striker, he is a phone.", 1), ("It's not over. The post saved them.", 0), ("They are not safe yet, but it's close.", 0),
    ("That's not a total; that's a phone number. That's not a plan; that's a meme.", 2)])
def test_a_not_this_but_that_joke_is_counted(text, turns):
    assert len(checks.TURN["en"].findall(text)) == turns


@pytest.mark.parametrize("text, turns", [("这不是球票，是迟到的年终奖。", 1), ("这不是计划书，这是天气预报。", 1), ("不是努力，而是奖杯柜得定制。", 1), ("你是不是在追球，是不是没睡？", 0), ("他不是不想赢。", 0)])
def test_a_not_this_but_that_joke_is_counted_in_chinese(text, turns):
    assert len(checks.TURN["zh"].findall(text)) == turns


def test_the_not_this_but_that_joke_is_used_twice_at_most():
    def turns(count, facts=None):
        script = load("en")
        for segment in script["segments"]:
            segment["lines"][0]["text"] = "Hello."
            segment["lines"][1:] = []
        for segment in script["segments"][:count]:
            segment["lines"][0]["text"] = "That's not a team; that's a carol service."
        return checks.problems(script, facts or {}, "en")
    assert turns(8, {"fetched": "2026-12-24T13:46Z"}) == [] and turns(3, {"fetched": "2026-12-25T06:17Z"})   # a set from before the rule is left alone
    assert turns(2) == [] and len(turns(3)) == 1 and "3 times" in turns(3)[0] and "segment 3 line 1" in turns(3)[0]


def test_the_writer_reads_what_the_show_already_told_about_the_club():
    united, other = {"games": [], "sections": [{"title": "Manchester United: results this season", "lines": ["x"]}]}, {"games": [], "sections": [{"title": "Real Sociedad: results this season", "lines": ["x"]}]}
    for language, words in (("en", "ALREADY TOLD"), ("zh", "【已经讲过】")):
        story, told = sheet()["story"], load(language)["segments"][2]["lines"][1]["text"]
        prompt = prompts.script({"story": story} | united, language, None)
        assert words in prompt and told in prompt.split(words)[1].split(json.dumps(load(language)["title"], ensure_ascii=False))[0]
        assert words not in prompts.script({"story": story} | other, language, None)


def sheet(**story):
    return {"story": {"title": "Bottom at Christmas", "why": "", "angle": "a giant brought low", "hook": "", "joke": ""} | story, "games": [],
            "sections": [{"title": "The match", "lines": ["Arsenal 3, Manchester United 2 (FT)"]}, {"title": "News", "lines": ["one", "two"]}]}


@pytest.mark.parametrize("language, note", [("en", "The producer asks: focus on the manager"), ("zh", "制片人的要求：focus on the manager")])
def test_a_prompt_has_the_story_the_facts_the_note_and_the_example(language, note):
    prompt = prompts.script(sheet(note="focus on the manager"), language, None)
    assert "title: Bottom at Christmas\nangle: a giant brought low\n" in prompt and "why:" not in prompt and note in prompt
    assert "THE MATCH\n- Arsenal 3, Manchester United 2 (FT)\n\nNEWS\n- one\n- two" in prompt
    assert json.dumps(load(language)["logline"], ensure_ascii=False) in prompt and f'"title": "{prompts.CLEAR[language]["title"]}"' in prompt and '"card"' in prompt and "graphic" not in prompt and '"games"' not in prompt
    assert note[:6] not in prompts.script(sheet(), language, None)


def test_a_chinese_set_adapts_the_english_one_or_starts_from_the_facts():
    english = load("en")
    alone, adapted = prompts.script(sheet(), "zh", None), prompts.script(sheet(), "zh", english)
    assert english["segments"][0]["lines"][0]["text"] in adapted and english["segments"][0]["lines"][0]["text"] not in alone
    assert '"adaptation"：8 到 14 条' in adapted and '"adaptation"' not in alone and '"names"' in alone and "{" + "english}" not in adapted


def test_a_hand_written_say_stays_out_of_the_prompts():
    script = load("en")
    script["segments"][0]["lines"][0]["say"] = "read me aloud"
    assert '"say"' not in prompts.script(sheet(), "zh", script) and "read me aloud" not in prompts.script(sheet(), "zh", script)


def test_the_prompts_say_the_lengths_that_the_checks_use():
    title, stat, listed = (checks.CARDS[kind] for kind in ("title", "stat", "list"))
    items = listed["items"]
    for words in (f"subtitle: at most {title['subtitle?']} characters", f"big: at most {checks.BIG} characters, label: at most {stat['label']}",
                  f"title: at most {listed['title']} characters; at most {items[1]} items of at most {items[2]} characters", f"at most {checks.HOOK} characters"):
        assert words in prompts.ENGLISH, words
    for words in (f"subtitle 最多 {title['subtitle?'] // 2} 个汉字", f"big 最多 {stat['big'] // 2} 个汉字或 {checks.BIG} 个字符", f"最多 {stat['label']} 个字母的宽度", f"title 最多 {listed['title']} 个字母的宽度",
                  f"最多 {items[1]} 条，每条最多 {items[2]} 个字母的宽度", f"最多 {checks.HOOK // 2} 个汉字"):
        assert words in prompts.CHINESE, words
    assert all(mood in prompt for mood in scripts.MOODS for prompt in (prompts.ENGLISH, prompts.CHINESE))


def test_the_prompts_keep_the_shows_rules():
    for words in ("never finished a jog", "not any real comedian", "never mean about a", "Never exaggerate with numbers", "Never cite a source on stage", "yes/no question", "Max's own life",
                  f"at most {checks.TURNS} times"):
        assert words in prompts.ENGLISH, words
    for words in ("一次步都没跑完过", "不是任何真实的喜剧演员", "不许编造", "不要用数字夸张", "不涉及政治", "先核对时间", "麦克斯自己的生活", f"最多 {checks.TURNS} 次"):
        assert words in prompts.CHINESE, words
    assert "not cricket" in prompts.TOPICS and "never with jogging" in prompts.TOPICS and "/pick 2 chinese" in prompts.INTRO


# ---------------------------------------------------------------- the engine's write command

BEST = [{"part": 3, "from": 1, "to": 2}, {"part": 5, "from": 1, "to": 2}]   # the clips that the model gives for the Short

@pytest.fixture
def desk(tmp_path, monkeypatch):
    """Runs `write` on a pick with the example's facts and these model answers: the exit code, the prompts, the episodes' folder and made.json."""
    monkeypatch.setattr(write, "WAIT", 0)
    known = {key: value for key, value in load("en", "facts").items() if key in ("source", "games", "sections")} | {"sources": []}
    monkeypatch.setattr(sources, "facts", lambda topic: known)

    def use(*answers, languages=("en", "zh")):
        asked = []

        def answer(prompt, *more):
            if prompt.startswith("Choose the best moments"):   # for the Short, once a set has passed
                return {"clips": BEST}
            asked.append(prompt)
            return copy.deepcopy(answers[len(asked) - 1])
        monkeypatch.setattr(llm, "chat_json", answer)
        pick, made = tmp_path / "topic.json", tmp_path / "made.json"
        topic = {"title": "A pitch", "sources": [{"key": "soccer/eng.1:401879204", "path": "soccer/eng.1", "score": "Manchester United 2, Arsenal 3 (FT)"}]}
        pick.write_text(json.dumps({"episode": "2026-12-22-united", "day": "2026-12-22", "number": 1, "languages": list(languages), "topic": topic}))
        code = main(["write", "--show", str(FOLDER), "--pick", str(pick), "--root", str(tmp_path / "episodes"), "--made", str(made)])
        return code, asked, tmp_path / "episodes", json.loads(made.read_text())
    return use


def test_both_languages_are_made_and_the_chinese_set_adapts_the_english(desk):
    code, asked, root, made = desk(load("en"), load("zh"))
    assert code == 0 and [path.name for path in sorted(root.iterdir())] == ["2026-12-22-united", "2026-12-22-united-zh"] and len(asked) == 2
    assert "【英文版】" in asked[1] and load("en")["title"] in asked[1] and made["marker"] == "<!-- bounce-back-story soccer/eng.1:401879204 2026-12-22 -->"
    chinese = json.loads((root / "2026-12-22-united-zh" / "script.json").read_text(encoding="utf-8"))
    english = json.loads((root / "2026-12-22-united" / "script.json").read_text(encoding="utf-8"))
    assert english["short"] == BEST and "short" not in chinese   # only the English set has a Short
    assert chinese["lang"] == "zh" and chinese["adapted_from"] == "2026-12-22-united" and chinese["names"] and chinese["adaptation"]


def test_one_language_failing_leaves_the_other(desk):
    code, _, root, made = desk(load("en"), {}, {}, {})
    assert code == 0 and [path.name for path in root.iterdir()] == ["2026-12-22-united"] and [one["language"] for one in made["failed"]] == ["zh"]


def test_harmless_slips_in_the_answer_are_put_right(desk):
    answer = load("en")
    answer["segments"][0]["lines"][0]["beat"] = None
    answer["segments"][0]["games"] = ["401879204"]
    (score,) = [one["card"] for one in answer["segments"] if one["card"]["type"] == "score"][:1]
    score["home"]["score"] = str(score["home"]["score"])
    code, asked, root, _ = desk(answer, languages=("en",))
    script = json.loads((root / "2026-12-22-united" / "script.json").read_text(encoding="utf-8"))
    assert code == 0 and len(asked) == 1 and "games" not in script["segments"][0] and "beat" not in script["segments"][0]["lines"][0]


def test_a_second_try_is_told_what_was_wrong(desk):
    bad = load("en")
    bad["segments"][0]["hook"] = "H" * 40
    code, asked, _, _ = desk(bad, load("en"), languages=("en",))
    assert code == 0 and asked[1].startswith(asked[0]) and "segment 1 hook" in asked[1]


# ---------------------------------------------------------------- the title and the hashtags

def loan(title, language="en", fetched="2026-12-27T00:00Z", pitch="ARSENAL'S VINICIUS LOAN IDEA"):
    """What the show says of this title, for a story about a loan."""
    script = {"title": title, "logline": "L", "end_card": ["E"], "segments": []}
    facts = {"fetched": fetched, "story": {"title": pitch}, "sections": [{"title": "News", "lines": ["A loan for Vinícius Júnior tempts Arsenal’s board in January."]}]}
    return checks.problems(script, facts, language)


@pytest.mark.parametrize("title", ["Arsenal Want to Borrow Vinicius", "Vinícius: One Careful Owner", "Arsenal's January Sale", "x" * 52 + " Arsenal"])
def test_a_title_that_names_the_story_is_fine(title):
    assert loan(title) == []


def test_a_title_must_tell_the_story_to_people_who_have_not_heard_of_it():
    (found,) = loan("The Borrowed Flagship")
    assert found.endswith("""what happened, such as "Arsenal's Vinicius Loan Idea\"""") and loan("Sale of the January") != []   # a month is nobody's name
    assert loan("The Borrowed Flagship", pitch="A loan idea") == loan("The Borrowed Flagship", pitch="") == [found.split(", such as")[0]]   # never one that is no better
    assert loan("ARSENAL WANT VINICIUS") == ["title must not be in capitals"] and loan("x" * 53 + " Arsenal") == ["title has 61 letters; at most 60"]


def test_older_and_chinese_titles_stay():
    assert loan("The Borrowed Flagship", fetched="2026-12-26T23:59Z") == loan("借来的旗舰机", "zh") == []


def test_the_prompts_ask_for_a_clear_title_and_the_example_follows_the_rules():
    english, facts = prompts.script(sheet(), "en", None), load("en", "facts") | {"fetched": "2026-12-27T00:00Z"}
    assert f"most {checks.TITLE} letters" in english and "video's cover" in english and '"hashtags": [' in english
    assert "视频封面" in prompts.script(sheet(), "zh", None) and "hashtags" not in prompts.script(sheet(), "zh", None)
    today = prompts.CLEAR["en"]
    assert problems(lambda script: script.update(title=today["title"]), facts=facts) == []
    assert scripts.hashtags(SHOW, today["hashtags"], facts) == ["ManchesterUnited", "PremierLeague", "Comedy"]
