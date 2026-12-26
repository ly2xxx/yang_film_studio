"""Where the stories come from, with made-up feeds and a stand-in for the model: no network."""
from __future__ import annotations

import datetime as dt
import io
import json
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

from vdlc_shows import llm, settings, topics, write
from vdlc_shows.__main__ import main

FOLDER = Path(__file__).resolve().parents[1]
SHOW = settings.load(FOLDER)
feeds = SHOW.module("sources")
GET = feeds.get
NOW = dt.datetime(2026, 12, 22, 18, 0, tzinfo=dt.timezone.utc)
URLS = {site.name: site.url for site in feeds.SITES}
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
    def __init__(self, ars=rss(), techcrunch=rss(), hn=hacker_news(), fail=(), ai=rss()):
        self.pages, self.fail = {URLS["Ars Technica"]: ars, URLS["TechCrunch"]: techcrunch, URLS["TechCrunch AI"]: ai, URLS["Hacker News"]: hn}, set(fail)

    def __call__(self, url):
        if url in self.fail:
            raise OSError("down")
        return self.pages[url]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    monkeypatch.setattr(feeds, "get", FakeFetch())


def read(*args, **pages):
    """The items of these made-up feeds."""
    feeds.get = FakeFetch(*args, **pages)
    return feeds.read(now=NOW)


def titles(**pages):
    return [item["title"] for item in read(**pages)]


def test_a_page_is_asked_for_by_name_and_with_a_time_limit(monkeypatch):
    asked = []
    monkeypatch.setattr(feeds.urllib.request, "urlopen", lambda request, timeout: asked.append((request.full_url, request.get_header("User-agent"), timeout)) or io.BytesIO(b"news"))
    assert GET("https://example.com/feed") == b"news" and asked == [("https://example.com/feed", "safe-mode-topics/1.0", 30)]


def test_an_item_without_a_title_or_a_link_is_left_out():
    assert titles(ars=rss(entry("Whole", "a"), entry("", "b"), entry("No link", "c").replace("<link>https://example.com/tech/2026/12/c/</link>", "")), hn=hacker_news({"title": " "})) == ["Whole"]


def test_read_keeps_only_the_last_four_days():
    assert titles(ars=rss(entry("New", hours=95), entry("Old", hours=97))) == ["New"]


def test_keys_and_fields_for_three_sources():
    found = read(rss(entry("Ars", "big-chip", encoded="<p>Text.</p>")), rss(entry("TC", guid="https://techcrunch.com/?p=3012")), hacker_news({"objectID": "99"}))
    assert [item["key"] for item in found] == ["ars:big-chip", "tc:3012", "hn:99"]
    assert [item["source"] for item in found] == ["Ars Technica", "TechCrunch", "Hacker News"]
    assert all(set(item) == FIELDS and all(isinstance(text, str) for text in item["text"]) for item in found)
    assert found[2]["url"] == "" and found[0]["date"] == "2026-12-22T17:00:00+00:00"


def test_techcrunch_key_without_a_number_is_the_links_last_part():
    assert read(techcrunch=rss(entry("TC", "a-launch")))[0]["key"] == "tc:a-launch"


def test_ars_text_drops_closing_lines():
    html = '<p>Opening <a href="x">one</a>.</p><figure>A photo</figure><p>Two &amp; three.</p><p><a href="y">Read full article</a></p><p><a>Comments</a></p>'
    assert read(rss(entry("Ars", encoded=html)))[0]["text"] == ["Opening one.", "Two & three."]
    assert read(rss(entry("Ars", encoded="Bare text")))[0]["text"] == ["Bare text"]


def test_techcrunch_and_hacker_news_text():
    tc, hn = read(techcrunch=rss(entry("TC")), hn=hacker_news({}))
    assert tc["text"] == ["One sentence."]
    assert hn["text"] == ["12 points and 3 comments on Hacker News"] and (hn["points"], hn["comments"]) == (12, 3)


def test_feed_failure_warns_and_continues(capsys):
    found = read(rss(entry("Ars")), rss(entry("TC")), hacker_news({}), fail=[URLS["TechCrunch"]])
    assert [item["source"] for item in found] == ["Ars Technica", "Hacker News"]
    assert "::warning title=Safe Mode news::could not read TechCrunch" in capsys.readouterr().out


