"""The file of news sites and leagues: what it holds, what is refused, and what a league's fields do, without any new code."""
from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

import pytest

from vdlc_shows import settings, topics

FOLDER = Path(__file__).resolve().parents[1]
sites = settings.load(FOLDER).module("sites")
TODAY = dt.date(2026, 12, 22)
CUP, OPEN = {"name": "The Cup", "path": "soccer/cup"}, {"name": "The Open", "path": "golf/open"}
ESPN = {"name": "ESPN", "key": "espn", "type": "espn", "api": "https://example.com/apis", "articles": "https://example.com/news", "leagues": [CUP]}


def load(tmp_path, *listed, text=None):
    path = tmp_path / "sources.json"
    path.write_text(json.dumps({"sites": list(listed)}) if text is None else text, encoding="utf-8")
    return sites.load(path)


def refused(tmp_path, *listed, **more):
    with pytest.raises(settings.SettingsError) as error:
        load(tmp_path, *listed, **more)
    return error.value.problems


def news(headline, number, match=None):
    return {"headline": headline, "description": "It happened.", "published": "2026-12-21T10:00Z", "id": number, "categories": [{"type": "event", "eventId": match}] if match else []}


GUARD = {"name": "The Guard", "key": "guard", "type": "feed", "url": "https://example.com/rss"}
LONG = "The captain counted every single step of the way home. " * 10   # 100 words


def rss(*items):
    """(title, last part of the link, text) of each item, or with a time and a section too."""
    whole = [(*one, *("Mon, 21 Dec 2026 10:00:00 GMT", "Football")[len(one) - 3:]) for one in items]
    return ('<rss version="2.0"><channel>' + "".join(f"<item><title>{title}</title><link rel='self'>https://example.com/self</link><link>https://example.com/{last}</link><guid>https://example.com/?p=5{n}</guid><pubDate>{when}</pubDate>"
            f"<category>{section}</category><description><![CDATA[{text}]]></description></item>" for n, (title, last, text, when, section) in enumerate(whole)) + "</channel></rss>").encode()


def game(number):
    sides = [{"homeAway": where, "team": {"id": team, "displayName": team}, "score": "1"} for where, team in (("home", "Reds"), ("away", "Blues"))]
    return {"id": number, "date": "2026-12-21T16:30Z", "competitions": [{"competitors": sides, "status": {"type": {"completed": True, "detail": "FT"}}}]}


@pytest.fixture
def show(tmp_path):
    """The show with these leagues and answers, and no other change: its files are copied, none is touched."""
    def use(*leagues, more=(), espn=True, pages=(), **answers):
        folder = tmp_path / f"show-{len(list(tmp_path.iterdir()))}"
        folder.mkdir()
        for path in [*FOLDER.glob("*.py"), FOLDER / "show.toml"]:
            shutil.copy(path, folder)
        (folder / "sources.json").write_text(json.dumps({"sites": [ESPN | {"leagues": list(leagues), "active": espn}, *more]}), encoding="utf-8")
        sources = settings.load(folder).module("sources")
        sources.asked = []
        sources.get_json = lambda url: sources.asked.append(url) or next((answer for part, answer in answers.items() if part in url), {})
        sources.get = lambda url, *_: dict(pages)[url]
        return sources
    return use


def test_the_real_file_has_the_same_one_site_and_seventeen_leagues_in_order():
    (espn,) = sites.load(FOLDER / "sources.json")
    assert (espn.name, espn.key, espn.type, espn.active) == ("ESPN", "espn", "espn", True)
    assert (espn.api, espn.articles) == ("https://site.api.espn.com/apis", "https://content.core.api.espn.com/v1/sports/news")
    assert [(league.name, league.path) for league in espn.leagues] == [
        ("Premier League", "soccer/eng.1"), ("LaLiga", "soccer/esp.1"), ("Serie A", "soccer/ita.1"), ("Bundesliga", "soccer/ger.1"), ("Ligue 1", "soccer/fra.1"),
        ("Champions League", "soccer/uefa.champions"), ("Formula 1", "racing/f1"), ("Cricket", "cricket/8039"), ("Tennis (men)", "tennis/atp"), ("Tennis (women)", "tennis/wta"),
        ("World football", "soccer/all"), ("Golf", "golf/pga"), ("UFC", "mma/ufc"), ("NBA", "basketball/nba"), ("NFL", "football/nfl"), ("NHL", "hockey/nhl"),
        ("College football", "football/college-football")]
    assert [league.name for league in espn.leagues if league.american] == ["NBA", "NFL", "NHL", "College football"]
    assert [[league.name for league in espn.leagues if test(league)] for test in (lambda one: one.never_first, lambda one: not one.scores, lambda one: not one.table)] == [["Cricket"], ["World football"], ["Cricket"]]


