<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#piece-1@1200fbb -->
## Approach
Add a validated `sources.json` and `sites.py` under `shows/tech-daily/`, then move `sources.py` and `checks.py` onto that file while preserving today’s URLs, order, keys, items, facts and prompts. Finish by deriving talk-site prompt wording from the file and documenting the schema, with tests covering every refusal, RSS/Atom, paused sites, fourth sites, banners and the unchanged existing behaviour.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `sources.json` is accepted with `ars`, `tc` and `hn` in today's order and values, and `sites.load` refuses a non-JSON file, a missing or unknown field, a wrong type or value, a repeated name or key, or a file with no active site, raising `SettingsError` with every problem as one plain sentence naming the site and field. | 1–8 | 1 |
| Reading the active sites gives the same addresses, items, keys, order and facts as before; keys such as `ars:<last part of the link>`, `tc:<p number or last part of the link>` and `hn:<objectID>` do not change, and no new site is added. | 9–10 | 2 |
| The feed reader handles RSS 2.0 and Atom, uses `id`, `skip_sections`, `skip_lines`, `talk` and `active` as specified, leaves out an empty id alone with a warning, warns and continues when a site does not answer, and `items` reports how many each active site gave. | 11–19, 23 | 2 |
| `talk` sites drive grouping and prompts; without the model the fallback lists enough-text items from every non-`talk` site; `checks.SOURCES` names every site in the file, paused ones too, so old-episode banners still work; `README.md` documents each field, how to add a site, pausing with `"active": false`, and never changing a `key`. | 20–22, 24–27, 30 | 2, 3 |
| A fourth site, RSS and then Atom, goes through read, banner and prompts with no code change; tests cover each refusal, the real file, and a paused site that is not read but whose banner still works; lint passes with `ruff check shows`. | 28–32 | 3 |
| The existing tests still pass. | 33 | 1, 2, 3 |

## Phase 1: Validated site file and loader
<!-- phase: 1 -->
<!-- targets: shows/tech-daily/sources.json, shows/tech-daily/sites.py, shows/tech-daily/tests/test_safe_mode_sites.py -->
<!-- frozen: shows/tech-daily/sources.py, shows/tech-daily/checks.py, shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_script.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_stage.py -->

**Goal:** A new `sites.py` loads and strictly validates `sources.json`, returning the three real sites in file order without changing any existing show behaviour.

**Changes:**
- `shows/tech-daily/sources.json`: create exactly:
  ```json
  {
    "sites": [
      {
        "name": "Ars Technica",
        "key": "ars",
        "type": "feed",
        "url": "<copy exact ARS_URL from shows/tech-daily/sources.py>",
        "skip_sections": ["Culture", "Health", "Cars"],
        "skip_lines": ["Read full article", "Comments"],
        "talk": false,
        "active": true
      },
      {
        "name": "TechCrunch",
        "key": "tc",
        "type": "feed",
        "url": "<copy exact TC_URL from shows/tech-daily/sources.py>",
        "id": "guid",
        "skip_sections": ["Culture", "Health", "Cars"],
        "skip_lines": [],
        "talk": false,
        "active": true
      },
      {
        "name": "Hacker News",
        "key": "hn",
        "type": "hacker-news",
        "url": "<copy exact HN_URL from shows/tech-daily/sources.py>",
        "skip_sections": [],
        "skip_lines": [],
        "talk": true,
        "active": true
      }
    ]
  }
  ```
  The three URL strings must be copied unchanged from the approved tag’s `shows/tech-daily/sources.py`; do not rewrite or guess them.