def test_an_unreadable_feed_or_item_does_not_stop_the_others(capsys):
    undated = "<item><title>Undated</title><link>https://example.com/x/</link></item>"
    assert titles(ars=b"<html>not a feed", techcrunch=rss(undated, entry("Fine"))) == ["Fine"]
    assert "could not read Ars Technica" in capsys.readouterr().out


def test_all_feeds_failure_returns_empty(capsys):
    assert read(fail=URLS.values()) == []
    assert capsys.readouterr().out.count("::warning ") == len(feeds.SITES) == 4


def test_an_article_in_both_techcrunch_feeds_is_one_item():
    both, sport, new = (entry(title, slug, guid=f"https://techcrunch.com/?p={n}", section=section) for title, slug, n, section in (("Both", "both", 301, "AI"), ("Film", "film", 302, "Culture"), ("New", "new", 303, "AI")))
    found = read(techcrunch=rss(both, sport), ai=rss(new, sport, both))
    assert [(item["key"], item["source"]) for item in found] == [("tc:301", "TechCrunch"), ("tc:303", "TechCrunch AI")]
    assert [item["key"] for item in read(ai=rss(both), fail=[URLS["TechCrunch"]])] == ["tc:301"]   # an episode's marker knows it from either feed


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
    assert titles(hn=odd) == ["Still fine"] and capsys.readouterr().out == ""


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
    assert "left out one Ars Technica item" in (out := capsys.readouterr().out) and "left out one TechCrunch item" in out


# ---------------------------------------------------------------- what the engine asks for

def item(key="ars:one", title="New title", source="Ars Technica", words=95, **more):
    """An item as `read` gives it."""
    return {"key": key, "source": source, "section": "Tech", "title": title, "date": "2026-12-21T21:44:38+00:00", "url": f"https://example.com/{key[-3:]}",
            "text": [" ".join(["word"] * words)], "points": 0, "comments": 0} | more


@pytest.fixture
def news(monkeypatch):
    """These items as the feeds' news."""
    return lambda *items: monkeypatch.setattr(feeds, "read", lambda: list(items))


def test_a_story_already_made_leaves_the_list(news):
    news(item("ars:one"), item("tc:301"), item("hn:2"), item("ars:ai"))
    assert [found["key"] for found in feeds.items(["2026-12-22 ai ars:one tc:301", "2026-12-21 other hn:99"])] == ["hn:2", "ars:ai"]


def test_the_facts_are_the_items_as_the_feeds_have_them_now(news, capsys):
    news(item("hn:two", "Second", "Hacker News", text=[]), item(text=["A line.", "Another."]), item("ars:other"))
    topic = {"title": "A pitch", "sources": [{"key": key, "title": "Stale title"} for key in ("ars:one", "ars:gone", "hn:two", "ars:one")]}
    assert feeds.facts(topic) == {"sources": [{"title": "New title", "url": "https://example.com/one"}, {"title": "Second", "url": "https://example.com/two"}],
                                  "sections": [{"title": "Ars Technica: New title (2026-12-21)", "lines": ["A line.", "Another."]},
                                               {"title": "Hacker News: Second (2026-12-21)", "lines": []}]}
    assert "No longer in the feeds: `ars:gone`" in capsys.readouterr().out
    assert set(write.collect(SHOW, topic, "")) == {"fetched", "rule", "story", "sources", "sections"}


@pytest.mark.parametrize("sources", [None, "ars:one", ["ars:one"], [{"key": None}, {"key": ["ars:one"]}, {}]])
def test_a_damaged_pick_has_no_facts_and_no_marker(news, sources):
    news(item())
    assert feeds.facts({"sources": sources})["sections"] == [] and feeds.mark({"sources": sources}, {}, "2026-12-22") == ""


def test_without_the_model_the_newest_long_stories_of_non_talk_sites_are_listed():
    listed = [item("ars:old", "Old", date="2026-12-20T10:00:00+00:00"), item("ars:short", "Short", words=88), item("tc:1", "Launch", "TechCrunch", date="2026-12-21T09:00:00+00:00"),
              item("hn:1", "Posted", "Hacker News"), item("ars:new", "New", words=89)]
    assert SHOW.min_words == feeds.MIN_WORDS == 90
    assert [(story["title"], story["items"], story["joke"]) for story in feeds.arrange([], listed, [])] == [("New", [5], ""), ("Launch", [3], ""), ("Old", [1], "")]


