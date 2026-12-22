# Build log

## Phase 1: Coerce text and bound the tool

Status: built. Files: `shows/sports-daily/tools/write.py`, `shows/sports-daily/tools/episode.py`, `shows/sports-daily/tests/test_flow.py`.

`write.clean` now turns the title, the logline, the end card's lines and the team names on score cards into text, so a null or a number no longer raises later. `episode.tool` gives each video step 600 seconds.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 78 passed.
- The new tests on the old code: 4 failed (logline, title, end card and names, timeout); the other 2 guard behaviour that was already right.

Deviations: none.
