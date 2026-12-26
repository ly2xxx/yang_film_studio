<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#done,docs/news-sites.md#piece-3@64ea6f7 -->
## Approach
Add a `Feed` site type and validation beside the existing ESPN `Site`, copy Safe Mode’s RSS/Atom reader into `sources.py`, make `gather` append feed stories and warnings, branch `facts` for feed paths, then name the active sites in the plate and Chinese prompt and document feed setup. `sources.json` stays unchanged so today’s ESPN-only stories and output do not move.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A site of type `"feed"` is accepted with its own name, key, URL and Safe Mode-like id/skip/active settings plus `american`; key `espn` is refused, ESPN may be paused but not removed, and no feed site is added to today's file, so today's stories and output are unchanged. | 1–11 | 1 |
| Feed RSS/Atom items since yesterday become stories with key `<site key>:news:<id>`, path the site's key, league the site's name, no match or team, a first-paragraph summary cut to 300 letters at a word, one entry in `news`, and sensitive items are left out by title and by summary; the run page says how many stories each feed site gave. | 12–19 | 2 |
| An item needs 90 words of text, a feed that answers with none gets a clear warning, and feed stories go through `items`, `arrange`, `mark` and `facts`. | 15–20 | 2, 3 |
| A feed story's facts use `"News"` and `"Article: <headline> (<day>)"`, with non-sensitive feed paragraphs up to 16; a story that has left the feed raises a clear `ValueError`; feed articles are not joined to ESPN match stories, and ESPN is not asked for a table. | 21–25 | 3 |
| The plate and Chinese prompt name the active sites, two at most then `"and others"` / `等`, and do not change with today's file; `facts_intro` and its test say `"新闻网站的英文原文"` instead of the ESPN-only phrase; and the README explains adding a site and that its feed must carry article text. | 26–34 | 4 |
| The existing tests still pass. | 35 | 1–4 |

## Phase 1: Feed site type and validation
<!-- phase: 1 -->
<!-- targets: shows/sports-daily/sites.py, shows/sports-daily/tests/test_bounce_back_sites.py -->
<!-- frozen: shows/sports-daily/sources.json, shows/sports-daily/sources.py, shows/sports-daily/look.py, shows/sports-daily/prompts.py, shows/sports-daily/show.toml, shows/sports-daily/README.md, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/tests/test_bounce_back_stage.py, shows/sports-daily/tests/conftest.py -->

**Goal:** `sites.load` accepts a valid `type: "feed"` entry, returns a `Feed`, refuses the listed bad feed files, and still refuses removal of ESPN.

**Changes:**
- `shows/sports-daily/sites.py`: add the frozen dataclass exactly as:
  ```python
  @dataclasses.dataclass(frozen=True)
  class Feed:
      name: str
      key: str
      type: str
      url: str
      id: str = "link"
      skip_sections: list[str] = dataclasses.field(default_factory=list)
      skip_lines: list[str] = dataclasses.field(default_factory=list)
      active: bool = True
      american: bool = False
  ```
  Keep `Site` unchanged. Change `TYPES` to `TYPES = {"espn": Site, "feed": Feed}`.
- `shows/sports-daily/sites.py`: keep `load(path: Path) -> tuple[Site | Feed, ...]`; collect every problem in a `problems: list[str]` and raise `settings.SettingsError(problems)` once. Use these exact plain sentences, prefixed with `sources.json: ` where the existing file already does so:
  - unknown type: `Site <name> must have a type: it must be espn or feed`
  - feed key `espn`: `Site <name> has a bad key: it must not be espn`
  - missing `url`: `Site <name> is missing url`
  - unknown field: `Site <name> has unknown field <field>`
  - repeated key: `Site key <key> is repeated`
  - no ESPN entry: `ESPN may be paused but not removed`
  - no active site: `The file has no active site`
