<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#piece-1@4e1483a -->
## Approach
Add a validated `shows/tech-daily/sources.json` and `sites.py` without changing today’s three sites, then point `sources.py` at the active `Site` records with one RSS/Atom reader plus the existing Hacker News reader, keeping every item key and field. `checks.py` keeps every site name for banners, `prompts.py` derives only the two talk-site sentences, and the README documents the file. Tests cover every refusal, the real file, RSS and Atom fourth sites, paused banners, grouping, prompts, and lint.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `sources.json` is accepted with `ars`, `tc` and `hn` in today's order and values, and `sites.load` refuses a non-JSON file, a missing or unknown field, a wrong type or value, a repeated name or key, or a file with no active site, raising `SettingsError` with every problem as one plain sentence naming the site and field. | 1-8 | Phase 1 |
| Reading the active sites gives the same addresses, items, keys, order and facts as before; keys such as `ars:<last part of the link>`, `tc:<p number or last part of the link>` and `hn:<objectID>` do not change, and no new site is added. | 2, 9, 10 | Phase 2 |
| The feed reader handles RSS 2.0 and Atom, uses `id`, `skip_sections`, `skip_lines`, `talk` and `active` as specified, leaves out an empty id alone with a warning, warns and continues when a site does not answer, and `items` reports how many each active site gave. | 3, 9, 11-19, 23 | Phase 2 |
| `talk` sites drive grouping and prompts; without the model the fallback lists enough-text items from every non-`talk` site; `checks.SOURCES` names every site in the file, paused ones too, so old-episode banners still work; `README.md` documents each field, how to add a site, pausing with `"active": false`, and never changing a `key`. | 20-22, 25-27, 30 | Phase 2, Phase 3 |
| A fourth site, RSS and then Atom, goes through read, banner and prompts with no code change; tests cover each refusal, the real file, and a paused site that is not read but whose banner still works; lint passes with `ruff check shows`. | 28-29, 31-32 | Phase 2, Phase 3 |
| The existing tests still pass. | 33 | Phase 2, Phase 3 |

## Phase 1: Validated site file

<!-- phase: 1 -->
<!-- targets: shows/tech-daily/sources.json, shows/tech-daily/sites.py, shows/tech-daily/README.md, shows/tech-daily/tests/test_safe_mode_sites.py -->
<!-- frozen: shows/tech-daily/sources.py, shows/tech-daily/checks.py, shows/tech-daily/prompts.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_script.py, shows/tech-daily/tests/test_safe_mode_show.py -->

**Goal:** `sites.load` accepts the real file and refuses every malformed file in one test run, and the README lists the two new files.

**Changes:**
- `shows/tech-daily/sources.json`: create `{"sites": [...]}` in exactly this file order: `ars`, `tc`, `hn`. Copy the exact current `ARS_URL`, `TC_URL`, `HN_URL` string literals from `shows/tech-daily/sources.py`; do not retype them from memory. Use the values from the approved spec: `ars` is `feed` with `skip_sections` `["Culture", "Health", "Cars"]`, `skip_lines` `["Read full article", "Comments"]`, `talk: false`, `active: true`; `tc` is `feed` with `id: "guid"`, the same `skip_sections`, empty `skip_lines`, `talk: false`, `active: true`; `hn` is `hacker-news` with empty `skip_sections`, empty `skip_lines`, `talk: true`, `active: true`.
- `shows/tech-daily/sites.py`: add exactly:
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
  `load` reads UTF-8 text, calls `json.loads`, and catches `json.JSONDecodeError` to raise `SettingsError(["sources.json is not JSON"])`. It collects every other problem in file order and raises once with `SettingsError(problems)`. Use these exact sentence forms:
  - missing top-level: `The file has no sites field`
  - `sites` not a list: `The sites field is not a list`
  - site not an object: `Site #<1-based index> is not an object`
  - missing required field: `Site <label> is missing <field>`, where `<label>` is the site `name` when it is a non-empty string, otherwise `#<1-based index>`
  - unknown field: `Site <label> has unknown field <field>`
  - bad value: `Site <label> has a bad <field>`
  - repeated: `Site name <value> is repeated` or `Site key <value> is repeated`
  - no active site: `The file has no active site`
  Required fields are exactly `name`, `key`, `type`, `url`. Optional fields are exactly `id`, `skip_sections`, `skip_lines`, `talk`, `active`. Validate `name` as a string of length 1 to 24 with no `:`; `key` as a string matching `^[a-z0-9]+$`; `type` as `"feed"` or `"hacker-news"`; `url` as a string starting `https://`; `id` as `"link"` or `"guid"`; `skip_sections` and `skip_lines` as lists of strings; `talk` and `active` as real booleans. Default `id` to `"link"`, the two lists to empty lists, `talk` to `False`, and `active` to `True`. Detect repeated names and keys in file order. After validation, if no site has `active is True`, append `The file has no active site`.