@pytest.mark.parametrize("change, problem", [
    ({"name": ""}, "has a bad name: it must be text that isn't empty"), ({"key": "E S"}, "has a bad key: it must be small letters and digits"), ({"type": "rss"}, "has a bad type: it must be espn or feed"), ({"type": None}, "has a bad type: it must be espn or feed"),
    ({"api": "http://example.com"}, "has a bad api: it must be an address that starts with https:// and has no / at its end"), ({"articles": "https://example.com/"}, "has a bad articles: it must be an address that starts with https:// and has no / at its end"),
    ({"leagues": []}, "has a bad leagues: it must be a list with at least one league"), ({"leagues": "all"}, "has a bad leagues: it must be a list with at least one league"), ({"url": "x"}, "has unknown field url"), ({"active": "no"}, "has a bad active: it must be true or false")])
def test_a_wrong_or_unknown_espn_field_is_refused(tmp_path, change, problem):
    said = refused(tmp_path, ESPN | change)
    assert said[0].startswith("sources.json: Site ") and said[0].endswith(problem)


@pytest.mark.parametrize("change, problem", [
    ({"name": 5}, "has a bad name: it must be text that isn't empty"), ({"path": "soccer"}, "has a bad path: it must be a sport and a league, such as soccer/eng.1"), ({"path": "a/b/c"}, "has a bad path: it must be a sport and a league, such as soccer/eng.1"),
    ({"american": "yes"}, "has a bad american: it must be true or false"), ({"never_first": 1}, "has a bad never_first: it must be true or false"), ({"scores": None}, "has a bad scores: it must be true or false"),
    ({"table": "no"}, "has a bad table: it must be true or false"), ({"country": "x"}, "has unknown field country")])
def test_bad_league_value_names_site_league_and_field(tmp_path, change, problem):
    (said,) = refused(tmp_path, ESPN | {"leagues": [CUP, OPEN | change]})
    assert said.startswith("sources.json: Site ESPN league ") and said.endswith(problem)


def test_several_mistakes_are_all_reported(tmp_path):
    assert refused(tmp_path, {"type": "espn", "leagues": [CUP, "golf", {"path": "soccer/cup"}]}, "site") == [f"sources.json: {problem}" for problem in (
        "Site #1 is missing name", "Site #1 is missing key", "Site #1 is missing api", "Site #1 is missing articles", "Site #1 league #2 is not an object with a name and a path",
        "Site #1 league #3 is missing name", "Site #1 league path soccer/cup is repeated", "Site #2 is not an object with a name, a key and a type")]


def test_missing_fields_are_each_named(tmp_path):
    assert refused(tmp_path, {"name": "ESPN", "type": "espn"}) == [f"sources.json: Site ESPN is missing {field}" for field in ("key", "api", "articles", "leagues")]
    assert refused(tmp_path, ESPN | {"leagues": [{}]}) == ["sources.json: Site ESPN league #1 is missing name", "sources.json: Site ESPN league #1 is missing path"]


def test_a_site_without_a_type_or_with_another_one_names_what_every_site_needs(tmp_path):
    assert refused(tmp_path, ESPN, {}) == [f"sources.json: Site #2 is missing {field}" for field in ("name", "key", "type")]
    assert refused(tmp_path, ESPN, {"name": "Rugby", "type": "rss"}) == ["sources.json: Site Rugby is missing key", "sources.json: Site Rugby has a bad type: it must be espn or feed"]


