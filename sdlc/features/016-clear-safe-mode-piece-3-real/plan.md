<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#done,docs/safe-mode-clear.md#piece-3@70dcd1a -->
## Approach
Raise the Safe Mode source window to four days, make `column()` count the approved first-person words outside quotes with the exact `I` rules, and reorder `arrange()` into fresh news, older news, then columns while preserving arrival order and the existing no-model fallback and AI follow-up signal. Update the prompt, README and `sources.py` docstring, then prove every behaviour in the existing Safe Mode source test file plus the frozen Safe Mode tests.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `sources.read` keeps four days (`HOURS = 96`): 95-hour-old items are kept, 97-hour-old items are not, and the old 48-hour test is updated to 96. | 1, 2, 23 | 1 |
| `sources.column(item)` is true only for a writer's own column: at least three of `I`, `my`, `me`, `myself`, `mine` outside quotation marks, with `I` only as a capital (including `I'm` and `I’ve`, but not initials before a full stop), and `my`, `me`, `myself` and `mine` counting in small letters as well as with a capital first letter at the start of a sentence; quotes, `AI`, and ordinary news do not count. | 3, 4, 5, 6, 7, 8 | 1 |
| With a fixed `now`, `sources.arrange` puts stories in fresh news (newest item at most `FRESH` = 48 hours old), older news, then columns (every non-Hacker News item is a column and there is at least one), preserving arrival order; a lone column is still listed, and without the model the list is still every Ars Technica item with enough text, newest first, then the same groups. | 9, 10, 11, 12, 13, 14, 15 | 1 |
| After an episode about AI, `arrange` moves the first non-AI, non-column story to the top; if there is none, nothing moves, and a column is never lifted. | 16, 17 | 1 |
| `prompts.TOPICS` asks for real news (something that happened, was launched, decided, found, or went wrong), at least five separate facts per story, and leaves personal columns, opinion, reviews, predictions, best-of lists, and year-in-review for last only when there are fewer than three real stories; the prompt includes item dates. The README and `sources.py` docstring say four days with the group order, and lint (`ruff check shows`) passes. | 18, 19, 20, 21, 22, 24 | 1 |
| The existing tests still pass. | 23, 24 | 1 |

## Phase 1: Four-day window and real-news order
<!-- phase: 1 -->
<!-- targets: shows/tech-daily/sources.py, shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/tests/test_safe_mode_sources.py -->
<!-- frozen: shows/tech-daily/checks.py, shows/tech-daily/look.py, shows/tech-daily/stage.py, shows/tech-daily/show.toml, shows/tech-daily/tests/test_safe_mode_script.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_stage.py -->

**Goal:** Safe Mode reads four days of items, classifies a writer's own column consistently, and orders fresh news before older news before columns, with the prompt and docs updated and all Safe Mode tests plus `ruff check shows` passing.

**Changes:**
- `shows/tech-daily/sources.py`: set `HOURS = 96`; add `FRESH = 48`. Keep the existing `read(now: dt.datetime | None = None) -> list[dict]` signature and all existing item keys. Update the module docstring to say: `Reads the last four days and arranges stories as fresh news, older news, then columns.`
- `shows/tech-daily/sources.py`: add `import re` if it is not already imported, and add this public function exactly:
  ```python
  def column(item) -> bool:
      text = item.get("text") or []
      if isinstance(text, str):
          text = [text]
      plain = re.sub(r'“[^”]*”|"[^"]*"', " ", " ".join(text))
      lower = re.findall(r"(?<![A-Za-z])(?:my|me|myself|mine)(?![A-Za-z])", plain)
      capital = re.findall(r"(?:^|[.!?]\s+|\n\s*)(?:My|Me|Myself|Mine)(?![A-Za-z])", plain)
      first = re.findall(r"(?<![A-Za-z])I(?![A-Za-z])(?!\.)", plain)
      return len(lower) + len(capital) + len(first) >= 3
  ```
  Missing or empty `text` returns `False`. Quotation marks `“…”` and `"…"` are removed before counting. Lower-case `my`, `me`, `myself`, `mine` count anywhere; capital `My`, `Me`, `Myself`, `Mine` count only at the start of the text, after `.`, `!`, `?`, or a newline. Capital `I` counts only as a word, including `I'm` and `I’ve`, not in `AI`, and not when immediately followed by `.`.
- `shows/tech-daily/sources.py`: add these private helpers with exactly these signatures:
  ```python
  def _entry_items(entry: dict, items: list[dict]) -> list[dict]:
  def _newest(entry: dict, items: list[dict]) -> dt.datetime | None:
  def _is_column(entry: dict, items: list[dict]) -> bool:
  def _after_ai(made: list[str]) -> bool:
  ```
  `_entry_items` returns the item dicts for a story entry by mapping each 1-based integer in `entry.get("items", [])` to `items[number - 1]` when `1 <= number <= len(items)`; if the entry itself has a `"text"` key, return `[entry]`; otherwise return `[]`. `_newest` parses each item's `date` with `dt.datetime.fromisoformat`, normalises with `_utc`, ignores missing or invalid dates, and returns the maximum or `None`. `_is_column` takes the `_entry_items` items whose `source != "Hacker News"`, returns `False` if that list is empty, otherwise returns `all(column(item) for item in picked)`. `_after_ai` must keep the exact meaning of the current `arrange()` made-based check for "the previous episode was about AI"; move that existing expression into this helper and do not add a new AI classifier.
