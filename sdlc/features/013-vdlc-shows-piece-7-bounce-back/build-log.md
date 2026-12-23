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

## Phase 2: The news and the words

Status: built. Files changed: in `shows/sports-daily/`: `show.toml`, `sources.py`, `prompts.py`, `checks.py`, `tests/test_bounce_back_sources.py`, `tests/test_bounce_back_script.py`, `script.json` and `timing.json` of the five episodes. Deleted: `tests/test_flow.py`.

The show's settings, its news, its prompts in both languages and its rules for a script, in the files the engine reads. The five episodes have the engine's names for a card and a voice file.

**Checks**

- `python -m pytest shows/sports-daily/tests -v`: 127 passed
- `sdlc_stage.py verify --phase 2`: exit 0

**Deviations and notes**

- The cases of the old test file came along where they are about this show. Those about the voice, the numbers, the mail, the book, the report and the picks are the engine's own tests now.
- What the engine calls and hands over comes from its README, as the design says, where the plan guessed. `sources.items(made)` gives the news to choose from, not the markers; `mark` gives what the marker says, not the whole comment; the engine reads settings as numbers and lists too, not only text; the refusal of a Chinese set without `names` is the engine's own check, on the script and not on the facts.
- In `checks.CARDS` a stat's `big` is 10, the width of five Chinese characters, and `problems` holds it at 8 characters, as today. The plan has 8 for both.
- `test_flow.py` goes in this phase, as the design says, and not in phase 3.
- The tests have other names than in the plan and prove the same behaviours. That the four later episodes pass and the first is refused is in phase 3's `test_bounce_back_show.py`: the engine's `check` also looks for the stage.
- The match itself is a section of the fact sheet, `The match`, so a set's score is checked against it like any other fact.
- 200 and then 240 small faults were put into the new files, one at a time. What the tests missed and could matter got a test: a score's number that isn't drawn, a line's second page of captions, the order and the limits of the day's stories, a failed score feed, the team in the news.
