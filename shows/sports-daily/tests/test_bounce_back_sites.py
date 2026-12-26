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


def game(number):
    sides = [{"homeAway": where, "team": {"id": team, "displayName": team}, "score": "1"} for where, team in (("home", "Reds"), ("away", "Blues"))]
    return {"id": number, "date": "2026-12-21T16:30Z", "competitions": [{"competitors": sides, "status": {"type": {"completed": True, "detail": "FT"}}}]}


@pytest.fixture
def show(tmp_path):
    """The show with these leagues and answers, and no other change: its files are copied, none is touched."""
    def use(*leagues, **answers):
        folder = tmp_path / f"show-{len(list(tmp_path.iterdir()))}"
        folder.mkdir()
        for path in [*FOLDER.glob("*.py"), FOLDER / "show.toml"]:
            shutil.copy(path, folder)
        (folder / "sources.json").write_text(json.dumps({"sites": [ESPN | {"leagues": list(leagues)}]}), encoding="utf-8")
        sources = settings.load(folder).module("sources")
        sources.asked = []
        sources.get_json = lambda url: sources.asked.append(url) or next((answer for part, answer in answers.items() if part in url), {})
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