- `shows/tech-daily/README.md`: in the existing files/settings table, add rows for `sites.py` and `sources.json`, using the same column format as the neighbouring rows. State that `sites.py` validates and loads the news sites, and that `sources.json` is the site list. Do not add the `News sites` section yet.
- `shows/tech-daily/tests/test_safe_mode_sites.py`: create the file with `from vdlc_shows import settings`, `from vdlc_shows.settings import SettingsError`, `FOLDER = Path(__file__).parents[1]`, and `SHOW = settings.load(FOLDER)`. Use `sites = SHOW.module("sites")`, `tmp_path` for bad files, and helper `write_json(tmp_path, value) -> Path`. Include tests named exactly:
  - `test_the_real_file_loads_three_sites_in_order`: load `FOLDER / "sources.json"` and assert keys `("ars", "tc", "hn")`, names `("Ars Technica", "TechCrunch", "Hacker News")`, types `("feed", "feed", "hacker-news")`, `tc.id == "guid"`, `ars.skip_sections == ["Culture", "Health", "Cars"]`, `tc.skip_sections == ["Culture", "Health", "Cars"]`, `ars.skip_lines == ["Read full article", "Comments"]`, `hn.talk is True`, all `active is True`, and URLs equal the three literal old URL strings copied from the approved pre-change `sources.py`.
  - `test_load_refuses_a_file_that_is_not_json`: write `{not json`; assert `.problems == ["sources.json is not JSON"]`.
  - `test_load_reports_missing_top_level_and_site_fields`: test `{}` and a site missing `url`; assert `The file has no sites field` and `Site <label> is missing url`.
  - `test_load_reports_unknown_fields`: add `"colour": "red"`; assert `Site <label> has unknown field colour`.
  - `test_load_reports_wrong_types_and_values`: one file with bad `name`, `key`, `type`, `url`, `id`, `skip_sections`, `skip_lines`, `talk`, `active`; assert every `Site <label> has a bad <field>` sentence is in `.problems`.
  - `test_load_reports_repeated_names_and_keys`: two sites with the same name and two with the same key; assert both repeated sentences.
  - `test_load_reports_no_active_site_and_every_problem`: assert `{"sites": []}`, all-`false` file, and a multi-problem file all report their expected sentences.
  - `test_load_applies_defaults`: a minimal site with only `name`, `key`, `type`, `url` loads with `id == "link"`, empty lists, `talk is False`, `active is True`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, tests `test_the_real_file_loads_three_sites_in_order`, `test_load_refuses_a_file_that_is_not_json`, `test_load_reports_missing_top_level_and_site_fields`, `test_load_reports_unknown_fields`, `test_load_reports_wrong_types_and_values`, `test_load_reports_repeated_names_and_keys`, `test_load_reports_no_active_site_and_every_problem`, and `test_load_applies_defaults`: prove spec behaviours 1-8 with `tmp_path`, exact `.problems` membership, and no network or background processes.
- [ ] `shows/tech-daily/README.md` names `sites.py` and `sources.json` in its file table, so the existing README coverage test still passes.
- [ ] `ruff check shows` exits 0.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_sites.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Read the active sites from the file

