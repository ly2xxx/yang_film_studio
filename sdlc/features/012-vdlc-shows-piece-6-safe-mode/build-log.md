# Build log

## Phase 1: The call

Status: built. Files changed: `.github/workflows/safe-mode.yml`, `.github/workflows/safe-mode-tests.yml`; in `shows/tech-daily/`: `install.sh`, `tests/conftest.py`, `tests/test_safe_mode_daily.py`.

Safe Mode's workflow is now a call to the shows' engine at one commit, with the show's own hour, form and rules on who may pick. `install.sh` gets the engine at that same commit for the tests.

**Checks**

- `python -m pytest shows/tech-daily/tests/test_safe_mode_daily.py -v`: 9 passed
- `sdlc_stage.py verify --phase 1`: exit 0

**Deviations and notes**

- The first plan came from a design with short paths; the design was made exact and the plan written again, before anything was built.
- `install.sh` fetches one commit instead of cloning the engine with its history, and fails when the workflow names none. It is tested as it is: the engine it installed must be the one the workflow names. The plan has stand-ins for `git` and the installer.
- The tests workflow installs what this show needs with `pip`, as before, and not Bounce Back's packages.
- Without the engine, `conftest.py` stops at once and says what to run. The plan lets the tests start and fail one by one.
- The tests compare who may pick, the hour, the permissions and concurrency with their words, not with a tag, which a pull request's checkout doesn't have. They also check that every value and secret is one the engine declares, and that a changed comment starts nothing.
- The README's part of the old test file comes back in phase 3, with the README.
