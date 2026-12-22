<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-3@b59ca50 -->
## Summary
This change makes match-report filtering ignore ordinary sports wording, merges duplicate stories for the same sport and event across feeds, and lets non-match stories be offered again after seven days. It applies to the daily topics, facts and episode flow in `topics.py`, `story.py` and `episode.py`, while keeping existing tests passing.

## Behaviour
1. Given a text made only of an ordinary sports phrase from the approved list (`sudden death`; `death over`/`death overs`; `at the death`; `on`/`off`/`down`/`across` with optional `the` before `court`; `home`/`full`/`half`/`centre court`; `court one` or `court` followed by a number; `shooting guard`/`from`/`percentage`/`night`/`slump`/`streak` or `shooting` followed by a number; `three-point`/`free-throw`/`field-goal`/`outside`/`poor`/`hot`/`cold`/`jump shooting`; `charged down`/`forward`/`upfield`/`toward`/`towards`), when `topics.sensitive(text)` is called, then it returns `False`.
2. Given an empty string, when `topics.sensitive("")` is called, then it returns `False`.
3. Given the text `shooting 31 percent from the field`, when `topics.sensitive` is called, then it returns `False`.
4. Given a text containing a sensitive term together with an ordinary sports phrase, such as `arrest at the death`, when `topics.sensitive` is called, then it returns `True`.
5. Given a summary whose article story has one paragraph about an arrest and another paragraph containing `shooting 31 percent from the field`, when `story.report(summary)` is called, then the returned list contains the shooting paragraph and does not contain the arrest paragraph.
6. Given a summary with no article or an empty article story, when `story.report(summary)` is called, then it returns an empty list.
7. Given a summary whose article headline is sensitive, such as `Arrest after the match`, when `story.match(summary, league, event)` is called, then the returned game has `recap_title` equal to the empty string.
8. Given a summary whose article headline is `At the death`, when `story.match(summary, league, event)` is called, then the returned game has `recap_title` equal to `At the death`.
9. Given a summary with no article or no article headline, when `story.match(summary, league, event)` is called, then the returned game has `recap_title` equal to the empty string.
10. Given a scoreboard story whose `recap` is sensitive, when `topics.gather` returns it, then that story's `recap` is the same empty value used when the feed has no recap.
11. Given a scoreboard story whose `recap_title` is sensitive, when `topics.gather` returns it, then that story's `recap_title` is the same empty value used when the feed has no recap title.
12. Given a scoreboard story whose `recap` and `recap_title` contain no sensitive term, when `topics.gather` returns it, then `recap` and `recap_title` are unchanged.
13. Given two gathered stories whose `path` values have the same text before `/` and whose event id is `77`, when `topics.gather` returns, then exactly one story for event `77` remains.
14. Given those two event-`77` stories and exactly one has a score, when `topics.gather` returns, then the remaining story is based on the scored story; given neither has a score, then it is based on the first story.
15. Given those two event-`77` stories have news headlines `A`, `B` and `A`, when `topics.gather` returns, then the remaining story's news contains each of `A` and `B` once.
16. Given those two event-`77` stories have `mentions` values `2` and `3`, when `topics.gather` returns, then the remaining story has `mentions` equal to `5`.
17. Given those two event-`77` stories have different league keys and the second story is retained because it has the score, when `topics.gather` returns, then the remaining story's `key` is the second story's key.
18. Given two stories have event id `77` but different sport text before `/` in `path`, when `topics.gather` returns, then both stories remain.
19. Given done text contains `<!-- bounce-back-story soccer/eng.1:77 2026-01-15 -->`, when `topics.done_stories` is called, then the returned set contains both `soccer/eng.1:77` and `event:77`.
20. Given done text contains a marker for `soccer/eng.1:team:360`, when `topics.done_stories` is called, then the returned set contains `soccer/eng.1:team:360` and does not contain `event:360`.
21. Given a match marker dated more than seven days before `today`, when `topics.done_stories` is called with that `today`, then the returned set still contains the match key and its `event:<id>` key.
22. Given a team-news story with key `soccer/eng.1:team:360` and `today` is `2026-01-15`, when `topics.is_done` is called with the done set from a marker dated `2026-01-01`, then it returns `False`; when the marker is dated `2026-01-13`, then it returns `True`.
23. Given a marker for a `:team:`, `:athlete:` or `:news:` key dated exactly seven days before `today`, when `topics.done_stories` is called, then the key remains in the returned set.
24. Given a marker for a `:team:`, `:athlete:` or `:news:` key with no date, when `topics.done_stories` is called with a `today`, then the key remains in the returned set.
25. Given a marker for a `:team:`, `:athlete:` or `:news:` key dated more than seven days before `today`, when `topics.done_stories` is called without `today`, then the key remains in the returned set.
26. Given empty done text, when `topics.done_stories` is called, then it returns an empty set.
27. Given a merged story with key `soccer/eng.1:77`, when `topics.is_done` is called with a done set containing its key or `event:77`, then it returns `True`.
28. Given a topic whose `date` is `2026-01-15`, when `episode.make` returns `made`, then `made["date"]` is `2026-01-15`.
29. Given `made` with story key `soccer/eng.1:team:360` and date `2026-01-15`, when `episode.report` is called, then the returned pull-request text contains `<!-- bounce-back-story soccer/eng.1:team:360 2026-01-15 -->`.
30. Given `made` with story key `soccer/eng.1:team:360` and no date, when `episode.report` is called, then the returned pull-request text contains `<!-- bounce-back-story soccer/eng.1:team:360 -->` and no date before `-->`.
31. Given the daily find runs for `2026-01-15`, when it checks done stories, then it uses `2026-01-15` as `today`, so a team marker dated `2026-01-01` is not done and one dated `2026-01-13` is done.
32. Given the existing test suite, when it is run offline with no secrets or manual steps, then every pre-existing test still passes.
33. Given `shows/sports-daily/README.md` describes a made story as never suggested again, when the change is complete, then the README states that `:team:`, `:athlete:` and `:news:` stories are left out for seven days after their dated marker, undated markers count as done, and match stories remain done.

