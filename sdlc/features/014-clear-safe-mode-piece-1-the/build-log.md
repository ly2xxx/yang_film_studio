## Phase 1: Logline checks, prompt, pilot

Status: built. Files changed: `docs/safe-mode/pilot/script.json`; in `shows/tech-daily/`: `checks.py`, `prompts.py`, `README.md`, `episodes/2026-12-22-pilot/script.json`, `tests/test_safe_mode_script.py`.

A script's summary (`logline`) is now one sentence of news with its source. `checks.banner` reads it, and a script whose sentence is too long, has no source of the story or names Norbert is sent back with a correction. The pilot has its new sentence in both copies.

**Checks**

- `python -m pytest shows/tech-daily/tests -q`: 187 passed
- `ruff check shows`: exit 0
- `sdlc_stage.py verify --phase 1`: exit 0

**Deviations and notes**

- A source with nothing after it is sent back too, with its own message. The plan let it through, and the episode would have had no banner.
- Norbert's name is found in small letters and capitals too, as the check for other shows' phrases does.
- Both were put right after the pipeline's review: the first had the message for a missing source, and only "Norbert" was found.
- The prompt's test also reads the letters from `checks.BANNER`, so the two can't drift apart. `test_a_second_try…` got a sentence with a source, as `valid_script()` did.
- The README also says why the first episodes show "Safe Mode" there, and names the sentence in its table of files.

## Phase 2: Story band on the stage

Status: built. Files changed in `shows/tech-daily/`: `stage.py`, `tests/test_safe_mode_stage.py`.

After each hook, the news and its source now stand at the top of the screen: "The story" and the source in amber, and the sentence beside them. A script whose summary isn't made for it shows the name "Safe Mode" there, as before.

**Checks**

- `python -m pytest shows/tech-daily/tests -q`: 199 passed
- `ruff check shows`: exit 0
- `sdlc_stage.py verify --phase 2 --full`: exit 0

**Deviations and notes**

- The amber block has its own ink outline, as in the picture the owner approved. The plan drew it without one.
- The lines are placed by their middle, as in `hook_band`, so one line and two lines are both centred.
- `test_story_band_draws_cream_strip_amber_block_and_text` reads the fonts that were used from the drawing calls. The width test also measures the ink that was drawn, with a third sentence that breaks at its spaces, and one more test does so for each source.