<!-- phase: 2 -->
<!-- targets: shows/tech-daily/sources.py, shows/tech-daily/checks.py, shows/tech-daily/tests/test_safe_mode_sites.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_script.py -->
<!-- frozen: shows/tech-daily/sites.py, shows/tech-daily/sources.json, shows/tech-daily/README.md, shows/tech-daily/prompts.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/conftest.py -->

**Goal:** Safe Mode reads only the active sites from `SITES`, produces the same item keys and facts as before, supports RSS and Atom fourth sites, and banners accept every site name including paused ones.

**Changes:**
- `shows/tech-daily/sources.py`: keep the existing imports plus `import email.utils`, `import json`, `import re`, `import xml.etree.ElementTree as ET`, `from vdlc_shows import report`, and `from . import sites`. Add exactly:
  ```python
  SITES: tuple[sites.Site, ...] = sites.load(Path(__file__).with_name("sources.json"))
  ```
  Remove `ARS_URL`, `TC_URL`, `HN_URL`, `FEEDS`, `SECTION_DROP`, and `CLOSING`. Keep `get`, `_Paragraphs`, `_paragraphs`, `_last_part`, `_utc`, `_item`, and the public signatures `read(now: dt.datetime | None = None) -> list[dict]`, `items(made: list[str]) -> list[dict]`, `_group(story: dict, items: list[dict], now: dt.datetime) -> int`, and `arrange(stories: list[dict], items: list[dict], made: list[str], now: dt.datetime | None = None) -> list[dict]`.
  Add private helpers:
  ```python
  def _local(tag: str) -> str
  def _first_text(element: ET.Element, name: str) -> str
  def _feed_link(element: ET.Element, atom: bool) -> str
  def _feed_category(element: ET.Element, atom: bool) -> str
  def _when(text: str) -> dt.datetime | None
  def _key(site: sites.Site, link: str, guid: str) -> str
  def _feed(data: bytes, site: sites.Site, now: dt.datetime) -> list[dict]
  def _hacker_news(data: bytes, site: sites.Site) -> list[dict]
  def _is_talk(source: str) -> bool
  def _is_active_non_talk(source: str) -> bool
  ```
  `_local` returns the part after the last `}` in an ElementTree tag. `_first_text` returns the first non-empty stripped text of a descendant whose local tag equals `name`. `_feed_link` returns the first `link` descendant whose `rel` is absent or `alternate`, using `href` for Atom and text for RSS. `_feed_category` returns the first `category` text for RSS or `term` attribute for Atom. `_when` tries `email.utils.parsedate_to_datetime(text)` then `dt.datetime.fromisoformat(text.replace("Z", "+00:00"))`, normalises with `_utc`, and returns `None` on failure. `_key` returns `site.key + ":" + value`, where `value` is `_last_part(link)` for `site.id == "link"`; for `site.id == "guid"` use the first `[?&]p=(\d+)` number in `guid`, otherwise `_last_part(link)`.
  `_feed` parses the root: local tag neither `rss` nor `feed` calls `report.warning("Safe Mode news", f"could not read {site.name}")` and returns `[]`. For RSS use `item` descendants; for Atom use `entry` descendants. For each entry: require non-empty `title` and `link`, otherwise skip silently; compute `section` from `_feed_category`; skip when `section.casefold()` is in `{value.casefold() for value in site.skip_sections}`; compute `guid` from `guid` (RSS) or `id` (Atom); compute the key with `_key`; if the part after the first `:` is empty, call `report.warning("Safe Mode news", f"{site.name} item has no id")` and skip that item alone; parse date from `pubDate` (RSS) or `published` then `updated` (Atom); skip when missing or older than `now - dt.timedelta(days=4)`; choose raw text from `encoded` (RSS) or `content` (Atom), else `description` (RSS) or `summary` (Atom); turn raw text into paragraphs with `_paragraphs`, then remove paragraphs whose `casefold()` matches any `site.skip_lines` `casefold()`; append `_item(key, site.name, section, title, when, link, text)`.
  `_hacker_news(data, site)` keeps the existing Hacker News JSON parsing body unchanged except it uses `site.name` as `source`, `site.key + ":"` as the key prefix, and leaves the existing broken-entry isolation in place.
  `read(now)` normalises `now` with `_utc` and `dt.datetime.now(dt.timezone.utc)` when `None`, iterates `SITES` in file order, skips `not site.active`, calls `_hacker_news` for `hacker-news` and `_feed` for `feed`, and catches `OSError`, `ET.ParseError`, `ValueError`, `TypeError`, `KeyError`, and `json.JSONDecodeError` per site to call `report.warning("Safe Mode news", f"could not read {site.name}")` and continue. It returns the concatenated items in site order.
  `items(made)` calls `read()`, builds `counts = {site.name: 0 for site in SITES if site.active}`, increments `counts[story["source"]]` for each story whose source is a key, calls `report.say("- News read: " + ", ".join(f"{name} {count}" for name, count in counts.items()))`, and returns `[story for story in read_result if story["key"] not in made]`.
  `_group` replaces any literal comparison against `"Hacker News"` with `_is_talk(story["source"])`, leaving the existing returned group index unchanged. `arrange`'s no-model fallback replaces any literal source check with `_is_active_non_talk(story["source"])`, leaving the existing enough-text and ordering rules unchanged.
