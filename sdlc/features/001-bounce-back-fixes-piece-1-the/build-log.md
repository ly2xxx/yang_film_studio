# Build log

## Phase 1: Coerce text and bound the tool

Status: built. Files: `shows/sports-daily/tools/write.py`, `shows/sports-daily/tools/episode.py`, `shows/sports-daily/tests/test_flow.py`.

`write.clean` now turns the title, the logline, the end card's lines and the team names on score cards into text, so a null or a number no longer raises later. `episode.tool` gives each video step 600 seconds.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 78 passed.
- The new tests on the old code: 4 failed (logline, title, end card and names, timeout); the other 2 guard behaviour that was already right.

Deviations: none.

## Phase 2: Split the topics close, add time limits and per-pick concurrency

Status: built. Files: `.github/workflows/bounce-back.yml`, `shows/sports-daily/tests/test_flow.py`.

Closing the older topics issues is now a step of its own that may fail without stopping the episode. Writing the sets stops after 50 minutes and is reported on the issue, the job may take 120 minutes, and every pick has its own run.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 81 passed.
- `actionlint .github/workflows/bounce-back.yml`: no findings.
- The new step run with a stand-in `gh`: it closes #23 and #21 and leaves the new #40; when GitHub refuses, it exits 1, which `continue-on-error` allows.

Deviations: the plan names `gh issue create --json number`, which `gh` does not have. The step keeps its `gh api` command, which already gives the number.
