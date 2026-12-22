<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-3@2175091 -->
## Approach
Add `topics.sensitive` to remove only the approved ordinary sports phrases before checking the existing `SENSITIVE` pattern, use it in `story.report`, `story.match` and `topics.gather`, merge gathered event stories by sport plus event id, add `event:<id>` done keys and seven-day date filtering for non-match stories, and carry the topic date through `episode.make` into the pull-request marker. No new dependency or file format is needed.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A match report leaves out a paragraph about an arrest but keeps a line such as “shooting 31 percent from the field”. | 1–6 | 1 |
| A scoreboard recap or recap title that is sensitive is treated as if there were no recap at all. | 7–12 | 1 |
| Two feeds carrying event 77 give one story with both headlines (preferring the version that has a score), and it is done after either its league key or its event key is marked. | 13–19, 21, 27 | 2 (13–19, 27); 3 (21) |
| A story without a match is done for 7 days only: a club’s news marked 14 days ago is offered again and one marked 2 days ago is not; a marker without a date still counts as done. | 20, 22–26, 28–31, 33 | 2 (20); 3 (22–26, 28–31, 33) |
| The existing tests still pass. | 32 | 1–3 (final suite) |

## Phase 1: Sports-word filtering and recap titles
<!-- phase: 1 -->
<!-- targets: shows/sports-daily/tools/topics.py, shows/sports-daily/tools/story.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/episode.py, shows/sports-daily/tools/write.py, shows/sports-daily/README.md, .github/workflows/bounce-back.yml -->

**Goal:** Ordinary sports wording no longer hides match-report paragraphs or scoreboard recaps, while real sensitive terms still do.

**Changes:**
- `shows/sports-daily/tools/topics.py`: add a compiled `_SPORTS_PHRASES` regular expression using the existing `re` import, with `re.IGNORECASE`, matching exactly: `sudden death`, `death over`/`death overs`, `at the death`, `(on|off|down|across)( the)? court`, `(home|full|half|centre) court`, `court one` or `court` + digits, `shooting (guard|from|percentage|night|slump|streak|digits)`, `(three-point|free-throw|field-goal|outside|poor|hot|cold|jump) shooting`, and `charged (down|forward|upfield|toward|towards)`. Add:
  ```python
  def sensitive(text: str) -> bool:
      """True when the text has a sensitive term, ignoring ordinary sports wording."""
      if not text:
          return False
      return bool(SENSITIVE.search(_SPORTS_PHRASES.sub(" ", text)))
  ```
  Do not change `topics.SENSITIVE`. In `gather`, immediately after each scoreboard story dict is built and before it is appended or merged, blank the fields with the same empty value used when the feed has none:
  ```python
  for field in ("recap", "recap_title"):
      if topics.sensitive(str(story.get(field) or "")):
          story[field] = ""
  ```