- `shows/tech-daily/sites.py`: new file with:
  ```python
  from __future__ import annotations

  import json
  import re
  from dataclasses import dataclass, field
  from pathlib import Path
  from typing import Literal

  from vdlc_shows.settings import SettingsError

  @dataclass(frozen=True)
  class Site:
      name: str
      key: str
      type: Literal["feed", "hacker-news"]
      url: str
      id: Literal["link", "guid"] = "link"
      skip_sections: list[str] = field(default_factory=list)
      skip_lines: list[str] = field(default_factory=list)
      talk: bool = False
      active: bool = True

  def load(path: Path) -> tuple[Site, ...]:
      ...
  ```
  `load` must:
  - Read `path.read_text(encoding="utf-8")`; catch `json.JSONDecodeError` and `UnicodeDecodeError` and raise `SettingsError([f"{path.name} is not JSON"])`.
  - Require a JSON object with `sites`; missing top-level `sites` adds `"The file is missing the sites field"`.
  - Require `sites` to be a list; otherwise add `"The sites field is not a list"`.
  - Reject non-object site entries with `f"Site {index} is not an object"`.
  - Allowed site fields exactly: `name`, `key`, `type`, `url`, `id`, `skip_sections`, `skip_lines`, `talk`, `active`.
  - Required site fields exactly: `name`, `key`, `type`, `url`. For each missing field add `f"Site {label} is missing the {field} field"`, where `label` is the site name when it is a non-empty string, otherwise the index.
  - For each unknown field add `f"Site {label} has an unknown field {field}"`.
  - Validate present fields and add `f"Site {label} has an invalid {field}"` for each failure:
    - `name`: string, length 1–24, no `:`.
    - `key`: string matching `^[a-z0-9]+$`.
    - `type`: exactly `"feed"` or `"hacker-news"`.
    - `url`: string starting `https://`.
    - `id`: exactly `"link"` or `"guid"`.
    - `skip_sections` and `skip_lines`: list of strings.
    - `talk` and `active`: actual `bool`, not integer.
  - Track repeated names and keys; add `f"Site name {value!r} is repeated"` or `f"Site key {value!r} is repeated"`.
  - Track `active`; if no site has `active is True` (missing defaults to `True`), add `"The file has no active site"`.
  - Accumulate every problem, then `raise SettingsError(problems)` if non-empty.
  - Return `tuple(Site(...))` in file order, including inactive sites, copying list fields.
- `shows/tech-daily/tests/test_safe_mode_sites.py`: new pytest file. Obtain the module as neighbouring tests do: `sites = SHOW.module("sites")` using the existing `SHOW` from `conftest.py`. Import `SettingsError` from `vdlc_shows.settings`. Use `tmp_path` and `json.dumps` for malformed files; no network, no threads, no teardown beyond pytest’s `tmp_path`/`monkeypatch`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_load_real_sources_json`: loads `Path(__file__).resolve().parents[1] / "sources.json"`; asserts three `Site` records in order `Ars Technica`, `TechCrunch`, `Hacker News`; keys `ars`, `tc`, `hn`; types `feed`, `feed`, `hacker-news`; URLs equal local constants copied unchanged from the approved `sources.py` `ARS_URL`, `TC_URL`, `HN_URL`; `tc.id == "guid"`; `ars.skip_sections == ["Culture", "Health", "Cars"]`; `tc.skip_sections == ["Culture", "Health", "Cars"]`; `ars.skip_lines == ["Read full article", "Comments"]`; `tc.skip_lines == []`; `hn.talk is True`; all `active is True`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_load_rejects_non_json`: write `b"{not json"` to `tmp_path / "sources.json"`; assert `pytest.raises(SettingsError)` and one problem containing `"not JSON"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_load_reports_missing_sites_field`: write `{"other": []}`; assert one problem containing `"sites"` and `"missing"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_load_reports_missing_required_field`: parameterize field `name`, `key`, `type`, `url`; remove that field from one site; assert one problem containing the site label and the field name.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_load_reports_unknown_field`: add `"colour": "blue"` to one site; assert one problem containing the site name and `"colour"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_load_reports_invalid_values`: parameterize each invalid case from spec behaviour 5; assert one problem containing the site label and the field name. Cases: empty name, 25-character name, name containing `:`, key `Ars-1`, key `ars_1`, type `rss`, URL `http://example.com`, id `url`, `skip_sections` as `"Culture"`, `skip_lines` as `[1]`, `talk` as `"yes"`, `active` as `0`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_load_reports_duplicate_name_and_key`: two sites sharing `name` and two sharing `key`; assert problems naming repeated `name` and repeated `key`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_load_reports_no_active_site`: parameterize `{"sites": []}` and a valid site with `"active": false`; assert one problem containing `"no active site"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_load_reports_every_problem`: one JSON file with a missing required field, an unknown field, an invalid key, a duplicate name, and no active site; assert all expected problem sentences are present, not just the first.
- [ ] `ruff check shows` passes.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_sites.py -k load -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Read, group and banner from the site file
<!-- phase: 2 -->
<!-- targets: shows/tech-daily/sources.py, shows/tech-daily/checks.py, shows/tech-daily/tests/test_safe_mode_sites.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_script.py -->
<!-- frozen: shows/tech-daily/sites.py, shows/tech-daily/sources.json, shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_stage.py -->

