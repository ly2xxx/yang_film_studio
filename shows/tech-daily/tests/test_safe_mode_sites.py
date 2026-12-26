"""The file of news sites: what it holds, what is refused, and a new site without any new code."""
from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

import pytest

from vdlc_shows import settings

FOLDER = Path(__file__).resolve().parents[1]
sites = settings.load(FOLDER).module("sites")
ARS = {"name": "Ars Technica", "key": "ars", "type": "feed", "url": "https://example.com/ars"}
REAL = json.loads((FOLDER / "sources.json").read_text(encoding="utf-8"))["sites"]
NEW = {"name": "New Site", "key": "new", "type": "feed", "url": "https://example.com/new"}
NOW = dt.datetime(2026, 12, 22, 18, 0, tzinfo=dt.timezone.utc)
RSS = ('<rss version="2.0"><channel><item><title>A phone folds</title><link>https://example.com/a-phone/</link><pubDate>Tue, 22 Dec 2026 10:00:00 GMT</pubDate>'
       "<category>Phones</category><description>&lt;p&gt;It folds twice.&lt;/p&gt;&lt;p&gt;Read more&lt;/p&gt;</description></item></channel></rss>")


def atom(*entries):
    return '<feed xmlns="http://www.w3.org/2005/Atom"><title>Feed</title>' + "".join(f"<entry>{entry}</entry>" for entry in entries) + "</feed>"


def load(tmp_path, *listed, text=None):
    path = tmp_path / "sources.json"
    path.write_text(json.dumps({"sites": list(listed)}) if text is None else text, encoding="utf-8")
    return sites.load(path)


def refused(tmp_path, *listed, **more):
    with pytest.raises(settings.SettingsError) as error:
        load(tmp_path, *listed, **more)
    return error.value.problems


def test_the_real_file_loads_its_sites_in_order():
    found = sites.load(FOLDER / "sources.json")
    assert [(site.name, site.key, site.type, site.id, site.talk, site.active) for site in found] == [
        ("Ars Technica", "ars", "feed", "link", False, True), ("TechCrunch", "tc", "feed", "guid", False, True), ("TechCrunch AI", "tc", "feed", "guid", False, True), ("Hacker News", "hn", "hacker-news", "link", True, True)]
    assert found[0].skip_lines == ["Read full article", "Comments"] and found[0].skip_sections == found[1].skip_sections == found[2].skip_sections == ["Culture", "Health", "Cars"]
    assert [site.url for site in found] == ["https://feeds.arstechnica.com/arstechnica/index", "https://techcrunch.com/feed/", "https://techcrunch.com/category/artificial-intelligence/feed/", "https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=30"]


def test_load_refuses_a_file_that_is_not_json(tmp_path):
    (said,) = refused(tmp_path, text="{not json")
    assert said.startswith("sources.json is not JSON: ")
    with pytest.raises(settings.SettingsError, match="gone.json is missing"):
        sites.load(tmp_path / "gone.json")


def test_load_reports_missing_top_level_and_site_fields(tmp_path):
    for text in ("{}", "[]", '{"other": []}'):
        assert refused(tmp_path, text=text) == ["sources.json: The file has no sites field"]
    assert refused(tmp_path, text='{"sites": {}}') == ["sources.json: The sites field is not a list"]
    assert refused(tmp_path, text='{"sites": [], "more": 1}') == ["sources.json: The file holds more than its sites field"]
    assert refused(tmp_path, ARS, {"key": "new"}) == [f"sources.json: Site #2 is missing {field}" for field in ("name", "type", "url")]
    assert refused(tmp_path, ARS, {field: value for field, value in NEW.items() if field != "url"}) == ["sources.json: Site New Site is missing url"]


def test_load_reports_unknown_fields(tmp_path):
    assert refused(tmp_path, ARS | {"colour": "red"}) == ["sources.json: Site Ars Technica has unknown field colour"]


