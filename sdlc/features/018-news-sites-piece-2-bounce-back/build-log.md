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
- After the pipeline's review: a site without a `type`, or with an unknown one, also has its missing `name` and `key` named. What else it needs depends on its type.
- The review's other points stand as built: `sites.load` is strict about addresses and paths, so that a slip is found in the pull request and not at night; a story's league is found by name, as before; two `espn` sites are refused when both are active, as the plan says. The exact key of an old story is checked in `test_bounce_back_sources.py`.

## Phase 2: Sources use SITES and league flags

Status: done. Files: `shows/sports-daily/sources.py`, `shows/sports-daily/README.md`, `shows/sports-daily/tests/test_bounce_back_sites.py`.

Bounce Back asks for the leagues of `sources.json`, in its order, and each league's flags decide what the five old constants decided. The README says how to add, move or take out a league.

**Checks**

- `python -m pytest shows/sports-daily/tests -v`: passed. The whole suite, with `sdlc_stage.py verify --phase 2 --full`: passed.
- `ruff check shows`: no findings.
- Beside the plan: the old and the new code read the same saved ESPN answers, from today. Both asked for the same 97 addresses and gave the same 22 stories, with the same keys, order and facts. ESPN's articles can't be reached from here, so for them only the addresses were compared.

**Deviations and notes**

- Instead of six small helpers there are `ESPN` (the active site), `LEAGUES` (its leagues by path) and `_league(story)`. The behaviour is the same, and the tests check it through `gather`, `arrange`, `mark` and `facts`.
- A pick from an old issue holds the league's name, not always its path, so the league of a story is found by its name, as before.
- "Which sports" was in the README already, one level lower. It was rewritten there.
