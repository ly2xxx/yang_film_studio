# Build log

## Phase 1: Feed reader and LLM client

Status: done. Files: `shows/tech-daily/requirements.in`, `requirements.txt`, `safemode/__init__.py`, `safemode/llm.py`, `safemode/feeds.py`, `tests/test_safe_mode_feeds.py`.

`feeds.read` returns the safe items of the last 48 hours from the three feeds, and one feed failing is reported while the others go on. The model client is the sports show's, with `SAFE_MODE_MODEL`.

Commands:
- `python -m pytest shows/tech-daily/tests/test_safe_mode_feeds.py -v`: 26 passed
- `ruff check shows`: all checks passed
- By hand on the live feeds of 2026-12-22: 52 items kept, 8 dropped by `UNSAFE`

Deviations:
- `UNSAFE_TERMS` differs from the plan's list, which its open questions allow. Left out because they are everyday technology words: "trial" (free trial), "court" (company lawsuits), "president" (of a company), "poll" and "minor" (a minor update). Added because the rules name the subject and the list missed it: "killed", "shooting", "indicted", "abuse", "assault", "trafficking", "Trump", "White House", "senator", "kids" and their forms.
- An item with no title, link or readable date is left out instead of failing its whole feed.

The first Phase check failed because the pipeline did not install Ruff. Pull request 69 added it on `main`, and `main` was merged into the feature branch.

After the review of pull request 74: a broken Hacker News entry is left out alone, and `UNSAFE_TERMS` also has "Supreme Court", "on trial", "US president", "presidential", "lawmakers", "underage" and "a minor" (not "a minor update"). 34 tests pass.

## Phase 2: Topics, fallback, markers and issue body

Status: done. Files: `shows/tech-daily/safemode/topics.py`, `tests/test_safe_mode_topics.py`.

`suggest` groups the items into at most eight stories with the model and keeps only those that hold up; without the model each Ars Technica item with 90 words is a story. `markdown` writes the issue with its data on the last line, and `read_topics` and `parse_pick` read it back.

Commands:
- `python -m pytest shows/tech-daily/tests/test_safe_mode_topics.py -v`: 19 passed
- `ruff check shows`: all checks passed

Deviations:
- "--" inside the data is written as an escape. A title with "-->" would otherwise end the hidden comment and break the pick.
- When the model answers but no story holds up, the fallback is used, as when it does not answer. The design wants a list every evening.
- At most six items a story, as the design says; the plan only asked the model for it.

After the review of pull request 74: damaged topics data raises `ValueError`, so `pick` prints an error instead of a traceback.

## Phase 3: CLI `find` and `pick`

Status: done. Files: `shows/tech-daily/safemode/__main__.py`, `tests/test_safe_mode_cli.py`.

`python -m safemode find` writes `out/topics.md` from the three feeds without the stories in `out/done.txt`, and `pick` writes the chosen story and its episode name.

Commands:
- `python -m pytest shows/tech-daily/tests/test_safe_mode_cli.py -v`: 10 passed
- `ruff check shows`: all checks passed
- By hand on the live feeds of 2026-12-22, without a model key: 6 stories from 52 items, and `pick` of the first. The model's own choice can't be tried here.

Deviations: none.