@pytest.mark.parametrize("field, values, right", [
    ("name", ["", "N" * 25, "A: B", " Ars", 5], "must be 1 to 24 letters without a colon"), ("key", ["Ars", "a:b", "", 5], "must be small letters and digits"),
    ("type", ["atom", ["feed"]], "must be feed or hacker-news"), ("id", ["title", None], "must be link or guid"),
    ("url", ["http://example.com", "https://", "https://example.com/a b", None], "must be an address that starts with https://"),
    ("skip_sections", ["Cars", [5]], "must be a list of texts"), ("skip_lines", [[""], None], "must be a list of texts"),
    ("talk", ["yes", 1], "must be true or false"), ("active", [0, None], "must be true or false")])
def test_load_reports_wrong_types_and_values(tmp_path, field, values, right):
    for value in values:
        said = refused(tmp_path, NEW, ARS | {field: value})
        assert len(said) == 1 and said[0].startswith("sources.json: Site ") and said[0].endswith(f" has a bad {field}: it {right}")


def test_load_reports_repeated_names_and_keys(tmp_path):
    assert refused(tmp_path, ARS, NEW | {"name": "ars technica"}, NEW) == ["sources.json: Site name ars technica is repeated", "sources.json: Site key new is repeated"]


def test_two_feeds_of_one_website_may_share_a_key(tmp_path):
    two = ARS | {"name": "Ars AI", "url": "https://example.com/ars/ai"}
    assert [site.key for site in load(tmp_path, ARS, two)] == ["ars", "ars"]
    for change in ({"url": ARS["url"]}, {"url": "https://other.com/ai"}, {"id": "guid"}, {"type": "hacker-news"}):
        assert refused(tmp_path, ARS, two | change) == ["sources.json: Site key ars is repeated"]


def test_load_reports_no_active_site_and_every_problem(tmp_path):
    for listed in ([], [ARS | {"active": False}]):
        assert refused(tmp_path, *listed) == ["sources.json: The file has no active site"]
    assert refused(tmp_path, {"name": "New Site", "type": "rss", "url": "https://example.com", "active": False, "more": 1}, "site", ARS | {"active": False}, ARS | {"active": False}) == [
        "sources.json: Site New Site has unknown field more", "sources.json: Site New Site is missing key", "sources.json: Site New Site has a bad type: it must be feed or hacker-news",
        "sources.json: Site #2 is not an object with a name, a key, a type and a url", "sources.json: Site name Ars Technica is repeated", "sources.json: Site key ars is repeated",
        "sources.json: The file has no active site"]


def test_load_applies_defaults(tmp_path):
    assert load(tmp_path, ARS) == (sites.Site("Ars Technica", "ars", "feed", "https://example.com/ars", "link", [], [], False, True),)


# ---------------------------------------------------------------- a new site, with no new code

@pytest.fixture
def show(tmp_path):
    """The show with these sites and answers, and no other change: its files are copied, none is touched."""
    def use(*listed, **answers):
        folder = tmp_path / f"show-{len(list(tmp_path.iterdir()))}"
        folder.mkdir()
        for path in [*FOLDER.glob("*.py"), FOLDER / "show.toml"]:
            shutil.copy(path, folder)
        (folder / "sources.json").write_text(json.dumps({"sites": list(listed)}), encoding="utf-8")
        found = settings.load(folder)
        found.module("sources").get = lambda url: answers["hn" if "hn." in url else url.rstrip("/").rsplit("/", 1)[1]].encode()
        return found
    return use


def test_rss_feed_uses_the_required_fields(show):
    whole = RSS.replace("<rss ", '<rss xmlns:content="http://purl.org/rss/1.0/modules/content/" ').replace("<link>", '<link rel="self">https://example.com/self</link><link>').replace("<description>", "<content:encoded>&lt;p&gt;First.&lt;/p&gt;&lt;p&gt;Second.&lt;/p&gt;</content:encoded><description>")
    feeds = show(NEW, new=whole).module("sources")
    assert feeds.read(NOW) == [{"key": "new:a-phone", "source": "New Site", "section": "Phones", "title": "A phone folds", "date": "2026-12-22T10:00:00+00:00", "url": "https://example.com/a-phone/",
                                "text": ["First.", "Second."], "points": 0, "comments": 0}]


