"""Offline tests for the Bounce Back daily flow: topics, the pick, and the script checks.

    pip install pytest pillow reportlab numpy && python -m pytest -q shows/sports-daily/tests
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
EPISODE = TOOLS.parent / "episodes" / "2026-12-22-man-united"
sys.path.insert(0, str(TOOLS))

import episode  # noqa: E402
import llm  # noqa: E402
import mail  # noqa: E402
import topics  # noqa: E402
import write  # noqa: E402


def team(tid, name, score):
    return {"homeAway": "", "team": {"id": tid, "displayName": name, "shortDisplayName": name}, "score": score, "records": [], "leaders": []}


def board():
    home, away = team("359", "Arsenal", "3"), team("360", "Manchester United", "2")
    home["homeAway"], away["homeAway"] = "home", "away"
    return {"events": [{"id": "401879204", "date": "2026-12-20T16:30Z", "competitions": [{
        "date": "2026-12-20T16:30Z", "competitors": [home, away],
        "status": {"type": {"completed": True, "state": "post", "detail": "FT"}}, "headlines": []}]}]}


def article(headline, published, teams=(), event=None):
    cats = [{"type": "team", "teamId": int(t), "team": {"id": int(t), "description": n}} for t, n in teams]
    if event:
        cats.append({"type": "event", "eventId": int(event)})
    return {"headline": headline, "description": headline + ".", "published": published, "categories": cats,
            "links": {"web": {"href": "https://www.espn.com/x"}}}


def fake_fetch(url):
    if "eng.1/scoreboard" in url and "20261220" in url:
        return board()
    if "eng.1/news" in url:
        return {"articles": [
            article("United bottom at Christmas", "2026-12-21T10:00Z", [("360", "Manchester United")]),
            article("Can United avoid the drop?", "2026-12-21T12:00Z", [("360", "Manchester United"), ("359", "Arsenal")], "401879204"),
            article("Chelsea sign a striker", "2026-12-21T09:00Z", [("363", "Chelsea")]),
            article("Too old", "2026-12-10T09:00Z", [("363", "Chelsea")]),
            article("United player indicted by grand jury", "2026-12-21T11:00Z", [("360", "Manchester United")]),
        ]}
    return {"events": [], "articles": []}


def test_gather_merges_team_news_into_the_game_and_follows_the_team_in_the_news():
    stories = topics.gather(__import__("datetime").date(2026, 12, 22), fetch=fake_fetch)
    by_key = {s["key"]: s for s in stories}
    game = by_key["soccer/eng.1:401879204"]
    assert {n["headline"] for n in game["news"]} == {"United bottom at Christmas", "Can United avoid the drop?"}
    assert game["team"] == "360"
    assert "Manchester United 2, Arsenal 3" in game["score"]
    assert [s["key"] for s in stories if s["key"].startswith("soccer/eng.1:team:")] == ["soccer/eng.1:team:363"]
    assert all(n["headline"] not in ("Too old", "United player indicted by grand jury") for s in stories for n in s["news"])


def test_topics_without_a_key_rank_by_news_and_round_trip_through_the_issue(monkeypatch):
    monkeypatch.delenv("OLLAMA_API_KEY", raising=False)
    chosen = topics.suggest(topics.gather(__import__("datetime").date(2026, 12, 22), fetch=fake_fetch))
    body = topics.markdown(__import__("datetime").date(2026, 12, 22), chosen)
    assert "/pick" in body and "No comedy angles today" in body
    day, lang, data = topics.read_topics(body)
    assert day == "2026-12-22" and lang == "all" and data[0]["key"] == "soccer/eng.1:401879204"


def test_topics_take_the_models_angles_and_ignore_unknown_stories(monkeypatch):
    monkeypatch.setenv("OLLAMA_API_KEY", "test")
    monkeypatch.setattr(llm, "chat_json", lambda prompt, timeout=300: {"topics": [
        {"key": "made-up", "title": "Nope"},
        {"key": "soccer/eng.1:401879204", "title": "Bottom at Christmas", "why": "w", "angle": "a", "hook": "H", "joke": "j"}]})
    chosen = topics.suggest(topics.gather(__import__("datetime").date(2026, 12, 22), fetch=fake_fetch))
    assert [c["title"] for c in chosen] == ["Bottom at Christmas", "Chelsea sign a striker"]   # its choice first, then topped up
    assert "**Comedy angle:** a" in topics.markdown(__import__("datetime").date(2026, 12, 22), chosen)


@pytest.mark.parametrize("comment, expected", [
    ("/pick 2", (2, "", "")), ("/pick #3 focus on the manager", (3, "", "focus on the manager")),
    ("/pick 2 chinese", (2, "zh", "")), ("/pick 2 English: focus on the manager", (2, "en", "focus on the manager")),
    ("/pick 2 中文\nfocus on the manager", (2, "zh", "focus on the manager")), ("/pick 2 all", (2, "all", ""))])
def test_parse_pick(comment, expected):
    assert topics.parse_pick(comment) == expected


def test_parse_pick_rejects_other_comments():
    with pytest.raises(SystemExit):
        topics.parse_pick("nice one")


def test_read_topics_accepts_only_a_date():
    with pytest.raises(SystemExit):
        topics.read_topics("<!-- bounce-back-topics $(whoami)\n[]\n-->")


def test_slug_cuts_at_a_word():
    assert topics.slug("Arsenal hold on to leave Man United bottom at Christmas") == "arsenal-hold-on-to-leave-man-united"


@pytest.mark.parametrize("text, expected", [
    ("Nineteen thirty-six!", {1936}), ("thirteen titles", {13}), ("four of the 34", {4, 34}),
    ("twenty-first", {21}), ("3-2 after 7 minutes", {2, 3, 7}), ("the fifth defeat", {5}),
    ("Two million fans", {2000000}), ("2.5 million", {2500000}), ("£50m", {50000000}), ("50m", {50000000}), ("a hundred goals", {100}),
    ("two hundred thousand", {200000}), ("3亿", {300000000}), ("三亿五千万", {350000000}), ("2.3 goals", {2.3}), ("hundreds of fans", set()),
    ("50k and £2bn", {50000, 2000000000}), ("1,204 runs", {1204}), ("a hundred and eighty", {180}), ("two hundred, three times", {200, 3}),
    ("two thousand and twenty-six", {2026}), ("nineteen point four overs", {19.4}), ("two point five million", {2500000}),
    ("场均两点五个", {2.5}), ("八点四十开球", {8, 40}), ("凌晨三点一个人看球", {3, 1}), ("六点一起床", {6, 1}), ("晚上八点五个人", {8, 5}),
    ("差一点三个人", {3}), ("half a million fans", {500000}), ("a quarter of a million", {250000}), ("seven and a half million", {7500000}), ("one hundred fans and three dogs", {100, 3})])
def test_numbers(text, expected):
    assert write.numbers(text) == expected


def facts_and_script():
    return (json.loads((EPISODE / "facts.json").read_text()), json.loads((EPISODE / "script.json").read_text()))


def test_the_hand_written_set_passes_its_own_facts():
    facts, script = facts_and_script()
    problems, _ = write.check(script, facts)
    assert problems == []


def test_an_invented_number_is_a_problem():
    facts, script = facts_and_script()
    script["segments"][0]["lines"][0]["text"] = "Fifty-seven titles!"
    script["segments"][2]["graphic"]["big"] = "99"
    problems, _ = write.check(script, facts)
    assert any("line 1: 57 not in the facts" in p for p in problems)
    assert any("segment 3 card: 99 not in the facts" in p for p in problems)


def test_a_bad_shape_is_a_problem():
    facts, script = facts_and_script()
    script["segments"][1]["lines"][0]["mood"] = "angry"
    script["segments"][2]["graphic"] = {"type": "stat", "big": "2"}
    problems, _ = write.check(script, facts)
    assert any("line 1 mood must be" in p for p in problems)
    assert any("stat card needs big, label" in p for p in problems)


def test_write_retries_with_the_problems_then_saves(tmp_path, monkeypatch):
    facts, script = facts_and_script()
    (tmp_path / "facts.json").write_text(json.dumps(facts))
    bad = json.loads(json.dumps(script))
    bad["segments"][0]["lines"][0]["text"] = "Fifty-seven titles!"
    prompts = []
    monkeypatch.setattr(llm, "chat_json", lambda prompt, timeout=300: (prompts.append(prompt), [bad, script][len(prompts) - 1])[1])
    assert write.write(tmp_path, {"note": "focus on 1936"}) == 0
    assert len(prompts) == 2 and "57 not in the facts" in prompts[1] and "The producer asks: focus on 1936" in prompts[0]
    saved = json.loads((tmp_path / "script.json").read_text())
    assert saved["episode"] == tmp_path.name and saved["show"] == "Bounce Back"
    assert json.loads((tmp_path / "check.json").read_text())["tries"] == 2


def test_write_gives_up_after_three_tries(tmp_path, monkeypatch):
    facts, script = facts_and_script()
    (tmp_path / "facts.json").write_text(json.dumps(facts))
    script["segments"][0]["lines"][0]["text"] = "Fifty-seven titles!"
    monkeypatch.setattr(llm, "chat_json", lambda prompt, timeout=300: script)
    assert write.write(tmp_path, {}) == 1
    assert not (tmp_path / "script.json").exists()
    assert json.loads((tmp_path / "check.json").read_text())["problems"]


ZH = TOOLS.parent / "episodes" / "2026-12-22-man-united-zh"


@pytest.mark.parametrize("text, expected", [("十三次", {13}), ("三十四分之四", {34, 4}), ("第二十一名", {21}), ("一九三六", {1936}), ("两场", {2}),
                                            ("百分之五十", {50}), ("七八个人", {7, 8}), ("千万别走，乱七八糟，像双十一", set()), ("五万人", {50000}), ("7.5万", {75000})])
def test_chinese_numbers(text, expected):
    assert write.numbers(text) == expected


def test_the_chinese_set_passes_the_same_facts():
    facts, script = json.loads((ZH / "facts.json").read_text()), json.loads((ZH / "script.json").read_text())
    assert write.check(script, facts)[0] == []
    script["segments"][0]["lines"][0]["text"] = "拿过九十九次英超冠军。"
    assert any("99 not in the facts" in p for p in write.check(script, facts)[0])


def test_chinese_lines_break_between_characters_and_keep_punctuation():
    import book
    pieces = book.tokens("门柱！就是“谢谢惠顾”。B费 2球")
    assert pieces[:3] == ["门", "柱！", "就"] and "“谢" in pieces and pieces[-2:] == [" 2", "球"]
    lines = book.wrap_with(len, "上一次曼联圣诞节在顶级联赛垫底……是1936年。", 8)
    assert all(not line.startswith(("…", "。", "，")) for line in lines) and "".join(lines) == "上一次曼联圣诞节在顶级联赛垫底……是1936年。"
    assert book.wrap_with(len, "two words here", 9) == ["two words", "here"]


# --- the language switch, both books, and a daily run that nothing optional can stop ---

@pytest.fixture
def story(tmp_path, monkeypatch):
    """A picked story with its facts, and a model that answers with the two hand-written sets."""
    monkeypatch.setattr(write, "WAIT", 0)
    facts, english = facts_and_script()
    (tmp_path / "facts.json").write_text(json.dumps(facts))
    chinese = json.loads((ZH / "script.json").read_text())
    prompts = []

    def answer(prompt, timeout=300):
        prompts.append(prompt)
        return json.loads(json.dumps(chinese if "触底反弹" in prompt else english))
    monkeypatch.setattr(llm, "chat_json", answer)
    topic = {"key": "soccer/eng.1:401879204", "episode": "2026-12-22-united", "language": "all", "note": ""}
    return tmp_path, topic, prompts


def made_by(story, **changes):
    folder, topic, _ = story
    return episode.make(topic | changes, folder / "facts.json", folder / "episodes")


@pytest.mark.parametrize("value, expected", [("All", "all"), ("Chinese", "zh"), ("english", "en"), ("", "all"), ("Klingon", "all")])
def test_language_switch(value, expected):
    assert topics.language(value) == expected


@pytest.mark.parametrize("chosen, comment, expected", [("Chinese", "/pick 1", "zh"), ("Chinese", "/pick 1 all", "all"), ("", "/pick 1", "all")])
def test_a_pick_follows_the_days_language_unless_it_names_one(tmp_path, monkeypatch, chosen, comment, expected):
    monkeypatch.setattr(topics, "gather", lambda day, real=topics.gather: real(day, fetch=fake_fetch))
    monkeypatch.setattr(topics.done_stories, "__defaults__", (tmp_path,))
    monkeypatch.delenv("OLLAMA_API_KEY", raising=False)
    assert topics.main(["find", "--date", "2026-12-22", "--out-dir", str(tmp_path), "--language", chosen]) == 0
    assert topics.main(["pick", "--body-file", str(tmp_path / "topics.md"), "--comment", comment, "--out", str(tmp_path / "t.json")]) == 0
    assert json.loads((tmp_path / "t.json").read_text())["language"] == expected


def test_a_story_already_made_is_not_suggested_again(tmp_path):
    stories = topics.gather(__import__("datetime").date(2026, 12, 22), fetch=fake_fetch)
    done = topics.done_stories("a pull request\n<!-- bounce-back-story soccer/eng.1:team:363 -->\n", tmp_path)
    assert [s["key"] for s in stories if not topics.is_done(s, done)] == ["soccer/eng.1:401879204"]
    in_repository = topics.done_stories("")   # the Man United episode is one story: its game is done
    assert [s["key"] for s in stories if not topics.is_done(s, in_repository)] == ["soccer/eng.1:team:363"]


def test_all_makes_both_and_the_chinese_set_adapts_the_english(story):
    made = made_by(story)
    assert [(b["lang"], Path(b["folder"]).name) for b in made["books"]] == [("en", "2026-12-22-united"), ("zh", "2026-12-22-united-zh")]
    chinese = json.loads((Path(made["books"][1]["folder"]) / "script.json").read_text())
    assert chinese["lang"] == "zh" and chinese["adapted_from"] == "2026-12-22-united" and chinese["adaptation"] and chinese["names"]
    assert "There is no twenty-first" in story[2][1] and "改编" in story[2][1]


@pytest.mark.parametrize("language", ["en", "zh"])
def test_one_language_makes_one_book(story, language):
    made = made_by(story, language=language)
    assert [b["lang"] for b in made["books"]] == [language] and len(story[2]) == 1
    if language == "zh":   # nothing to adapt, so no notes that compare it with an English version
        script = json.loads((Path(made["books"][0]["folder"]) / "script.json").read_text())
        assert "adaptation" not in script and "adapted_from" not in script


def test_one_language_failing_leaves_the_other_and_is_reported(story, monkeypatch):
    answer = llm.chat_json
    monkeypatch.setattr(llm, "chat_json", lambda prompt, timeout=300: {"segments": []} if "触底反弹" in prompt else answer(prompt))
    made = made_by(story)
    assert [b["lang"] for b in made["books"]] == ["en"] and [f["lang"] for f in made["failed"]] == ["zh"]
    assert not (story[0] / "episodes" / "2026-12-22-united-zh").exists()
    _, pr, comment = episode.report(made)
    assert "No Chinese version" in pr and "No Chinese version" in comment and "<!-- bounce-back-story soccer/eng.1:401879204 -->" in pr


def test_the_report_links_both_books(story, monkeypatch):
    for key, value in {"REPO": "o/r", "BRANCH": "bounce-back/x-1", "ISSUE": "5", "RUN_URL": "https://run", "PR": "https://pr"}.items():
        monkeypatch.setenv(key, value)
    title, pr, comment = episode.report(made_by(story))
    assert "/ 圣诞快乐，倒数第一" in title
    for name in ("bounce-back-2026-12-22-united.pdf", "bounce-back-2026-12-22-united-zh.pdf"):
        assert f"/{name})" in pr and f"/{name})" in comment
    assert "曼联 = Manchester United" in pr and "https://pr" in comment


def test_a_second_episode_of_a_story_gets_its_own_folder_in_both_languages(story):
    made_by(story, language="zh")
    assert made_by(story)["episode"] == "2026-12-22-united-2"


def test_a_chinese_set_must_be_in_chinese_with_names_from_the_facts():
    facts, script = json.loads((ZH / "facts.json").read_text()), json.loads((ZH / "script.json").read_text())
    script["segments"][1]["lines"][0]["text"] = "The last time was 1936."
    script["names"].append({"en": "Lionel Messi", "zh": "梅西"})
    problems, _ = write.check(script, facts)
    assert any("segment 2 line 1 must be in Chinese" in p for p in problems) and any("Lionel Messi" in p for p in problems)


def test_the_models_own_pitch_is_not_a_fact():
    facts, script = facts_and_script()
    facts["story"] = {"joke": "57 titles"}
    script["segments"][0]["lines"][0]["text"] = "Fifty-seven titles!"
    assert any("57 not in the facts" in p for p in write.check(script, facts)[0])


def test_harmless_slips_in_the_answer_are_put_right():
    facts, script = facts_and_script()
    script["segments"][0]["lines"][0]["beat"] = None
    script["segments"][0]["games"] = None
    card = next(s["graphic"] for s in script["segments"] if s["graphic"]["type"] == "score")
    card["home"]["score"] = str(card["home"]["score"])
    assert write.check(write.clean(script), facts)[0] == [] and card["home"]["score"] == 3
    assert write.check(write.clean(["not", "a", "set"]), facts)[0]


def test_a_model_outage_is_retried(story, monkeypatch):
    answer, calls = llm.chat_json, []

    def flaky(prompt, timeout=300):
        calls.append(1)
        if len(calls) == 1:
            raise OSError("503")
        return answer(prompt)
    monkeypatch.setattr(llm, "chat_json", flaky)
    assert [b["lang"] for b in made_by(story, language="en")["books"]] == ["en"] and len(calls) == 2


@pytest.mark.parametrize("settings", [
    {}, {"MAIL_USERNAME": "a@b.c"}, {"MAIL_PORT": "abc"}, {"MAIL_USERNAME": "a\nb"}, {"MAIL_SERVER": "no.such.host.invalid"}, {"MAIL_TO": "not an address"}])
def test_mail_never_stops_the_show(tmp_path, monkeypatch, capsys, settings):
    base = {} if set(settings) <= {"MAIL_USERNAME"} and "\n" not in settings.get("MAIL_USERNAME", "") else \
        {"MAIL_USERNAME": "a@b.c", "MAIL_PASSWORD": "secret-word", "MAIL_TO": "a@b.c", "MAIL_SERVER": "127.0.0.1", "MAIL_PORT": "9"}
    for key in ("MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO", "MAIL_SERVER", "MAIL_PORT"):
        monkeypatch.delenv(key, raising=False)
    for key, value in (base | settings).items():
        monkeypatch.setenv(key, value)
    (tmp_path / "body.md").write_text("hello")
    assert mail.main(["--subject", "s", "--body-file", str(tmp_path / "body.md")]) == 0
    out = capsys.readouterr().out
    assert ("::warning" if base else "skipped") in out and "secret-word" not in out


def test_without_a_key_it_gives_up_at_once(tmp_path, monkeypatch):
    monkeypatch.delenv("OLLAMA_API_KEY", raising=False)
    monkeypatch.setattr(write.time, "sleep", lambda s: pytest.fail("waited for nothing"))
    (tmp_path / "facts.json").write_text((EPISODE / "facts.json").read_text())
    assert write.write(tmp_path, {}) == 1
    assert "OLLAMA_API_KEY is not set" in (tmp_path / "check.json").read_text()


# --- stories for the whole world ---

def test_american_stories_come_last_and_are_few():
    s = lambda key, league, title="t": {"key": key, "league": league, "title": title}
    stories = [s("a", "NFL"), s("b", "NBA"), s("c", "Formula 1"), s("d", "World football", "New USMNT coach"), s("e", "Premier League"), s("f", "NHL")]
    assert [x["key"] for x in topics.world_first(stories, 8, topics.US_MAX)] == ["c", "e", "a", "b"]


def test_an_american_first_choice_is_moved_down_and_the_list_filled_up(monkeypatch):
    monkeypatch.setenv("OLLAMA_API_KEY", "test")
    base = {"teams": [], "score": "", "summary": "", "news": [], "event": None}
    stories = [base | {"key": k, "league": league, "title": k} for k, league in (("nfl1", "NFL"), ("nfl2", "NFL"), ("nba", "NBA"), ("epl", "Premier League"), ("f1", "Formula 1"))]
    monkeypatch.setattr(llm, "chat_json", lambda prompt, timeout=300: {"topics": [{"key": k, "title": k} for k in ("nfl1", "nba", "nfl2", "epl")]})
    assert [t["key"] for t in topics.suggest(stories)] == ["epl", "f1", "nfl1", "nba"]


def test_news_without_a_team_is_a_story_and_an_article_counts_once():
    today = __import__("datetime").date(2026, 12, 22)
    boss = article("Who will be Ferrari's next boss?", "2026-12-22T01:00Z") | {"id": 5}
    star = article("Messi says goodbye", "2026-12-22T01:00Z") | {"id": 6}
    star["categories"] = [{"type": "athlete", "athleteId": 45843}]
    fetch = lambda url: {"articles": [boss, star]} if "f1/news" in url else {"articles": [star]} if "soccer/all/news" in url else {"events": [], "articles": []}
    assert sorted(s["key"] for s in topics.gather(today, fetch=fetch)) == ["racing/f1:athlete:45843", "racing/f1:news:5"]


def test_articles_become_facts_and_a_failed_one_is_skipped():
    import story as facts_tool
    topic = {"news": [{"id": "1", "headline": "H", "published": "2026-12-22T01:00"}, {"id": "2", "headline": "gone"}, {"id": "", "headline": "clip"}]}

    def fetch(url):
        if url.endswith("/2"):
            raise OSError("404")
        return {"headlines": [{"story": "<p>Ferrari won 1 race.</p><p>Police were called.</p>"}]}
    assert facts_tool.articles(topic, fetch) == [{"title": "Article: H (2026-12-22)", "lines": ["Ferrari won 1 race."]}]


def test_the_formula_one_table_lists_drivers_in_order():
    import story as facts_tool
    entry = lambda name, rank, pts: {"athlete": {"displayName": name}, "stats": [{"name": "rank", "displayValue": rank}, {"name": "championshipPts", "displayValue": pts}]}
    lines = facts_tool.table({"children": [{"name": "Driver Standings", "standings": {"entries": [entry("B", "2", "10"), entry("A", "1", "20")]}}]})
    assert lines == ["Driver Standings: 1. A: 20 points", "Driver Standings: 2. B: 10 points"]


def test_the_jogging_gag_is_used_once_at_most():
    facts, script = facts_and_script()
    for i in (0, 1):
        script["segments"][i]["lines"][0]["text"] += " I never finished a jog."
    assert any("jogging gag" in p for p in write.check(script, facts)[0])


def test_cricket_is_never_the_daily_story_unless_it_is_all_there_is():
    s = lambda key, league: {"key": key, "league": league, "title": "t"}
    keys = lambda *stories: [x["key"] for x in topics.world_first(list(stories), 8, topics.US_MAX)]
    assert keys(s("c1", "Cricket"), s("c2", "Cricket"), s("f1", "Formula 1"), s("epl", "Premier League")) == ["f1", "c1", "c2", "epl"]
    assert keys(s("c1", "Cricket"), s("nba", "NBA")) == ["c1", "nba"]
    assert keys(s("nba", "NBA")) == ["nba"] and keys() == []


def test_a_chinese_line_breathes_before_the_punchline_and_captions_keep_up():
    pytest.importorskip("soundfile")
    import book
    import voice
    line = "门柱！就是足球界的饮料瓶盖：“谢谢惠顾。”曼联……第20，VAR看过了。"
    said = voice.sentences(line)
    assert said == ["门柱！", "就是足球界的饮料瓶盖：", "“谢谢惠顾。”", "曼联……", "第20，VAR看过了。"]
    assert sum(len(book.tokens(s)) for s in said) == len(book.tokens(line))
    assert voice.sentences("Two-nil. Then… nothing!") == ["Two-nil.", "Then…", "nothing!"]


def test_mandarin_is_read_as_spoken():
    pytest.importorskip("soundfile")
    pytest.importorskip("jieba")
    pytest.importorskip("pypinyin")
    import voice
    read = lambda text: " ".join(s for word in voice.pinyin(text) for s in word)
    assert read("一次") == "yi2 ci4" and read("一起") == "yi4 qi3" and read("第一名") == "di4 yi1 ming2"
    assert read("一九三六年") == "yi1 jiu3 san1 liu4 nian2" and read("不错") == "bu2 cuo4"
    assert read("老板") == "lao2 ban3" and read("争冠") == "zheng1 guan4" and read("够不着") == "gou4 bu5 zhao2"


def test_scores_are_read_as_scores_in_mandarin():
    pytest.importorskip("soundfile")
    pytest.importorskip("cn2an")
    import voice
    said = {"223/3就是只出局3个人": "二百二十三比三就是只出局三个人", "4/34": "三十四分之四", "2-3输了": "二比三输了", "1–0": "一比零",
            "赢了2场，输了12场": "赢了两场，输了十二场", "第2场2比0": "第二场二比零", "7分钟": "七分钟", "1936年": "一九三六年"}
    assert {text: voice.numbers(text) for text in said} == said


def test_each_set_is_filmed_in_its_language_and_a_failed_video_never_stops_the_show(story, monkeypatch):
    ran = []

    def tool(name, folder, *args):
        ran.append((name, Path(folder).name, *args))
        if name == "animate.py":
            (Path(folder) / "half.mp4").write_bytes(b"x")
            if folder.endswith("-zh") and broken:
                raise episode.subprocess.CalledProcessError(1, name)
    monkeypatch.setattr(episode, "tool", tool)
    monkeypatch.setenv("BOUNCE_BACK_VOICE", "")
    monkeypatch.setenv("BOUNCE_BACK_VOICE_ZH", "zm_yunjian")
    broken, made = False, made_by(story)
    comment = episode.report(episode.film(made))[2]
    assert ran == [("voice.py", "2026-12-22-united"), ("animate.py", "2026-12-22-united"),
                   ("voice.py", "2026-12-22-united-zh", "--voice", "zm_yunjian"), ("animate.py", "2026-12-22-united-zh")]
    assert "**English and Chinese videos:**" in comment and "No Chinese video" not in comment
    broken = True
    _, pr, comment = episode.report(episode.film(made))
    assert "**English video:**" in pr and "**No Chinese video:**" in pr and "script book:** bounce-back-2026-12-22-united-zh.pdf" in comment
    assert not list(Path(made["books"][1]["folder"]).glob("*.mp4"))


# --- the run always finishes or says why ---

def _score_card(value):
    """The first score card in a script."""
    if isinstance(value, dict) and all(isinstance(value.get(side), dict) and "name" in value[side] for side in ("away", "home")):
        return value
    items = value.values() if isinstance(value, dict) else value if isinstance(value, list) else []
    return next((card for card in map(_score_card, items) if card), None)


def test_a_none_logline_passes_and_makes_a_book(tmp_path):
    import book
    facts, script = facts_and_script()
    script["logline"] = None
    cleaned = write.clean(script)
    assert write.check(cleaned, facts)[0] == []
    text = book.markdown(write.finish(cleaned, facts, tmp_path), facts)
    assert isinstance(text, str) and text


def test_a_number_title_becomes_text():
    _, script = facts_and_script()
    script["title"] = 20
    assert write.clean(script)["title"] == "20"


def test_a_missing_title_is_a_problem_not_an_exception():
    facts, script = facts_and_script()
    script["title"] = None
    assert "title is missing" in write.check(write.clean(script), facts)[0]


def test_an_empty_logline_is_allowed():
    facts, script = facts_and_script()
    script["logline"] = ""
    assert write.check(write.clean(script), facts)[0] == []


def test_end_card_items_and_score_card_names_become_text():
    _, script = facts_and_script()
    card = _score_card(script)
    assert card is not None
    card["away"]["name"] = card["home"]["name"] = 20
    script["end_card"] = [20]
    cleaned = write.clean(script)
    assert cleaned["end_card"] == ["20"]
    card = _score_card(cleaned)
    assert card["away"]["name"] == "20" and card["home"]["name"] == "20"


def test_the_episode_tool_times_out_after_ten_minutes(monkeypatch):
    calls = []
    monkeypatch.setattr(episode.subprocess, "run", lambda *args, **kwargs: calls.append(kwargs))
    episode.tool("write.py", "--help")
    assert calls and calls[0]["timeout"] == 600


def workflow():
    return (Path(__file__).resolve().parents[3] / ".github/workflows/bounce-back.yml").read_text(encoding="utf-8")


def test_the_topics_job_closes_older_issues_after_opening_the_new_one():
    text = workflow()
    open_at, close_at = text.index("- name: Open the topics issue"), text.index("- name: Close the older topics issues")
    assert close_at > open_at
    open_block, close_block = text[open_at:close_at], text[close_at:text.index("- name: Email the topics")]
    assert all(x in open_block for x in ("id: issue", "GITHUB_OUTPUT", "number="))
    assert "Superseded by #" not in open_block and "not_planned" not in open_block
    assert all(x in close_block for x in ("continue-on-error: true", "steps.issue.outputs.number", "bounce-back-topics", "Superseded by #", "not_planned"))


def test_the_episode_job_has_time_limits():
    text = workflow()
    step_at = text.index("- name: Collect the facts and write the sets")
    assert "timeout-minutes: 50" in text[step_at:step_at + 600]
    assert "timeout-minutes: 120" in text


def test_the_workflow_concurrency_gives_each_pick_its_own_group():
    assert ("concurrency:\n  group: bounce-back-${{ (github.event_name == 'issue_comment' || inputs.issue) && github.run_id || 'topics' }}\n"
            "  cancel-in-progress: false") in workflow()


def job(name):
    text = workflow()
    start, end = text.index("\n  topics:\n"), text.index("\n  episode:\n")
    return text[start:end] if name == "topics" else text[end:]


def steps(job):
    """The job's steps, each under its name (or the action it uses)."""
    parts = re.split(r"(?m)^      - ", job[job.index("\n    steps:\n"):])[1:]
    return {re.match(r"(?:name: |uses: |run: )([^#@\n]*)", part)[1].strip(): part for part in parts}