- `shows/tech-daily/checks.py`: add `from . import sources` if absent. Replace the literal `SOURCES` right-hand side with every `Site.name` from `sources.SITES` in file order, including paused sites. Keep the exact existing collection constructor: if the current line uses parentheses use `SOURCES = tuple(site.name for site in sources.SITES)`, if it uses square brackets use `SOURCES = [site.name for site in sources.SITES]`.
- `shows/tech-daily/tests/test_safe_mode_sources.py`: update `FakeFetch` to map `sources.SITES[0].url`, `sources.SITES[1].url`, and `sources.SITES[2].url` to the existing `ars`, `techcrunch`, and `hn` pages. Replace every use of `ARS_URL`, `TC_URL`, or `HN_URL` with the matching `sources.SITES[i].url`. In the no-model fallback test, rename it to `test_without_the_model_the_newest_long_stories_of_non_talk_sites_are_listed`, add a 95-word TechCrunch item with `source="TechCrunch"`, and assert `arrange(...)` includes it while still excluding talk-site items.
- `shows/tech-daily/tests/test_safe_mode_script.py`: change only `test_banner_sources_match_feeds` to assert `list(checks.SOURCES) == [site.name for site in sources.SITES]` instead of using `sources.FEEDS`.
- `shows/tech-daily/tests/test_safe_mode_sites.py`: add a helper `custom_show(tmp_path, data) -> SHOW` that copies every `*.py` file and `show.toml` from `FOLDER` into `tmp_path`, writes `tmp_path / "sources.json"` with `json.dumps(data)`, and returns `settings.load(tmp_path)`. Add tests named exactly:
  - `test_rss_feed_uses_the_required_fields`: custom one-site file; fake `get` returns RSS 2.0 with `title`, `link rel="alternate"`, `pubDate`, first `category`, and `content:encoded`; call `read(now=dt.datetime(2026, 12, 26, 12, tzinfo=dt.timezone.utc))`; assert `key == "ex:rss-story"`, source, section, title, URL, `text == ["First.", "Second."]`, `points == 0`, `comments == 0`, and `date` is not `None`.
  - `test_atom_feed_uses_the_required_fields`: same shape with `<feed><entry>`, `link rel="alternate" href`, `published`, first `category term`, and `content`; assert key `ex:atom-story`, source, section, title, URL, and text.
  - `test_skip_sections_and_skip_lines_drop_matching_parts`: site with `skip_sections: ["Culture"]`, `skip_lines: ["Comments"]`; feed has a Culture item and a Tech item with paragraphs `["Read full article", "Comments", "Keep this"]`; assert the Culture item is absent and the Tech item text is `["Read full article", "Keep this"]`.
  - `test_other_feed_root_warns_and_other_sites_continue`: two active sites; first returns `<html/>`, second returns one valid RSS item; assert the second item is returned and captured stdout contains the first site name and `Safe Mode news`.
  - `test_empty_id_warns_and_omits_only_that_item`: one site; RSS has one item whose link is `https://example.com/` and one valid link; assert only the valid item is returned and captured stdout contains the site name and `no id`.
  - `test_items_count_line_has_each_active_site_in_file_order`: monkeypatch `sources.read` to return exactly 12 Ars Technica items, 18 TechCrunch items, and 29 Hacker News items with keys; call `sources.items([])`; assert `captured.out` contains exactly `- News read: Ars Technica 12, TechCrunch 18, Hacker News 29`.
  - `test_talk_field_drives_grouping_not_the_name_hacker_news`: custom show with `Hacker News` `talk: false` and `Lobsters` `talk: true`; build complete items with `sources._item`; compare `custom_sources._group(lobsters_item, [], now)` to the real show’s `_group` result for its real Hacker News talk item; assert the custom `Hacker News` item does not get that group.
  - `test_fourth_rss_site_is_read_and_banner_accepted`: start from `json.loads((FOLDER / "sources.json").read_text())`, append a fourth `feed` site `Example RSS`, fake other URLs with empty RSS, return one RSS item for the fourth; assert its key, source and title, and `checks.banner("Example RSS " + "a" * 120) == ("Example RSS", "a" * 120)`.
  - `test_fourth_atom_site_is_read_and_banner_accepted`: same with an Atom fourth site named `Example Atom`; assert its item and banner.
  - `test_paused_site_is_not_read_but_banner_works`: append a paused site named `Paused Site`; fake `get` records URLs and returns empty RSS for active sites; assert the paused URL is not in the recorded URLs, `list(checks.SOURCES)` contains every site name in file order including `Paused Site`, and `checks.banner("Paused Site " + "a" * 120)` is accepted.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, tests `test_rss_feed_uses_the_required_fields`, `test_atom_feed_uses_the_required_fields`, `test_skip_sections_and_skip_lines_drop_matching_parts`, `test_other_feed_root_warns_and_other_sites_continue`, `test_empty_id_warns_and_omits_only_that_item`, and `test_items_count_line_has_each_active_site_in_file_order`: prove spec behaviours 11-19 with fixed `now`, fake `get`, `capsys`, and no real HTTP.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, tests `test_talk_field_drives_grouping_not_the_name_hacker_news`, `test_fourth_rss_site_is_read_and_banner_accepted`, `test_fourth_atom_site_is_read_and_banner_accepted`, and `test_paused_site_is_not_read_but_banner_works`: prove spec behaviours 20, 22-23, 28-29 with copied show modules and custom `sources.json`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`: the updated `FakeFetch`, failure tests, key tests, feed tests, fallback test, and existing tests all pass.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py::test_banner_sources_match_feeds` passes using `sources.SITES`.