- `shows/sports-daily/sites.py`: extend `_fields` type checks to `Feed` by using its dataclass fields. Require `name`, `key`, `type`, `url`; allow `id` only `"link"` or `"guid"`; else add `Site <name> has a bad id: it must be link or guid`. `skip_sections` and `skip_lines` must be lists of text; `active` and `american` must be bool.
- `shows/sports-daily/sites.py`: keep the existing `_twice` rule that two `espn` sites are refused only when both are active; duplicate feed keys are still refused.
- `shows/sports-daily/sites.py`: after reading all entries, add `ESPN may be paused but not removed` when no site has `type == "espn"`, regardless of active. Accept an inactive ESPN when at least one feed site is active.
- `shows/sports-daily/tests/test_bounce_back_sites.py`: update the existing expected sentence in `test_a_site_without_a_type_or_with_another_one_names_what_every_site_needs` from `it must be espn` to `it must be espn or feed`.
- `shows/sports-daily/tests/test_bounce_back_sites.py`: extend `test_the_real_file_has_the_same_one_site_and_seventeen_leagues_in_order` with `assert not any(isinstance(site, sites.Feed) for site in found)`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_a_feed_site_is_read_with_its_fields`: call `load(tmp_path, espn, feed)` where `feed` has `{"type": "feed", "name": "BBC Sport", "key": "bbc", "url": "https://example.com/feed.xml", "id": "guid", "skip_sections": ["sport"], "skip_lines": ["ad"], "active": True, "american": True}`; assert the returned feed is `sites.Feed(...)` with every field equal.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_feed_key_espn_is_refused`: call `refused(tmp_path, espn, feed_with_key_espn)`; assert one problem contains `Site BBC Sport has a bad key: it must not be espn`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_paused_espn_with_active_feed_is_accepted`: call `load(tmp_path, dict(espn, active=False), feed)`; assert ESPN is returned with `active is False` and the feed is returned with `active is True`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_espn_may_not_be_removed`: call `refused(tmp_path, feed)`; assert one problem contains `ESPN may be paused but not removed`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_feed_missing_url_unknown_field_and_repeated_key_are_refused`: call `refused` with a feed missing `url`, a feed with `colour`, and two feeds with key `bbc`; assert the three expected sentences are all in `SettingsError.problems`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_no_active_site_is_refused`: call `refused(tmp_path, dict(espn, active=False), dict(feed, active=False))`; assert one problem contains `The file has no active site`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_several_feed_problems_are_all_reported`: pass a feed missing `url`, a feed with key `espn`, and no ESPN entry; assert all three problems are present in `SettingsError.problems`.
- [ ] Observable check: `python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py -v` exits 0; `ruff check shows/sports-daily/sites.py shows/sports-daily/tests/test_bounce_back_sites.py` exits 0.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py -v
ruff check shows/sports-daily/sites.py shows/sports-daily/tests/test_bounce_back_sites.py
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Feed reader, stories, warnings and run-page counts
<!-- phase: 2 -->
<!-- targets: shows/sports-daily/sources.py, shows/sports-daily/tests/test_bounce_back_sites.py -->
<!-- frozen: shows/sports-daily/sites.py, shows/sports-daily/sources.json, shows/sports-daily/look.py, shows/sports-daily/prompts.py, shows/sports-daily/show.toml, shows/sports-daily/README.md, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/tests/test_bounce_back_stage.py, shows/sports-daily/tests/conftest.py -->

**Goal:** `gather(today)` reads active feed sites, turns usable RSS/Atom entries since yesterday into the exact story shape, emits warnings for unusable sites/items, says each feed site’s story count on the run page, and leaves ESPN-only output untouched.

**Changes:**
- `shows/sports-daily/sources.py`: add `WORDS = 90` beside the other module constants.
- `shows/sports-daily/sources.py`: add `get_feed(url: str) -> bytes`. Copy the body of `shows/tech-daily/sources.py::get`; send the same `User-Agent` string already used by this file’s `get_json`, and decompress gzip. Do not parse JSON.
- `shows/sports-daily/sources.py`: add `_FeedParagraphs(HTMLParser)` and `_feed_paragraphs(html: str) -> list[str]` by copying `_Paragraphs` and `_paragraphs` from `shows/tech-daily/sources.py`; use them only for feed text so the raw first paragraph is available before `sensitive()` filtering. Keep sports-daily `paragraphs()` unchanged.
- `shows/sports-daily/sources.py`: add `_last_part(link: str) -> str`, copied from `shows/tech-daily/sources.py`.
- `shows/sports-daily/sources.py`: add `_rss_item(element: ET.Element) -> dict` returning exactly `{"title": str, "link": str, "guid": str, "published": dt.datetime, "text": list[str]}`. RSS text is `content:encoded` when present, else `description`; parse `pubDate` with `email.utils.parsedate_to_datetime`; require `title` and `link`.
- `shows/sports-daily/sources.py`: add `_atom_entry(element: ET.Element) -> dict` with the same keys. Atom text is `content` when present, else `summary`; link is the first `link` whose `rel` is missing or `"alternate"`, using `href`; date is `published` when present, else `updated`; parse ISO date replacing a trailing `Z` with `+00:00`.
- `shows/sports-daily/sources.py`: add `_id(site: Feed, guid: str, link: str) -> str`. If `site.id == "guid"` and `guid` contains `?p=123` or `&p=123`, return the digits after `p=`. Otherwise return `_last_part(link)`.
- `shows/sports-daily/sources.py`: add `_feed(data: bytes, site: Feed) -> list[dict]` returning `[{"id": str, "title": str, "url": str, "published": dt.datetime, "text": list[str]}]`. Detect RSS by `rss/channel/item` and Atom by Atom `entry`. For each bad entry catch `KeyError`, `TypeError`, `ValueError`, call `report.warning("Bounce Back news", f"{site.name} left out an item: {error}")`, and continue.
- `shows/sports-daily/sources.py`: add `_summary(text: list[str]) -> str`: take the first non-empty paragraph, return it unchanged at 300 characters or fewer; otherwise cut at the last space before 300, `rstrip()`, and append `" …"`.
- `shows/sports-daily/sources.py`: change `ESPN` to the configured ESPN site even when inactive: `ESPN = next(site for site in SITES if site.type == "espn")`. Keep `LEAGUES` built from that `ESPN`.
- `shows/sports-daily/sources.py`: keep `gather(today: dt.date) -> list[dict]`’s existing ESPN work unchanged and wrap it in `if ESPN.active:`. When inactive, start from an empty ESPN story list. After the ESPN list is built, append feed stories after it; never reorder the ESPN entries.
- `shows/sports-daily/sources.py`: in `gather`, compute `start = dt.datetime.combine(today - dt.timedelta(days=1), dt.time.min, tzinfo=dt.timezone.utc)`. For each `Feed` in `SITES` order with `active is True`:
  - `try: data = get_feed(site.url)`, `except Exception as error: report.warning("Bounce Back news", f"{site.name} did not answer: {error}")` and continue.
  - `entries = _feed(data, site)`; for each entry, normalise `entry["published"]` to UTC, skip if before `start`, set `title = entry["title"]`, `text = entry["text"]`, `summary = _summary(text)`, skip if `sensitive(title)` or `sensitive(summary)`, skip if `len(" ".join(text).split()) < WORDS`.
  - Append exactly:
    ```python
    {
        "key": f"{site.key}:news:{entry['id']}",
        "league": site.name,
        "path": site.key,
        "event": None,
        "team": None,
        "teams": [],
        "score": "",
        "date": "",
        "team_ids": [],
        "title": title,
        "summary": summary,
        "news": [{
            "headline": title,
            "description": summary,
            "published": when.strftime("%Y-%m-%dT%H:%M"),
            "id": entry["id"],
            "url": entry["url"],
        }],
    }
    ```
  - If the feed produced zero usable stories, call `report.warning("Bounce Back news", f"{site.name} gave no usable story")`. Otherwise call `report.say(f"{site.name}: {count} " + ("story" if count == 1 else "stories"))`.
- `shows/sports-daily/tests/test_bounce_back_sites.py`: extend the existing `show` fixture signature to `show(*leagues, sites=None, feeds=None, **answers)`. Keep the current behaviour when `sites is None`. When `sites` is given, write `{"sites": sites}` exactly. Continue to monkeypatch `sources.get_json` and record `show.asked`. When `feeds` is not `None`, monkeypatch `sources.get_feed` to record `show.feed_asked`, return the bytes value for that URL, or raise the stored exception. Default `feeds={}`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_a_feed_site_gives_one_story_per_rss_item_since_yesterday`: build a copied show with an inactive ESPN and one active feed; fake RSS with one item dated yesterday and two paragraphs. Call `gather(today)`. Assert the story has key `bbc:news:<id>`, `path == "bbc"`, `league == "BBC Sport"`, `event is None`, `team is None`, `teams == []`, `team_ids == []`, `score == ""`, `date == ""`, `len(news) == 1`, `news[0]["published"] == "2026-12-21T10:00"`, and `summary` is the first paragraph cut at a word with `" …"`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_atom_entry_and_guid_id_are_read`: use an Atom feed with `id` site setting `"guid"` and a guid `https://example.com/?p=456`; assert key `bbc:news:456` and that the Atom `content` paragraph became the story text.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_sensitive_feed_title_and_summary_are_left_out`: feed two items, one with a sensitive title and one with a sensitive first paragraph; assert neither becomes a story.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_feed_item_needs_ninety_words_and_warns`: feed one item with 89 words; assert no story and captured output contains the site name and `gave no usable story`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_a_feed_that_does_not_answer_warns_and_others_continue`: two active feed sites, first raises `OSError("down")`, second returns one usable item; assert warning names the first site and the second site’s story is present.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_run_page_names_each_feed_site_and_count`: one feed returns two stories; assert captured output contains `BBC Sport: 2 stories`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_an_odd_feed_item_is_left_out_alone`: RSS has one item missing `link` and one valid item; assert warning names the site and missing field, and the valid item still becomes a story.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_a_paused_feed_site_is_not_read`: inactive feed with a `get_feed` fake that fails if called; assert `gather` returns no feed story and `show.feed_asked == []`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_paused_espn_reads_only_feeds`: ESPN inactive, feed active; assert `gather` returns only the feed story and `show.asked == []`.
- [ ] Observable check: `python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py -v` exits 0; `ruff check shows/sports-daily/sources.py shows/sports-daily/tests/test_bounce_back_sites.py` exits 0.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py -v
ruff check shows/sports-daily/sources.py shows/sports-daily/tests/test_bounce_back_sites.py
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Feed facts, mark and no ESPN table
<!-- phase: 3 -->
<!-- targets: shows/sports-daily/sources.py, shows/sports-daily/tests/test_bounce_back_sites.py -->
<!-- frozen: shows/sports-daily/sites.py, shows/sports-daily/sources.json, shows/sports-daily/look.py, shows/sports-daily/prompts.py, shows/sports-daily/show.toml, shows/sports-daily/README.md, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/tests/test_bounce_back_stage.py, shows/sports-daily/tests/conftest.py -->

