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
