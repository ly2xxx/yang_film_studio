"""Tonight's stories: grouping, the fallback, markers and the issue's text. The model is replaced."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from safemode import llm, topics  # noqa: E402

DAY = dt.date(2026, 12, 22)


def item(n=1, title="A title", words=100, source="Ars Technica", section="Tech", date="2026-12-22T10:00:00+00:00", **more):
    return {"key": f"ars:{n}", "source": source, "section": section, "title": title, "date": date, "url": f"https://example.com/{n}",
            "text": [" ".join(["word"] * words)], "points": 0, "comments": 0} | more


def story(*numbers, **more):
    return {"items": list(numbers), "title": f"Story {numbers[0]}", "why": "w", "angle": "a", "hook": "h", "joke": "j"} | more


@pytest.fixture
def model(monkeypatch):
    def answers(*stories):
        prompts = []
        monkeypatch.setattr(llm, "available", lambda: True)
        monkeypatch.setattr(llm, "chat_json", lambda prompt: prompts.append(prompt) or {"stories": list(stories)})
        return prompts
    return answers


def test_suggest_returns_eight_stories_with_fields(model):
    prompts = model(*[story(n) for n in range(1, 11)])
    chosen = topics.suggest([item(n) for n in range(1, 11)])
    assert len(chosen) == 8 and all({"items", "title", "why", "angle", "hook", "joke"} <= set(s) for s in chosen)
    assert '"n": 10' in prompts[0] and "Norbert" in prompts[0]


def test_suggest_drops_unknown_and_repeated_numbers(model):
    model(story(1, 1, 99), story(99), {"items": "all"}, "nonsense", story("2", None))
    assert [s["items"] for s in topics.suggest([item(1), item(2)])] == [[1], [2]]


def test_suggest_keeps_item_in_one_story(model):
    model(story(1), story(1, 2), story(1))
    assert [s["items"] for s in topics.suggest([item(1), item(2)])] == [[1], [2]]


def test_an_item_of_a_refused_story_is_free_for_the_next(model):
    model(story(1), story(1, 2))
    assert [s["items"] for s in topics.suggest([item(1, words=20), item(2)])] == [[1, 2]]


def test_suggest_keeps_at_most_six_items(model):
    model(story(*range(1, 9)))
    assert topics.suggest([item(n) for n in range(1, 9)])[0]["items"] == [1, 2, 3, 4, 5, 6]


def test_suggest_drops_short_stories_and_keeps_90_words(model):
    model(story(1, title="Two words"), story(2, title="Two words"))
    assert [s["items"] for s in topics.suggest([item(1, words=87), item(2, words=88)])] == [[2]]


@pytest.mark.parametrize("title", ["", None, "  ", ["x"]])
def test_suggest_fills_missing_title_from_first_item(model, title):
    model(story(1, title=title, why=None))
    (chosen,) = topics.suggest([item(1, title="A title")])
    assert chosen["title"] == "A title" and chosen["why"] == ""


def test_suggest_fallback_uses_ars_items_newest_first(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)
    items = [item(1, title="Old", words=89, date="2026-12-21T10:00:00+00:00"), item(2, title="Short", words=88), item(3, title="New", words=89),
             item(4, source="TechCrunch")]
    chosen = topics.suggest(items)
    assert [(s["title"], s["items"]) for s in chosen] == [("New", [3]), ("Old", [1])] and chosen[0]["joke"] == ""


def test_a_failing_or_useless_model_falls_back(monkeypatch, model, capsys):
    model(story(99))
    assert [s["items"] for s in topics.suggest([item(1)])] == [[1]]

    def broken(prompt):
        raise OSError("down")
    monkeypatch.setattr(llm, "chat_json", broken)
    assert [s["items"] for s in topics.suggest([item(1)])] == [[1]]
    assert capsys.readouterr().err.count("warning:") == 2


def test_done_keys_and_ai_first():
    text = ("<!-- safe-mode-story 2026-12-21 ai ars:K tc:5 -->\n<!-- safe-mode-story 2026-12-20 other hn:7 -->")
    assert topics.done_keys(text) == {"ars:K", "tc:5", "hn:7"} and topics.newest_kind(text) == "ai"
    assert topics.done_keys("") == set() and topics.newest_kind("") is None
    named = lambda name, section: {"title": name, "sources": [{"section": section}]}
    stories = [named("a", "AI"), named("b", "ai"), named("c", "Space"), named("d", "Tech")]
    order = lambda found, newest: [s["title"] for s in topics.order_for_marker(found, newest)]
    assert order(stories, "ai") == ["c", "a", "b", "d"]
    assert order(stories, "other") == order(stories, None) == ["a", "b", "c", "d"]
    assert order(stories[:2], "ai") == ["a", "b"] and order([], "ai") == []


def made(monkeypatch, *items):
    monkeypatch.setattr(llm, "available", lambda: False)
    return topics.suggest(list(items))


def test_markdown_ends_with_json_without_text(monkeypatch):
    found = made(monkeypatch, item(1, title="Chips [new]", text=["SECRET_ARTICLE_TEXT " * 100]))
    found[0]["sources"][0]["text"] = ["SECRET_ARTICLE_TEXT"]
    body = topics.markdown(DAY, found)
    last = body.splitlines()[-1]
    assert last.startswith("<!-- safe-mode-topics 2026-12-22 ") and last.endswith(" -->") and "SECRET_ARTICLE_TEXT" not in body
    data = json.loads(last.removeprefix("<!-- safe-mode-topics 2026-12-22 ").removesuffix(" -->"))
    assert data["topics"][0]["title"] == "Chips [new]"
    assert (data["topics"][0]["sources"][0]["url"], data["topics"][0]["sources"][0]["key"]) == ("https://example.com/1", "ars:1")
    keys = lambda value: ({*value} | {k for v in value.values() for k in keys(v)} if isinstance(value, dict)
                          else {k for v in value for k in keys(v)} if isinstance(value, list) else set())
    assert "text" not in keys(data) and "[Chips \\[new\\]](<https://example.com/1>)" in body


def test_read_topics_and_parse_pick(monkeypatch):
    found = made(monkeypatch, item(1, title="Ends --> here -- or {not} --"), item(2, title="Ünïcode 4K"))
    body = topics.markdown(DAY, found)
    assert body.count("-->") == 2   # the title in the list, and the end of the data
    assert topics.read_topics(body) == (DAY, found) == topics.read_topics(body.replace("\n", "\r\n"))
    assert topics.parse_pick("/pick 2 a note") == (2, "a note") and topics.parse_pick(" /pick #3\r\n") == (3, "")
    for wrong in ("/wrong", "/pick two", "pick 2"):
        with pytest.raises(ValueError):
            topics.parse_pick(wrong)
    marker = "<!-- safe-mode-topics 2026-12-22 %s -->"
    for wrong in ("no data", marker % "{}", marker % "[]", marker % '{"topics":[1]}', marker % '{"topics":[{"title":"x"}', marker % '{"topics":{}}',
                  "<!-- safe-mode-topics 2026-99-99 {} -->"):
        with pytest.raises(ValueError):
            topics.read_topics(wrong)


def test_no_story_tonight_still_makes_an_issue():
    body = topics.markdown(DAY, [])
    assert "No story tonight" in body and topics.read_topics(body) == (DAY, [])


@pytest.mark.parametrize("text, expected", [("Strava's $80 “Year”", "strava-s-80-year"), ("!!!", "topic"), ("a" * 80, "a" * 60)])
def test_slug(text, expected):
    assert topics.slug(text) == expected


def test_the_issue_says_when_the_model_did_not_choose(monkeypatch, model):
    model(story(1))
    assert "made without the model" not in topics.markdown(DAY, topics.suggest([item(1)]))
    monkeypatch.setattr(llm, "available", lambda: False)
    body = topics.markdown(DAY, topics.suggest([item(1)]))
    assert "made without the model" in body and "OLLAMA_API_KEY" in body and topics.read_topics(body)[1]
    assert "made without the model" not in topics.markdown(DAY, [])


def test_a_mistake_in_the_prompt_is_not_the_models(monkeypatch, model):
    model(story(1))
    monkeypatch.setattr(topics, "PROMPT", "{unknown}")
    with pytest.raises(KeyError, match="unknown"):
        topics.suggest([item(1)])