- `shows/tech-daily/sources.py`: change the signature to `def arrange(stories, items, made, now=None):`. Keep the existing made-filtering, no-model fallback, element shapes and return shape exactly as today; bind the list that current `arrange()` would return after made-filtering and fallback selection to `chosen`. Replace only the final ordering with:
  ```python
  fresh, older, columns = [], [], []
  current = _utc(now or dt.datetime.now(dt.timezone.utc))
  for entry in chosen:
      if _is_column(entry, items):
          columns.append(entry)
          continue
      newest = _newest(entry, items)
      if newest is not None and newest >= current - dt.timedelta(hours=FRESH):
          fresh.append(entry)
      else:
          older.append(entry)
  ordered = fresh + older + columns
  if _after_ai(made):
      for index, entry in enumerate(ordered):
          if not _about_ai(entry) and not _is_column(entry, items):
              ordered.insert(0, ordered.pop(index))
              break
  return ordered
  ```
  Use `FRESH` for the 48-hour boundary; exactly 48 hours is fresh. Preserve arrival order by appending in input order. A story with no usable dates goes to older news. A lone column remains in `columns` and is returned. Empty `stories` and empty `items` returns `[]`.
- `shows/tech-daily/prompts.py`: replace `TOPICS` with this text, keeping the constant name unchanged:
  ```python
  TOPICS = (
      "Choose real news: something that happened, was launched, decided, "
      "found, or went wrong. Each story needs at least five separate facts "
      "that a set can use. Leave personal columns, opinion, reviews, "
      "predictions, best-of lists, and year-in-review for last, and only "
      "when there are fewer than three real stories."
  )
  ```
