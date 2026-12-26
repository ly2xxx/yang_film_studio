<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#done,docs/news-sites.md#piece-2@e7e34cc -->
## Approach
Use two small phases: first add Bounce Back’s `sources.json`, its own `sites.py` loader/validator, the README rows and load-refusal tests while `sources.py` still uses its old constants; then switch `sources.py` to `SITES` and league flags, add the README “Which sports” section, and extend the same tests to prove requests, keys, warnings, defaults and flags. Every value copied from today’s `sources.py` is taken from the approved tag, never guessed, so addresses, items, keys, order and facts stay unchanged.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `shows/sports-daily/sources.json` describes one active ESPN site with today’s API/articles and exactly the 17 leagues in order, with defaults. | 1, 2, 3, 4, 5, 26 | Phase 1 |
| `shows/sports-daily/sites.py` provides frozen `League`/`Site` and `load`, refusing bad files with `SettingsError` and every problem named. | 1, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22 | Phase 1 |
| `shows/sports-daily/sources.py` uses `SITES` in place of `API`, `ARTICLE`, `SPORTS`, `US_LEAGUES`, `NEVER_FIRST`; scores/table/default flags work. | 23, 24, 25, 28, 29, 30, 31, 32 | Phase 2 |
| With this epic’s `sources.json`, Bounce Back reads the same addresses and gives the same items, keys, order and facts; no new site. | 2, 3, 4, 26, 27, 30 | Phase 1, Phase 2 |
| README has `sites.py`/`sources.json` rows and “Which sports”; `tests/test_bounce_back_sites.py` covers refusals, real file and added-league flags; `ruff check shows` passes. | 33, 34, 35 | Phase 1, Phase 2 |
| The existing tests still pass. | 36 | Phase 1, Phase 2 |

## Phase 1: Bounce Back file, loader and README rows
<!-- phase: 1 -->
<!-- targets: shows/sports-daily/sources.json, shows/sports-daily/sites.py, shows/sports-daily/README.md, shows/sports-daily/tests/test_bounce_back_sites.py -->
<!-- frozen: shows/sports-daily/sources.py, shows/sports-daily/checks.py, shows/sports-daily/prompts.py, shows/sports-daily/look.py, shows/sports-daily/stage.py, shows/sports-daily/show.toml, shows/sports-daily/tests/conftest.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_stage.py -->

**Goal:** Loading `shows/sports-daily/sources.json` through the new `sites.load` returns exactly one active `ESPN` site with today’s API/articles and the 17 leagues in today’s order, and every malformed file is refused with plain `SettingsError` sentences.

**Changes:**
- `shows/sports-daily/sources.json`: create one JSON object with exactly key `"sites"`, whose value is a one-item list. Copy the site object’s `api` from `API` and `articles` from `ARTICLE` with the trailing `"/{id}"` removed, reading those exact literals from the approved tag’s `shows/sports-daily/sources.py` (`git show sdlc/018-news-sites-piece-2-bounce-back/approved:shows/sports-daily/sources.py`). Set `"name": "ESPN"`, `"key": "espn"`, `"type": "espn"`, `"active": true`. Build `"leagues"` by walking `SPORTS` in its current order and emitting one object per entry with `name` and `path`; set `american` to the exact value the current code’s `US_LEAGUES` membership gives for that league, `never_first` to the exact value the current `NEVER_FIRST` membership gives, `scores` to `path != "soccer/all"`, and `table` to `not path.startswith("cricket/")`. Do not add, remove, rename or reorder a league; do not add a second site.
- `shows/sports-daily/sites.py`: create `from __future__ import annotations`, `import json`, `from dataclasses import dataclass`, `from pathlib import Path`, `from vdlc_shows.settings import SettingsError`, and the frozen dataclasses exactly:
  - `League(name: str, path: str, american: bool = False, never_first: bool = False, scores: bool = True, table: bool = True)`
  - `Site(name: str, key: str, type: str, api: str, articles: str, leagues: list[League], active: bool = True)`