**Goal:** `facts(topic)` returns the approved feed sections without calling ESPN, raises `ValueError` for a feed item that left its feed, and feed stories survive `items`, `arrange`, `mark` and `facts`.

**Changes:**
- `shows/sports-daily/sources.py`: import `Feed` from `.sites` if not already imported: `from .sites import Feed`.
- `shows/sports-daily/sources.py`: add `_feed_site(key: str) -> Feed | None` returning the first `Feed` in `SITES` whose `key == key`, else `None`.
- `shows/sports-daily/sources.py`: in `facts(topic: dict) -> dict`, after `story = _picked(topic)`, branch first when `_feed_site(story["path"])` is not `None`. Do not call `_match_facts` or `get_json` for that branch.
- `shows/sports-daily/sources.py`: add `_feed_facts(story: dict) -> dict`:
  - `site = _feed_site(story["path"])`; if `None`, fall through to existing ESPN logic.
  - `entries = _feed(get_feed(site.url), site)`; find `entry` whose `entry["id"] == story["news"][0]["id"]`. If none, raise `ValueError(f"The item has left the feed: {story['key']}")`.
  - `headline = story["news"][0]["headline"]`; `day = story["news"][0]["published"][:10]`.
  - `paragraphs = [p.strip() for p in entry["text"] if p.strip() and not sensitive(p)][:16]`.
  - Return exactly:
    ```python
    {
        "source": site.name,
        "games": [],
        "sources": [{"title": headline, "url": story["news"][0]["url"]}],
        "sections": [
            {"title": "News", "lines": [story["summary"]]},
            {"title": f"Article: {headline} ({day})", "lines": paragraphs},
        ],
    }
    ```
  - Do not add a `table` key, `parts` key or any extra section.
