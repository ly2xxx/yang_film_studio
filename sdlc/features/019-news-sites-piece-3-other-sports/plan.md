<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#done,docs/news-sites.md#piece-3@4fe014c -->
## Approach
Add a `Feed` site type beside ESPN, validate it in `sites.py`, reuse RSS/Atom reading in `sources.py` to turn usable entries into feed stories and warnings, give feed stories their own `facts` branch, then update the plate/prompt wording and README. The committed `sources.json` is not changed, so today’s ESPN-only stories and output stay the same.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A site of type `"feed"` is accepted with its own name, key, URL and Safe Mode-like id/skip/active settings plus `american`; key `espn` is refused, ESPN may be paused but not removed, and no feed site is added to today's file, so today's stories and output are unchanged. | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11 | 1, 3, 4 |
| Feed RSS/Atom items since yesterday become stories with key `<site key>:news:<id>`, path the site's key, league the site's name, no match or team, a first-paragraph summary cut to 300 letters at a word, one entry in `news`, and sensitive items are left out by title and by summary; the run page says how many stories each feed site gave. | 12, 13, 14, 16, 17, 18, 19 | 2 |
| An item needs 90 words of text, a feed that answers with none gets a clear warning, and feed stories go through `items`, `arrange`, `mark` and `facts`. | 15, 16, 20 | 2, 3 |
| A feed story's facts use "News" and "Article: <headline> (<day>)", with non-sensitive feed paragraphs up to 16; a story that has left the feed raises a clear `ValueError`; feed articles are not joined to ESPN match stories, and ESPN is not asked for a table. | 21, 22, 23, 24, 25 | 2, 3 |
| The plate and Chinese prompt name the active sites, two at most then "and others" / "等", and do not change with today's file; `facts_intro` and its test say "新闻网站的英文原文" instead of the ESPN-only phrase; and the README explains adding a site and that its feed must carry article text. | 26, 27, 28, 29, 30, 31, 32, 33, 34 | 4 |
| The existing tests still pass. | 35 | 1, 2, 3, 4 |

## Phase 1: Feed site model and validation
<!-- phase: 1 -->
<!-- targets: shows/sports-daily/sites.py, shows/sports-daily/tests/test_bounce_back_feed_sites.py -->
<!-- frozen: shows/sports-daily/sources.py, shows/sports-daily/sources.json, shows/sports-daily/look.py, shows/sports-daily/prompts.py, shows/sports-daily/show.toml, shows/sports-daily/README.md, shows/sports-daily/tests/conftest.py, shows/sports-daily/tests/test_bounce_back_sites.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/tests/test_bounce_back_stage.py -->

**Goal:** `sources.json` can describe an inactive or active `"feed"` site, but rejects `key="espn"`, missing `url`, unknown fields, repeated keys, a missing ESPN entry, and a file with no active site, without changing the committed ESPN-only file.

**Changes:**
- `shows/sports-daily/sites.py`: add the frozen dataclass `Feed` beside `Site`:
  ```python
  @dataclass(frozen=True)
  class Feed:
      name: str
      key: str
      url: str
      id: str = "link"
      skip_sections: list[str] = field(default_factory=list)
      skip_lines: list[str] = field(default_factory=list)
      active: bool = True
      american: bool = False
  ```