def test_omitted_league_flags_use_defaults(tmp_path):
    (site,) = load(tmp_path, ESPN)
    assert site.leagues == (sites.League("The Cup", "soccer/cup", american=False, never_first=False, scores=True, table=True),) and site.active is True


def test_repeated_league_name_or_path_is_refused(tmp_path):
    assert refused(tmp_path, ESPN | {"leagues": [CUP, CUP | {"name": "the cup"}]}) == ["sources.json: Site ESPN league name the cup is repeated", "sources.json: Site ESPN league path soccer/cup is repeated"]


def test_repeated_site_key_or_name_ignoring_case_and_two_active_espn_sites(tmp_path):
    assert refused(tmp_path, ESPN, ESPN | {"name": "espn", "leagues": [OPEN]}) == [f"sources.json: {problem}" for problem in (
        "Site name espn is repeated", "Site key espn is repeated", "The espn site is repeated: put the leagues in one, or pause the other")]


def test_no_active_site(tmp_path):
    assert refused(tmp_path) == refused(tmp_path, ESPN | {"active": False}) == ["sources.json: The file has no active site"]


def test_active_and_paused_sites_are_returned(tmp_path):
    found = load(tmp_path, ESPN | {"name": "Old", "key": "old", "active": False}, ESPN)
    assert [(site.name, site.active) for site in found] == [("Old", False), ("ESPN", True)]


def test_missing_file_invalid_json_and_bad_sites_field(tmp_path):
    for text in ("[]", '{"other": []}'):
        assert refused(tmp_path, text=text) == ["sources.json: The file has no sites field"]
    assert refused(tmp_path, text='{"sites": {}}') == ["sources.json: The sites field is not a list"]
    assert refused(tmp_path, text='{"sites": [], "more": 1}') == ["sources.json: The file holds more than its sites field"]
    assert "sources.json is not JSON" in refused(tmp_path, text='{"sites": [')[0]
    with pytest.raises(settings.SettingsError, match="gone.json is missing"):
        sites.load(tmp_path / "gone.json")


# ---------------------------------------------------------------- what a league's fields do

def test_sources_has_sites_and_no_old_names():
    sources = settings.load(FOLDER).module("sources")
    assert sources.SITES == sources.sites.load(FOLDER / "sources.json") and not any(hasattr(sources, name) for name in ("API", "ARTICLE", "SPORTS", "US_LEAGUES", "NEVER_FIRST"))


def test_failed_espn_request_is_a_warning(show, capsys):
    sources = show(CUP, OPEN)
    sources.get_json = lambda url: exec("raise OSError('down')")
    assert sources.gather(TODAY) == []
    said = capsys.readouterr().out
    assert "title=Bounce Back news::could not read the The Cup scores of 2026-12-22: down" in said and "could not read the The Open news: down" in said


def test_file_addresses_drive_requests(show):
    sources = show(CUP, OPEN, **{"cup/scoreboard?dates=20261221": {"events": [game("7")]}, "cup/news": {"articles": [news("What a match", 1, "7")]}, "open/news": {"articles": [news("A long putt", 2)]}})
    found = sources.gather(TODAY)
    assert [(one["key"], one["league"]) for one in found] == [("golf/open:news:2", "The Open"), ("soccer/cup:7", "The Cup")]
    assert sources.asked[0] == "https://example.com/apis/site/v2/sports/soccer/cup/scoreboard?dates=20261220" and len(sources.asked) == 8
    assert all(url.startswith("https://example.com/apis/") for url in sources.asked)
    sources.facts({"sources": [found[0]]})
    assert "https://example.com/news/2" in sources.asked and "https://example.com/apis/v2/sports/golf/open/standings" in sources.asked


def test_a_league_without_scores_adds_its_news_to_the_match_of_another(show):
    answers = {"cup/scoreboard?dates=20261221": {"events": [game("7")]}, "world/news": {"articles": [news("Everyone saw it", 1, "7")]}}
    sources = show(CUP, {"name": "World", "path": "soccer/world", "scores": False}, **answers)
    (one,) = sources.gather(TODAY)
    assert one["key"] == "soccer/cup:7" and [item["headline"] for item in one["news"]] == ["Everyone saw it"] and not any("world/scoreboard" in url for url in sources.asked)


