# Build log

Before phase 1, main was merged into the feature branch: it holds a separate fix to `write.py` (pull request 42) that this piece does not touch.

## Phase 1: Sports-word filtering and recap titles

Status: built. Files: `shows/sports-daily/tools/topics.py`, `shows/sports-daily/tools/story.py`, `shows/sports-daily/tests/test_flow.py`.

`topics.sensitive(text)` ignores ordinary sports phrases and still sees the real thing. Match reports, their titles and the scoreboard's recaps now go through it.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 185 passed.

Deviations:
- A gathered story has no `recap` or `recap_title`; they become its `summary` and `title`. `gather` blanks them on the game just before, so the title falls back to the two teams, as it does when the feed has none. The two `gather` tests check `title` and `summary`.
- `board()` in the tests is a scoreboard, not a match summary, so the `match` tests use a small helper that wraps it as one.
- The phrase list also takes "center court", "3-point shooting" and hyphens ("sudden-death").

## Phase 2: One story per match and event done keys

Status: built. Files: `shows/sports-daily/tools/topics.py`, `shows/sports-daily/tests/test_flow.py`.

A match that several leagues' feeds carry is one story, with the score and all the news. Once it is made, it is done whichever feed it comes from next.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 192 passed.

Deviations:
- `mentions` counts per team ({"359": 2}), so merging adds the counts team by team. News items are objects, joined by headline.
- `gather` keeps its stories by key, so the merge takes and gives back a list around that. The plan's test that `gather` calls the merge was replaced by one that runs `gather` on two feeds and finds one story.
- The marker's optional date is already accepted here, because this phase's own tests use dated markers.

## Phase 3: Seven-day news memory and dated markers

Status: built. Files: `shows/sports-daily/tools/topics.py`, `shows/sports-daily/tools/episode.py`, `shows/sports-daily/README.md`, `shows/sports-daily/tests/test_flow.py`.

The marker in an episode's pull request now carries the day, and news about a club or a player is left out for seven days instead of for ever. A match stays done.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 203 passed.
- `verify --full`: the whole suite and all three phases passed.
- `gather` on the real feeds for 2026-12-22: 26 stories, 14 of them matches, none twice, a Premier League match first.

Deviations:
- The plan's helper `_find_done` was not needed: `main` passes its day straight to `done_stories`. The test runs `find` itself with a marker 14 and 2 days old, which proves more than a recorder on the helper.
- The two marker tests and the `make` date test are one test with and without a date, which also reads the marker back.
- The pull request's own text said "the story is not suggested again"; it now says a match is not, and news not for 7 days.
- A marker with an impossible date counts as undated.