def script_of(job, name):
    """A step's own script, as bash gets it."""
    return textwrap.dedent(steps(job)[name].split("\n        run: ", 1)[1].removeprefix("|\n"))


def run_step(job, name, folder, **env):
    """Run a step's script in the folder, with a gh that notes its calls in gh.txt and answers 7. Gives what the run's summary shows."""
    tools, summary = folder / "bin", folder / "summary.md"
    tools.mkdir(exist_ok=True)
    (tools / "gh").write_text('#!/bin/sh\necho "$*" >> gh.txt\necho 7\n', encoding="utf-8")
    (tools / "gh").chmod(0o755)
    summary.unlink(missing_ok=True)
    kept = {key: value for key, value in os.environ.items() if key not in ("PR", "DOWNLOAD", "ISSUE", "RUN_URL", "BRANCH")}
    paths = os.pathsep.join((str(tools), str(Path(sys.executable).parent), os.environ["PATH"]))
    subprocess.run(["bash", "-e", "-o", "pipefail", "-c", script_of(job, name)], cwd=folder, check=True, env=kept | {
        "PATH": paths, "TOOLS": str(TOOLS), "REPO": "owner/repo", "GITHUB_STEP_SUMMARY": str(summary), "GITHUB_OUTPUT": str(folder / "output.txt")} | env)
    return summary.read_text(encoding="utf-8")


