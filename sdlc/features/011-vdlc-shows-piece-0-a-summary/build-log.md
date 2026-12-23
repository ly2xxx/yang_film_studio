# Build log

## Phase 1: Topics summary and corrected comment

Status: built. Files changed: `.github/workflows/bounce-back.yml`, `.github/workflows/safe-mode.yml`, `shows/sports-daily/tests/test_flow.py`, `shows/tech-daily/tests/test_safe_mode_daily.py`.

Both `Open the topics issue` steps write the issue's link, a blank line and `out/topics.md` to the run's summary. The comment at the top of `bounce-back.yml` says each version gets a book and a video, and where the Chinese voice is set.

Verify: `python -m pytest shows/sports-daily/tests/test_flow.py shows/tech-daily/tests/test_safe_mode_daily.py -v` → 363 passed, exit 0.

Deviations:

- The step keeps its own way of opening the issue, `gh api` with the number, so the link is made from the number. The plan assumed `gh issue create` and an `ISSUE_URL`.
- A second line of the same comment, "Kokoro voices the English one", was out of date for the same reason and is corrected too.
- One helper, `run_step`, runs a step's script with a stand-in `gh`. The later phases use it in place of the plan's `run_show`.

## Phase 2: Job names, step names, and report-only episode summary

Status: built. Files changed: `.github/workflows/bounce-back.yml`, `.github/workflows/safe-mode.yml`, `shows/sports-daily/tests/test_flow.py`, `shows/tech-daily/tests/test_safe_mode_daily.py`.

The jobs are called `1 · Find the stories` and `2 · Make the episode`, every step has a plain name, and the new step `Show what was made` writes the report to the run's summary before `Report on the issue` posts it.

Verify: `python -m pytest shows/sports-daily/tests/test_flow.py shows/tech-daily/tests/test_safe_mode_daily.py -v` → 371 passed, exit 0.

Deviations:

- The tests run the show's real report command on a committed episode with a stand-in video. The plan replaced `python` with a stand-in and wrote the report by hand, which would not notice a report that fails.

## Phase 3: Episode file table and optional download line

Status: built. Files changed: `.github/workflows/bounce-back.yml`, `.github/workflows/safe-mode.yml`, `shows/sports-daily/tests/test_flow.py`, `shows/tech-daily/tests/test_safe_mode_daily.py`.

`Show what was made` adds a table of the videos, books and scripts with their sizes, and the download link when there is one.

Verify: `python -m pytest shows/sports-daily/tests/test_flow.py shows/tech-daily/tests/test_safe_mode_daily.py -v` → 376 passed, exit 0.

Deviations:

- The table is made with `find` and `numfmt`, not the plan's Python script inside the workflow. The design's `9.1MB` is the same; a small file shows as `4.3KB`, where the plan would show `0.0MB`.
- Bounce Back reads its folders from `out/made.json`; Safe Mode uses `$FOLDER`, as its other steps do.

## Phase 4: Failure text in the summary before posting

Status: built. Files changed: `.github/workflows/bounce-back.yml`, `.github/workflows/safe-mode.yml`, `shows/sports-daily/tests/test_flow.py`, `shows/tech-daily/tests/test_safe_mode_daily.py`.

`Report a failure` writes its text to the run's summary before it posts it. In Safe Mode the check that the issue is a number comes after that.

Verify: `python -m pytest shows/sports-daily/tests/test_flow.py shows/tech-daily/tests/test_safe_mode_daily.py -v` → 377 passed, exit 0.

Deviations:

- Bounce Back kept its text in a variable; it now writes `out/failure.md`, as the plan expects, and posts that file with `gh api`.
- That step has no `out/errors.txt` in Bounce Back, so its test uses the problems in `out/made.json`.