**Goal:** Safe Mode reads only active sites in file order through one RSS/Atom feed reader, preserves all current keys/items/facts, treats paused sites as known to banners, and groups talk sites by the `talk` field.

**Changes:**
- `shows/tech-daily/sources.py`:
  - Add `from pathlib import Path`, `import re`, `import email.utils`, and `from . import sites`.
  - Replace the three URL constants and `FEEDS` with:
    ```python
    SITES: tuple[sites.Site, ...] = sites.load(Path(__file__).with_name("sources.json"))
    ```
  - Remove `ARS_URL`, `TC_URL`, `HN_URL`, `FEEDS`, `SECTION_DROP` and `CLOSING`. Keep `get`, `_Paragraphs`, `_paragraphs`, `_last_part`, `_utc`, `_item`, the existing four-day window constants, and all other public signatures named in the spec.
  - Add private helpers:
    - `def _site_for(source: str) -> sites.Site | None` returns the matching `Site` by `name` from `SITES`.
    - `def _is_talk(source: str) -> bool` returns `True` only when that `Site.talk is True`.
    - `def _key(site: sites.Site, link: str, guid: str = "") -> str`: choose `guid` when `site.id == "guid"` and `guid` is non-empty, otherwise `link`; if the chosen text contains `?p=<digits>` or `&p=<digits>`, use those digits; otherwise use existing `_last_part`; return `f"{site.key}:{suffix}"`.
    - `def _feed(data: bytes, site: sites.Site) -> list[dict]`: parse XML with `xml.etree.ElementTree`; on `ET.ParseError` emit `report.warning("Safe Mode news", f"{site.name} is not RSS or Atom")` and return `[]`. Accept root local names `rss` and `feed`; any other root emits the same warning and returns `[]`.
    - RSS 2.0 path: iterate `channel/item`; use first non-empty `<title>`; choose `<link>` with no `rel` or `rel="alternate"`; use `<pubDate>`; use first `<category>` text as section; text HTML is first non-empty `<content:encoded>` then `<description>`. Omit items with no title or no link as today. Omit an item when `section.lower()` is in `{s.lower() for s in site.skip_sections}`. Split text via `_paragraphs` and drop paragraphs whose stripped lower-case text is in `{s.lower() for s in site.skip_lines}`.
    - Atom path: entries are `{http://www.w3.org/2005/Atom}entry`; use entry `title`, the `link` whose `rel` is absent or `alternate`, `published` else `updated`, first `category`’s `term`, and `content` else `summary`. Apply the same section and line skipping.
    - Compute each feed item key with `_key(site, link, guid)`; if the suffix after `:` is empty, emit `report.warning("Safe Mode news", f"{site.name} has an item with no id")` and skip that item alone.
    - `def _hacker_news(data: bytes, site: sites.Site) -> list[dict]`: parse JSON; on `json.JSONDecodeError` emit `report.warning("Safe Mode news", f"{site.name} is not JSON")` and return `[]`; keep existing HN field extraction, but use `site.name` as `source` and `f"{site.key}:{objectID}"` as key. If `objectID` is empty, emit `report.warning("Safe Mode news", f"{site.name} has an item with no id")` and skip that hit.
  - Rewrite `read(now: dt.datetime | None = None) -> list[dict]` to iterate `SITES` in file order, skip `not site.active`, call `get(site.url)`, on `OSError` emit exactly `report.warning("Safe Mode news", f"could not read {site.name}")` and continue, dispatch `site.type` to `_hacker_news(data, site)` or `_feed(data, site)`, collect results, and keep the existing four-day filtering with `now`.
  - In `items(made: list[str]) -> list[dict]`, keep the existing made-filtering return shape, but before returning call `read()`, count returned items per active site name in file order, and `report.say("- News read: " + ", ".join(f"{site.name} {counts[site.name]}" for site in SITES if site.active))`. Exact example: `- News read: Ars Technica 12, TechCrunch 18, Hacker News 29`.
  - In `_group(story: dict, items: list[dict], now: dt.datetime) -> int`, replace the literal `Hacker News` check with `_is_talk(story["source"])`; keep the existing talk group index.
  - In `arrange(...)`, change only the no-model fallback condition from “Ars Technica” to: site exists from `_site_for(story["source"])`, site is active, and `site.talk is False`.