def test_the_topics_reach_the_summary(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out/topics.md").write_text("STORY ONE\n", encoding="utf-8")
    said = run_step(job("topics"), "Open the topics issue", tmp_path, OWNER="owner")
    assert said == "The topics issue: https://github.com/owner/repo/issues/7\n\nSTORY ONE\n"
    assert (tmp_path / "output.txt").read_text(encoding="utf-8") == "number=7\n"


def test_the_comment_no_longer_denies_a_chinese_voice():
    assert "no Chinese voice" not in workflow() and "Chinese voice" in workflow()


def test_both_jobs_and_every_step_have_a_plain_name():
    topics_job, episode_job = job("topics"), job("episode")
    assert "\n    name: 1 · Find the stories\n" in topics_job and "\n    name: 2 · Make the episode\n" in episode_job
    assert all(part.startswith("name: ") for text in (topics_job, episode_job) for part in re.split(r"(?m)^      - ", text[text.index("\n    steps:\n"):])[1:])
    assert {"Get the repository", "Set up Python", "Install what the topics need"} <= set(steps(topics_job))
    assert {"Get the repository", "Set up Python", "Install the video tools and packages", "Get the voice model", "Keep the videos and books to download"} <= set(steps(episode_job))


def show_what_was_made(tmp_path, download):
    """The step's summary for an episode in two languages: the committed script, with a stand-in video for each."""
    books = []
    for lang, name in (("en", "match"), ("zh", "match-zh")):
        folder = tmp_path / name
        if not folder.exists():
            shutil.copytree(EPISODE, folder, ignore=shutil.ignore_patterns("*.mp4", "*.pdf", "pictures", "voice"))
            (folder / "check.json").write_text('{"tries": 1, "seconds": 150, "names_to_read": []}', encoding="utf-8")
            (folder / f"bounce-back-{name}.mp4").write_bytes(b"x" * 9_050_000)
        books.append({"lang": lang, "folder": name, "video": True})
    (tmp_path / "out").mkdir(exist_ok=True)
    made = {"episode": "match", "story": "soccer/eng.1:1", "date": "2026-12-22", "number": 1, "books": books, "failed": []}
    (tmp_path / "out/made.json").write_text(json.dumps(made), encoding="utf-8")
    return run_step(job("episode"), "Show what was made", tmp_path, PR="https://example.test/pull/7", DOWNLOAD=download)


def test_show_what_was_made_shows_the_report(tmp_path):
    said = show_what_was_made(tmp_path, "")
    assert said.startswith((tmp_path / "out/report.md").read_text(encoding="utf-8")) and said.startswith("### Episode ready: ")
    assert "**Pull request to review:** https://example.test/pull/7" in said


def test_show_what_was_made_sits_between_the_pull_request_and_the_issue():
    found, order = steps(job("episode")), ["Open the pull request", "Show what was made", "Report on the issue"]
    assert [name for name in found if name in order] == order
    assert "PR: ${{ steps.pr.outputs.url }}" in found["Show what was made"] and "DOWNLOAD: ${{ steps.files.outputs.artifact-url }}" in found["Show what was made"]
    assert "        id: files\n" in found["Keep the videos and books to download"]


def test_report_on_the_issue_only_posts_the_report():
    step = steps(job("episode"))["Report on the issue"]
    assert "body=@out/report.md" in step and "episode.py report" not in step


def test_show_what_was_made_writes_the_report_table_and_download(tmp_path):
    said = show_what_was_made(tmp_path, "https://example.test/files")
    assert "\n\n| File made | Size |\n| :-- | --: |\n| bounce-back-match.mp4 | 9.1MB |\n| script.md | " in said and "facts.json" not in said
    assert said.endswith("\n\n**Download the videos and books** (kept for 30 days): https://example.test/files\n")


def test_show_what_was_made_leaves_out_an_empty_download(tmp_path):
    said = show_what_was_made(tmp_path, "")
    assert "| File made | Size |" in said and "Download the videos" not in said


def test_show_what_was_made_lists_every_book_folder(tmp_path):
    said = show_what_was_made(tmp_path, "")
    assert "| bounce-back-match.mp4 | 9.1MB |" in said and "| bounce-back-match-zh.mp4 | 9.1MB |" in said and said.count("\n| script.md | ") == 2


def test_a_failure_is_written_to_the_summary_before_it_is_posted(tmp_path):
    step = steps(job("episode"))["Report a failure"]
    assert step.index('cat out/failure.md >> "$GITHUB_STEP_SUMMARY"') < step.index("gh api")
    env = {"ISSUE": "7", "RUN_URL": "https://example.test/run"}
    assert run_step(job("episode"), "Report a failure", tmp_path, **env) == "Bounce Back episode failed: https://example.test/run\n"   # before anything is made
    (tmp_path / "out/made.json").write_text(json.dumps({"books": [], "failed": [{"lang": "en", "problems": ["12 is not in the facts"]}]}), encoding="utf-8")
    said = run_step(job("episode"), "Report a failure", tmp_path, **env)
    assert "**English**\n- 12 is not in the facts\n" in said
    assert "issues/7/comments -F body=@out/failure.md" in (tmp_path / "gh.txt").read_text(encoding="utf-8")


# --- checks that catch what the model invents ---

@pytest.mark.parametrize("text", ["Two million fans", "2.5 million", "£50m", "50m", "a hundred goals", "two hundred thousand", "3亿", "三亿五千万"])
def test_whole_amounts_are_ints(text):
    assert [type(n) for n in write.numbers(text)] == [int]
    assert [type(n) for n in write.numbers("2.3 goals")] == [float]


def test_known_numbers_reads_the_facts_the_reader_sees():
    def side(n):
        return {"name": f"Club {n}", "short": f"C{n + 1}", "score": n + 2, "record": f"{n + 3}-0", "leaders": {"goals": [f"Ann {n + 4}"]}}
    facts = {"sections": [{"title": "Top 11", "lines": ["12 wins"]}],
             "games": [{"league": "Division 13", "date": "14 May", "status": "After 15", "recap_title": "16 up", "recap": "17 down",
                        "away": side(20), "home": side(30)}]}
    assert write.known_numbers(facts) == {0, *range(11, 18), *range(20, 25), *range(30, 35)}
    assert write.known_numbers({}) == set()


def test_known_numbers_ignores_metadata_and_game_ids():
    facts = {"fetched": "08:47Z", "from": "147", "to": "247", "source": "347", "rule": "447", "story": "547", "games": [{"id": "647"}]}
    assert write.known_numbers(facts) == set()


@pytest.mark.parametrize("line, expected", [("50m", {50000000, 50}), ("50mn", {50000000, 50}), ("50k", {50000}), ("50bn", {50000000000})])
def test_known_numbers_adds_the_bare_metre_figure(line, expected):
    assert write.known_numbers({"sections": [{"title": "", "lines": [line]}]}) == expected


def test_a_number_in_the_fetched_time_is_still_invented():
    _, script = facts_and_script()
    script["segments"][0]["lines"][0]["text"] = "47"
    problems, _ = write.check(script, {"fetched": "08:47Z", "games": [{"id": "647"}]})
    assert any("line 1: 47 not in the facts" in p for p in problems)


def test_the_man_united_set_catches_two_million_fans():
    facts, script = facts_and_script()
    script["segments"][0]["lines"][0]["text"] += " Two million fans cried."
    assert any("2000000" in p for p in write.check(script, facts)[0])


def test_book_beat_words_are_the_known_sounds():
    import book
    import sfx
    assert book.BEAT_WORDS == ("rimshot", "air horn", "trombone", "groan", "gasp", "shout", "cheer", "applause", "roar", "laugh")
    assert "import sfx" not in Path(book.__file__).read_text(encoding="utf-8")
    assert all(sfx.cue(word, 1.0) is not None for word in book.BEAT_WORDS) and sfx.cue("观众大笑", 1.0) is None


def test_clean_lowercases_a_beat():
    _, script = facts_and_script()
    script["segments"][0]["lines"][0]["beat"] = "Big Laugh"
    assert write.clean(script)["segments"][0]["lines"][0]["beat"] == "big laugh"


@pytest.mark.parametrize("beat, known", [("Big laugh", True), ("audience groans, then laughs", True), ("观众大笑", False), ("", False)])
def test_a_big_laugh_passes_and_an_unknown_or_empty_beat_is_a_problem(beat, known):
    facts, script = facts_and_script()
    script["segments"][0]["lines"][0]["beat"] = beat
    found = [p for p in write.check(script, facts)[0] if p.startswith("segment 1 line 1 beat must be one of ")]
    assert found == [] if known else "laugh" in found[0]


def test_clean_removes_say_from_every_line():
    _, script = facts_and_script()
    script["segments"][0]["lines"][0]["say"] = script["segments"][0]["lines"][-1]["say"] = "spoken"
    assert all("say" not in line for seg in write.clean(script)["segments"] for line in seg["lines"])


@pytest.mark.parametrize("lang", ["en", "zh"])
def test_prompts_hide_say_and_warn_about_number_exaggeration(lang):
    facts, english = facts_and_script()
    english["segments"][0]["lines"][0]["say"] = "spoken"
    topic = {"title": "Topic", "key": "sport/league:1", "angle": "angle"}
    for text in (write.prompt(facts, topic, lang), write.prompt(facts, topic, lang, english)):
        assert '"say"' not in text and "a million times" in text and "a hundred percent" in text
    assert english["segments"][0]["lines"][0]["say"] == "spoken"   # the set itself is left alone


def test_a_hand_written_say_is_read_by_voice():
    import voice
    line = {"text": "caption", "say": "spoken"}
    assert voice._speech_text(line) == "spoken" and line["text"] == "caption"
    assert voice._speech_text({"text": "caption"}) == "caption"


@pytest.mark.parametrize("line, known, invented", [("凌晨三点一个人看球。", "", False), ("场均十点一个篮板。", "10.1", False), ("场均十点一个篮板。", "", True)])
def test_a_chinese_clock_time_is_not_an_invented_decimal(line, known, invented):
    script = json.loads((ZH / "script.json").read_text())
    script["segments"][0]["lines"][0]["text"] = line
    facts = {"sections": [{"title": "", "lines": [known]}], "games": []}
    assert any(p.startswith("segment 1 line 1: ") for p in write.check(script, facts)[0]) == invented


@pytest.mark.parametrize("kind", [["title"], {"a": 1}, None, 3])
def test_a_card_type_that_is_not_text_is_a_problem(kind):
    facts, script = facts_and_script()
    script["segments"][0]["graphic"]["type"] = kind
    assert any(p.startswith("segment 1 graphic type must be one of") for p in write.check(script, facts)[0])


# --- the right stories ---

@pytest.mark.parametrize("phrase", [
    "", "shooting 31 percent from the field", "sudden death", "bowled the death overs", "at the death", "on the court", "off court", "down the court",
    "across the court", "home court", "full court", "half court", "Centre Court", "court one", "court 3", "shooting guard", "shooting percentage",
    "shooting night", "shooting slump", "shooting streak", "three-point shooting", "free-throw shooting", "field-goal shooting", "outside shooting",
    "poor shooting", "hot shooting", "cold shooting", "jump shooting", "charged down", "charged forward", "charged upfield", "charged towards"])
def test_sensitive_ignores_ordinary_sports_phrases(phrase):
    assert topics.sensitive(phrase) is False


@pytest.mark.parametrize("text", ["arrest at the death", "He is on trial in a London court.", "A shooting outside the stadium delayed kick-off.",
                                  "The former captain died on Sunday.", "charged with assault"])
def test_sensitive_still_sees_a_sensitive_term_beside_a_sports_phrase(text):
    assert topics.sensitive(text) is True


def summary_with(**article):
    """ESPN's match summary, with this article."""
    return {"header": {"competitions": board()["events"][0]["competitions"]}, "article": article}


def test_report_drops_a_sensitive_paragraph_and_keeps_shooting():
    import story as story_tool
    summary = summary_with(story="<p>A man was arrested after the match.</p><p>They were shooting 31 percent from the field.</p>")
    assert story_tool.report(summary) == ["They were shooting 31 percent from the field."]
    assert story_tool.match(summary, "eng.1", "77")["recap"] == "They were shooting 31 percent from the field."


def test_report_without_an_article_is_empty():
    import story as story_tool
    assert story_tool.report({}) == story_tool.report({"article": {"story": ""}}) == story_tool.report({"article": {"story": None}}) == []


@pytest.mark.parametrize("headline, expected", [("Arrest after the match", ""), ("At the death", "At the death"), (None, "")])
def test_match_blanks_a_sensitive_recap_title(headline, expected):
    import story as story_tool
    assert story_tool.match(summary_with(headline=headline), "eng.1", "77")["recap_title"] == expected
    assert story_tool.match(summary_with(), "eng.1", "77")["recap_title"] == ""


@pytest.mark.parametrize("title, recap, expected", [
    ("Player arrested", "— Police came.", ("Manchester United at Arsenal", "")), ("At the death", "— A late goal.", ("At the death", "A late goal."))])
def test_gather_blanks_only_a_sensitive_recap_and_recap_title(title, recap, expected):
    def fetch(url):
        answer = fake_fetch(url)
        for event in answer.get("events", []):
            event["competitions"][0]["headlines"] = [{"shortLinkText": title, "description": recap}]
        return answer
    game = next(s for s in topics.gather(dt.date(2026, 12, 22), fetch=fetch) if s["event"] == "401879204")
    assert (game["title"], game["summary"]) == expected


def feed_story(key, *headlines, score="", **mentions):
    return {"key": key, "path": key.split(":")[0], "score": score, "news": [{"headline": h} for h in headlines],
            "mentions": {team.strip("t"): n for team, n in mentions.items()}}


def test_merge_events_merges_two_feeds_for_event_77():
    one, = topics._merge_events([feed_story("soccer/eng.1:77", "A", t359=2), feed_story("soccer/esp.1:77", "B", "A", t359=3, t360=1)])
    assert one["key"] == "soccer/eng.1:77" and one["mentions"] == {"359": 5, "360": 1}
    assert [n["headline"] for n in one["news"]] == ["A", "B"]


def test_merge_events_keeps_the_scored_story_and_its_key():
    other = feed_story("soccer/eng.1:team:360", "C")
    one, last = topics._merge_events([feed_story("soccer/eng.1:77", "A"), feed_story("soccer/esp.1:77", "B", score="1-0"), other])
    assert (one["key"], one["score"]) == ("soccer/esp.1:77", "1-0") and [n["headline"] for n in one["news"]] == ["A", "B"]
    assert last == other


def test_merge_events_does_not_merge_different_sports():
    assert len(topics._merge_events([feed_story("soccer/eng.1:77", "A"), feed_story("basketball/nba:77", "B")])) == 2


def test_gather_gives_one_story_for_a_match_in_two_feeds():
    def fetch(url):   # the Champions League feed has news about the match, without its score
        if "uefa.champions/news" in url:
            return {"articles": [article("Europe watches Arsenal", "2026-12-21T13:00Z", [("359", "Arsenal")], "401879204")]}
        return fake_fetch(url)
    stories = [s for s in topics.gather(dt.date(2026, 12, 22), fetch=fetch) if s["event"] == "401879204"]
    assert [s["key"] for s in stories] == ["soccer/eng.1:401879204"]
    assert {n["headline"] for n in stories[0]["news"]} == {"United bottom at Christmas", "Can United avoid the drop?", "Europe watches Arsenal"}


def test_done_stories_adds_the_event_key_for_a_match_marker(tmp_path):
    for marker in ("soccer/eng.1:77 2026-01-15", "soccer/eng.1:77"):
        assert topics.done_stories(f"<!-- bounce-back-story {marker} -->", tmp_path) == {"soccer/eng.1:77", "event:77"}


def test_done_stories_does_not_add_an_event_key_for_team_news(tmp_path):
    assert topics.done_stories("<!-- bounce-back-story soccer/eng.1:team:360 2026-01-15 -->", tmp_path) == {"soccer/eng.1:team:360"}


def test_is_done_accepts_the_event_key_of_a_merged_story():
    story = {"key": "soccer/eng.1:77"}
    assert topics.is_done(story, {"soccer/eng.1:77"}) and topics.is_done(story, {"event:77"}) and not topics.is_done(story, {"event:78"})
    assert not topics.is_done({"key": "soccer/eng.1:team:77"}, {"event:77"})


NEWS_KEYS = ["soccer/eng.1:team:360", "tennis/atp:athlete:42", "golf/pga:news:7"]


@pytest.mark.parametrize("key", NEWS_KEYS)
def test_done_stories_keeps_news_for_seven_days_and_undated_markers(tmp_path, key):
    today = dt.date(2026, 1, 15)
    done = lambda marked, day=today: key in topics.done_stories(f"<!-- bounce-back-story {key}{marked} -->", tmp_path, today=day)
    assert done(" 2026-01-08") and done("") and done(" 2026-01-01", None) and done(" 2026-13-45")
    assert not done(" 2026-01-07")


def test_is_done_forgets_a_team_story_after_seven_days(tmp_path):
    story, today = {"key": "soccer/eng.1:team:360"}, dt.date(2026, 1, 15)
    old, new = (f"<!-- bounce-back-story soccer/eng.1:team:360 2026-01-{day} -->" for day in ("01", "13"))
    assert not topics.is_done(story, topics.done_stories(old, tmp_path, today=today))
    assert topics.is_done(story, topics.done_stories(new, tmp_path, today=today))
    assert topics.is_done(story, topics.done_stories(new + old, tmp_path, today=today))   # the last time counts


def test_done_stories_keeps_an_old_match_marker_and_its_event_key(tmp_path):
    marker = "<!-- bounce-back-story soccer/eng.1:77 2026-01-01 -->"
    assert topics.done_stories(marker, tmp_path, today=dt.date(2026, 1, 15)) == {"soccer/eng.1:77", "event:77"}


def test_done_stories_on_empty_text_is_empty(tmp_path):
    assert topics.done_stories("", tmp_path) == set()


@pytest.mark.parametrize("date, marker", [("2026-01-15", "<!-- bounce-back-story soccer/eng.1:team:360 2026-01-15 -->"),
                                          (None, "<!-- bounce-back-story soccer/eng.1:team:360 -->")])
def test_the_topics_date_reaches_the_report_marker(story, tmp_path, date, marker):
    made = made_by(story, key="soccer/eng.1:team:360", date=date)
    assert made["date"] == date
    pr = episode.report(made)[1]
    assert marker in pr
    assert topics.done_stories(pr, tmp_path / "none", today=dt.date(2026, 1, 16)) == {"soccer/eng.1:team:360"}   # what find reads back


@pytest.mark.parametrize("marked, suggested", [("2026-12-08", True), ("2026-12-20", False)])
def test_find_checks_done_stories_with_its_day(tmp_path, monkeypatch, marked, suggested):
    monkeypatch.setattr(topics, "gather", lambda day, real=topics.gather: real(day, fetch=fake_fetch))
    monkeypatch.setattr(topics.done_stories, "__defaults__", (tmp_path,))
    monkeypatch.delenv("OLLAMA_API_KEY", raising=False)
    (tmp_path / "done.txt").write_text(f"<!-- bounce-back-story soccer/eng.1:team:363 {marked} -->")
    assert topics.main(["find", "--date", "2026-12-22", "--out-dir", str(tmp_path), "--done", str(tmp_path / "done.txt")]) == 0
    keys = [t["key"] for t in json.loads((tmp_path / "topics.json").read_text())]
    assert ("soccer/eng.1:team:363" in keys) == suggested


def test_readme_says_news_is_left_out_for_seven_days():
    text = (TOOLS.parent / "README.md").read_text(encoding="utf-8").lower()
    assert all(word in text for word in (":team:", ":athlete:", ":news:", "seven days", "undated", "match"))


# --- cards and pages that hold their text ---

@pytest.fixture
def vera(monkeypatch):
    """The drawing tools with the fonts inside reportlab, which every machine that runs these tests has."""
    import animate
    import book
    import reportlab
    fonts = Path(reportlab.__file__).parent / "fonts"
    latin = tuple(str(fonts / name) for name in ("Vera.ttf", "VeraBd.ttf", "VeraIt.ttf"))
    for name, value in (("LATIN_FONTS", latin), ("CJK_FONT", latin[0]), ("FONT", latin[0]), ("FONT_BOLD", latin[1]), ("FONT_ITALIC", latin[2]), ("LANG", "en")):
        monkeypatch.setattr(book, name, value)
    animate.font.cache_clear()
    yield book
    animate.font.cache_clear()


@pytest.fixture
def pdf_pages(vera, monkeypatch, tmp_path):
    """Builds a book and gives its pages, each a list of (height from the bottom, text)."""
    from PIL import Image
    pages = [[]]
    for name in ("drawString", "drawRightString"):
        def draw(self, x, y, text, *args, real=getattr(vera.canvas.Canvas, name), **more):
            pages[-1].append((y, text))
            return real(self, x, y, text, *args, **more)
        monkeypatch.setattr(vera.canvas.Canvas, name, draw)
    monkeypatch.setattr(vera.canvas.Canvas, "showPage", lambda self, real=vera.canvas.Canvas.showPage: (pages.append([]), real(self))[1])
    picture = tmp_path / "p.png"
    Image.new("RGB", (1280, 720), "white").save(picture)

    def build(script, facts=None):
        vera.build_pdf(tmp_path, script, facts, [picture] * len(script["segments"]), picture)
        return [page for page in pages if page]
    return build


def two_segments_with_one_name():
    script = facts_and_script()[1]
    first = script["segments"][0]
    script["segments"] = [{**first, "name": "Same", "lines": [{**first["lines"][0], "text": text}]} for text in ("Alpha unique line.", "Beta unique line.")]
    return script


def test_duplicate_segment_names_get_distinct_timeline_and_card_starts(vera):
    import animate
    script = two_segments_with_one_name()
    rows = vera.timeline(script)
    assert [r["index"] for r in rows] == [0, 1] and rows[0]["start"] < rows[1]["start"]
    show = animate.Show(script)
    assert [s["start"] for s in show.segments] == [r["start"] for r in show.rows] and len(set(s["start"] for s in show.segments)) == 2


def test_duplicate_segment_names_keep_markdown_and_pdf_pages_apart(vera, pdf_pages):
    script = two_segments_with_one_name()
    text = vera.markdown(script, None)
    assert text.count("Alpha unique line.") == text.count("Beta unique line.") == 1
    pages = [" ".join(text for _, text in page) for page in pdf_pages(script)]
    assert [("Alpha" in page, "Beta" in page) for page in pages if "unique" in page] == [(True, False), (False, True)]


def test_plain_cleans_bullet_and_accents_recursively():
    import book
    has = {ord(c): 1 for c in "· SeskoGyökers"}
    assert book.plain("Šeško •", has) == "Sesko ·" and book.plain("Gyökeres", has) == "Gyökeres"
    assert book.plain("é", {ord("e"): 1}) == "e" and book.plain("é", {ord("é"): 1}) == "é" and book.plain("•", {ord("•"): 1}) == "•"
    assert book.plain("曼 ł", has) == "曼 ł"   # no plain form in the font: left as it is
    assert book.plain({"Š": ["Šeško •", 3, "", None], "b": {"c": "Gyökeres"}}, has) == {"Š": ["Sesko ·", 3, "", None], "b": {"c": "Gyökeres"}}
    assert book.plain([], has) == [] and book.plain({}, has) == {}


def chinese_episode(folder, monkeypatch, book):
    """A Chinese episode with a name its font cannot draw, and a font that lacks what WenQuanYi Zen Hei lacks."""
    from types import SimpleNamespace
    letters = {code: 1 for code in range(0x20, 0x10000) if chr(code) not in "•ćčšžşğřőțŠĆ"}
    monkeypatch.setattr(book, "TTFont", lambda name, *a, real=book.TTFont, **k: SimpleNamespace(face=SimpleNamespace(charToGlyph=letters)) if name == "letters" else real(name, *a))
    script, facts = (json.loads((ZH / f"{name}.json").read_text()) for name in ("script", "facts"))
    script["segments"][0]["lines"][0]["text"] = "Šeško • 又没进球"
    script["segments"][0]["graphic"] = {"type": "list", "title": "Šeško", "items": ["Šeško •"]}
    facts["sections"].insert(0, {"title": "GOALS", "lines": ["Šeško 10'"]})
    folder.mkdir()
    for name, value in (("script", script), ("facts", facts)):
        (folder / f"{name}.json").write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    return folder


def test_chinese_pdf_is_drawn_plain_and_markdown_keeps_original_letters(vera, pdf_pages, monkeypatch, tmp_path):
    import animate
    from PIL import Image
    folder, shown = chinese_episode(tmp_path / "zh", monkeypatch, vera), []
    blank = Image.new("RGB", (64, 36))
    monkeypatch.setattr(animate, "Show", lambda script: shown.append(script) or type("Show", (), {"stills": lambda self: [blank] * len(script["segments"])})())
    monkeypatch.setattr(animate, "host_sheet", lambda: blank)
    before, drawn = (folder / "script.json").read_bytes(), []
    monkeypatch.setattr(vera.Pdf, "para", lambda self, text, *a, real=vera.Pdf.para, **k: drawn.append(text) or real(self, text, *a, **k))
    assert vera.main([str(folder)]) == 0
    text = "\n".join(drawn) + json.dumps(shown, ensure_ascii=False)
    assert "Sesko · 又没进球" in drawn and "Sesko 10'" in drawn and "Š" not in text and "•" not in text
    assert "Šeško • 又没进球" in (folder / "script.md").read_text(encoding="utf-8") and (folder / "script.json").read_bytes() == before


def test_chinese_animation_cleans_drawn_script_without_rewriting_files(vera, monkeypatch, tmp_path):
    import animate
    folder, shown = chinese_episode(tmp_path / "zh", monkeypatch, vera), []
    (folder / "script.md").write_text("Šeško •", encoding="utf-8")
    before = [(folder / name).read_bytes() for name in ("script.json", "script.md")]
    monkeypatch.setattr(animate, "Show", lambda script: shown.append(script) or type("Show", (), {"duration": 1.0, "render": lambda self, out: None})())
    assert animate.main([str(folder)]) == 0
    text = json.dumps(shown, ensure_ascii=False)
    assert "Sesko · 又没进球" in text and "Š" not in text and "•" not in text
    assert [(folder / name).read_bytes() for name in ("script.json", "script.md")] == before


@pytest.mark.parametrize("lang, bullet", [("en", "•"), ("zh", "·")])
def test_a_list_cards_bullet_is_one_the_font_has(vera, monkeypatch, lang, bullet):
    from PIL import Image, ImageDraw
    drawn = []
    monkeypatch.setattr(ImageDraw.ImageDraw, "text", lambda self, xy, text, **k: drawn.append(text))
    vera.set_language(lang)
    vera.screen(Image.new("RGB", (1280, 720)), {"type": "list", "title": "T", "items": ["one"]})
    assert drawn == ["T", f"{bullet}  one"]


CARD = (700, 120, 1230, 480)   # the screen card in book.screen


@pytest.fixture
def card_texts(vera, monkeypatch):
    """Draws a card and gives the (text, box) of everything written on it."""
    from PIL import Image, ImageDraw

    def draw(graphic, lang="en"):
        drawn = []
        def text(self, xy, text, font=None, real=ImageDraw.ImageDraw.text, **more):
            drawn.append((text, self.textbbox(xy, text, font=font)))
            return real(self, xy, text, font=font, **more)
        vera.set_language(lang)
        with monkeypatch.context() as patch:
            patch.setattr(ImageDraw.ImageDraw, "text", text)
            vera.screen(Image.new("RGB", (1280, 720)), graphic)
        return drawn
    return draw


def test_list_title_font_shrinks_to_fit_card(vera):
    from PIL import Image, ImageDraw
    draw = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    assert vera._fit_font(draw, "Short", 480).size == 32
    fitted = vera._fit_font(draw, "W" * 30, 480)
    assert fitted.size < 32 and draw.textlength("W" * 30, font=fitted) <= 480


@pytest.mark.parametrize("lang", ["en", "zh"])
@pytest.mark.parametrize("graphic", [
    {"type": "list", "title": "MANCHESTER UNITED: A BIG MESS!", "items": ["MANCHESTER UNITED LOST AGAIN AT HOME AND CRIED"] * 5},
    {"type": "list", "title": "Five", "items": ["Wing", "Jog", "Pie", "Bus", "Fog"]},
    {"type": "list", "title": "One", "items": ["Wing"]},
    {"type": "title", "title": "MANCHESTER UNITED ARE BOTTOM AT CHRISTMAS...", "subtitle": "after 17 games"},
    {"type": "stat", "big": "20th", "label": "MANCHESTER UNITED ARE TWENTIETH IN THE LEAGUE TABLE AT CHRISTMAS THIS YEAR!"}])
def test_the_longest_card_text_stays_on_the_card(card_texts, graphic, lang):
    drawn = card_texts(graphic, lang)
    for text, (left, top, right, bottom) in drawn:
        assert CARD[0] < left and right < CARD[2] and CARD[1] < top and bottom < CARD[3] - 4, text
    if graphic["type"] == "stat":
        assert " ".join(text for text, _ in drawn[1:]) == graphic["label"]   # no line of it is dropped


@pytest.mark.parametrize("graphic, problem", [
    ({"type": "list", "title": "A" * 30, "items": ["B" * 46]}, ""), ({"type": "list", "title": "A" * 31, "items": ["B"]}, "title"),
    ({"type": "list", "title": "A", "items": ["B", "B" * 47]}, "item"), ({"type": "stat", "big": "1", "label": "C" * 75}, ""),
    ({"type": "stat", "big": "1", "label": "C" * 76}, "label"), ({"type": "title", "title": "A" * 45}, "44"),
    ({"type": "list", "title": "曼" * 15, "items": ["曼" * 23]}, ""), ({"type": "list", "title": "曼" * 16, "items": ["曼"]}, "title")])
def test_check_uses_list_and_stat_width_limits_and_keeps_existing_limits(graphic, problem):
    facts, script = facts_and_script()
    script["segments"][1]["graphic"] = graphic
    found = [p for p in write.check(script, facts)[0] if p.startswith("segment 2 card: ") and "at most" in p]
    assert (len(found) == 1 and problem in found[0]) if problem else not found


def test_both_prompts_state_the_new_width_limits():
    facts, english = facts_and_script()
    topic = {"title": "Test", "reason": "Test"}
    for text in (write.prompt(facts, topic, "en"), write.prompt(facts, topic, "zh", english)):
        rules = [line for line in text.splitlines() if '"type": "list"' in line or '"type": "stat"' in line]
        assert all(any(limit in line for line in rules) for limit in ("30", "46", "75"))


@pytest.mark.parametrize("words", [44, 120])
def test_pdf_segment_breaks_before_footer_and_draws_above_nine_mm(vera, pdf_pages, words):
    mm, script = vera.mm, facts_and_script()[1]
    first = script["segments"][0]
    line = {**first["lines"][0], "text": " ".join(["word"] * words), "direction": "mimes it", "beat": "big laugh"}
    script["segments"] = [{**first, "name": "Same", "lines": [line] * 4}, {**first, "name": "Next"}]
    pages = [page for page in pdf_pages(script) if page[0][1] in ("1. Same", "2. Next")]
    assert [page[0][1] for page in pages][-2:] == ["1. Same", "2. Next"] and len(pages) > 2   # its heading is on each of its pages
    for page in pages:
        *body, (foot, text) = page
        assert foot == 10 * mm and "script book" in text and min(y for y, _ in body) >= 16 * mm
    assert sum(text.count("word") for page in pages for _, text in page) == 4 * words   # nothing is lost at a break


def test_a_segment_that_fits_stays_on_one_page(vera, pdf_pages):
    script = facts_and_script()[1]
    headings = [page[0][1] for page in pdf_pages(script)]
    assert [h for h in headings if h[0].isdigit()] == [f"{i}. {s['name']}" for i, s in enumerate(script["segments"], 1)]


def test_a_name_is_one_caption_word_with_and_without_its_accents(vera):
    line = "Šeško 和 Gyökeres 都没进球，2-1。"
    has = {ord(c): 1 for c in line if c not in "Šš"} | {ord("S"): 1, ord("s"): 1}
    assert vera.tokens(line)[:3] == ["Šeško", " 和", " Gyökeres"]
    assert len(vera.tokens(line)) == len(vera.tokens(vera.plain(line, has)))   # the voice counts the first, the captions the second
    assert vera.plain("ﬁve", {ord(c): 1 for c in "five"}) == "five"


# --- the voice, its model files and the linters ---

@pytest.mark.parametrize("text, said", [
    ("UFC", "U F C"), ("VAR", "V eigh R"), ("ATP", "eigh T P"), ("ERS", "E R S"), ("FIA", "F I eigh"), ("KO", "K O"), ("ODI", "O D I"), ("IPL", "I P L"),
    ("FA", "F eigh"), ("UFC VAR ATP ERS FIA KO ODI IPL FA", "U F C V eigh R eigh T P E R S F I eigh K O O D I I P L F eigh"),
    ("The FA Cup had no VAR, twice!", "The F eigh Cup had no V eigh R, twice!")])
def test_speakable_spells_each_approved_abbreviation_as_letters(text, said):
    import voice
    assert voice.speakable(text) == said


def test_speakable_spells_a_whole_capital_a_as_eigh():
    import voice
    assert voice.speakable("FA, FIA, ATP") == "F eigh, F I eigh, eigh T P"
    assert voice.speakable("A vending machine. A VAR check.") == "A vending machine. A V eigh R check."   # the article is not a letter to spell


@pytest.mark.parametrize("text", ["ufc", "Ufc", "", "NBA NFL PSG FIFA UEFA", "The KOALA had a FAN", "OK, I know"])
def test_speakable_leaves_lowercase_mixed_case_empty_and_approved_untouched(text):
    import voice
    shouted = {"The KOALA had a FAN": "The koala had a fan"}   # shouted words are still read in lower case, not spelled
    assert voice.speakable(text) == shouted.get(text, text)


def test_speakable_finds_tokens_beside_chinese_characters():
    import voice
    assert voice.speakable("看VAR回放") == "看V eigh R回放"


def test_mandarin_phonemizes_spelled_latin_runs():
    from types import SimpleNamespace
    import voice
    seen = []
    tokenizer = SimpleNamespace(vocab={}, phonemize=lambda text, lang: seen.append(text) or "")
    read = voice.mandarin(SimpleNamespace(tokenizer=tokenizer))
    read("看VAR回放")
    read("NBA")
    assert seen == ["V eigh R", "NBA"]


@pytest.fixture
def model_folder(tmp_path, monkeypatch):
    """A models folder with small files' hashes in place of the real ones, and a download that gives what `serve` holds."""
    import hashlib
    import voice
    good = {name: f"good {name}".encode() for name in voice.FILES}
    serve, fetched = dict(good), []

    def download(url, file):
        name = Path(file).name.removesuffix(".part")
        assert url == voice.RELEASE + name and Path(file).name.endswith(".part")
        fetched.append(name)
        Path(file).write_bytes(serve[name])
    monkeypatch.setenv("BOUNCE_BACK_MODELS", str(tmp_path))
    monkeypatch.setattr(voice, "SHA256", {name: hashlib.sha256(data).hexdigest() for name, data in good.items()})
    monkeypatch.setattr(voice.urllib.request, "urlretrieve", download)
    return tmp_path, good, serve, fetched


def files_in(folder):
    return {path.name: path.read_bytes() for path in folder.iterdir()}


def test_models_keeps_good_files_without_downloading(model_folder):
    import voice
    folder, good, _, fetched = model_folder
    for name, data in good.items():
        (folder / name).write_bytes(data)
    assert voice.models() == folder and not fetched and files_in(folder) == good


def test_models_downloads_missing_file_to_part_then_renames(model_folder):
    import voice
    folder, good, _, fetched = model_folder
    assert voice.models() == folder and fetched == list(voice.FILES) and files_in(folder) == good


def test_models_replaces_a_bad_existing_file(model_folder):
    import voice
    folder, good, _, fetched = model_folder
    bad = voice.FILES[0]
    for name, data in (good | {bad: b"bad"}).items():
        (folder / name).write_bytes(data)
    assert voice.models() == folder and fetched == [bad] and files_in(folder) == good


@pytest.mark.parametrize("already", [None, b"old and bad"])
def test_models_deletes_a_bad_download_and_names_it(model_folder, already):
    import voice
    folder, _, serve, _ = model_folder
    bad = voice.FILES[0]
    serve[bad] = b"bad"
    if already:
        (folder / bad).write_bytes(already)
    with pytest.raises(SystemExit, match=bad):
        voice.models()
    assert files_in(folder) == {}   # nothing wrong is left for the next run, or for the cache


def test_every_model_file_has_a_hash():
    import voice
    assert set(voice.SHA256) == set(voice.FILES) and all(len(value) == 64 for value in voice.SHA256.values())


ROOT = Path(__file__).resolve().parents[3]


def test_ruff_config_has_the_approved_select_and_ignore():
    import tomllib
    assert tomllib.loads((ROOT / "ruff.toml").read_text()) == {"lint": {"select": ["E4", "E7", "E9", "F"], "ignore": ["E731"]}}


def test_topics_markdown_has_no_placeholderless_f_string():
    import ast
    tree = ast.parse(Path(topics.__file__).read_text(encoding="utf-8"))
    specs = {id(node.format_spec) for node in ast.walk(tree) if isinstance(node, ast.FormattedValue)}   # the "02d" in {n:02d} is one too
    assert not [node.lineno for node in ast.walk(tree) if isinstance(node, ast.JoinedStr) and id(node) not in specs
                and not any(isinstance(part, ast.FormattedValue) for part in node.values)]


@pytest.mark.parametrize("name, count", [("bounce-back.yml", 6), ("lint.yml", 2)])
def test_every_action_in_bounce_back_and_lint_is_an_approved_pinned_commit(name, count):
    approved = {"actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0", "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0",
                "actions/cache@0057852bfaa89a56745cba8c7296529d2fc39830 # v4.3.0", "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2"}
    used = [line.split("uses:")[1].strip() for line in (ROOT / ".github/workflows" / name).read_text(encoding="utf-8").splitlines() if "uses:" in line]
    assert len(used) == count and set(used) <= approved
    assert all(re.fullmatch(r"actions/[a-z-]+@[0-9a-f]{40} # v[0-9.]+", ref) for ref in used)


def test_lint_workflow_has_pull_request_push_main_and_read_only_contents():
    text = (ROOT / ".github/workflows/lint.yml").read_text(encoding="utf-8")
    assert "on:\n  pull_request:\n  push:\n    branches: [main]\n" in text and "permissions:\n  contents: read\n" in text
    assert "write" not in text and "secrets." not in text


def test_lint_workflow_runs_ruff_and_sha_verified_actionlint():
    text = (ROOT / ".github/workflows/lint.yml").read_text(encoding="utf-8")
    steps = ["pip install ruff==0.17.8", "ruff check shows",
             "https://github.com/rhysd/actionlint/releases/download/v1.7.7/actionlint_1.7.7_linux_amd64.tar.gz",
             "023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757  actionlint.tar.gz\" | sha256sum -c -", "./actionlint -shellcheck= -pyflakes="]
    places = [text.find(step) for step in steps]
    assert -1 not in places and places == sorted(places)   # the hash is checked before it runs


@pytest.mark.parametrize("text, said", [("The NBA's best", "The NBA's best"), ("VAR's call", "V eigh R's call"), ("I'M DONE, DON'T ASK", "i'm done, don't ask"),
                                        ("THE FANS' CHOICE", "the fans' choice"), ("Serie A", "Serie A")])
def test_speakable_reads_an_abbreviations_possessive(text, said):
    import voice
    assert voice.speakable(text) == said


# ---------------------------------------------------------------- the third QA run

def summary_of(state, completed, scores=("", "")):
    side = lambda where, name, score: {"homeAway": where, "team": {"displayName": name}, "score": score}
    return {"header": {"competitions": [{"date": "2026-12-26T12:30Z", "status": {"type": {"state": state, "completed": completed, "detail": "Sat"}},
                                         "competitors": [side("home", "Arsenal", scores[0]), side("away", "Liverpool", scores[1])]}]}}


def facts_from(monkeypatch, tmp_path, summary, news=True):
    import story as facts
    monkeypatch.setattr(facts, "get_json", lambda url: summary if "summary?" in url else {})
    topic = {"key": "soccer/eng.1:77", "path": "soccer/eng.1", "league": "Premier League", "event": "77", "title": "Before the match",
             "news": [{"headline": "Arsenal wait for Liverpool", "description": "They meet on Saturday.", "published": "2026-12-22T10:00"}] if news else []}
    (tmp_path / "topic.json").write_text(json.dumps(topic))
    assert facts.main(["--topic", str(tmp_path / "topic.json"), "--out", str(tmp_path / "out.json")]) == 0
    return json.loads((tmp_path / "out.json").read_text())


@pytest.mark.parametrize("state, completed, scores", [("pre", False, ("", "")), ("in", False, ("1", "0"))])
def test_a_match_that_is_not_over_is_told_from_its_news_only(monkeypatch, tmp_path, state, completed, scores):
    facts = facts_from(monkeypatch, tmp_path, summary_of(state, completed, scores))
    assert facts["games"] == [] and [s["title"] for s in facts["sections"]] == ["News"]
    with pytest.raises(SystemExit, match="not over"):
        facts_from(monkeypatch, tmp_path, summary_of(state, completed, scores), news=False)


def test_a_finished_match_is_still_a_game(monkeypatch, tmp_path):
    assert facts_from(monkeypatch, tmp_path, summary_of("post", True, ("2", "1")))["games"][0]["home"]["score"] == "2"


def test_an_episode_before_the_match_leaves_the_result_for_later(story, tmp_path):
    folder, topic, _ = story
    facts = json.loads((folder / "facts.json").read_text()) | {"games": []}
    (folder / "facts.json").write_text(json.dumps(facts))
    before = topics.done_stories(f"<!-- bounce-back-story {episode.made_key(topic, facts)} 2026-12-22 -->", tmp_path, today=dt.date(2026, 12, 23))
    assert topics.is_done({"key": topic["key"], "score": ""}, before)   # not the same preview again
    assert not topics.is_done({"key": topic["key"], "score": "Arsenal 3, Manchester United 2 (FT)"}, before)
    assert episode.made_key(topic | {"score": "3-2"}, facts) == topic["key"]   # the match was over; only its summary could not be read
    assert episode.made_key(topic, {"games": [{}]}) == topic["key"]


def test_fresh_news_about_a_club_outlives_its_match(tmp_path):
    def fetch(url):
        if "eng.1/news" not in url:
            return fake_fetch(url)
        return {"articles": [article("United sack the manager", "2026-12-22T09:00Z", [("360", "Manchester United")]),
                             article("United fans on the defeat", "2026-12-21T01:00Z", [("360", "Manchester United")])]}
    marker = "<!-- bounce-back-story soccer/eng.1:401879204 2026-12-21 -->"
    left = lambda text: topics.still_to_make(topics.gather(dt.date(2026, 12, 22), fetch=fetch), topics.done_stories(text, tmp_path), topics.made_days(text, tmp_path))
    assert [s["key"] for s in left("")] == ["soccer/eng.1:401879204"]
    (club,) = left(marker)
    assert club["key"] == "soccer/eng.1:team:360" and club["title"] == "United sack the manager" and club["event"] is None
    assert club["made_before"].startswith("2026-12-21: ") and "made_before" in topics.PROMPT
    assert [n["headline"] for n in club["news"]] == ["United sack the manager"]   # what came before the episode is the old story
    assert [n["headline"] for s in left(marker.replace("-21 ", "-22 ")) for n in s["news"]] == ["United sack the manager"]   # news from later that day
    assert left(marker + "<!-- bounce-back-story soccer/eng.1:team:360 2026-12-22 -->") == []
    assert left(marker.replace(" 2026-12-21", "")) == []   # no day to count from


def test_made_days_reads_the_markers_and_the_episodes(tmp_path):
    (tmp_path / "2026-12-20-cup").mkdir()
    (tmp_path / "2026-12-20-cup" / "facts.json").write_text(json.dumps({"games": [{"id": "5"}]}))
    text = "<!-- bounce-back-story soccer/eng.1:77 2026-12-18 --><!-- bounce-back-story soccer/all:77 2026-12-19 --><!-- bounce-back-story soccer/eng.1:team:3 2026-12-19 -->"
    assert topics.made_days(text, tmp_path) == {"77": "2026-12-19", "5": "2026-12-20"}


@pytest.mark.parametrize("text, expected", [("seventeenth", 17), ("fourteenth", 14), ("nineteenth", 19), ("fortieth", 40), ("ninetieth", 90),
                                            ("fifty-first", 51), ("the hundredth", 100), ("two hundredth", 200), ("a hundred and fiftieth", 150)])
def test_every_ordinal_is_a_number(text, expected):
    assert write.numbers(text) == {expected}


@pytest.mark.parametrize("text, expected", [
    ("三万五", {35000}), ("两千五", {2500}), ("一百八", {180}), ("三亿五", {350000000}), ("三万零五", {30005}), ("一百零八", {108}), ("三万五千", {35000}),
    ("十五", {15}), ("二十五", {25}), ("一九三六", {1936}), ("1亿5000万", {150000000}), ("1亿5千万", {150000000}), ("3万5", {35000}), ("3万5千", {35000}),
    ("1万2000", {12000}), ("2.5万", {25000}), ("5千万", {50000000}), ("3亿", {300000000}), ("5万人，2026年", {50000, 2026})])
def test_everyday_chinese_amounts(text, expected):
    assert write.numbers(text) == expected


@pytest.mark.parametrize("text, expected", [("周六晚上", set()), ("上周五", set()), ("星期五", set()), ("礼拜四", set()), ("每周六", set()), ("八卦", set()),
                                            ("一周五场", {1, 5}), ("五周六场", {5, 6}), ("四面八方", set()), ("八个人", {8})])
def test_a_weekday_is_not_a_count(text, expected):
    assert write.numbers(text) == expected


def test_a_number_in_the_logline_is_checked():
    facts, script = facts_and_script()
    script["logline"] = "United lose their 987th game in a row"
    assert any(p.startswith("logline: 987") for p in write.check(script, facts)[0])
    script["logline"] = ""
    assert write.check(script, facts)[0] == []


@pytest.mark.parametrize("names", [True, 5, "Max", {"en": "Max"}])
def test_names_of_the_wrong_type_are_a_problem_not_a_crash(names):
    facts, script = facts_and_script()
    assert any("names must be a list" in p for p in write.check(script | {"names": names}, facts)[0])


@pytest.mark.parametrize("text, said", [("She won the US Open", "She won the US Open"), ("AC Milan", "AC Milan"), ("MMA and NHL", "MMA and NHL"),
                                        ("the NCAA final", "the N C eigh eigh final"), ("WHAT A GAME", "what A game"), ("BYU", "B Y U"), ("GIVE US A BREAK", "give us A break"), ("THE US OPEN", "the US open")])
def test_known_abbreviations_stay_in_capitals(text, said):
    import voice
    assert voice.speakable(text) == said


@pytest.mark.parametrize("text, said", [("Max – an armchair fan – is here.", "Max, an armchair fan, is here."), ("won 2–1", "won 2 to 1"),
                                        ("2 – 1", "2 to 1"), ("Patriots–Chiefs", "Patriots Chiefs"), ("£50m–£60m", "£50m to £60m")])
def test_a_dash_is_to_only_between_numbers(text, said):
    import voice
    assert voice.speakable(text) == said


@pytest.mark.parametrize("answer, title", [({}, "Real title"), ({"title": None}, "Real title"), ({"title": " "}, "Real title"), ({"title": "Better"}, "Better")])
def test_a_topic_keeps_its_title_when_the_model_gives_none(monkeypatch, answer, title):
    found = {"key": "a/b:1", "league": "L", "path": "a/b", "event": "1", "team": None, "teams": [], "score": "", "title": "Real title", "summary": "s", "news": []}
    monkeypatch.setenv("OLLAMA_API_KEY", "x")
    monkeypatch.setattr(llm, "chat_json", lambda prompt: {"topics": [{"key": "a/b:1", "angle": "x", "why": None} | answer]})
    (topic,) = topics.suggest([found])
    assert topic["title"] == title and topic["why"] == ""


def test_a_title_cards_subtitle_has_a_limit_and_stays_on_the_card():
    import book
    from PIL import Image
    facts, script = facts_and_script()
    limit = write.CARD_LIMITS["subtitle"]
    card = {"type": "title", "title": "Bottom at Christmas", "subtitle": ("WWWWW " * 40)[:limit]}
    script["segments"][1]["graphic"] = card
    assert write.check(script, facts)[0] == []
    script["segments"][1]["graphic"] = card | {"subtitle": card["subtitle"] + "WW"}
    assert any("subtitle" in p for p in write.check(script, facts)[0])
    draw = lambda subtitle: book.screen(image := Image.new("RGB", (1280, 720)), card | {"subtitle": subtitle}) or image
    edge = (690, 470, 1241, 491)   # the foot of the card, its border included
    assert draw(card["subtitle"]).crop(edge).tobytes() == draw("").crop(edge).tobytes()
    assert all(words in text for words, text in ((f"subtitle: at most {limit}", write.PROMPT), (f"subtitle 最多 {limit // 2}", write.PROMPT_ZH)))


@pytest.mark.parametrize("samples", [3095520, 3075361, 24001])
def test_room_tone_is_as_long_as_asked(samples):
    import sfx
    assert len(sfx.room_tone(samples / sfx.RATE)) == samples


def test_ordinary_sports_words_do_not_drop_news_or_paragraphs():
    import story as facts
    news = {"articles": [article("Alcaraz back on-court after a rest", "2026-12-21T10:00Z"), article("Player in court on a charge", "2026-12-21T10:00Z")]}
    found = topics.gather(dt.date(2026, 12, 22), fetch=lambda url: news if "tennis/atp/news" in url else {"events": [], "articles": []})
    assert [s["title"] for s in found] == ["Alcaraz back on-court after a rest"]
    text = "<p>He won on Centre Court.</p><p>He was charged by police.</p>"
    (section,) = facts.articles({"news": [{"id": "1", "headline": "h"}]}, fetch=lambda url: {"headlines": [{"story": text}]})
    assert section["lines"] == ["He won on Centre Court."]


def test_the_issue_comment_carries_the_marker_too(story):
    _, pr, comment = episode.report(made_by(story, date="2026-12-22"))
    marker = "<!-- bounce-back-story soccer/eng.1:401879204 2026-12-22 -->"
    assert marker in pr and marker in comment
    flow = (ROOT / ".github/workflows/bounce-back.yml").read_text(encoding="utf-8")
    listing = flow.split("name: List the stories already made")[1].split("- name:")[0]
    assert "/issues/comments?" in listing and 'github-actions[bot]' in listing and listing.count("out/done.txt") == 2


def test_the_email_shows_the_script_formatted():
    pytest.importorskip("markdown")
    page = mail.html("<details><summary>The English set</summary>\n\n**HOOK**\n\n> line *(mimes)*\n\n</details>\n")
    assert "<strong>HOOK</strong>" in page and "<blockquote>" in page and "<em>(mimes)</em>" in page and "**" not in page
    assert "The English set" in page and "markdown=" not in page


def test_pull_requests_to_main_run_these_tests():
    text = (ROOT / ".github/workflows/bounce-back-tests.yml").read_text(encoding="utf-8")
    assert "pull_request:\n    branches: [main]" in text and "permissions:\n  contents: read\n" in text and "secrets." not in text
    assert "pip install -r shows/sports-daily/requirements.txt pytest" in text and "python -m pytest -q shows/sports-daily/tests" in text
    pins = re.findall(r"uses: (\S+)", text)
    assert pins and all(re.fullmatch(r"actions/[a-z-]+@[0-9a-f]{40}", pin) for pin in pins)
