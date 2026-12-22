"""The feed reader, with made-up feeds: no network."""
from __future__ import annotations

import datetime as dt
import json
import sys
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from safemode import feeds  # noqa: E402

NOW = dt.datetime(2026, 12, 22, 18, 0, tzinfo=dt.timezone.utc)
FIELDS = {"key", "source", "section", "title", "date", "url", "text", "points", "comments"}


def entry(title, slug="story", hours=1, section="Tech", encoded=None, description="One sentence.", guid=""):
    body = f"<content:encoded>{escape(encoded)}</content:encoded>" if encoded is not None else ""
    return (f"<item><title>{escape(title)}</title><link>https://example.com/{section.lower()}/2026/12/{slug}/</link><guid>{escape(guid)}</guid>"
            f"<pubDate>{format_datetime(NOW - dt.timedelta(hours=hours))}</pubDate><category>{escape(section)}</category><category>Other</category>"
            f"<description>{escape(description)}</description>{body}</item>")


def rss(*entries):
    return ('<?xml version="1.0"?><rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><title>Feed</title>'
            + "".join(entries) + "</channel></rss>").encode()


def hacker_news(*hits):
    base = {"objectID": "7", "title": "A thing", "points": 12, "num_comments": 3, "created_at": "2026-12-22T17:00:00Z"}
    return json.dumps({"hits": [base | hit for hit in hits]}).encode()


class FakeFetch:
    def __init__(self, ars=rss(), techcrunch=rss(), hn=hacker_news(), fail=()):
        self.pages, self.fail = {feeds.ARS_URL: ars, feeds.TC_URL: techcrunch, feeds.HN_URL: hn}, set(fail)

    def __call__(self, url):
        if url in self.fail:
            raise OSError("down")
        return self.pages[url]


def titles(**pages):
    return [item["title"] for item in feeds.read(fetch=FakeFetch(**pages), now=NOW)]


def test_read_keeps_only_last_48_hours():
    assert titles(ars=rss(entry("New", hours=47), entry("Old", hours=49))) == ["New"]


def test_keys_and_fields_for_three_sources():
    found = feeds.read(fetch=FakeFetch(rss(entry("Ars", "big-chip", encoded="<p>Text.</p>")), rss(entry("TC", guid="https://techcrunch.com/?p=3012")),
                                       hacker_news({"objectID": "99"})), now=NOW)
    assert [item["key"] for item in found] == ["ars:big-chip", "tc:3012", "hn:99"]
    assert [item["source"] for item in found] == ["Ars Technica", "TechCrunch", "Hacker News"]
    assert all(set(item) == FIELDS and all(isinstance(text, str) for text in item["text"]) for item in found)
    assert found[2]["url"] == "" and found[0]["date"] == "2026-12-22T17:00:00+00:00"


def test_techcrunch_key_without_a_number_is_the_links_last_part():
    assert feeds.read(fetch=FakeFetch(techcrunch=rss(entry("TC", "a-launch"))), now=NOW)[0]["key"] == "tc:a-launch"


def test_ars_text_drops_closing_lines():
    html = '<p>Opening <a href="x">one</a>.</p><figure>A photo</figure><p>Two &amp; three.</p><p><a href="y">Read full article</a></p><p><a>Comments</a></p>'
    assert feeds.read(fetch=FakeFetch(rss(entry("Ars", encoded=html))), now=NOW)[0]["text"] == ["Opening one.", "Two & three."]
    assert feeds.read(fetch=FakeFetch(rss(entry("Ars", encoded="Bare text"))), now=NOW)[0]["text"] == ["Bare text"]


def test_techcrunch_and_hacker_news_text():
    tc, hn = feeds.read(fetch=FakeFetch(techcrunch=rss(entry("TC")), hn=hacker_news({})), now=NOW)
    assert tc["text"] == ["One sentence."]
    assert hn["text"] == ["12 points and 3 comments on Hacker News"] and (hn["points"], hn["comments"]) == (12, 3)


