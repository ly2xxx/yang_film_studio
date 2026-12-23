# Build log

## Phase 1: The call

Status: built. Files changed: `.github/workflows/bounce-back.yml`, `.github/workflows/bounce-back-tests.yml`; in `shows/sports-daily/`: `install.sh`, `tests/conftest.py`, `tests/test_bounce_back_daily.py`, `tests/test_flow.py`.

Bounce Back's workflow is now a call to the shows' engine at one commit, with the show's own hour, form, languages and rules on who may pick. `install.sh` gets the engine at that same commit for the tests, and still installs the packages of the show's old tools.

**Checks**

- `python -m pytest shows/sports-daily/tests -v`: 354 passed
- `sdlc_stage.py verify --phase 1`: exit 0

**Deviations and notes**

- The plan guesses at `install.sh` and tests it with stand-ins for `git` and the installer. This one is Safe Mode's, and is tested as it is: the engine it installed must be the one the workflow names, and without a full commit it installs nothing.
- Without the engine, `conftest.py` stops at once and says what to run.
- The tests workflow installs with `pip`, as before; it has no `uv`. It never installed `ffmpeg`.
- `test_flow.py` lost its tests of the old workflow and its check of the tests' own workflow, which is in `test_bounce_back_daily.py` now. Its other tests are as they were.
