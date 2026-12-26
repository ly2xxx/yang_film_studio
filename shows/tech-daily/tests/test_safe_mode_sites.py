"""The file of news sites: what it holds, what is refused, and a new site without any new code."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from vdlc_shows import settings

FOLDER = Path(__file__).resolve().parents[1]
sites = settings.load(FOLDER).module("sites")
ARS = {"name": "Ars Technica", "key": "ars", "type": "feed", "url": "https://example.com/ars"}
NEW = {"name": "New Site", "key": "new", "type": "feed", "url": "https://example.com/new"}


def load(tmp_path, *listed, text=None):
    path = tmp_path / "sources.json"
    path.write_text(json.dumps({"sites": list(listed)}) if text is None else text, encoding="utf-8")
    return sites.load(path)


def refused(tmp_path, *listed, **more):
    with pytest.raises(settings.SettingsError) as error:
        load(tmp_path, *listed, **more)
    return error.value.problems


def test_the_real_file_loads_three_sites_in_order():
    found = sites.load(FOLDER / "sources.json")
    assert [(site.name, site.key, site.type, site.id, site.talk, site.active) for site in found] == [
        ("Ars Technica", "ars", "feed", "link", False, True), ("TechCrunch", "tc", "feed", "guid", False, True), ("Hacker News", "hn", "hacker-news", "link", True, True)]
    assert found[0].skip_lines == ["Read full article", "Comments"] and found[0].skip_sections == found[1].skip_sections == ["Culture", "Health", "Cars"]
    assert [site.url for site in found] == ["https://feeds.arstechnica.com/arstechnica/index", "https://techcrunch.com/feed/", "https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=30"]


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


def test_load_reports_no_active_site_and_every_problem(tmp_path):
    for listed in ([], [ARS | {"active": False}]):
        assert refused(tmp_path, *listed) == ["sources.json: The file has no active site"]
    assert refused(tmp_path, {"name": "New Site", "type": "rss", "url": "https://example.com", "active": False, "more": 1}, "site", ARS | {"active": False}, ARS | {"active": False}) == [
        "sources.json: Site New Site has unknown field more", "sources.json: Site New Site is missing key", "sources.json: Site New Site has a bad type: it must be feed or hacker-news",
        "sources.json: Site #2 is not an object with a name, a key, a type and a url", "sources.json: Site name Ars Technica is repeated", "sources.json: Site key ars is repeated",
        "sources.json: The file has no active site"]


def test_load_applies_defaults(tmp_path):
    assert load(tmp_path, ARS) == (sites.Site("Ars Technica", "ars", "feed", "https://example.com/ars", "link", [], [], False, True),)
