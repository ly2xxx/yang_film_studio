## Phase 1: Logline checks, prompt, pilot

Status: built. Files changed: `docs/safe-mode/pilot/script.json`; in `shows/tech-daily/`: `checks.py`, `prompts.py`, `README.md`, `episodes/2026-12-22-pilot/script.json`, `tests/test_safe_mode_script.py`.

A script's summary (`logline`) is now one sentence of news with its source. `checks.banner` reads it, and a script whose sentence is too long, has no source of the story or names Norbert is sent back with a correction. The pilot has its new sentence in both copies.

**Checks**

- `python -m pytest shows/tech-daily/tests -q`: 187 passed
- `ruff check shows`: exit 0
- `sdlc_stage.py verify --phase 1`: exit 0

**Deviations and notes**

- A source with nothing after it is sent back too, with the message for a missing source. The plan let it through, and the episode would have had no banner.
- The prompt's test also reads the letters from `checks.BANNER`, so the two can't drift apart. `test_a_second_try…` got a sentence with a source, as `valid_script()` did.
- The README also says why the first episodes show "Safe Mode" there, and names the sentence in its table of files.