- `shows/sports-daily/tools/story.py`: change `report(summary: dict) -> list[str]` to read `article = summary.get("article") or {}` and `body = article.get("story") or ""`, then return `[p for p in paragraphs(body) if not topics.sensitive(p)]`. In `match(summary: dict, league: str, event: str) -> dict`, compute `headline = (summary.get("article") or {}).get("headline") or ""` and set the returned game’s `recap_title` to `"" if topics.sensitive(headline) else headline`.
- `shows/sports-daily/tests/test_flow.py`: append the new tests below; do not alter or delete any existing test function. Add `import copy` at the top if absent, and inside tests that need the module use `import story as story_tool` because the test module already has a helper named `story`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_sensitive_ignores_ordinary_sports_phrases`: proves spec 1–3. Use `@pytest.mark.parametrize("phrase", [...])` with one value per listed phrase, including `""`, `"shooting 31 percent from the field"`, `"at the death"`, `"on the court"`, `"off court"`, `"half court"`, `"court 3"`, `"shooting guard"`, `"shooting slump"`, `"three-point shooting"`, `"jump shooting"`, `"charged down"`, and `"charged towards"`; assert `topics.sensitive(phrase) is False` for every value. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_sensitive_still_sees_a_sensitive_term_beside_a_sports_phrase`: proves spec 4; assert `topics.sensitive("arrest at the death") is True`. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_report_drops_a_sensitive_paragraph_and_keeps_shooting`: proves spec 5; build `summary = {"article": {"story": "<p>A man was arrested after the match.</p><p>He was shooting 31 percent from the field.</p>"}}`; call `story_tool.report(summary)`; assert any returned paragraph contains `"shooting 31 percent"` and no returned paragraph contains `"arrest"` case-insensitively. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_report_without_an_article_is_empty`: proves spec 6; assert `story_tool.report({}) == []` and `story_tool.report({"article": {"story": ""}}) == []`. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_match_blanks_a_sensitive_recap_title`: proves spec 7 and 9; use `summary = board()`, set `summary["article"] = {"headline": "Arrest after the match"}`, assert `story_tool.match(summary, "eng.1", "77")["recap_title"] == ""`; then remove `article`, and assert the same empty string. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_match_keeps_an_ordinary_recap_title`: proves spec 8; use `summary = board()`, set `summary["article"] = {"headline": "At the death"}`, assert `story_tool.match(summary, "eng.1", "77")["recap_title"] == "At the death"`. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_gather_blanks_a_sensitive_recap_and_recap_title`: proves spec 10–11; define a local `fetch(url)` that calls `fake_fetch(url)`, deep-copies dict results with an `"events"` key, sets each event’s `recap` to `"Arrest at the death"` and `recap_title` to `"On court"`; call `topics.gather(dt.date(2026, 1, 15), fetch=fetch)`; select stories with a `"recap"` key and assert every one has `recap == ""` and `recap_title == ""`. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_gather_keeps_an_ordinary_recap_and_recap_title`: proves spec 12; same wrapping pattern but set `recap` to `"A late goal"` and `recap_title` to `"At the death"`; assert the selected story keeps both strings unchanged. No cleanup.
- [ ] No extra CLI, HTTP or MCP check is needed for this phase; all behaviour is exercised in-process by the tests above.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: One story per match and event done keys
<!-- phase: 2 -->
<!-- targets: shows/sports-daily/tools/topics.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/story.py, shows/sports-daily/tools/episode.py, shows/sports-daily/tools/write.py, shows/sports-daily/README.md, .github/workflows/bounce-back.yml -->

**Goal:** Duplicate feeds for the same sport and event become one story, and a match is done when either its league key or its event key is present.

**Changes:**
- `shows/sports-daily/tools/topics.py`: add:
  ```python
  _EVENT_KEY = re.compile(r"^(?P<sport>[^/]+)/(?P<league>[^:]+):(?P<event>\d+)$")

  def _event_id(story: dict) -> str | None:
      match = _EVENT_KEY.match(str(story.get("key", "")))
      return match.group("event") if match else None
  ```
  Add `_merge_events(stories: list[dict]) -> list[dict]` that preserves order and merges only stories with a non-empty `_event_id(story)` and the same `str(story.get("path", "")).split("/", 1)[0]`. For each group, keep the first story unless the current kept story has no truthy `score` and the later story has one; in that case replace it with the later story. Join `news` by appending headlines from the later story only when not already present, set `mentions` to the sum of both integer `mentions` values, and leave the retained story’s `key` unchanged. In `gather`, after the gathered story list is complete and before the existing `:team:` news join loop, insert `stories = _merge_events(stories)`.