- `shows/tech-daily/checks.py`: add `from pathlib import Path` and `from . import sites`; replace the fixed `SOURCES` literal with the same collection type, currently:
  ```python
  SOURCES = tuple(site.name for site in sites.load(Path(__file__).with_name("sources.json")))
  ```
  This includes paused sites and preserves file order.
- `shows/tech-daily/tests/test_safe_mode_sources.py`: update only how it finds addresses/names now that constants are gone. Replace `sources.ARS_URL`, `sources.TC_URL`, `sources.HN_URL` and `sources.FEEDS` with values derived from `sources.SITES` (for example a local `SITE_URL = {site.key: site.url for site in sources.SITES}`). Change the existing no-model fallback test that leaves out a 95-word TechCrunch item so it now expects that TechCrunch item to be listed.
- `shows/tech-daily/tests/test_safe_mode_script.py`: update `test_banner_sources_match_feeds` to assert `checks.SOURCES == tuple(site.name for site in sources.SITES)` instead of using removed `sources.FEEDS`. Keep the test’s meaning.
- `shows/tech-daily/tests/test_safe_mode_sites.py`: extend with the read/grouping/checks tests below. Use `monkeypatch.setattr(sources, "get", fake_get)` and `monkeypatch.setattr(sources, "SITES", ...)`; never use real network. Use fixed UTC datetimes such as `dt.datetime(2026, 12, 22, 12, tzinfo=dt.timezone.utc)`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_read_uses_active_sites_in_file_order_and_keeps_keys_and_fields`: with real `sources.SITES` and a fake `get`, record requested URLs; assert they equal `[site.url for site in sources.SITES if site.active]` in order. Return RSS for `ars` with link `https://arstechnica.com/story`, RSS for `tc` with guid `https://techcrunch.com/?p=3203703`, and HN JSON with `objectID: 123`; assert keys `ars:story`, `tc:3203703`, `hn:123`, sources/order `Ars Technica`, `TechCrunch`, `Hacker News`, and all item dictionaries contain exactly `key`, `source`, `section`, `title`, `date`, `url`, `text`, `points`, `comments`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_read_parses_rss_2_0_and_atom`: use two temporary `Site` records and fake XML. RSS asserts title, alternate/no-rel link, `pubDate`, first category, `content:encoded` preferred over description, paragraph skipping, and section skipping. Atom asserts entry title, alternate/no-rel link, `published` preferred over `updated`, first category `term`, `content` preferred over `summary`, paragraph skipping, and section skipping.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_read_warns_and_continues_when_site_does_not_answer`: two active sites; first `get` raises `OSError`, second returns a good feed; assert combined captured output contains `could not read <first site name>` and the second site’s item is returned.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_read_bad_root_warns_and_continues`: one active site returns `<html />`, another returns a good feed; assert warning names the bad site and good site items continue.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_read_empty_id_warns_and_continues`: HN JSON has one hit with empty `objectID` and one hit with `objectID: 123`; assert one warning naming the site, only the good hit is returned, and other sites continue when present.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_all_active_sites_fail_returns_empty_and_warns_each`: two active sites both raise `OSError`; assert `read() == []` and combined output contains one `could not read <name>` per active site.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_items_prints_exact_news_read_line`: monkeypatch `sources.read` to return dicts with `source` counts 12 `Ars Technica`, 18 `TechCrunch`, 29 `Hacker News` and keys present; call `sources.items([])`; assert combined captured output contains exactly `- News read: Ars Technica 12, TechCrunch 18, Hacker News 29`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_talk_grouping_uses_talk_field_not_name`: monkeypatch `sources.SITES` with a talk `Hacker News`, a talk `Lobsters`, and a non-talk `Ars Technica`; build equivalent `_item(...)` stories; assert `_group` gives the same group for both talk-site stories and a different group for the non-talk story.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_paused_site_is_not_fetched`: monkeypatch `sources.SITES` with one active and one inactive site and a fake `get`; assert only the active URL was requested and only active items are returned.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_checks_sources_include_paused_and_banner_accepts_it`: monkeypatch `checks.SOURCES` to tuple containing active and paused names, assert the paused name is present, and build a banner logline exactly as the existing `test_banner_accepts_120_letters_for_every_source` helper does, substituting the paused name; assert `checks.banner(...) is not None`.
- [ ] Existing `shows/tech-daily/tests/test_safe_mode_sources.py` and `test_safe_mode_script.py` pass after the constant-reference updates and the new 95-word TechCrunch fallback expectation.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_sites.py shows/tech-daily/tests/test_safe_mode_sources.py shows/tech-daily/tests/test_safe_mode_script.py shows/tech-daily/tests/test_safe_mode_show.py shows/tech-daily/tests/test_safe_mode_daily.py shows/tech-daily/tests/test_safe_mode_stage.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Talk prompts, README and fourth-site proof
<!-- phase: 3 -->
<!-- targets: shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/tests/test_safe_mode_sites.py -->
<!-- frozen: shows/tech-daily/sites.py, shows/tech-daily/sources.json, shows/tech-daily/sources.py, shows/tech-daily/checks.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_script.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_stage.py -->

