## Phase 1: Bounce Back file, loader and README rows

Status: done. Files: `shows/sports-daily/sources.json`, `shows/sports-daily/sites.py`, `shows/sports-daily/README.md`, `shows/sports-daily/tests/test_bounce_back_sites.py`.

`sources.json` holds ESPN with its two addresses and today's 17 leagues in their order. `sites.load` returns the sites, or refuses the file with every problem in it. Nothing reads the file yet.

**Checks**

- `python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py shows/sports-daily/tests/test_bounce_back_show.py -v`: passed.
- `ruff check shows`: no findings.
- `sdlc_stage.py verify --phase 1`: passed.

**Deviations and notes**

- The sentences are those of Safe Mode's `sites.py`, as the design's "Done" asks, where the plan has others: `The file has no sites field`, `The sites field is not a list`, `has a bad path: it must be a sport and a league, such as soccer/eng.1`, `has a bad type: it must be espn`.
- In the file, a league holds only the flags that differ from the defaults, so that it is easy to read. The test compares the flags of all 17 leagues.
- `leagues` is a tuple, because the dataclass is frozen.
- As the plan says, a second site of the type `espn` is refused only when both are active.
- Some of the plan's tests are cases of one test, and a few names differ. Each case that the plan names is tested.
