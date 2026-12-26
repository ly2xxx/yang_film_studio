"""The file of news sites and leagues: what it holds, what is refused."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from vdlc_shows import settings

FOLDER = Path(__file__).resolve().parents[1]
sites = settings.load(FOLDER).module("sites")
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
    ({"name": ""}, "has a bad name: it must be text that isn't empty"), ({"key": "E S"}, "has a bad key: it must be small letters and digits"), ({"type": "rss"}, "has a bad type: it must be espn"), ({"type": None}, "has a bad type: it must be espn"),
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
