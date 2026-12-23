# Build log

## Phase 1: The call

Status: built. Files changed: `.github/workflows/safe-mode.yml`, `.github/workflows/safe-mode-tests.yml`; in `shows/tech-daily/`: `install.sh`, `tests/conftest.py`, `tests/test_safe_mode_daily.py`.

Safe Mode's workflow is now a call to the shows' engine at one commit, with the show's own hour, form and rules on who may pick. `install.sh` gets the engine at that same commit for the tests.

**Checks**

- `python -m pytest shows/tech-daily/tests/test_safe_mode_daily.py -v`: 9 passed
- `sdlc_stage.py verify --phase 1`: exit 0

**Deviations and notes**

- The first plan came from a design with short paths; the design was made exact and the plan written again, before anything was built.
- After the review: `install.sh` says so when the workflow doesn't name the engine's full commit, and finds it with `sed`, because a Mac's `grep` can't.
- `install.sh` fetches one commit instead of cloning the engine with its history, and fails when the workflow names none. It is tested as it is: the engine it installed must be the one the workflow names. The plan has stand-ins for `git` and the installer.
- The tests workflow installs what this show needs with `pip`, as before, and not Bounce Back's packages.
- Without the engine, `conftest.py` stops at once and says what to run. The plan lets the tests start and fail one by one.
- The tests compare who may pick, the hour, the permissions and concurrency with their words, not with a tag, which a pull request's checkout doesn't have. They also check that every value and secret is one the engine declares, and that a changed comment starts nothing.
- The README's part of the old test file comes back in phase 3, with the README.

## Phase 2: The news and the words

Status: built. Files changed: in `shows/tech-daily/`: `show.toml`, `sources.py`, `prompts.py`, `checks.py`, `tests/test_safe_mode_sources.py`, `tests/test_safe_mode_script.py`.

The show's settings, its news, its two prompts and its rules for a script, in the files the engine reads. The old tests of these came along, and run the engine with the real show.

**Checks**

- `python -m pytest shows/tech-daily/tests/test_safe_mode_sources.py shows/tech-daily/tests/test_safe_mode_script.py -v`: 102 passed
- `sdlc_stage.py verify --phase 2`: exit 0

**Deviations and notes**

- The names in `show.toml` are the engine's, from its README: `prefix`, `languages`, `[voices]`, and in `[aloud]` and `[book.en]` the words themselves, as the design says. The plan has other names, and the names of Python constants.
- A story's and an item's fields are the engine's: `items` with keys, `text` as paragraphs and `date`. The plan guessed `ai`, `when` and `left`. What has left the feeds is said on the run's page.
- The issue's opening is `prompts.INTRO`, the name the engine reads. Prompts are tested by their rules and what goes into them, and compared word for word by hand, so no test keeps a second copy.
- The tests have other names than in the plan and prove the same behaviours.
- Compared by hand with the old code, on 55 items from tonight's feeds: 300 topics issues, both prompts, fact sheets and markers are the same, and 3,000 good and bad scripts get the same verdict. All 116 English lines of the committed episodes, of both shows, are read out in the same words.
- Meant to differ: a list made without the model stops at 8 stories and says it was made without the model; `Norbert` and words shouted in capitals are no longer among the names to read; scripts say `"lang": "en"`.

## Phase 3: The stage, and the old code goes

Status: built. Files changed: in `shows/tech-daily/`: `stage.py`, `look.py`, `README.md`, `tests/test_safe_mode_stage.py`, `tests/test_safe_mode_show.py`; `docs/safe-mode.md`. Deleted: `safemode/`, `requirements.in`, `requirements.txt` and nine test files.

The server room and Norbert in the files the engine reads, a test of the whole folder with the pilot and its script book, and a README for the show as it runs now. The old code is gone.

**Checks**

- `python -m pytest shows/tech-daily/tests -v`: 173 passed
- `sdlc_stage.py verify --phase 3`: exit 0

**Deviations and notes**

- `docs/safe-mode.md` also says where the show is described now.
- The README's commands are the engine's and work from the repository's top folder; `install.sh` is shown with `pip`.
- Compared by hand with the old code: 1,027 frames spread over all three episodes, the stills and the host sheet are the same, pixel for pixel, and so are both committed PDFs, 10 pages each. In `script.md` only the end card differs: it is one line.
- Rehearsed by hand: the engine's whole workflow with this folder, its real scripts, `git` and `jq`, and stand-ins for GitHub, the model, the voice and `ffmpeg`. An evening, an evening whose first story and voice fail, a pick with a note, a run by hand whose script fails, and an evening without news did what they should; a stranger's pick, another comment and a pick on another issue started nothing.
- The tests of the voice, the numbers, the mail, the book and the report are the engine's now, so they went with the old code.