- `shows/sports-daily/sources.py`: keep `mark(topic: dict, facts: dict, day: str) -> str` key-based. Do not special-case feed keys; its returned marker must contain the feed story key `<site>:news:<id>` unchanged.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_feed_facts_have_news_and_article_sections`: build a feed story through `gather`, call `facts({"sources": [story]})`. Assert `source == "BBC Sport"`, `games == []`, `sources == [{"title": headline, "url": news_url}]`, `"table" not in result`, `sections[0] == {"title": "News", "lines": [story["summary"]]}`, and `sections[1]["title"] == f"Article: {headline} ({day})"`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_feed_facts_drop_sensitive_paragraphs_and_cap_at_sixteen`: feed 20 paragraphs, one sensitive; assert `len(sections[1]["lines"]) == 16` and the sensitive paragraph text is absent from every line.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_feed_item_that_left_the_feed_raises_value_error`: fake `get_feed` returns a feed without the story id; assert `pytest.raises(ValueError, match="left the feed")`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_feed_facts_do_not_ask_espn_for_a_table`: monkeypatch `sources.get_json` to raise `AssertionError("ESPN was asked")`; call `facts` for a feed story and assert it succeeds and `show.asked == []`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_feed_article_and_espn_match_both_survive_arrange`: make one synthetic ESPN match story with a key containing `/` before the colon and one feed story about the same match; call `sources.arrange([espn_story, feed_story], [espn_story, feed_story], [])`; assert both keys remain.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_feed_story_passes_items_arrange_mark_and_facts`: monkeypatch `sources.gather` to return the feed story; assert `sources.items([])` contains its key; assert `sources.arrange([story], items, [])` contains its key; call `facts({"sources": [story]})`; assert `story["key"] in sources.mark({"sources": [story]}, facts_result, "2026-12-22")`.
- [ ] Observable check: `python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py -v` exits 0; `ruff check shows/sports-daily/sources.py shows/sports-daily/tests/test_bounce_back_sites.py` exits 0.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py -v
ruff check shows/sports-daily/sources.py shows/sports-daily/tests/test_bounce_back_sites.py
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Active-site plate, prompt, facts_intro and README
<!-- phase: 4 -->
<!-- targets: shows/sports-daily/look.py, shows/sports-daily/prompts.py, shows/sports-daily/show.toml, shows/sports-daily/README.md, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/tests/test_bounce_back_sites.py -->
<!-- frozen: shows/sports-daily/sites.py, shows/sports-daily/sources.py, shows/sports-daily/sources.json, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/tests/test_bounce_back_stage.py, shows/sports-daily/tests/conftest.py -->