def test_atom_feed_uses_the_required_fields(show, capsys):
    whole = ('<title type="html">It&amp;#8217;s &lt;b&gt;new&lt;/b&gt;</title><link rel="self" href="https://example.com/self"/><link rel="alternate" href="https://example.com/post/"/><id>https://example.com/?p=77</id>'
             '<published>2026-12-22T10:00:00-05:00</published><updated>2026-12-22T16:00:00Z</updated><category term="Phones"/><summary>Short.</summary><content type="html">&lt;p&gt;One.&lt;/p&gt;&lt;p&gt;Two.&lt;/p&gt;</content>')
    plain = '<title>Plain</title><link href="https://example.com/plain"/><id>tag:example.com,2026:1</id><updated>2026-12-22T12:00:00Z</updated><summary>Short.</summary>'
    feeds = show(NEW | {"id": "guid"}, new=atom(whole, plain, plain.replace("Plain", ""), plain.replace("2026-12-22T12", "soon"))).module("sources")
    one, two = feeds.read(NOW)
    assert (one["key"], one["title"], one["url"], one["date"], one["section"], one["text"]) == (
        "new:77", "It’s new", "https://example.com/post/", "2026-12-22T15:00:00+00:00", "Phones", ["One.", "Two."])
    assert (two["key"], two["date"], two["section"], two["text"]) == ("new:plain", "2026-12-22T12:00:00+00:00", "", ["Short."])
    assert capsys.readouterr().out.count("left out one New Site item") == 1


def test_skip_sections_and_skip_lines_drop_matching_parts(show):
    other = RSS.replace("Phones", "CULTURE").replace("a-phone", "a-film")
    feeds = show(NEW | {"skip_sections": ["Culture"], "skip_lines": ["READ MORE"]}, NEW | {"name": "Other", "key": "other", "url": "https://example.com/other", "skip_sections": ["culture"]}, new=RSS, other=other).module("sources")
    assert [(item["key"], item["text"]) for item in feeds.read(NOW)] == [("new:a-phone", ["It folds twice."])]


def test_other_feed_root_warns_and_other_sites_continue(show, capsys):
    feeds = show(ARS, NEW, ars="<html><body/></html>", new=RSS).module("sources")
    assert [item["key"] for item in feeds.read(NOW)] == ["new:a-phone"]
    assert "title=Safe Mode news::could not read Ars Technica: the answer is neither RSS nor Atom" in capsys.readouterr().out


def test_empty_id_warns_and_omits_only_that_item(show, capsys):
    item = RSS[RSS.index("<item>"):RSS.index("</channel>")]
    feeds = show(NEW, new=RSS.replace("<item>", item.replace("a-phone/", "") + "<item>", 1)).module("sources")
    assert [one["key"] for one in feeds.read(NOW)] == ["new:a-phone"]
    assert "left out one New Site item (ValueError: its link has no last part" in capsys.readouterr().out


def test_items_count_line_has_each_active_site_in_file_order(monkeypatch, capsys):
    feeds = settings.load(FOLDER).module("sources")
    found = [{"key": f"{name}:{n}", "source": name} for name, count in (("Hacker News", 29), ("Ars Technica", 12), ("TechCrunch", 18), ("TechCrunch AI", 9)) for n in range(count)]
    monkeypatch.setattr(feeds, "read", lambda: found)
    assert len(feeds.items(["2026-12-22 other TechCrunch:3"])) == 67
    assert "- News read: Ars Technica 12, TechCrunch 18, TechCrunch AI 9, Hacker News 29\n" in capsys.readouterr().out


def test_talk_field_drives_grouping_not_the_name_hacker_news(show):
    """What a reader posts is never a column, so it can't move a story to the last group. A news site's own column does."""
    feeds = show(NEW | {"name": "Hacker News"}, NEW | {"name": "Lobsters", "key": "lo", "talk": True}).module("sources")

    def group(module, name):
        return module._group({"items": [1]}, [module._item("a", name, "", "A title", NOW, "", ["I sold my phone, and I miss my charger."])], NOW)
    assert (group(feeds, "Lobsters"), group(feeds, "Hacker News"), group(settings.load(FOLDER).module("sources"), "Hacker News")) == (0, 2, 0)