- `shows/sports-daily/sites.py`: change `TYPES` to `TYPES = {"espn": Site, "feed": Feed}`.
- `shows/sports-daily/sites.py`: change `load(path: Path) -> tuple[Site | Feed, ...]` while keeping the existing JSON reading and existing `_fields`, `_twice`, and `_problems` helpers. For a `"feed"` entry, copy the raw dict, remove its `"type"` key before calling `_fields(where, raw, Feed)`, then construct `Feed(**raw)`; for ESPN, keep the current `Site` path.
- In `load`, after each feed entry is validated, append the exact problem `sources.json: Site <name> has a bad key: it must not be espn` when the key is `espn`.
- Keep the existing missing-field sentence shape: `sources.json: Site <name> is missing url`; unknown-field sentence shape: `sources.json: Site <name> has unknown field <field>`; repeated-key sentence shape: `sources.json: Site key <key> is repeated`.
- After all entries are read, append `sources.json: ESPN may be paused but not removed` when no site with `type == "espn"` was present, and append `sources.json: The file has no active site` when no site has `active=True`.
- Raise `settings.SettingsError(problems)` once with every collected problem, preserving `SettingsError.problems`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_bounce_back_feed_sites.py`, test `test_feed_site_is_read_with_every_field`: read the committed `sources.json` top-level shape (support both a list and a dict with `sites`), append a feed dict with `name="The Athletic"`, `key="athletic"`, `url="https://example.com/feed.xml"`, `id="guid"`, `skip_sections=["x"]`, `skip_lines=["y"]`, `active=True`, `american=True`; call `sites.load(tmp_path / "sources.json")`; assert the returned entry is `sites.Feed` and every field equals the input.
- [ ] `test_key_espn_is_refused`: append a feed site with `key="espn"`; assert `settings.SettingsError.problems` has a sentence containing the site name and `must not be espn`.
- [ ] `test_an_inactive_feed_is_accepted`: keep real ESPN active and add `active=False` feed; assert `sites.load` returns no error and the feed entry has `active is False`.
- [ ] `test_espn_may_be_paused_when_a_feed_is_active`: set the real ESPN entry to `active=False`, add an active feed; assert `sites.load` succeeds.
- [ ] `test_removing_espn_is_refused`: remove the real ESPN entry, add an active feed; assert a problem contains `ESPN` and `may be paused but not removed`.
- [ ] `test_a_feed_without_url_is_refused`, `test_an_unknown_feed_field_is_refused`, `test_a_repeated_key_is_refused`, `test_no_active_site_is_refused`: assert the exact problem substrings from **Changes**.
- [ ] `test_every_problem_is_reported`: write two bad feed sites; assert `len(exc.value.problems) >= 2` and every problem is one sentence naming its site/field.
- [ ] `test_the_committed_file_has_no_feed_site`: call `sites.load(FOLDER / "sources.json")`; assert no returned site is `sites.Feed` and at least one returned site is an active `Site` with `key == "espn"`.
- [ ] Fixtures use only `tmp_path` and `monkeypatch`; no network, no server, no thread teardown needed.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_feed_sites.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Read feeds and gather feed stories
<!-- phase: 2 -->
<!-- targets: shows/sports-daily/sources.py, shows/sports-daily/tests/test_bounce_back_feeds.py -->
<!-- frozen: shows/sports-daily/sites.py, shows/sports-daily/sources.json, shows/sports-daily/look.py, shows/sports-daily/prompts.py, shows/sports-daily/show.toml, shows/sports-daily/README.md, shows/sports-daily/tests/test_bounce_back_feed_sites.py, shows/sports-daily/tests/conftest.py, shows/sports-daily/tests/test_bounce_back_sites.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/tests/test_bounce_back_stage.py -->

**Goal:** Active feed sites are fetched, parsed as RSS 2.0 or Atom, filtered by date/sensitivity/90 words, turned into one story per usable entry, and reported count-by-count, while ESPN can be paused and feed articles are not joined to ESPN matches.

**Changes:**
- `shows/sports-daily/sources.py`: add `WORDS = 90`.
- `shows/sports-daily/sources.py`: add `get_text(url: str) -> str` using `urllib.request.urlopen(url, timeout=30).read().decode("utf-8", "replace")`; tests monkeypatch this name.
- `shows/sports-daily/sources.py`: add `_feed(data: str, site: sites.Feed) -> list[dict]`; detect RSS by root local tag `rss` and Atom by local tag `feed`; use local tag names so the Atom namespace works.
- `shows/sports-daily/sources.py`: add `_rss_item(item: xml.etree.ElementTree.Element, site: sites.Feed) -> dict | None` and `_atom_entry(entry: xml.etree.ElementTree.Element, site: sites.Feed) -> dict | None`. Each returns a dict with keys `key`, `title`, `url`, `date` (`datetime.date`), `paragraphs` (`list[str]`), and `summary` (`str`), or returns `None` after calling `report.warning("Bounce Back news", f"{site.name} left out an item with a missing field.")` when a required field is missing.
- `shows/sports-daily/sources.py`: add `_id(site: sites.Feed, guid: str | None, link: str | None) -> str`; use `guid` first, else `link`, strip whitespace, take the last path part of an absolute URL, and return `f"{site.key}:news:{raw}"`.
- `shows/sports-daily/sources.py`: add `_paragraphs(value: str) -> list[str]` using `html.parser.HTMLParser`; treat `p`, `div`, `br`, `li`, `h1`, `h2`, `h3`, and `blockquote` as paragraph breaks, normalise whitespace, and drop empty paragraphs.
- `shows/sports-daily/sources.py`: add `_summary(paragraphs: list[str]) -> str`; use the first paragraph, collapse whitespace, return it unchanged if `len(text) <= 300`, otherwise return `text[:300].rsplit(" ", 1)[0].rstrip(" ,.;:")`; if there is no space, return `text[:300]`; do not append an ellipsis.
- `shows/sports-daily/sources.py`: replace the `ESPN` global with the configured ESPN `Site` even when inactive: `ESPN = next(site for site in SITES if isinstance(site, sites.Site) and site.key == "espn")`; build `LEAGUES` from that `ESPN`.
- `shows/sports-daily/sources.py`: keep `gather(today: dt.date) -> list[dict]`’s signature. Read only active ESPN sites as today. After ESPN stories have been merged and `_join_team_news` has run, loop `SITES` in file order for active `sites.Feed` sites.
- For each active feed site: `data = get_text(site.url)` inside `try/except Exception`; on failure call `report.warning("Bounce Back news", f"{site.name} did not answer.")` and continue.
- For each parsed entry: keep only `today - dt.timedelta(days=1) <= entry["date"] <= today`; skip when `sensitive(entry["title"])` or `sensitive(entry["summary"])`; skip when `len(" ".join(entry["paragraphs"]).split()) < WORDS`.
- For each kept entry, add exactly one story:
  ```python
  {
      "key": entry["key"],
      "source": site.name,
      "section": site.name,
      "title": entry["title"],
      "date": entry["date"].isoformat(),
      "url": entry["url"],
      "text": "",
      "points": 0,
      "comments": 0,
      "path": site.key,
      "league": site.name,
      "summary": entry["summary"],
      "news": [{
          "title": entry["title"],
          "url": entry["url"],
          "summary": entry["summary"],
          "date": entry["date"].isoformat(),
      }],
  }
  ```
  Do not add `match` or `team`.
- Count kept stories per feed site. If count is zero, call `report.warning("Bounce Back news", f"{site.name} gave no usable story.")`; otherwise call `report.say(f"{site.name}: {count} stories")`.
- Add feed stories after the ESPN merge/join steps, so `_join_team_news` never sees them.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_bounce_back_feeds.py`: fixture copies `FOLDER.glob("*.py")` and `show.toml` into `tmp_path`, writes a `sources.json` made from the committed file with real ESPN set `active=False` and the test feed sites appended, loads it with `settings.load(tmp_path)`, then gets `sources = SHOW.module("sources")` and `sites = SHOW.module("sites")`. Monkeypatch `sources.get_text` and, where needed, `sources.get_json`; `monkeypatch` and `tmp_path` handle teardown.
- [ ] `test_rss_and_atom_items_become_feed_stories`: `get_text` returns RSS with today and yesterday `<item>` entries plus an older one, and Atom with one today `<entry>`; call `sources.gather(dt.date(2026, 12, 22))`; assert the RSS/Atom stories have key `athletic:news:<id>`, `path == "athletic"`, `league == "The Athletic"`, no `"match"` key, no `"team"` key, `summary` equal to the first paragraph, and exactly one `news` entry.
- [ ] `test_old_sensitive_short_and_odd_items_are_left_out`: use `sources.SENSITIVE` to inject a sensitive title, a sensitive summary, an older date, a fewer-than-90-word entry, and an entry missing `title`; assert only the good entry becomes a story and the malformed entry produces a `"Bounce Back news"` warning naming the site.
- [ ] `test_a_feed_with_no_usable_story_warns`: feed has only a short entry; capture `sources.report.warning`; assert a warning has title `"Bounce Back news"` and text containing the site name and `no usable story`.
- [ ] `test_a_failing_feed_names_the_site_and_others_continue`: two active feeds, `get_text` raises `OSError` for the first URL and returns a good feed for the second; assert a warning names the first site and the second site’s story is returned.
- [ ] `test_the_run_page_names_each_feed_and_its_story_count`: capture `sources.report.say`; two usable feed entries; assert a line contains the site name and `2`.
- [ ] `test_an_inactive_feed_is_not_read`: one inactive feed and one active feed; `get_text` raises `AssertionError` when called with the inactive URL; call `gather`; assert no `AssertionError` escapes and the active story is returned.
- [ ] `test_espn_may_be_paused_and_is_not_asked`: real ESPN `active=False` plus active feed; monkeypatch `sources.get_json` to raise `AssertionError`; call `gather`; assert the feed story is returned and no `AssertionError` escapes.
- [ ] `test_a_feed_article_is_not_joined_to_an_espn_match`: build a dict of one minimal ESPN-style match story and one feed story, call `sources._join_team_news(stories)`, then assert both keys remain and the feed story’s `news` list length is unchanged.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_feeds.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Feed facts and pipeline pass-through
<!-- phase: 3 -->
<!-- targets: shows/sports-daily/sources.py, shows/sports-daily/tests/test_bounce_back_feed_facts.py -->
<!-- frozen: shows/sports-daily/sites.py, shows/sports-daily/sources.json, shows/sports-daily/look.py, shows/sports-daily/prompts.py, shows/sports-daily/show.toml, shows/sports-daily/README.md, shows/sports-daily/tests/test_bounce_back_feed_sites.py, shows/sports-daily/tests/test_bounce_back_feeds.py, shows/sports-daily/tests/conftest.py, shows/sports-daily/tests/test_bounce_back_sites.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/tests/test_bounce_back_stage.py -->

