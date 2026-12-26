<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#done,docs/safe-mode-clear.md#piece-3@820ae35 -->
## Approach
Make the smallest change in `shows/tech-daily`: keep four days of feed items, add a quotation-safe first-person `column` classifier, apply a stable three-group order around the existing `arrange` pipeline, keep the existing AI move but never lift columns, and update `TOPICS`, the README, the module docstring, and the source tests to prove every boundary.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `sources.HOURS = 96`; 95-hour items kept, 97-hour items dropped, old 48-hour read test updated to 96. | 1, 2, 3, 23 | 1 |
| `sources.column(item)` is true only for a writer’s own column: at least three qualifying first-person words, ignoring quotes, `AI`, initials, lowercase `my/me/myself/mine`, and ordinary news. | 4, 5, 6, 7, 8, 9, 10 | 1 |
| With fixed `now`, `arrange` orders fresh news, older news, then columns, preserving arrival order; a lone column remains; the no-model path still lists Ars Technica items newest first and then applies the same groups. | 11, 12, 13, 14 | 1 |
| After an episode about AI, the first non-AI, non-column story moves to the top; if none exists nothing moves; a column is never lifted. | 15, 16, 17 | 1 |
| `prompts.TOPICS` asks for real news, at least five separate facts, defers columns/opinion/reviews/predictions/best-of/year-in-review, includes item dates; README and `sources.py` docstring describe four days and group order; `ruff check shows` passes. | 18, 19, 20, 21, 22 | 1 |
| Existing tests still pass. | 23 | 1 |