**Goal:** The plate, Chinese prompt, `facts_intro` and README name active sites as approved, while today’s ESPN-only text stays byte-for-byte unchanged.

**Changes:**
- `shows/sports-daily/look.py`: add `from . import sites` near the other imports. Add the pure helper:
  ```python
  def plate(language: str) -> str:
      names = [site.name for site in sites.SITES if site.active]
      if language == "zh":
          if len(names) == 1:
              return f"数据：{names[0]}"
          if len(names) == 2:
              return f"数据：{names[0]}、{names[1]}"
          return f"数据：{names[0]}、{names[1]}等"
      if len(names) == 1:
          return f"facts: {names[0]}"
      if len(names) == 2:
          return f"facts: {names[0]} and {names[1]}"
      return f"facts: {names[0]}, {names[1]} and others"
  ```
  In the existing drawing code, replace the literals `facts: ESPN` and `数据：ESPN` with `plate(language)`. Keep `host_sheet(language: str) -> Image.Image` and every other existing drawing function name and parameter unchanged.
- `shows/sports-daily/prompts.py`: add `from . import sites`. Add:
  ```python
  def _sites() -> str:
      names = [site.name for site in sites.SITES if site.active]
      if len(names) == 1:
          return names[0]
      if len(names) == 2:
          return "、".join(names)
      return "、".join(names[:2]) + "等"
  ```
  In the Chinese prompt text inside `script(facts, language, source)`, replace the literal ESPN site name with `_sites()`. Keep the English branch and the function name/parameters unchanged. With today’s file this must still produce `ESPN`.
