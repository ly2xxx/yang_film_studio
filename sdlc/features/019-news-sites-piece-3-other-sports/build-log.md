## Phase 1: Feed site type and validation

Status: done. Files: `shows/sports-daily/sites.py`, `shows/sports-daily/tests/test_bounce_back_sites.py`.

`sources.json` may hold sites of the type `feed` beside ESPN. A wrong one is refused with every problem in it, and ESPN may be paused but not taken out. The file itself didn't change.

**Checks**

- `python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py -v`: passed.
- `ruff check shows`: no findings.
- `sdlc_stage.py verify --phase 1`: passed.

**Deviations and notes**

- `Site` is now the name for both kinds, `Espn | Feed`, and ESPN's dataclass is `Espn`: `load` returns `Site`s, as before.
- The sentences keep the form that `sites.py` has since piece 2, where the plan has others: `has a bad type: it must be espn or feed`, `has a bad key: espn belongs to ESPN`, and `The file has no site of the type espn: pause it with "active": false instead`, which also says what to do.
- `skip_sections` and `skip_lines` are tuples in small letters, as in Safe Mode, because the dataclass is frozen.
- Not in the plan: a feed can't have the name of one of ESPN's leagues, because a story's league is found by its name.
- Some of the plan's tests are cases of one test, and a few names differ, in every phase. Each case that the plan names is tested.