def test_american_leagues_come_last_and_a_league_can_be_kept_from_the_first_place(show):
    sources = show(CUP | {"american": True}, OPEN | {"never_first": True}, {"name": "Darts", "path": "darts/pdc"})
    listed = [{"key": f"{path}:news:1", "league": league, "path": path, "title": league, "summary": "s", "news": [], "text": []} for league, path in (("The Cup", "soccer/cup"), ("The Open", "golf/open"), ("Darts", "darts/pdc"))]
    assert [story["title"] for story in sources.arrange([], listed, [])] == ["Darts", "The Open", "The Cup"]


def test_table_flag_and_old_league_path_uses_default_flags(show):
    sources = show(CUP | {"table": False}, OPEN)
    for path, asked in (("soccer/cup", False), ("golf/open", True), ("chess/world", True)):
        sources.asked.clear()
        sheet = sources.facts({"sources": [{"key": f"{path}:news:1", "path": path, "league": "x", "news": [{"headline": "H", "description": "D."}]}]})
        assert [part["title"] for part in sheet["sections"]] == ["News"] and any("standings" in url for url in sources.asked) is asked
    gone = topics.story([1], [{"key": "chess/world:news:1", "league": "Chess", "path": "chess/world", "title": "Mate", "text": []}])
    assert sources.is_american({"league": "Chess", "title": "Mate"}) is False and sources.mark(gone, {}, "2026-12-22") == "chess/world:news:1 2026-12-22"


# ---------------------------------------------------------------- other sites

@pytest.mark.parametrize("change, problem", [
    ({"key": "espn"}, "has a bad key: espn belongs to ESPN"), ({"url": "http://example.com"}, "has a bad url: it must be an address that starts with https://"), ({"id": "title"}, "has a bad id: it must be link or guid"),
    ({"skip_sections": "Golf"}, "has a bad skip_sections: it must be a list of texts"), ({"skip_lines": [1]}, "has a bad skip_lines: it must be a list of texts"), ({"american": "no"}, "has a bad american: it must be true or false"),
    ({"leagues": [CUP]}, "has unknown field leagues"), ({"name": "The Cup"}, "has the name of a league")])
def test_a_wrong_field_of_a_feed_is_named(tmp_path, change, problem):
    said = refused(tmp_path, ESPN, GUARD | change)
    assert said[-1].startswith("sources.json: Site ") and said[-1].endswith(problem)


def test_a_feed_needs_four_fields_and_espn_stays_in_the_file(tmp_path):
    assert load(tmp_path, ESPN, GUARD)[1] == sites.Feed("The Guard", "guard", "feed", "https://example.com/rss", "link", (), (), False, True)
    assert refused(tmp_path, GUARD) == ['sources.json: The file has no site of the type espn: pause it with "active": false instead']


def test_every_mistake_of_a_feed_is_told_at_once(tmp_path):
    short = {field: value for field, value in GUARD.items() if field != "url"} | {"key": "espn", "colour": "red"}
    assert refused(tmp_path, short, GUARD, GUARD | {"name": "Third"}) == [f"sources.json: {problem}" for problem in (
        "Site The Guard has unknown field colour", "Site The Guard is missing url", "Site The Guard has a bad key: espn belongs to ESPN", "Site name The Guard is repeated", "Site key guard is repeated",
        'The file has no site of the type espn: pause it with "active": false instead')]
    assert refused(tmp_path, ESPN | {"active": False}, GUARD | {"active": False}) == ["sources.json: The file has no active site"]
    assert [site.active for site in load(tmp_path, ESPN | {"active": False}, GUARD)] == [False, True]