- `shows/sports-daily/sites.py`: implement `def load(path: Path) -> tuple[Site, ...]`. Read UTF-8 JSON, collect every problem in `problems: list[str]`, then `raise SettingsError(problems)` if non-empty. Use the file’s `path.name` in every sentence. Exact message shapes: missing file `f"{name}: File not found"`; invalid JSON `f"{name}: The file is not JSON"`; non-object file `f"{name}: The file must be a JSON object"`; no `sites` field `f"{name}: The field sites is missing"`; `sites` not list `f"{name}: The field sites must be a list"`; non-object site entry `f"{name}: Site {index} is not an object"` with 1-based index.
- `shows/sports-daily/sites.py`: for each site object, label it `f"Site {raw['name']}"` when `name` is text, else `f"Site {index}"`. Common fields are `name`, `key`, `type`, `active`. For type `"espn"` the only allowed extra fields are `api`, `articles`, `leagues`. Unknown fields add `f"{name}: {label} has unknown field {field}"`. Missing common/ESPN fields add `f"{name}: {label} is missing {field}"`. A bad key adds `f"{name}: {label} has a bad key: it must be small letters and digits"` and accepts only non-empty ASCII lower-case letters/digits. A non-boolean `active` adds `f"{name}: {label} has a bad active: it must be true or false"`. A present non-`"espn"` type adds `f"{name}: {label} has a bad type: only espn is allowed"`.
- `shows/sports-daily/sites.py`: duplicate checks use `key` exact, `name.casefold()`, and active `espn` sites. Add `f"{name}: Site key {key} is repeated"`, `f"{name}: Site name {name_value} is repeated"`, and `f"{name}: The espn site is repeated"` for a second **active** `espn` site so the active/paused case in behaviour 17 remains loadable. After all sites, if no site has `active` true (missing `active` counts as true), add exactly `f"{name}: The file has no active site"`.
- `shows/sports-daily/sites.py`: validate `leagues` for `espn` as a non-empty list; absent/not-list adds `f"{name}: {label} is missing leagues"` or `f"{name}: {label} has a bad leagues: it must be a list"`; empty adds `f"{name}: {label} has no league"`. Each league must be an object with `name` and `path` exactly once. Allowed league fields are `name`, `path`, `american`, `never_first`, `scores`, `table`; unknown adds `f"{name}: {label} league {league_label} has unknown field {field}"`. Missing field adds `f"{name}: {label} league {league_label} is missing {field}"`. Bad boolean flag adds `f"{name}: {label} league {league_label} has a bad {field}: it must be true or false"`. A path without `/` adds `f"{name}: {label} league {league_label} path must be sport/league"`. Repeated league name/path add `f"{name}: {label} league name {value} is repeated"` and `f"{name}: {label} league path {value} is repeated"`. Use the league’s `name` as `league_label` when it is text, else its 1-based league number. Build `League` with omitted booleans as `False`, `False`, `True`, `True`.
- `shows/sports-daily/README.md`: add two table rows naming `sites.py` and `sources.json`, with short plain-English descriptions (“reads and checks `sources.json`” and “the one ESPN site and its leagues”). Keep the existing README file-table shape so `test_the_readme_names_every_setting_file_and_command` passes.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_the_real_file_has_the_same_one_site_and_seventeen_leagues_in_order`: load `FOLDER / "sources.json"` through `SHOW.module("sites").load`; assert one site with `name == "ESPN"`, `key == "espn"`, `type == "espn"`, `active is True`, and that `api`, `articles`, and `[(l.name, l.path, l.american, l.never_first, l.scores, l.table), ...]` equal module-level literals copied exactly from the approved tag’s `sources.py`; assert there are exactly 17 league tuples.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_omitted_league_flags_use_defaults`: write a temp `sources.json` with one `espn` site and league `{"name": "Test", "path": "test/one"}`; assert the loaded `League` has `american is False`, `never_first is False`, `scores is True`, `table is True`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, tests `test_bad_league_boolean_names_site_league_and_field`, `test_missing_league_fields_are_each_named`, `test_repeated_league_name_or_path_is_refused`, `test_league_path_needs_sport_slash_league`: use `pytest.raises(SettingsError)`, join `.problems`, and assert the relevant sentence contains `"ESPN"`, the league name or number, and the field/value named in the change above.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, tests `test_unknown_espn_field_is_refused`, `test_non_espn_type_is_refused`, `test_missing_espn_fields_are_all_listed`, `test_empty_league_list_and_two_espn_sites_are_refused`, `test_repeated_site_key_or_name_ignoring_case`: cover unknown `colour`, type `"rss"`, one site missing several fields at once, `leagues: []`, two active `espn` sites, and duplicate key/name ignoring case; assert each expected problem sentence is present.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, tests `test_no_active_site`, `test_active_and_paused_sites_are_returned`: cover `sites: []` and all-paused (`The file has no active site`), then one active `espn` and one paused `espn` with different `name`/`key`; assert `load` returns both with `active is True` and `active is False`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, tests `test_missing_file_invalid_json_and_bad_sites_field`, `test_site_entry_not_object`, `test_several_mistakes_are_all_reported`: cover missing path, non-JSON text, missing/non-list `sites`, a non-object site, and a file with a missing league field plus an unknown field; assert `.problems` holds separate sentences and at least two independent errors.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py` uses only `tmp_path`, `json`, `pytest`, `Path`, `vdlc_shows.settings`, and `SHOW.module("sites")`; no network, no key, no git command.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py shows/sports-daily/tests/test_bounce_back_show.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Sources use SITES and league flags
<!-- phase: 2 -->
<!-- targets: shows/sports-daily/sources.py, shows/sports-daily/README.md, shows/sports-daily/tests/test_bounce_back_sites.py -->
<!-- frozen: shows/sports-daily/sites.py, shows/sports-daily/sources.json, shows/sports-daily/checks.py, shows/sports-daily/prompts.py, shows/sports-daily/look.py, shows/sports-daily/stage.py, shows/sports-daily/show.toml, shows/sports-daily/tests/conftest.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_stage.py -->

**Goal:** Importing `shows/sports-daily/sources.py` exposes `SITES` from `sources.json`, no longer exposes the five old constants, and every old address, item key, story order and fallback default still behaves as before.

**Changes:**
- `shows/sports-daily/sources.py`: add `from pathlib import Path`, `from . import sites`, `from .sites import League, Site`, and module-level `SITES: tuple[Site, ...] = sites.load(Path(__file__).with_name("sources.json"))`. Remove the module-level names `API`, `ARTICLE`, `SPORTS`, `US_LEAGUES`, `NEVER_FIRST`; leave all remaining constants and every existing function signature unchanged.
- `shows/sports-daily/sources.py`: add private helpers exactly:
  - `def _active_site() -> Site:` returns the first `site` in `SITES` with `site.type == "espn" and site.active`.
  - `def _league(path: str, name: str = "") -> League:` returns the matching `League` from `_active_site().leagues` by exact `path`, else `League(name=name, path=path)` so old missing leagues use all defaults.
  - `def _api() -> str:` returns `_active_site().api`.
  - `def _article_url(article_id: str) -> str:` returns `f"{_active_site().articles}/{article_id}"`.
  - `def _wants_scores(path: str) -> bool:` returns `_league(path).scores`.
  - `def _wants_table(path: str) -> bool:` returns `_league(path).table`.
- `shows/sports-daily/sources.py`: replace every read of `API` with `_api()`, every `ARTICLE` formatting/concatenation with `_article_url(str(id))`, every `SPORTS` iteration with `for league in _active_site().leagues:` using `league.name`/`league.path`, every `US_LEAGUES` check with `_league(path, name).american`, and every `NEVER_FIRST` check with `_league(path, name).never_first`. Keep `_match_story` keys exactly `f"{path}:{event}"` and `_add_news` key construction unchanged.
- `shows/sports-daily/sources.py`: replace the current `soccer/all` score exception with `_wants_scores(path)` and the current `cricket/` table exception with `_wants_table(path)`. In `_with_league`, keep the same signature and return shape; when filling a missing story path, search `_active_site().leagues` by league `name` and leave the story unchanged when no league matches.
- `shows/sports-daily/sources.py`: preserve the existing failed-active-site behaviour: catch the request failure inside `gather`, call `report.warning("Bounce Back news", ...)`, and let no exception escape. The rest of `gather`, `_match_facts`, `items`, `facts`, `arrange`, `mark`, `above` and `below` keep their signatures and output shapes.
- `shows/sports-daily/README.md`: add a section headed exactly `## Which sports` (or an equivalent heading whose text is `Which sports`) explaining: add a league by adding an object to `sites[0].leagues`; reorder by moving that object; take one out by deleting it; `name` is the show name, `path` is ESPN’s `sport/league`, `american` sends it through the American story-order rule, `never_first` stops it being first, `scores` says the league has its own match scores (`soccer/all` is false), and `table` says to request standings (`cricket/` is false). State that omitted `american`/`never_first` are false and omitted `scores`/`table` are true.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_sources_has_sites_and_no_old_names`: get `sources = SHOW.module("sources")`; assert `isinstance(sources.SITES, tuple)`, every item is a `Site` loaded from the real `sources.json`, and `not hasattr(sources, "API")`, `"ARTICLE"`, `"SPORTS"`, `"US_LEAGUES"`, `"NEVER_FIRST"`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_file_addresses_drive_requests`: build a temp show by copying `FOLDER.glob("*.py")` and `FOLDER / "show.toml"` into `tmp_path`, write a one-league `sources.json` with custom `api` and `articles`, load it with `settings.load(tmp_path)`, monkeypatch `sources.get_json` to append URLs and return `{}`, call `sources.gather(dt.date(2026, 12, 26))`, and assert every recorded URL starts with the custom `api`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_failed_espn_request_is_a_warning`: in the same temp-show pattern, monkeypatch `sources.get_json` to raise `OSError("down")`, monkeypatch `sources.report.warning` with a recorder, call `sources.gather(...)`, assert no exception escapes and the recorder received title `"Bounce Back news"`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_article_url_and_key_stay_stable`: assert `sources._article_url("123") == f"{sources._active_site().articles}/123"` and `sources.event_id("soccer/eng.1:401879204") == "401879204"`; assert the reconstructed key `"soccer/eng.1:401879204"` is unchanged.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_added_league_flags_affect_decisions`: load a temp show whose `sources.json` adds leagues with `american: true`, `never_first: true`, `scores: false`, and `table: false`; assert `sources.is_american({"league": "Test American", "path": "test/american"}) is True`, `sources._league("test/never").never_first is True`, `sources._wants_scores("test/noscores") is False`, and `sources._wants_table("test/notable") is False`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_old_league_path_uses_default_flags`: assert `sources._league("gone/league", "Gone") == League(name="Gone", path="gone/league")` and `sources.is_american({"league": "Gone", "path": "gone/league"}) is False`, proving missing old leagues get `american=False`, `never_first=False`, `scores=True`, `table=True`.
- [ ] `shows/sports-daily/README.md` contains `sites.py`, `sources.json`, and a `Which sports` section whose text names every league field from the interface and the add/reorder/remove actions.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Copying the wrong `API`, `ARTICLE` or league rows would change addresses/keys. Phase 1’s literal real-file test and Phase 2’s stable-key/request tests catch this.
- The README test fails if the `sites.py` row is missing. Phase 1 runs `test_bounce_back_show.py`; Phase 2 also runs it.
- `sources.py` can accidentally leave an old constant or import `sites` wrongly. Phase 2’s no-old-names test and the full sports-daily tests catch this.
- Scores/table flags can be loaded but unused. Phase 2’s `_wants_scores`/`_wants_table` tests plus the old tests catch the wiring; hidden behaviour tests cover the real request paths.
- A missing old league can raise instead of defaulting. Phase 2’s old-path test catches this.
- Lint can fail on imports or unused names. Both Verify blocks run `ruff check shows`.

## Open questions
Spec behaviours 14 and 17 overlap for a paused `espn` site: 14 says two `espn` sites are refused, while 17 says one active and one paused site load. The plan assumes the repeated-`espn` refusal means more than one **active** `espn` site, allowing a paused `espn` site with a different `name` and `key` to be returned. It does not guess any current API, article or league value: Phase 1 copies those literals from the approved tag’s `shows/sports-daily/sources.py`.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/018-news-sites-piece-2-bounce-back/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/018-news-sites-piece-2-bounce-back`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