**Goal:** A feed story survives `items`, `arrange`, `mark`, and `facts`; `facts` uses the current feed’s paragraphs, filters sensitive ones, caps at 16, and raises `ValueError` when the item has left the feed without asking ESPN for a table.

**Changes:**
- `shows/sports-daily/sources.py`: add `_feed_site(story: dict) -> sites.Feed | None`; return the `Feed` in `SITES` whose `key == story.get("path")`, including inactive feeds.
- `shows/sports-daily/sources.py`: add `_feed_facts(topic: dict, site: sites.Feed) -> dict`:
  - `data = get_text(site.url)`;
  - `entries = _feed(data, site)`;
  - find `entry = next((one for one in entries if one["key"] == topic.get("key")), None)`;
  - if `entry is None`, raise `ValueError(f"Feed item {topic.get('key')} has left the feed")`;
  - build `paragraphs = [p for p in entry["paragraphs"] if not sensitive(p)][:16]`;
  - return the same key set used by the current ESPN `facts` result with `league=topic.get("league", "")`, `path=topic.get("path", "")`, `event=""`, `title=topic["title"]`, `day=topic["date"]`, `parts=["News", f"Article: {topic['title']} ({topic['date']})", *paragraphs]`, and `table=[]`.
- `shows/sports-daily/sources.py`: at the top of `facts(topic: dict) -> dict`, call `_feed_site(topic)` and return `_feed_facts(topic, site)` immediately when it is not `None`, before any `_match_facts` or `table` call.
- `shows/sports-daily/sources.py`: ensure `items`, `arrange`, and `mark` do not drop a story whose `path` is a feed site key; feed stories have no `match` and must pass through unchanged. `mark` must still return a marker containing the story key.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_bounce_back_feed_facts.py`: same copied-show fixture as Phase 2; monkeypatch `sources.get_text` with a feed containing the test item.
- [ ] `test_a_feed_story_goes_through_items_arrange_mark_and_facts`: create the feed story, monkeypatch `sources.gather` to return `[story]`, call `sources.items([])`, `sources.arrange(listed, [], [])`, `sources.facts(story)`, and `sources.mark(story, facts, "2026-12-22")`; assert the story key appears in the `items` result, the `arrange` result, and the marker.
- [ ] `test_feed_facts_parts`: XML title `"Big Win"`, date `2026-12-22`; assert `facts["parts"][0] == "News"` and `facts["parts"][1] == "Article: Big Win (2026-12-22)"`.
- [ ] `test_feed_facts_use_at_most_16_non_sensitive_paragraphs`: XML has 17 non-sensitive paragraphs and one paragraph containing `next(iter(sources.SENSITIVE))`; assert `len(facts["parts"]) == 18`, the 16 safe paragraphs are present, and the sensitive paragraph is absent.
- [ ] `test_a_feed_story_that_left_the_feed_raises_value_error`: XML lacks the story key; assert `pytest.raises(ValueError, match="left the feed")`.
- [ ] `test_feed_facts_do_not_ask_espn_for_a_table`: monkeypatch `sources.table` to raise `AssertionError`; call `sources.facts(feed_story)`; assert it returns and `facts["table"] == []`.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_feed_facts.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Site names in text and README
<!-- phase: 4 -->
<!-- targets: shows/sports-daily/look.py, shows/sports-daily/prompts.py, shows/sports-daily/show.toml, shows/sports-daily/README.md, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/tests/test_bounce_back_feed_texts.py -->
<!-- frozen: shows/sports-daily/sites.py, shows/sports-daily/sources.py, shows/sports-daily/sources.json, shows/sports-daily/tests/test_bounce_back_feed_sites.py, shows/sports-daily/tests/test_bounce_back_feeds.py, shows/sports-daily/tests/test_bounce_back_feed_facts.py, shows/sports-daily/tests/conftest.py, shows/sports-daily/tests/test_bounce_back_sites.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/tests/test_bounce_back_stage.py -->

**Goal:** The English plate, Chinese plate, and Chinese prompt name the active sites with the two-name cap and “and others” / “等”, today’s ESPN-only text is still exact, `facts_intro` and its test use “以下是新闻网站的英文原文”, and the README explains adding a feed site whose feed carries article text.

**Changes:**
- `shows/sports-daily/look.py`: import `Path` and `from . import sites`; build `_SITES = sites.load(Path(__file__).with_name("sources.json"))` at module load.
- `shows/sports-daily/look.py`: add `def sites_line(language: str) -> str`:
  ```python
  names = [site.name for site in _SITES if site.active]
  if language == "zh":
      if len(names) > 2:
          return f"{names[0]}、{names[1]}等"
      return "、".join(names[:2])
  if len(names) > 2:
      return f"{names[0]}, {names[1]} and others"
  return " and ".join(names[:2])
  ```
- `shows/sports-daily/look.py`: find the existing plate builder that currently renders `facts: ESPN` and `数据：ESPN`; keep its existing name and parameters; replace the literal `ESPN` with `sites_line(language)` (or the equivalent f-string insertion). With today’s file, the English text must be exactly `facts: ESPN` and the Chinese text exactly `数据：ESPN`.
- `shows/sports-daily/prompts.py`: import `Path` and `from . import sites`; build `_SITES = sites.load(Path(__file__).with_name("sources.json"))` at module load; add `def site_names_zh() -> str` with the same Chinese two-name/`等` rule as `look.sites_line("zh")`.
- `shows/sports-daily/prompts.py`: in the existing Chinese prompt text that currently names `ESPN`, keep the builder/constant name and parameters, but replace the literal `ESPN` with `site_names_zh()`. With today’s file the prompt text must remain unchanged.
- `shows/sports-daily/show.toml`: set `facts_intro = "以下是新闻网站的英文原文"`.
- `shows/sports-daily/tests/test_bounce_back_show.py`: change the quoted `facts_intro` expectation from `"以下是 ESPN 的英文原文"` to `"以下是新闻网站的英文原文"`.
- `shows/sports-daily/README.md`: add a section explaining how to add a `type: "feed"` site to `sources.json`, including an example object with `name`, `key`, `url`, `id`, `skip_sections`, `skip_lines`, `active`, and `american`; state that the feed must carry the article text (`content:encoded`, `description`, or Atom `content`), that an item needs 90 words, that `key` must not be `espn`, and that ESPN may be paused but not removed.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_bounce_back_feed_texts.py`: fixture copies the show `.py` files and `show.toml` into `tmp_path`, writes a `sources.json` with the real ESPN entry plus three active feed sites, loads `look` and `prompts` with `settings.load(tmp_path)`.
- [ ] `test_the_today_english_plate_is_still_facts_espn`: using the committed show folder, call the existing plate builder with English and assert exactly `facts: ESPN`; also assert `look.sites_line("en") == "ESPN"`.
- [ ] `test_the_today_chinese_prompt_is_unchanged`: using the committed show folder, call the existing Chinese prompt builder with the minimal facts dict already used by `tests/test_bounce_back_script.py`; assert the result contains `ESPN` and does not contain `等`.
- [ ] `test_more_than_two_sites_use_and_others_and_deng`: with the three-feed fixture, assert `look.sites_line("en")` contains the first two active names and `and others`, and does not contain the third feed name; assert `look.sites_line("zh")` contains the first two active names and `等`; assert `prompts.site_names_zh()` contains `等`.
- [ ] `test_readme_explains_feed_sites_and_article_text`: read `shows/sports-daily/README.md`; assert it contains `type: "feed"` and a sentence stating the feed must carry the article text.
- [ ] `test_facts_intro_uses_the_new_phrase`: read `shows/sports-daily/show.toml`; assert it contains `facts_intro = "以下是新闻网站的英文原文"`.
- [ ] Existing `shows/sports-daily/tests/test_bounce_back_show.py` passes with the updated expectation.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_feed_texts.py shows/sports-daily/tests/test_bounce_back_show.py shows/sports-daily/tests/test_bounce_back_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Feed validation can accidentally treat the JSON `"type": "feed"` key as an unknown field because `Feed` has no `type` field; Phase 1’s feed-loading test catches this.
- RSS/Atom date and content extraction can differ by namespace; Phase 2’s RSS+Atom test and malformed-entry test catch this.
- Report side effects can go to the wrong recorder if the module-level `report` object is not monkeypatched where `sources.py` uses it; Phase 2’s warning and count tests catch this.
- Feed stories can be dropped by `items`/`arrange` if those functions assume every story has a match; Phase 3’s pipeline test catches this.
- `facts` can accidentally call ESPN’s table path for a feed story; Phase 3’s `table`-raises test catches this.
- The plate/prompt literals can be in an existing function or constant whose name is not repeated here; Phase 4 locates them by the approved literals `facts: ESPN` and `数据：ESPN` and keeps the existing name, and the text tests catch changed today-text.
- Existing tests can fail after wording changes; Phase 4’s verify block runs the changed show test and script test, and final verification runs the whole suite.

## Open questions
None.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/019-news-sites-piece-3-other-sports/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/019-news-sites-piece-3-other-sports`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