def test_feed_failure_warns_and_continues(capsys):
    found = feeds.read(fetch=FakeFetch(rss(entry("Ars")), rss(entry("TC")), hacker_news({}), fail=[feeds.TC_URL]), now=NOW)
    assert [item["source"] for item in found] == ["Ars Technica", "Hacker News"]
    assert "warning: could not read TechCrunch" in capsys.readouterr().err


def test_an_unreadable_feed_or_item_does_not_stop_the_others(capsys):
    undated = "<item><title>Undated</title><link>https://example.com/x/</link></item>"
    assert titles(ars=b"<html>not a feed", techcrunch=rss(undated, entry("Fine"))) == ["Fine"]
    assert "Ars Technica" in capsys.readouterr().err


def test_all_feeds_failure_returns_empty(capsys):
    assert feeds.read(fetch=FakeFetch(fail=[feeds.ARS_URL, feeds.TC_URL, feeds.HN_URL]), now=NOW) == []
    assert len(capsys.readouterr().err.splitlines()) == 3


def test_ars_section_filter():
    assert titles(ars=rss(*[entry(section, section=section) for section in ("Culture", "Health", "Cars", "AI")])) == ["AI"]


@pytest.mark.parametrize("title", ["Kill switch", "dead link", "killer app", "Dead by Daylight", "electioneering", "A free trial for everyone",
                                   "Maker takes rival to court", "A minor update", "Warner", "The company's president resigns", "A poll of developers"])
def test_safe_titles_stay(title):
    assert titles(ars=rss(entry(title))) == [title]


@pytest.mark.parametrize("title", ["The election app", "Trump phone delayed", "Three killed by a robot", "App for teens", "Police buy drones", "War by drone"])
def test_unsafe_whole_words_and_approved_examples(title):
    assert titles(ars=rss(entry(title), entry("Fine", encoded=f"<p>{title}</p>"), entry("Kill switch"), entry("electioneering"))) == ["Kill switch", "electioneering"]


def test_a_broken_hacker_news_entry_is_left_out_alone(capsys):
    broken = [{"objectID": None}, {"created_at": None}, {"created_at": "soon"}, {"points": "many"}, {"title": 5}]
    assert titles(hn=hacker_news(*broken, {"title": "Fine", "points": None})) == ["Fine"]
    odd = json.dumps({"hits": ["nonsense", None, json.loads(hacker_news({"title": "Still fine"}))["hits"][0]]}).encode()
    assert titles(hn=odd) == ["Still fine"] and capsys.readouterr().err == ""


@pytest.mark.parametrize("title", ["Supreme Court rules on app stores", "Founder goes on trial", "US president signs chip order", "Presidential app",
                                   "Lawmakers grill CEO", "App tracked a minor", "Underage users found"])
def test_politics_crime_and_minors_in_everyday_words_go(title):
    assert titles(ars=rss(entry(title))) == []


@pytest.mark.parametrize("title, stays", [
    ("Update kills battery life", True), ("Google kills its reader again", True), ("New chip kills lag\nTwo people cheered", True),
    ("Crash kills two", False), ("Heat kills nearly seventeen", False), ("Fire kills at least 12", False), ("Robot kills a factory worker", False), ("Blast KILLS dozens", False), ("Google killed it", False)])
def test_kills_is_unsafe_only_near_people(title, stays):
    assert (not feeds.UNSAFE.search(title)) is stays


@pytest.mark.parametrize("odd", [entry("Odd").replace("https://example.com", "https://[example.com"),
                                 entry("Odd").replace("<pubDate>", "<pubDate>soon ")])
def test_one_odd_item_does_not_lose_its_feed(odd, capsys):
    assert titles(ars=rss(entry("Before"), odd, entry("After")), techcrunch=rss(odd, entry("Last"))) == ["Before", "After", "Last"]
    assert "left out one Ars Technica item" in (err := capsys.readouterr().err) and "left out one TechCrunch item" in err