- [ ] `ruff check shows` exits 0.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_sites.py shows/tech-daily/tests/test_safe_mode_sources.py shows/tech-daily/tests/test_safe_mode_script.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Talk-site prompts and the README’s News sites part

<!-- phase: 3 -->
<!-- targets: shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/tests/test_safe_mode_sites.py -->
<!-- frozen: shows/tech-daily/sites.py, shows/tech-daily/sources.json, shows/tech-daily/sources.py, shows/tech-daily/checks.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_script.py, shows/tech-daily/tests/test_safe_mode_show.py -->

**Goal:** The two talk sentences are derived from `talk` sites, disappear when there are none, and the README documents the site file.

**Changes:**
- `shows/tech-daily/prompts.py`: add `from . import sources` if absent. At module load, compute the talk-site names in file order: `tuple(site.name for site in sources.SITES if site.talk)`. Replace the two literal Hacker News sentences wherever they currently appear in the prompt text with values derived from those names:
  - no talk names: omit both sentences entirely;
  - one name: exactly `A <name> title` and `<name> is`;
  - two names: exactly `A <first> or <second> title` and `<first> and <second> are`;
  - more than two names: join all but the last with `, `, then use ` or <last>` for the title sentence and ` and <last>` for the “is/are” sentence.
  Keep `RULES` a plain string that is never formatted, and keep `TOPICS` braces doubled. Do not change any other prompt wording, order, or signatures.
