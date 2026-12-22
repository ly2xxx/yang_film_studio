# Build log

## Phase 1: Follow-up fixes

**Status:** done

**Files:** `feeds.py`, `topics.py`, `write.py` and `__main__.py` in `shows/tech-daily/safemode/`; `test_safe_mode_feeds.py`, `test_safe_mode_topics.py`, `test_safe_mode_cli.py` and `test_safe_mode_write.py` in `shows/tech-daily/tests/`

"kills" is unsafe only near a figure, a number word or people. One odd news item no longer loses its whole feed. A missing file gives a message and 2 in every command. The issue says when the list was made without the model, a mistake in a prompt is no longer blamed on the model, and a story that can't be marked as made is reported.

**Checks:** the phase's Verify block: all passed. `ruff check shows`: clean. Faults put on purpose into copies of these files were each caught.

**Deviations**

- The rule for "kills" is one more entry in `UNSAFE`, not a second function, so one search still decides. It does not look past the title into the next paragraph.
- `__main__.py` imports what needs Pillow, NumPy and reportlab only in the commands that use it. The evening's list and the answer to a wrong `/pick` then need no installed package. A test proves it.
- The error message is `error: <file>: No such file or directory`, without Python's `[Errno 2]`.
- The prompt stays where it is in `topics.suggest`, just above the `try`, instead of in a function of its own.