def test_a_feed_goes_through_the_list_the_marker_and_the_facts(show, monkeypatch, capsys):
    class Clock(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 22, 6, 30, tzinfo=tz)
    text = f"<p>{LONG}</p><p>He was arrested by\n police.</p><ul><li>One</li><li>Two</li></ul><p>Read more</p>"
    sources = show(CUP, more=[GUARD | {"skip_lines": ["Read More"]}], pages={GUARD["url"]: rss(("Captain &amp; walks", "captain-walks", text))})
    monkeypatch.setattr(dt, "datetime", Clock)
    (one,) = sources.items([])
    assert (one["key"], one["league"], one["path"], one["event"], one["title"]) == ("guard:news:captain-walks", "The Guard", "guard", None, "Captain & walks")
    assert len(one["summary"]) <= 300 and one["summary"].endswith("The captain counted …") and one["news"] == [{"headline": "Captain & walks", "description": one["summary"], "published": "2026-12-21T10:00", "id": "", "url": "https://example.com/captain-walks"}]
    assert "- Stories from other sites: The Guard 1" in capsys.readouterr().out
    (picked,) = sources.arrange([], [one], [])
    marker = sources.mark(picked, {"games": []}, "2026-12-22")
    assert marker == "guard:news:captain-walks 2026-12-22" and sources.items([marker]) == [] and sources.above(picked) == "*The Guard*"
    assert "[Captain & walks](<https://example.com/captain-walks>)" in sources.below(picked)
    sources.asked.clear()
    sheet = sources.facts(picked)
    assert sheet["sections"] == [{"title": "News", "lines": ["2026-12-21 The Guard: Captain & walks"]}, {"title": "Article: Captain & walks (2026-12-21)", "lines": [LONG.strip(), "One", "Two"]}]
    assert sheet["sources"] == [{"title": part["title"], "url": "https://example.com/captain-walks"} for part in sheet["sections"]] and sheet["games"] == [] and sources.asked == []


def test_the_facts_have_at_most_sixteen_paragraphs_without_the_sensitive_ones(show):
    text = "<p>He was arrested.</p>" + "".join(f"<p>Step {n} of the long way home.</p>" for n in range(20))
    sources = show(CUP, more=[GUARD], pages={GUARD["url"]: rss(("Walk", "walk", text))})
    told = sources.facts({"sources": [{"key": "guard:news:walk", "path": "guard"}]})["sections"][1]["lines"]
    assert told == [f"Step {n} of the long way home." for n in range(16)]


def test_an_article_that_left_its_feed_and_a_site_that_left_the_file_are_refused(show):
    sources = show(CUP, more=[GUARD], pages={GUARD["url"]: rss(("Other", "other", LONG))})
    for path, problem in (("guard", "has left the feed of The Guard"), ("gone", "the site gone of this story is no longer in sources.json")):
        with pytest.raises(ValueError, match=problem):
            sources.facts({"sources": [{"key": f"{path}:news:captain", "path": path}]})


@pytest.mark.parametrize("item", [("Captain arrested", "a", LONG), ("Captain walks", "a", f"<p>Police came.</p><p>{LONG}</p>"), ("Old", "a", LONG, "Sun, 20 Dec 2026 23:59:00 GMT"),
                                  ("Short", "a", "Nine words are not enough for a whole set."), ("Bets", "a", LONG, "Mon, 21 Dec 2026 10:00:00 GMT", "BETTING"), ("Whole", "whole", LONG)])
def test_sensitive_old_short_and_skipped_items_give_no_story(show, item):
    sources = show(CUP, more=[GUARD | {"skip_sections": ["Betting"]}], pages={GUARD["url"]: rss(item, ("Whole", "b", LONG))})
    assert [one["title"] for one in sources.gather(TODAY)] == ["Whole"]


def test_a_feed_without_the_articles_text_or_without_an_answer_is_a_warning(show, capsys):
    other = GUARD | {"name": "Other", "key": "other", "url": "https://example.com/other"}
    third = GUARD | {"name": "Third", "key": "third", "url": "https://example.com/third", "active": False}   # paused, so nobody asks for it
    sources = show(CUP, more=[GUARD, other, third], pages={GUARD["url"]: rss(("Short", "a", "One line.")), other["url"]: b"<html/>"})
    assert sources.gather(TODAY) == []
    said = capsys.readouterr().out
    assert "no item of The Guard has 90 words of text, so it gives no stories" in said and "could not read Other: the answer is neither RSS nor Atom" in said
    assert "- Stories from other sites: The Guard 0, Other 0\n" in said
    assert show(CUP, more=[GUARD], pages={GUARD["url"]: rss()}).gather(TODAY) == [] and "::warning title=Bounce Back news::the feed of The Guard is empty" in capsys.readouterr().out