@pytest.mark.parametrize("name, answer", [("Example RSS", RSS), ("Example Atom", atom('<title>A phone folds</title><link href="https://example.com/a-phone"/><updated>2026-12-22T10:00:00Z</updated><summary>It folds.</summary>'))])
def test_fourth_site_is_read_and_banner_accepted(show, name, answer):
    """The real three sites and one more, RSS or Atom: only the file changes."""
    found = show(*REAL, NEW | {"name": name, "key": "ex"}, new=answer, index="<rss/>", feed="<rss/>", hn='{"hits": []}')
    (one,) = found.module("sources").read(NOW)
    assert (one["key"], one["source"], one["title"]) == ("ex:a-phone", name, "A phone folds")
    assert found.module("checks").banner(f"{name}: {'a' * 120}") == (name, "a" * 120)


def test_paused_site_is_not_read_but_banner_works(show, capsys):
    found = show(ARS | {"active": False}, NEW, new=RSS)   # asking for Ars Technica would fail
    assert [item["source"] for item in found.module("sources").read(NOW)] == ["New Site"] and capsys.readouterr().out == ""
    checks = found.module("checks")
    assert checks.SOURCES == ("Ars Technica", "New Site") and checks.banner("Ars Technica: An old story.") == ("Ars Technica", "An old story.")


def test_the_show_says_which_line_of_the_file_is_wrong(show):
    with pytest.raises(settings.SettingsError, match="Site New Site has a bad url"):
        show(NEW | {"url": "example.com"}).module("sources")


# ---------------------------------------------------------------- the prompts and the README

def asked(found):
    """All the model reads that names a site, from a real episode's facts."""
    prompts, facts = found.module("prompts"), FOLDER / "episodes/2026-12-26-the-4-300-laptop-nobody-needed/facts.json"
    prompts.EXAMPLE = FOLDER / prompts.EXAMPLE   # a copied show has no episodes
    return prompts.topics([]) + prompts.script(json.loads(facts.read_text(encoding="utf-8")), "en", None)


TITLE, RULE = "never add a number, a name or a claim. A {} title is only what somebody posted.\n", '- {} "someone online": what a reader posted there is never proof.\n\nA VIEWER'


def test_real_prompts_name_hacker_news_talk_sentences():
    text = asked(settings.load(FOLDER))
    assert TITLE.format("Hacker News") in text and RULE.format("Hacker News is") in text


@pytest.mark.parametrize("more, title, rule", [(1, "Hacker News or Lobsters", "Hacker News and Lobsters are"), (2, "Hacker News, Lobsters or Third", "Hacker News, Lobsters and Third are")])
def test_two_talk_sites_change_the_sentences(show, more, title, rule):
    new = [NEW | {"name": "Lobsters", "key": "lo", "talk": True}, NEW | {"name": "Third", "key": "third", "talk": True, "active": False}]   # a paused one proves nothing either
    text = asked(show(*REAL, *new[:more]))
    assert TITLE.format(title) in text and RULE.format(rule) in text


def test_no_talk_sites_omit_the_sentences(show):
    text = asked(show(*(site | {"talk": False} for site in REAL)))
    assert "somebody posted" not in text and "someone online" not in text and "TALK" not in text and "never add a number, a name or a claim.\n" in text


def test_fourth_rss_and_atom_sites_still_build_prompts(show):
    text = asked(show(*REAL, NEW, NEW | {"name": "Example Atom", "key": "exa"}))
    assert text == asked(settings.load(FOLDER))


def test_readme_documents_the_news_site_fields():
    part = (FOLDER / "README.md").read_text(encoding="utf-8").split("## News sites")[1].split("\n## ")[0]
    assert all(f"| `{field}` |" in part for field in sites.FIELDS) and "To add one" in part and '`"active": false`' in part and "Never change" in part