- `shows/sports-daily/show.toml`: change the `facts_intro` value to exactly `facts_intro = "以下是新闻网站的英文原文"`.
- `shows/sports-daily/tests/test_bounce_back_show.py`: in `test_the_script_book_says_who_max_is`, change the quoted `facts_intro` expectation from `"以下是 ESPN 的英文原文"` to `"以下是新闻网站的英文原文"`. Do not change the rest of that test.
- `shows/sports-daily/tests/test_bounce_back_show.py`: add test `test_the_readme_explains_a_feed_site`: read `shows/sports-daily/README.md`; assert it contains `"type": "feed"` and `article text`.
- `shows/sports-daily/README.md`: add a section `## Adding another sports site` with a JSON example containing `"type": "feed"`, `"name"`, `"key"`, `"url"`, `"id"`, `"active"`, `"american"`; state that `key` must not be `espn`; state ESPN may be paused with `"active": false` but not removed; state the feed must carry the article text (`content:encoded` or `description` for RSS, `content` or `summary` for Atom), because article web pages are not read.
- `shows/sports-daily/tests/test_bounce_back_sites.py`: add `test_english_plate_names_two_active_sites_and_others`, `test_chinese_plate_names_two_active_sites_and_others`, `test_todays_plate_and_prompt_are_unchanged`, and `test_chinese_prompt_names_two_active_sites_and_others` using the existing `show` fixture and `look`/`prompts` modules from the copied show.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_english_plate_names_two_active_sites_and_others`: copied show has active sites `ESPN`, `BBC Sport`, `Sky Sports`; assert `look.plate("en") == "facts: ESPN, BBC Sport and others"`. Also assert a two-active-site show gives `"facts: ESPN and BBC Sport"`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_chinese_plate_names_two_active_sites_and_others`: same sites; assert `look.plate("zh") == "数据：ESPN、BBC Sport等"`. Also assert a two-active-site show gives `"数据：ESPN、BBC Sport"`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_todays_plate_and_prompt_are_unchanged`: load the real `shows/sports-daily`; assert `look.plate("en") == "facts: ESPN"`, `look.plate("zh") == "数据：ESPN"`, and `prompts._sites() == "ESPN"`.
- [ ] `shows/sports-daily/tests/test_bounce_back_sites.py`, test `test_chinese_prompt_names_two_active_sites_and_others`: copied show has `ESPN`, `BBC Sport`, `Sky Sports` active; assert `prompts._sites() == "ESPN、BBC Sport等"`; with two active assert `prompts._sites() == "ESPN、BBC Sport"`.
- [ ] `shows/sports-daily/tests/test_bounce_back_show.py`, test `test_the_script_book_says_who_max_is`: the `facts_intro` assertion uses `以下是新闻网站的英文原文`.
- [ ] `shows/sports-daily/tests/test_bounce_back_show.py`, test `test_the_readme_explains_a_feed_site`: README contains `"type": "feed"` and `article text`.
- [ ] Observable check: `python -m pytest shows/sports-daily/tests/test_bounce_back_show.py shows/sports-daily/tests/test_bounce_back_sites.py -v` exits 0; `ruff check shows/sports-daily/look.py shows/sports-daily/prompts.py shows/sports-daily/tests/test_bounce_back_show.py shows/sports-daily/tests/test_bounce_back_sites.py` exits 0.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_show.py shows/sports-daily/tests/test_bounce_back_sites.py -v
ruff check shows/sports-daily/look.py shows/sports-daily/prompts.py shows/sports-daily/tests/test_bounce_back_show.py shows/sports-daily/tests/test_bounce_back_sites.py
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Feed parsing edge cases could drop valid RSS `content:encoded`, Atom `content`, or alternate links. Phase 2’s RSS and Atom tests catch this.
- Sensitive first paragraphs could be filtered before detection if `paragraphs()` is reused. Phase 2 deliberately adds `_feed_paragraphs` and tests sensitive summaries.
- `ESPN` could become the wrong site or disappear when paused. Phase 1 tests paused ESPN and no-removal; phase 2 tests `show.asked == []` when ESPN is paused.
- Appending feed stories could reorder today’s ESPN stories. Phase 1 freezes `sources.json`; phase 2 keeps the existing ESPN list and appends feeds; phase 4 pins today’s plate and prompt.
- `facts` could accidentally call ESPN for a feed story or add a `table` key. Phase 3 tests `get_json` is not called and `"table" not in result`.
- `mark` or `items` could drop a key without `/`. Phase 3’s pipeline test catches this.
- Plate/prompt text could name too many sites or use the wrong separator. Phase 4 exact-string tests catch this.
- README could miss the feed fields or article-text requirement. Phase 4’s README test and the existing README test catch this.

## Open questions
None. Assumption: `Feed` keeps the `type` field shown in the approved piece-3 design, and `sources.py` gains a private `get_feed(url: str) -> bytes` byte reader mirroring Safe Mode’s `get` because `get_json` cannot return XML.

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