## Interfaces
In `shows/sports-daily/tools/topics.py`:
```python
def sensitive(text: str) -> bool
def done_stories(text: str, episodes: Path = EPISODES, *, today: dt.date | None = None) -> set[str]
```

Existing signatures whose behaviour changes, with no signature change:
```python
# shows/sports-daily/tools/topics.py
def gather(today: dt.date, fetch=get_json, hours: int = 48) -> list[dict]
def is_done(story: dict, done: set[str]) -> bool

# shows/sports-daily/tools/story.py
def report(summary: dict) -> list[str]
def match(summary: dict, league: str, event: str) -> dict

# shows/sports-daily/tools/episode.py
def make(topic: dict, facts: Path, root: Path) -> dict
def report(made: dict) -> tuple[str, str, str]
```

`episode.make` returns `made` with `"date": topic.get("date")`. `episode.report` writes the `<!-- bounce-back-story KEY DATE -->` marker in its pull-request text, omitting the date portion when `made` has no date. The existing daily `find` path passes its day as `today=` to `done_stories`.

## Out of scope
- New sensitive terms beyond the ordinary sports phrases listed above, or changes to the existing `topics.SENSITIVE` pattern itself.
- New sports, sources, voices, video format, or changes to Max and the stage.
- Changes to `facts.json`, `script.json` or topic JSON formats, or anything under `shows/sports-daily/episodes/`, except the dated `bounce-back-story` marker written in the pull-request text.
- Changes to `.github/workflows/vdlc-book.yml`, `sdlc.yml`, `sdlc-phase.yml`, `dependabot-monitor.yml`, or the daily workflow.
- New runtime dependencies or changes to `requirements.txt`.
- Rework of pieces 1 and 2, or weakening/deleting existing tests.

## Open questions
None.
