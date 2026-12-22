# Build log

## Phase 1: Timing and number helpers

**Status:** built. **Files:** `shows/tech-daily/safemode/timing.py`, `shows/tech-daily/safemode/numbers.py`, `shows/tech-daily/tests/test_safe_mode_numbers.py`.

`timing.py` works out how long a set runs and copies the recorded lengths in when there are any. `numbers.py` reads the numbers in a text, in figures or words, and lists those the facts don't have.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_numbers.py -v`: 25 passed. `ruff check shows`: clean.

**Deviations:**
- `timeline` gives each segment's position and name, and the line itself, where the plan gives bare positions. The design asks for the same function as the other show's, and pieces 3 and 4 draw and voice the line. The keys and the start times are as planned.
- `invented` frees only 0, 1, 2 and 3. The plan's `value > 3` would also let an invented 2.5 pass.
- `invented` doesn't report the 4 of "4K" when 4,000 is known. A 4 elsewhere in the text is still reported.
- `apply_timing` stops with a `ValueError` when the recording has a different number of lines from the script, instead of putting a length on the wrong line.
