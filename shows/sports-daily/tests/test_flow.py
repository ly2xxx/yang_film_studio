"""Offline tests for the Bounce Back daily flow: topics, the pick, and the script checks.

    pip install pytest pillow reportlab numpy && python -m pytest -q shows/sports-daily/tests
"""
import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
EPISODE = TOOLS.parent / "episodes" / "2026-12-22-man-united"
sys.path.insert(0, str(TOOLS))

import llm  # noqa: E402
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
    day, data = topics.read_topics(body)
    assert day == "2026-12-22" and data[0]["key"] == "soccer/eng.1:401879204"


def test_topics_take_the_models_angles_and_ignore_unknown_stories(monkeypatch):
    monkeypatch.setenv("OLLAMA_API_KEY", "test")
    monkeypatch.setattr(llm, "chat_json", lambda prompt, timeout=300: {"topics": [
        {"key": "made-up", "title": "Nope"},
        {"key": "soccer/eng.1:401879204", "title": "Bottom at Christmas", "why": "w", "angle": "a", "hook": "H", "joke": "j"}]})
    chosen = topics.suggest(topics.gather(__import__("datetime").date(2026, 12, 22), fetch=fake_fetch))
    assert [c["title"] for c in chosen] == ["Bottom at Christmas"]
    assert "**Comedy angle:** a" in topics.markdown(__import__("datetime").date(2026, 12, 22), chosen)


@pytest.mark.parametrize("comment, expected", [("/pick 2", (2, "")), ("/pick #3 focus on the manager", (3, "focus on the manager"))])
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
    ("twenty-first", {21}), ("3-2 after 7 minutes", {2, 3, 7}), ("the fifth defeat", {5})])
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


@pytest.mark.parametrize("text, expected", [("十三次", {13}), ("三十四分之四", {34, 4}), ("第二十一名", {21}), ("一九三六", {1936}), ("两场", {2})])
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