def test_one_odd_item_does_not_lose_its_feed_and_a_guid_can_be_the_key(show, capsys):
    pages = {GUARD["url"]: rss(("No date", "a", LONG, "soon"), ("", "b", LONG), ("Whole", "c", LONG))}
    assert [one["key"] for one in show(CUP, more=[GUARD | {"id": "guid"}], pages=pages).gather(TODAY)] == ["guard:news:52"]
    assert capsys.readouterr().out.count("left out one The Guard item") == 2


def test_an_article_is_not_joined_with_espns_story_of_the_same_match(show):
    sources = show(CUP, more=[GUARD], pages={GUARD["url"]: rss(("Reds 1-1 Blues", "reds-blues", LONG))}, scoreboard={"events": [game("7")]}, **{"/news": {"articles": [news("Late goal", "1", "7")]}})
    found = sources.gather(TODAY)
    assert {one["key"]: len(one["news"]) for one in found} == {"guard:news:reds-blues": 1, "soccer/cup:7": 1}
    assert {one["sources"][0]["key"] for one in sources.arrange([], found, [])} == {"guard:news:reds-blues", "soccer/cup:7"}


def test_an_atom_feed_is_read_too(show):
    entry = (f'<title type="html">It&amp;#8217;s &lt;b&gt;over&lt;/b&gt;</title><link rel="self" href="https://example.com/self"/><link href="https://example.com/post/"/><id>tag:1</id>'
             f'<updated>2026-12-21T22:00:00-05:00</updated><category term="Golf"/><summary>Short.</summary><content type="html">&lt;p&gt;{LONG}&lt;/p&gt;</content>')
    page = f'<feed xmlns="http://www.w3.org/2005/Atom"><title>Feed</title><entry>{entry}</entry></feed>'.encode()
    (one,) = show(CUP, more=[GUARD], pages={GUARD["url"]: page}).gather(TODAY)
    assert (one["key"], one["title"], one["news"][0]["published"], one["news"][0]["url"]) == ("guard:news:post", "It’s over", "2026-12-22T03:00", "https://example.com/post/")


def test_espn_can_be_paused_and_an_american_feed_comes_last(show):
    pages = {GUARD["url"]: rss(("Here", "a", LONG)), "https://example.com/us": rss(("There", "b", LONG))}
    more = [GUARD | {"name": "US Sport", "key": "us", "url": "https://example.com/us", "american": True}, GUARD]
    sources = show(CUP, more=more, espn=False, pages=pages)
    assert [one["title"] for one in sources.gather(TODAY)] == ["Here", "There"] and sources.asked == []


@pytest.mark.parametrize("more, espn, english, chinese", [
    ([], True, "ESPN", "ESPN"), ([GUARD], True, "ESPN and The Guard", "ESPN、The Guard"), ([GUARD], False, "The Guard", "The Guard"),
    ([GUARD, GUARD | {"name": "Third", "key": "third"}], True, "ESPN, The Guard and others", "ESPN、The Guard 等")])
def test_the_sites_the_show_reads_are_named(show, more, espn, english, chinese):
    sources = show(CUP, more=more, espn=espn)
    assert (sources.named("en"), sources.named("zh")) == (english, chinese)


def test_the_stage_and_the_chinese_prompt_name_todays_site_as_before():
    today = settings.load(FOLDER)
    words, prompts = today.module("look").WORDS, today.module("prompts")
    assert (words["en"]["plate"], words["zh"]["plate"]) == ("AI-generated · facts: ESPN", "AI 生成 · 数据：ESPN")
    assert "【事实】（唯一的依据，ESPN 英文原文）" in prompts.script({"story": {"title": "T"}, "sections": []}, "zh", None)
    assert "新闻网站的英文原文" in today.book["zh"]["words"]["facts_intro"]