@pytest.mark.parametrize("made, first", [([], "Robots"), (["2026-12-22 ai ars:x"], "Rockets"), (["2026-12-22 AI ars:x", "2026-12-21 other ars:y"], "Rockets"),
                                         (["2026-12-21 ai ars:x", "2026-12-22 other ars:y"], "Robots"), (["2026-12-22 ai ars:x", "2026-12-22 other ars:y"], "Robots"),
                                         (["nonsense", "", "2026-12-22"], "Robots")])
def test_after_an_episode_about_ai_the_next_starts_with_something_else(made, first):
    listed = [item("ars:1", section="AI"), item("ars:2", section="ai"), item("ars:3"), item("ars:4")]
    stories = [topics.story([n], listed, title) for n, title in enumerate(("Robots", "Chatbots", "Rockets", "Phones"), 1)]
    rest = ["Robots", "Chatbots", "Rockets", "Phones"]
    rest.remove(first)
    assert [story["title"] for story in feeds.arrange(stories, listed, made)] == [first, *rest]
    assert [story["title"] for story in feeds.arrange(stories[:2], listed, made)] == ["Robots", "Chatbots"]   # all about AI: as they come


SMOKE = "Before you do, let me tell you about my smoke alarm. In September, my smoke alarm announced that it was about to expire."
LAPTOP = "Most of the products I see have interesting features, but often not at a price I’m willing to pay. This one has been in my house for months."


@pytest.mark.parametrize("text, own", [
    (SMOKE, True), (LAPTOP, True), ("Mine broke. My house is cold. Tell me.", True), ("I'm here. I’ve seen it. I am sure.", True),
    ("i am here. i've seen it. i am sure.", False), ("J. I. Smith, K. I. Jones and L. I. Hill wrote it.", False), ("AI helped an AI firm to sell AI.", False), ("My house is mine.", False),
    ("“I took my alarm apart,” said the owner of the house, “and I liked it.” The firm refused.", False), ('"I love my phone, and my phone loves me," she said.', False),
    ("The company launched a new phone today.", False), ("The My Phone app, My Phone Pro and a My Phone case are out.", False), ("", False)])
def test_a_column_is_told_as_i_and_my(text, own):
    assert feeds.column(item(text=[text])) is own
    assert feeds.column({}) is feeds.column({"text": []}) is False


def aged(key, hours, **more):
    return item(key, date=(NOW - dt.timedelta(hours=hours)).isoformat(), **more)


def order(listed, *groups, made=()):
    """The titles in the order of the list, for the model's stories: ("Title", the numbers of its items)."""
    stories = [topics.story(list(numbers), listed, title) for title, *numbers in groups]
    return [story["title"] for story in feeds.arrange(stories, listed, list(made), NOW)]


def test_window_constants():
    assert feeds.HOURS == 96 and feeds.FRESH == 48


def test_arrange_orders_fresh_older_columns_and_keeps_arrival_order():
    listed = [aged("ars:column", 5, text=[SMOKE]), aged("ars:old", 90), aged("ars:new", 48), aged("ars:older", 49), aged("ars:late", 1), aged("hn:1", 2, source="Hacker News", text=[SMOKE])]
    assert order(listed, ("Column", 1), ("Old", 2), ("New", 3), ("Older", 4), ("Late", 5)) == ["New", "Late", "Old", "Older", "Column"]
    assert order(listed, ("Old, talked about today", 2, 6), ("New", 3)) == ["Old, talked about today", "New"]   # the newest item counts
    assert order(listed, ("Column, talked about", 1, 6), ("Column and news", 1, 2), ("Post", 6)) == ["Column and news", "Post", "Column, talked about"]


def test_arrange_lists_a_lone_column():
    assert order([aged("ars:column", 5, text=[SMOKE])], ("Column", 1)) == ["Column"]   # better than an empty evening
    assert feeds.arrange([], [], [], NOW) == feeds.arrange([], [], []) == []