## Phase 1: Four-day real-news ordering
<!-- phase: 1 -->
<!-- targets: shows/tech-daily/sources.py, shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/tests/test_safe_mode_sources.py -->
<!-- frozen: shows/tech-daily/checks.py, shows/tech-daily/stage.py, shows/tech-daily/look.py, shows/tech-daily/show.toml, shows/tech-daily/install.sh, shows/tech-daily/tests/conftest.py, shows/tech-daily/tests/test_safe_mode_script.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/episodes/**, docs/safe-mode/pilot/** -->

**Goal:** A reviewer can run the source tests and see that Safe Mode reads four days, classifies columns correctly, orders fresh news before older news before columns, keeps the AI move from lifting columns, and documents the same rules.

**Changes:**
- `shows/tech-daily/sources.py`: update the module docstring to say the show reads `four days` and orders `fresh news` (at most `FRESH` hours old), `older news`, then `columns`. Change `HOURS = 96`. Add `FRESH = 48`. Add `import re` if it is not already imported. Add `_QUOTED = re.compile(r'“[^”]*”|"[^"]*"')` and `_FIRST_PERSON = re.compile(r'\b(?:Myself|Mine|My|Me)\b|\bI\b(?!\.)')`.
- `shows/tech-daily/sources.py`: add `def column(item: dict) -> bool:` with docstring. Join `item.get("text") or []` with spaces, replace matched `_QUOTED` spans with a space, then return `len(_FIRST_PERSON.findall(cleaned)) >= 3`. Empty or missing text returns `False`. This counts `I` only as uppercase, including `I'm` and `I’ve`, does not count `I.` initials, and does not count lowercase `my/me/myself/mine` or `AI`.
- `shows/tech-daily/sources.py`: add internal helpers with exact signatures:
  - `def _story_entries(story: dict, by_key: dict[str, dict]) -> list[dict]:` returns mapped `story["sources"]` entries when present, otherwise `[story]`.
  - `def _story_is_column(story: dict, by_key: dict[str, dict]) -> bool:` returns `False` when there are no non-Hacker News entries; otherwise returns `all(column(entry) for entry in non_hn_entries)`.
  - `def _story_newest(story: dict, by_key: dict[str, dict]) -> dt.datetime:` returns the max `_utc(dt.datetime.fromisoformat(entry["date"]))` across entries; use `dt.datetime.min.replace(tzinfo=dt.timezone.utc)` only when there are no entries.
  - `def _grouped(stories: list[dict], items: list[dict], now: dt.datetime) -> list[dict]:` builds `by_key = {item["key"]: item for item in items}` and stable-partitions `stories` into `fresh`, `older`, `columns`, returning `fresh + older + columns`. A story is a column when `_story_is_column` is true. Otherwise it is fresh when `now - _story_newest(...) <= dt.timedelta(hours=FRESH)`, else older. Columns are last even when their dates are fresh.
- `shows/tech-daily/sources.py`: change the signature to `def arrange(stories: list[dict], items: list[dict], made: list[str], now: dt.datetime | None = None) -> list[dict]:`. Keep the existing made-story filtering and existing no-model branch exactly as they are, but assign their candidate list to `topics`. Normalize `now = _utc(now or dt.datetime.now(dt.timezone.utc))`. Then set `topics = _grouped(topics, items, now)`. Then keep the existing AI-marker detection and AI move, but apply it after grouping and change its search predicate to `not _about_ai(story) and not _story_is_column(story, by_key)`. Move the first matching story to index `0` with `topics.insert(0, topics.pop(index))`; if no story matches, leave `topics` unchanged.
- `shows/tech-daily/prompts.py`: append these exact sentences to `TOPICS`, preserving existing text before them: `Choose real news first: something that happened, was launched, decided, found, or went wrong. Each story needs at least five separate facts that a set can use. Leave personal columns, opinion, reviews, predictions, best-of lists, and looks back at the year for last, and only when there are fewer than three real stories.`
- `shows/tech-daily/prompts.py`: in `def topics(items: list[dict]) -> str`, include each item’s existing `date` field in the item payload exactly once. If items are formatted as JSON, add `"date": item["date"]` to the same mapping as `key`, `source`, `section`, and `text`; if formatted as prose, add the line `Date: {item["date"]}` before that item’s text. Do not drop or rename any existing item field.
- `shows/tech-daily/README.md`: replace the existing phrase `the last two days' news` with `the last four days' news`. Add this sentence: `Stories are ordered: fresh news (at most 48 hours old), then older news, then personal columns.`
- `shows/tech-daily/tests/test_safe_mode_sources.py`: rename `test_read_keeps_only_last_48_hours` to `test_read_keeps_only_last_96_hours`, update its boundary entries to 95 and 97 hours, and add the tests listed below. Use the file’s existing `entry`, `rss`, `read`, `titles`, `no_network`, and `item` helpers. Add a local helper `def _entry_key(entry: dict) -> str:` that returns `entry["sources"][0]["key"]` when `"sources"` is present, otherwise `entry["key"]`, so tests cover both story-shaped and item-shaped `arrange` results.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_read_keeps_only_last_96_hours`: proves spec behaviours 1–3. Use `rss(entry("kept 95", hours=95), entry("dropped 97", hours=97))`, call the existing `read` helper with a fixed reference time, and assert only `"kept 95"` is returned. Update the old 48-hour test name and boundary from 47/49 to 95/97. No teardown is needed; monkeypatch fixtures clean up automatically.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_column_accepts_three_first_person_words`: proves spec behaviour 4. Use an item with text `["I'm writing this. I’ve seen My laptop. Me, Myself, and I agree."]` and assert `sources.column(item) is True`. No teardown.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_column_ignores_quoted_first_person_words`: proves spec behaviour 5. Use text containing both `“I’m My Me Myself Mine”` and `"I'm My Me Myself Mine"` and no qualifying words outside them; assert `sources.column(item) is False`. No teardown.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_column_ignores_initials_before_full_stop`: proves spec behaviour 6. Use text `["J. I. Smith and K. I. Jones. My friend."]` and assert `sources.column(item) is False`, because only one qualifying `My` remains outside initials.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_column_ignores_ai`: proves spec behaviour 7. Use text `["AI AI AI is not first person."]` and assert `sources.column(item) is False`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_column_ignores_ordinary_news_and_empty_text`: proves spec behaviours 8–9. Use text `["Strava now costs $80 a year."]` and assert `False`; use `{"text": []}` and assert `False`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_column_requires_three_qualifying_words_and_capital_first_letter`: proves spec behaviour 10 and the capital rule for `my/me/myself/mine`. Use text `["my me myself mine"]` and assert `False`; use text `["My Me Myself"]` and assert `True`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_orders_fresh_then_older_then_columns`: proves spec behaviour 11. Use fixed `now = dt.datetime(2026, 12, 25, 12, 0, tzinfo=dt.timezone.utc)`. Build items with keys `ars:old` (72 hours old, ordinary news), `ars:column` (1 hour old, text with `I'm`, `My`, `Me`), `ars:fresh1` (1 hour old, ordinary news), and `ars:fresh2` (2 hours old, ordinary news). Build stories with `{"items": [n], "sources": [item_without_text]}` and pass them in input order `[old, column, fresh1, fresh2]`. Assert `[ _entry_key(story) for story in sources.arrange(stories, items, [], now=now) ] == ["ars:fresh1", "ars:fresh2", "ars:old", "ars:column"]`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_keeps_a_lone_column`: proves spec behaviour 12. Use one column story and assert the returned list has one entry with the same key. No teardown.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_returns_empty_for_empty_inputs`: proves spec behaviour 13. Call `sources.arrange([], [], [], now=now)` and assert `== []`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_without_the_model_arrange_orders_fresh_then_older_then_columns`: proves spec behaviour 14. Use the existing `item` helper to build Ars Technica items with `words=95`, keys `ars:old`, `ars:column`, `ars:fresh1`, `ars:fresh2`, and dates matching the previous arrange test; the column item’s text has at least three qualifying first-person words. Call `sources.arrange([], feed, [], now=now)` and assert `_entry_key` order is `["ars:fresh1", "ars:fresh2", "ars:old", "ars:column"]`. Also keep the existing newest-first no-model assertion in the existing test.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_after_ai_episode_moves_first_non_ai_non_column_to_top`: proves spec behaviour 15. Reuse the exact `made` marker value from the existing `test_after_an_episode_about_ai_the_next_starts_with_something_else` test; do not invent a new marker format. Build fresh stories `[AI story, non-AI ordinary story, column]` in that order. Assert the non-AI ordinary story is first and the others keep their relative order.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_after_ai_episode_without_eligible_story_moves_nothing`: proves spec behaviour 16. Reuse the same AI `made` marker. Build grouped input `[AI story, column]`; assert the returned order is unchanged `[AI story, column]`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_after_ai_episode_never_lifts_a_lone_column`: proves spec behaviour 17. Reuse the same AI `made` marker. Build one column story; assert the returned list is exactly `[column]`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_topics_asks_for_real_news_and_five_separate_facts`: proves spec behaviour 18. Inspect `prompts.TOPICS.lower()` and assert it contains `"real news"`, `"happened"`, `"launched"`, `"decided"`, `"found"`, `"went wrong"`, `"at least five"`, and `"separate facts"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_topics_defers_columns_and_opinion_to_last_resort`: proves spec behaviour 19. Inspect `prompts.TOPICS.lower()` and assert it contains `"personal columns"`, `"opinion"`, `"reviews"`, `"predictions"`, `"best-of lists"`, `"year"`, `"last"`, and `"fewer than three real stories"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_topics_includes_item_dates`: proves spec behaviour 20. Build two items with `item(..., date="2026-12-21T10:00:00+00:00")` and `item(..., date="2026-12-22T10:00:00+00:00")`; call `prompts.topics([first, second])` and assert both exact date strings appear in the returned prompt.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_readme_and_sources_docstring_describe_the_four_day_window_and_group_order`: proves spec behaviour 21. Read `sources.__doc__ or ""` and `(Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")`; lower-case both and assert each contains `"four days"`, `"fresh news"`, `"older news"`, and `"columns"`.
- [ ] `ruff check shows` exits 0, proving spec behaviour 22.
- [ ] Final verification runs `python -m pytest -q` and it collects and passes the whole suite, proving spec behaviour 23 and that existing tests still pass. No test starts network, servers, or background threads.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_sources.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The `column` regex could over-count words inside quotes, initials, or lowercase words; the dedicated `column` tests fail if so.
- Story classification needs item text, but story `sources` omit text; if the key mapping in `_story_entries` is wrong, `test_arrange_orders_fresh_then_older_then_columns` and `test_without_the_model_arrange_orders_fresh_then_older_then_columns` fail.
- Applying the AI move before grouping would let a fresh column jump ahead; the AI/column tests and the grouping test catch that.
- Changing the no-model candidate shape or sorting would break existing test `test_without_the_model_the_newest_long_stories_of_ars_technica_are_listed` and the new no-model grouping test.
- Prompt edits could break existing prompt assertions in `test_safe_mode_script.py`; the final whole-suite run catches that, and the prompt changes preserve existing text.
- The README and docstring can drift from the code; `test_readme_and_sources_docstring_describe_the_four_day_window_and_group_order` fails if either misses a required phrase.

## Open questions
- The exact `made` marker format is not shown in the supplied facts. Assumption: the existing AI-marker parsing and `_about_ai` signal stay unchanged; the new tests reuse the existing AI test’s `made` value and introduce no new marker format.
- The exact element shape returned by `arrange` is not shown. Assumption: existing shape is preserved; tests use `_entry_key`, which accepts either a story with `sources` or an item with `key`.
- No new missing or unparsable date policy is introduced. Assumption: existing date handling stays; tests use valid ISO dates with zones.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/016-clear-safe-mode-piece-3-real/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/016-clear-safe-mode-piece-3-real`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