- `shows/tech-daily/README.md`: add a `## News sites` part. Include a field table with rows for `name`, `key`, `type`, `url`, `id`, `skip_sections`, `skip_lines`, `talk`, and `active`. State that `name` is 1-24 characters with no colon and unique; `key` uses lower-case letters and digits and is unique; `type` is `feed` or `hacker-news`; `url` starts with `https://`; `id` is `link` or `guid`; skip lists are matched in lower case; `talk` marks reader-discussion sites; `active` defaults to true. Add prose: to add a site, append an object to `sites` with a new unique `name` and `key`; to pause a site, set `"active": false` instead of deleting it; never change a `key` because it is stored in old episodes’ hidden markers.
- `shows/tech-daily/tests/test_safe_mode_sites.py`: add tests named exactly:
  - `test_readme_documents_the_news_site_fields`: read `FOLDER / "README.md"`, split on `## News sites`, and assert the part contains every field name `name`, `key`, `type`, `url`, `id`, `skip_sections`, `skip_lines`, `talk`, `active`, plus `"active": false`, `add`, and `never change`.
  - `test_real_prompts_name_hacker_news_talk_sentences`: use the real `SHOW.module("prompts")`, load one committed facts JSON from `FOLDER / "episodes/2026-12-26-the-4-300-laptop-nobody-needed/facts.json"`, build `topics([]) + script(facts, "en", None)`, and assert both `A Hacker News title` and `Hacker News is` are present.
  - `test_two_talk_sites_change_the_sentences`: custom show from the real file with Hacker News still `talk: true` and a new `Lobsters` site `talk: true`; build the same prompt text from its `prompts` module; assert exactly `A Hacker News or Lobsters title` and `Hacker News and Lobsters are` are present.
  - `test_no_talk_sites_omit_the_sentences`: custom show where every site has `"talk": false`; build the same prompt text; assert `A Hacker News title` and `Hacker News is` are absent.
  - `test_fourth_rss_and_atom_sites_still_build_prompts`: custom show with the real three sites plus the fourth RSS site, then plus the fourth Atom site; for each, build the prompt text and assert it contains `A Hacker News title` and `Hacker News is`, proving the fourth site does not break prompt construction.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py`, tests `test_real_prompts_name_hacker_news_talk_sentences`, `test_two_talk_sites_change_the_sentences`, `test_no_talk_sites_omit_the_sentences`, and `test_fourth_rss_and_atom_sites_still_build_prompts`: prove spec behaviours 25-29 with copied show modules, real facts JSON, and no network.
- [ ] `shows/tech-daily/tests/test_safe_mode_sites.py::test_readme_documents_the_news_site_fields`: proves the README documents every field, adding, pausing with `"active": false`, and never changing `key`.
- [ ] Existing prompt tests in `shows/tech-daily/tests/test_safe_mode_script.py` and the README coverage test in `shows/tech-daily/tests/test_safe_mode_show.py` still pass.
- [ ] `ruff check shows` exits 0.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_sites.py shows/tech-daily/tests/test_safe_mode_script.py shows/tech-daily/tests/test_safe_mode_show.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Removing `FEEDS`, `ARS_URL`, `TC_URL`, or `HN_URL` can break existing tests that import them; Phase 2’s updates to `test_safe_mode_sources.py` and `test_safe_mode_script.py` plus its Verify block catch this.
- A generic RSS/Atom reader can change item order, keys, section filtering, or text paragraphs; Phase 2’s key tests, existing source tests, and fourth-site tests catch regressions.
- `checks.SOURCES` can accidentally omit paused sites; the Phase 2 paused-banner test catches it.
- Prompt edits can change today’s wording; Phase 3’s real-file prompt assertion and the existing prompt tests catch it.
- A copied custom show can miss a module or `show.toml`; the Phase 2/3 custom-show tests fail immediately if `settings.load(tmp_path)` cannot import the package.

## Open questions
None.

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