def test_without_the_model_fallback_is_grouped():
    listed = [aged("ars:column", 5, text=[" ".join([SMOKE] * 5)]), aged("ars:old", 90), aged("ars:older", 91), aged("ars:new", 47)]
    assert [story["sources"][0]["key"] for story in feeds.arrange([], listed, [], NOW)] == ["ars:new", "ars:old", "ars:older", "ars:column"]


def test_arrange_after_ai_lifts_the_first_other_news_and_never_a_column():
    listed = [aged("ars:ai", 5, section="AI"), aged("ars:column", 5, text=[SMOKE]), aged("ars:old", 90)]
    made = ["2026-12-21 ai ars:x"]
    assert order(listed, ("Robots", 1), ("Column", 2), ("Rockets", 3), made=made) == ["Rockets", "Robots", "Column"]
    assert order(listed, ("Robots", 1), ("Column", 2), made=made) == ["Robots", "Column"] and order(listed, ("Column", 2), made=made) == ["Column"]


def test_topics_prompt_requires_real_news_five_facts_and_last_resort_columns():
    prompt = " ".join(SHOW.module("prompts").topics([aged("ars:one", 30)]).split())
    for words in ("Choose real news: something that happened, was launched, decided, found or went wrong", "at least five separate facts",
                  "personal columns, opinion, reviews, predictions, best-of lists and looks back at the year for last, and only when there are fewer than three real stories",
                  '"date": "2026-12-21"', "stand-up comedy show about technology"):
        assert words in prompt, words


def test_docs_state_four_days_and_group_order():
    for text in (feeds.__doc__, (FOLDER / "README.md").read_text(encoding="utf-8")):
        assert "last four days'" in text and "fresh news, older news, then columns" in " ".join(text.split())


def test_the_marker_says_the_day_the_kind_and_the_items():
    topic = {"sources": [{"key": "ars:one", "section": "Tech"}, {"key": "tc:301", "section": "AI"}, {"key": "bad key>"}]}
    assert feeds.mark(topic, {}, "2026-12-22") == "2026-12-22 ai ars:one tc:301"
    assert feeds.mark({"sources": [{"key": "hn:7", "section": ""}]}, {}, "2026-12-22") == "2026-12-22 other hn:7"


def test_an_evening_from_the_feeds_to_a_pick(news, tmp_path, monkeypatch):
    """The engine's own commands with this show: the issue, without the story of an earlier pull request, and a pick from it."""
    news(item("ars:done"), item("ars:robots", "Robots -- again", section="AI"), item("ars:rockets", "Rockets", words=200))
    prompts, done = [], tmp_path / "done.txt"
    done.write_text("text\n<!-- safe-mode-story 2026-12-21 ai ars:done -->\n", encoding="utf-8")
    monkeypatch.setenv("OLLAMA_API_KEY", "a key")
    monkeypatch.setattr(llm, "chat_json", lambda prompt, *more: prompts.append(prompt) or {"stories": [{"items": [1], "title": "Robots", "joke": "J"}, {"items": [2], "title": "Rockets", "why": "W"}]})
    assert main(["find", "--show", str(FOLDER), "--out-dir", str(tmp_path), "--done", str(done), "--date", "2026-12-22"]) == 0
    issue = (tmp_path / "topics.md").read_text(encoding="utf-8")
    assert issue.startswith("Tonight's stories for a **Safe Mode** stand-up episode, best first.\n") and "`/pick 2 focus on the price`" in issue
    assert issue.index("### 1. Rockets") < issue.index("### 2. Robots") and "ars:done" not in issue and "word word" not in issue
    assert "- **Sources:** Ars Technica: [Robots -- again](<https://example.com/ots>)" in issue
    assert len(prompts) == 1 and "Choose the 8 stories" in prompts[0] and '"items" holds 1 to 6 numbers' in prompts[0] and "word word" in prompts[0] and "ars:done" not in prompts[0]
    assert main(["pick", "--show", str(FOLDER), "--body-file", str(tmp_path / "topics.md"), "--comment", "/pick 2 focus on the price", "--out", str(tmp_path / "topic.json")]) == 0
    picked = json.loads((tmp_path / "topic.json").read_text(encoding="utf-8"))
    assert (picked["episode"], picked["languages"], picked["note"], picked["topic"]["sources"][0]["key"]) == ("2026-12-22-robots", ["en"], "focus on the price", "ars:robots")