- `shows/sports-daily/tools/topics.py`: in `done_stories`, while adding each marked key, if `_event_id({"key": key})` is not `None`, also add `f"event:{event_id}"`. In `is_done(story: dict, done: set[str]) -> bool`, return `True` when `str(story.get("key", "")) in done`; otherwise compute `_event_id(story)` and return `True` when `event` is not `None` and `f"event:{event}" in done`.
- `shows/sports-daily/tests/test_flow.py`: append tests below; do not alter or delete existing test functions.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_merge_events_merges_two_feeds_for_event_77`: proves spec 13–16; use `first = {"key": "soccer/eng.1:77", "path": "soccer/eng.1", "news": ["A"], "mentions": 2}` and `second = {"key": "soccer/esp.1:77", "path": "soccer/esp.1", "news": ["B", "A"], "mentions": 3}`; call `topics._merge_events([first, second])`; assert one result, key stays `"soccer/eng.1:77"`, news is `["A", "B"]`, and `mentions == 5`. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_merge_events_keeps_the_scored_story_and_its_key`: proves spec 14 and 17; copy the two stories from the previous test, give only the second `"score": {"home": 1, "away": 0}`, call `topics._merge_events(...)`, and assert one result whose `key == "soccer/esp.1:77"` and whose score is retained. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_merge_events_does_not_merge_different_sports`: proves spec 18; use `soccer/eng.1:77` and `basketball/eng.1:77` paths and keys; assert `len(topics._merge_events([soccer, basketball])) == 2`. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_gather_calls_merge_events`: proves `gather` uses the merge seam; use `monkeypatch.setattr(topics, "_merge_events", fake_merge)` where `fake_merge` records its argument and returns it unchanged; call `topics.gather(dt.date(2026, 1, 15), fetch=fake_fetch)`; assert the recorder received at least one story list. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_done_stories_adds_the_event_key_for_a_match_marker`: proves spec 19; call `topics.done_stories("<!-- bounce-back-story soccer/eng.1:77 2026-01-15 -->", episodes=tmp_path)`; assert the result is exactly `{"soccer/eng.1:77", "event:77"}`. `tmp_path` is the empty episodes folder and needs no manual cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_done_stories_does_not_add_an_event_key_for_team_news`: proves spec 20; call `topics.done_stories("<!-- bounce-back-story soccer/eng.1:team:360 2026-01-15 -->", episodes=tmp_path)`; assert `"soccer/eng.1:team:360"` is present and `"event:360"` is absent. `tmp_path` cleanup is automatic.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_is_done_accepts_the_event_key_of_a_merged_story`: proves spec 27; use `story = {"key": "soccer/eng.1:77"}`; assert `topics.is_done(story, {"soccer/eng.1:77"})` and `topics.is_done(story, {"event:77"})` are both `True`. No cleanup.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Seven-day news memory and dated markers
<!-- phase: 3 -->
<!-- targets: shows/sports-daily/tools/topics.py, shows/sports-daily/tools/episode.py, shows/sports-daily/tests/test_flow.py, shows/sports-daily/README.md -->
<!-- frozen: shows/sports-daily/tools/story.py, shows/sports-daily/tools/write.py, shows/sports-daily/tools/book.py, .github/workflows/bounce-back.yml -->

**Goal:** Team, athlete and news stories are forgotten after seven days unless their marker is undated, while match stories stay done and the pull-request marker carries the topic date.

**Changes:**
- `shows/sports-daily/tools/topics.py`: change the signature exactly to `def done_stories(text: str, episodes: Path = EPISODES, *, today: dt.date | None = None) -> set[str]:`. Keep the existing sources of marker text. Parse each marker as key plus optional ISO date using a regex equivalent to `rf"<!--\s*{re.escape(DONE)}\s+(\S+)(?:\s+(\d{{4}}-\d{{2}}-\d{{2}}))?\s*-->"`; convert a present date with `dt.date.fromisoformat`. For each key with `_event_id({"key": key})` not `None`, add the key and `f"event:{event_id}"` regardless of date. For `:team:`, `:athlete:` and `:news:` keys, add the key unless `today is not None` and the marker has a date and `(today - marker_date).days > 7`; undated markers and calls with `today=None` always add the key. Empty text with an empty `episodes` folder returns `set()`.
- `shows/sports-daily/tools/topics.py`: add `def _find_done(day: dt.date, text: str, episodes: Path = EPISODES) -> set[str]` returning `done_stories(text, episodes, today=day)`. In `topics.main`’s existing `find` branch, replace the existing `done_stories(...)` call with `_find_done(day, text)`, using the same `day` value already passed to `gather`/`markdown`.
- `shows/sports-daily/tools/episode.py`: in `make`, add `"date": topic.get("date")` to the returned `made` dict. In `report`, replace the final marker line with:
  ```python
  marker = f"{topics.DONE} {made['story']}"
  if made.get("date"):
      marker += f" {made['date']}"
  pr += [..., f"<!-- {marker} -->", ""]
  ```
- `shows/sports-daily/README.md`: update the made-story wording so it says `:team:`, `:athlete:` and `:news:` stories are left out for seven days after their dated marker, undated markers count as done, and match stories remain done.
- `shows/sports-daily/tests/test_flow.py`: append tests below; do not alter or delete existing test functions. Add `from pathlib import Path` if absent.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_done_stories_keeps_news_for_seven_days_and_undated_markers`: proves spec 23–25; parametrize `key` over `"soccer/eng.1:team:360"`, `"soccer/eng.1:athlete:42"` and `"soccer/eng.1:news:7"`; with `today = dt.date(2026, 1, 15)`, assert the key is present for a marker dated `2026-01-08`, for an undated marker, and for a marker dated `2026-01-01` when `today` is omitted. Use `episodes=tmp_path` for every call; no manual cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_is_done_forgets_a_team_story_after_seven_days`: proves spec 22; use `story = {"key": "soccer/eng.1:team:360"}` and `today = dt.date(2026, 1, 15)`; assert `not topics.is_done(story, topics.done_stories("<!-- bounce-back-story soccer/eng.1:team:360 2026-01-01 -->", episodes=tmp_path, today=today))` and `topics.is_done(story, topics.done_stories("<!-- bounce-back-story soccer/eng.1:team:360 2026-01-13 -->", episodes=tmp_path, today=today))`. `tmp_path` cleanup is automatic.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_done_stories_keeps_an_old_match_marker_and_its_event_key`: proves spec 21; call `topics.done_stories("<!-- bounce-back-story soccer/eng.1:77 2026-01-01 -->", episodes=tmp_path, today=dt.date(2026, 1, 15))`; assert both `"soccer/eng.1:77"` and `"event:77"` are present. `tmp_path` cleanup is automatic.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_done_stories_on_empty_text_is_empty`: proves spec 26; assert `topics.done_stories("", episodes=tmp_path) == set()`. `tmp_path` cleanup is automatic.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_make_keeps_the_topics_date`: proves spec 28; create `facts = tmp_path / "facts.json"` with `facts.write_text("{}", encoding="utf-8")`; `monkeypatch.setattr(episode.writer, "write", lambda folder, topic, lang, english=None: 0)`; call `episode.make({"episode": "2026-01-15", "key": "soccer/eng.1:team:360", "date": "2026-01-15", "language": "en"}, facts, tmp_path)`; assert `made["date"] == "2026-01-15"`. `tmp_path` and monkeypatch clean up automatically.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_the_report_marker_carries_a_date`: proves spec 29; use the existing `made_by(story)` helper, set `made["story"] = "soccer/eng.1:team:360"` and `made["date"] = "2026-01-15"`, call `episode.report(made)`, unpack `(_, pr, _)`, and assert `"<!-- bounce-back-story soccer/eng.1:team:360 2026-01-15 -->" in pr`. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_the_report_marker_omits_a_missing_date`: proves spec 30; use `made_by(story)`, set `made["story"] = "soccer/eng.1:team:360"` and `made["date"] = None`, call `episode.report(made)`, and assert `"<!-- bounce-back-story soccer/eng.1:team:360 -->" in pr` and `"soccer/eng.1:team:360  -->" not in pr`. No cleanup.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_find_checks_done_stories_with_its_day`: proves spec 31; monkeypatch `topics.done_stories` with a fake accepting `(text, episodes=topics.EPISODES, *, today=None)` that records `today` and returns `set()`; call `topics._find_done(dt.date(2026, 1, 15), "", tmp_path)`; assert the recorded `today` is `dt.date(2026, 1, 15)`. Monkeypatch and `tmp_path` clean up automatically.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_readme_says_news_is_left_out_for_seven_days`: proves spec 33; read `Path("shows/sports-daily/README.md").read_text(encoding="utf-8")`; assert it contains `":team:"`, `":athlete:"`, `":news:"`, `"seven days"` case-insensitively, `"undated"` case-insensitively, and `"match"` case-insensitively. No cleanup.
- [ ] No extra CLI, HTTP or MCP check is needed beyond the `_find_done` seam check; the daily find path uses that helper directly.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The sports-phrase regex could be too broad and remove a real sensitive term, or too narrow and leave an ordinary phrase. Phase 1’s parametrized phrase list and the `"arrest at the death"` test catch both directions.
- `story.report` or `story.match` could mishandle a missing `article` or missing `headline`. Phase 1’s empty-article and missing-headline tests catch that.
- `gather` could blank an ordinary recap. Phase 1’s unchanged-recap test catches that.
- Event merging could merge different sports or team-news stories. Phase 2’s different-sport test and the `_event_id` regex restricted to `<league>:<digits>` catch that.
- Merging could duplicate headlines, lose the scored story, or keep the wrong key. Phase 2’s news, score and key assertions catch that.
- Adding `event:<id>` for a team/athlete/news key would make unrelated stories done. Phase 2’s team-marker test catches that.
- Seven-day filtering could use `>= 7` instead of `> 7`, forgetting exactly seven-day-old stories, or filter when `today` is omitted. Phase 3’s exact-seven-day and no-`today` tests catch both.
- The pull-request marker could include an empty date or leave a trailing space. Phase 3’s exact marker assertions catch that.
- The find path could call `done_stories` without its day. Phase 3’s `_find_done` recorder test catches that the helper forwards `today`.

## Open questions
None.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/003-bounce-back-fixes-piece-3-the/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/003-bounce-back-fixes-piece-3-the`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

