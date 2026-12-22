"""Norbert's sets: the facts, the checks, the prompt and the write command, with made-up feeds and a replaced model."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

SHOW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHOW))
from safemode import facts  # noqa: E402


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