- `shows/tech-daily/prompts.py`: in the existing `def topics(items: list[dict]) -> str`, add the item's `date` to each rendered item line. Keep the rest of the line unchanged; use the exact value `item["date"]` and include it as text such as `(date: <value>)` or another fixed format that contains the date string. Do not change `topics`' signature or return type.
- `shows/tech-daily/README.md`: replace the source-window phrase "the last two days' news" (including the curly-apostrophe form if present) with wording that says four days and names the order: `four days' news, in this order: fresh news, older news, then columns.` Keep the rest of the README unchanged.
- `shows/tech-daily/tests/test_safe_mode_sources.py`: keep the existing helpers and fixtures; update the old 48-hour read test to 96 hours and add the tests listed below. Add `import datetime as dt`, `import re` only if needed, `from pathlib import Path`, and the prompt module import using the same import form already used for `sources` in this file. Add a module-level helper `def picked(key, *numbers, pool):` returning `{"key": key, "title": key, "items": list(numbers), "sources": [{k: v for k, v in pool[n - 1].items() if k != "text"} for n in numbers]}`. Add a module-level helper `def source_item(key, when, source="Ars Technica", text="A news sentence."):` returning a dict with keys `key`, `title`, `source`, `section`, `date`, `text`, and any existing item keys needed by `_about_ai`; use `date=when`, `text=[text]`, `title=key`, and `section="Tech"`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_window_constants`: assert `sources.HOURS == 96` and `sources.FRESH == 48`; proves spec 1.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_read_keeps_only_last_96_hours` (update the existing 48-hour test in place, including its name if the repository prefers the 96-hour name): use the existing `no_network` fixture and `read`/`titles` helpers; build one Ars entry with `entry(title="kept", hours=95)` and one with `entry(title="dropped", hours=97)`; assert only `"kept"` is returned; proves spec 2 and 23.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_column_counts_lowercase_and_sentence_start_first_person`: assert `sources.column({"text": ["Before you do, let me tell you about my smoke alarm. In September, my smoke alarm announced that it was about to expire."]})` is `True`; also assert a fixed laptop paragraph containing at least three of lower-case `my`, `me`, `mine` or sentence-start `My` is `True`; proves spec 3.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_column_counts_capital_i_forms_but_not_initials_or_ai`: parameterize `("I'm here. I’ve seen it. I am sure.", True)`, `("i am here. i've seen it. i am sure.", False)`, `("J. I. Smith wrote this news.", False)`, `("AI is here.", False)`; assert `sources.column({"text": [text]}) is expected`; proves spec 4 and 5.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_column_ignores_quoted_words_and_ordinary_news`: assert the same three first-person words inside `“…”` and inside `"…"` give `False`; assert `{"text": ["The company launched a new phone today."]}` gives `False`; proves spec 6 and 7.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_column_rejects_empty_or_missing_text`: assert `sources.column({}) is False`, `sources.column({"text": []}) is False`, and `sources.column({"text": [""]}) is False`; proves spec 8.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_orders_fresh_older_columns_and_keeps_arrival_order`: use `now = dt.datetime(2026, 12, 26, 12, tzinfo=dt.timezone.utc)`; build one fresh news item 1 hour old, one second fresh news item 24 hours old, one older news item 72 hours old, and one column item 1 hour old using `source_item`; put them in stories in arrival order `[older, column, fresh1, fresh2]` with `picked`; assert `[story["key"] for story in sources.arrange(stories, pool, [], now=now)] == ["fresh1", "fresh2", "older", "column"]`; proves spec 9, 10, 11 and 12.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_treats_exactly_48_hours_as_fresh_and_older_as_older`: build one non-column story whose only item is exactly `now - 48h` and one whose only item is `now - 49h`; assert the 48-hour story comes before the 49-hour story; proves spec 11.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_lists_a_lone_column`: build one column story only; assert `sources.arrange([story], pool, [], now=now) == [story]`; proves spec 13.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_returns_empty_without_stories_or_items`: assert `sources.arrange([], [], [], now=now) == []`; proves spec 15.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_without_the_model_fallback_is_grouped`: build two Ars Technica items with the existing `item(words=95, ...)` helper; set the column item's `text` to the smoke-alarm paragraph plus enough filler words to keep it eligible; date the column item 1 hour old and the news item 72 hours old; call `sources.arrange([], [column_item, news_item], [], now=now)`; assert the news item key comes before the column item key; proves spec 14.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_after_ai_lifts_first_non_ai_non_column`: use `monkeypatch.setattr(sources, "_after_ai", lambda made: True)` and `monkeypatch.setattr(sources, "_about_ai", lambda entry: entry.get("key") == "ai")`; build fresh `[ai, normal, column]` stories; assert returned keys are `["normal", "ai", "column"]`; proves spec 16 and 17.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_after_ai_never_lifts_a_column`: monkeypatch `_after_ai` to return `True` and `_about_ai` so the AI story is `ai`; build `[ai, column]`; assert returned keys remain `["ai", "column"]`; proves spec 17.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_topics_prompt_requires_real_news_five_facts_and_last_resort_columns`: lower-case `prompts.TOPICS`; assert it contains `real news`, `happened`, `launched`, `decided`, `found`, `went wrong`, `five separate facts`, `personal columns`, `opinion`, `reviews`, `predictions`, `best-of`, `year-in-review`, and `fewer than three real stories`; proves spec 18, 19 and 20.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_topics_prompt_includes_item_dates`: call `prompts.topics([source_item("one", "2026-12-21T12:00:00+00:00")])`; assert the returned string contains `"2026-12-21T12:00:00+00:00"`; proves spec 21.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_docs_state_four_days_and_group_order`: read `Path(sources.__file__).read_text()` and `Path(sources.__file__).with_name("README.md").read_text()`; lower-case both; assert each contains `four days` and `fresh news, older news, columns`; proves spec 22.
- [ ] Observable check: `python -m pytest shows/tech-daily/tests -v && ruff check shows` passes, proving spec 23 and 24 and that the frozen Safe Mode tests still pass; pytest and ruff return non-zero on failure, and no background process or external service is started.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests -v && ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Date and timezone handling in `_newest` and `arrange` could misclassify exactly 48 hours or 95/97 hours. Phase 1 tests `test_arrange_treats_exactly_48_hours_as_fresh_and_older_as_older` and `test_read_keeps_only_last_96_hours` catch it.
- The `column()` regexes could count inside quotes, `AI`, initials, or miss sentence-start `My`/`Me`. Phase 1 tests `test_column_ignores_quoted_words_and_ordinary_news`, `test_column_counts_capital_i_forms_but_not_initials_or_ai`, and `test_column_counts_lowercase_and_sentence_start_first_person` catch it.
- The no-model fallback return shape could change while adding grouping. Phase 1's `test_without_the_model_fallback_is_grouped` plus the existing `test_without_the_model_the_newest_long_stories_of_ars_technica_are_listed` catch it.
- Moving the existing made-based AI check into `_after_ai` could change its meaning. The existing `test_after_an_episode_about_ai_the_next_starts_with_something_else` plus the new monkeypatched `_after_ai` tests catch it.
- Prompt text changes could break existing prompt tests in `test_safe_mode_script.py`. The Verify block runs all `shows/tech-daily/tests`, so it catches that.
- README or docstring wording could fail the docs test. `test_docs_state_four_days_and_group_order` and `ruff check shows` catch it.

## Open questions
- The exact laptop article text is not quoted in the approved facts. Assumption: the plan proves the laptop case with a fixed literal paragraph containing three qualifying lower-case first-person words, plus the approved smoke-alarm sentence verbatim.
- `sources.arrange` has no return annotation in the facts. Assumption: its existing return shape and element keys stay unchanged; only the optional `now` parameter and ordering change.
- The current made-based expression that recognises "the previous episode was about AI" is not shown in the facts. Assumption: the builder moves that existing expression unchanged into `_after_ai`; no new AI classifier is added.
- The current `prompts.topics` item-line format is not shown in the facts. Assumption: the builder adds `item["date"]` to the existing line without changing any other field or the function signature.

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