**Goal:** Prompt talk sentences come from the file’s `talk` sites, the README explains the schema, and a fourth RSS or Atom site works through read, banner and prompts with no code change.

**Changes:**
- `shows/tech-daily/prompts.py`: add `from . import sources`. Do not change public signatures. Build the talk fragment at call time from `talk_names = tuple(site.name for site in sources.SITES if site.talk)`.
  - `or_phrase`: empty → omit; one → that name; two → `"Name1 or Name2"`; more → comma-separated with `or` before the last.
  - `and_phrase`: empty → omit; one → that name; two → `"Name1 and Name2"`; more → comma-separated with `and` before the last.
  - The two existing sentences become:
    - `f"A {or_phrase} title"`
    - `f"{and_phrase} {'is' if len(talk_names) == 1 else 'are'}"`
  - With the real file, produce exactly `A Hacker News title` and `Hacker News is`. With `Hacker News` and `Lobsters`, produce exactly `A Hacker News or Lobsters title` and `Hacker News and Lobsters are`. With no talk sites, omit both sentences entirely. Leave `RULES` a plain string that is never `%`/`.format`-ed; keep `TOPICS` doubled braces.
- `shows/tech-daily/README.md`: add a `## News sites` section documenting every field (`name`, `key`, `type`, `url`, `id`, `skip_sections`, `skip_lines`, `talk`, `active`), how to add a site, pausing with `"active": false` instead of deleting, and never changing a `key`.
- `shows/tech-daily/tests/test_safe_mode_sites.py`: extend with prompt, fourth-site and README tests. Use `prompts = SHOW.module("prompts")` and `sources = SHOW.module("sources")`. For prompt tests, load the committed pilot facts with `json.loads((Path(__file__).resolve().parents[1] / "episodes/2026-12-22-pilot/facts.json").read_text())` and pass `language="en"`, `source=None`. Use a fake item with exactly the item keys `key`, `source`, `section`, `title`, `date`, `url`, `text`, `points`, `comments`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_prompts_one_talk_site_matches_today`: with real `sources.SITES`, assert `"A Hacker News title"` is in `prompts.topics([fake_item])` and `"Hacker News is"` is in `prompts.script(pilot_facts, "en", None)`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_prompts_two_talk_sites`: monkeypatch `sources.SITES` to include talk `Hacker News` and talk `Lobsters`; assert `"A Hacker News or Lobsters title"` is in `prompts.topics([fake_item])` and `"Hacker News and Lobsters are"` is in `prompts.script(pilot_facts, "en", None)`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_prompts_omit_talk_sentences_without_talk_sites`: monkeypatch `sources.SITES` to active non-talk sites only; assert neither `"A Hacker News title"` nor `"Hacker News is"` appears in the built topic/script prompts.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_fourth_rss_site_works_without_code_change`: create a fourth `Site(name="Example RSS", key="exr", type="feed", url="https://example.com/rss", active=True)`, monkeypatch `sources.SITES` to that site, monkeypatch `sources.get` to return RSS with link `https://example.com/story`; assert `read()` returns key `exr:story`; monkeypatch `checks.SOURCES` to include `"Example RSS"` and assert the existing banner helper accepts a logline naming it; assert `prompts.topics([item])` and `prompts.script(pilot_facts, "en", None)` both build strings.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_fourth_atom_site_works_without_code_change`: same as above with an Atom feed, key `exa:story`, name `Example Atom`, `checks.SOURCES` accepted, and prompts build.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, test `test_readme_documents_news_sites`: read `Path(__file__).resolve().parents[1] / "README.md"`; assert it contains `"News sites"`, every field name, `'"active": false'`, and wording that a `key` must never change.
- [ ] `ruff check shows` passes.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_sites.py shows/tech-daily/tests/test_safe_mode_sources.py shows/tech-daily/tests/test_safe_mode_script.py shows/tech-daily/tests/test_safe_mode_show.py shows/tech-daily/tests/test_safe_mode_daily.py shows/tech-daily/tests/test_safe_mode_stage.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Phase 1 validation may miss one refusal or stop at the first problem; the Phase 1 parameterized refusal tests and `test_load_reports_every_problem` catch this.
- Phase 2 removes `ARS_URL`, `TC_URL`, `HN_URL`, `FEEDS`, `SECTION_DROP` and `CLOSING`, which existing tests use; Phase 2 targets those tests and runs all Safe Mode test files.
- Feed parsing can drift on namespaces, link `rel`, date preference or text fallback; the RSS/Atom tests in Phase 2 assert each named rule.
- The exact count line can gain different punctuation or ordering; `test_items_prints_exact_news_read_line` catches it.
- Removing the literal `Hacker News` from grouping can leave a non-talk site in the talk group; the talk-field test in Phase 2 catches it.
- Prompt wording can change by one letter; Phase 3’s one-talk-site test and existing `test_safe_mode_script.py` prompt tests catch it.
- A paused site may be fetched accidentally or dropped from banners; Phase 2 tests cover both sides.
- Later phases re-run Phase 1’s `-k load` verify, so Phase 1 tests must not import removed `sources.py` constants; the plan copies the pre-change URL strings into local test constants instead.

## Open questions
- The exact three URL strings are not repeated in this plan; the assumption is that the builder copies them unchanged from `shows/tech-daily/sources.py` as it exists on the approved tag.
- A present but non-array top-level `sites` value is treated as a malformed file with `The sites field is not a list`; the spec explicitly names only the missing-field and no-active cases.
- The paused-banner test reuses the existing banner logline shape from `test_safe_mode_script.py`; no new banner format is assumed.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/017-news-sites-piece-1-safe-mode/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/017-news-sites-piece-1-safe-mode`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

