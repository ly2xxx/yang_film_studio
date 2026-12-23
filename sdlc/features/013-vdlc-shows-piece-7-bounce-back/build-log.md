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
- After the pipeline's review: it saw only part of the diff and missed the limit for hooks, the names of a Chinese set, a big number of six Chinese characters and the story markers. The engine enforces the first three with `HOOK` and `CARDS`, and `test_bounce_back_script.py` proves them; `test_bounce_back_sources.py` proves the markers. `checks.py` now says which part is the engine's.

## Phase 3: The stage, and the old code goes

Status: built. Files changed: in `shows/sports-daily/`: `stage.py`, `look.py`, `install.sh`, `README.md`, `tests/test_bounce_back_stage.py`, `tests/test_bounce_back_show.py`. Deleted: `tools/`, `requirements.in`, `requirements.txt`.

The comedy club and Max in the files the engine reads, a test of the whole folder with both example sets and their script books, and a README for the show as it runs now. The old code is gone.

**Checks**

- `python -m pytest shows/sports-daily/tests -v`: 200 passed
- `sdlc_stage.py verify --phase 3`: exit 0

**Deviations and notes**

- What was compared with the old code is under Hand comparison, below.
- `look.py` has this show's own names (`draw_max`, not `norbert`), and the sound is mixed by the engine, not by `stage.py`: the plan guessed otherwise. How loud it is and how a book is laid out are the engine's tests; both were looked at by hand for this show, below.
- `install.sh` installs only the engine's packages now.
- The pipeline's machine had no Chinese font, so the first Phase check failed: these tests draw with the show's real fonts, where the old ones used a stand-in. The install command in `sdlc.yml` and `sdlc-phase.yml` gets the fonts now. That was changed on the default branch (pull request 147) and merged into this feature branch. One test of phase 1 pinned the old command word for word; it now asks for the engine's `install.sh` and for the three fonts.
- Rehearsed by hand: the engine's whole workflow with this folder, its real scripts, `git` and `jq`, and stand-ins for ESPN's answers, the model, the voice, `ffmpeg` and GitHub. A morning in both languages, a morning whose first story and English voice fail, a pick in Chinese with a note, a run by hand whose script fails, a morning without news, one in English only, and one whose Chinese script and English video fail did what they should. A stranger's pick, another comment and a pick on another issue started nothing.
- The first pilot, `2026-12-22`, has several stories and doesn't pass today's checks, as before. Its files are in the engine's shape, so it can still be filmed.

## Hand comparison

Done once, before the old code went, with two days of saved ESPN answers and stand-in article texts (`content.core.api.espn.com` can't be reached from where this was built). No test keeps the old code or the answers.

| Compared | Outcome |
| :-- | :-- |
| 1,200 topics issues, with the picks made from them | the same |
| Prompts, in English, in Chinese and adapted from the English set | the same, but for `card` where they said `graphic`, no `games`, and the match as a section |
| Fact sheets | the same, with the match as a section of its own. One number more counts as known: with "£117 million" in an article, a set may say 117 as well |
| Markers | the same |
| The verdict on 3,000 good and bad scripts, 2,293 of them refused | the same, but for 34 Chinese sets without `names`, which only the new checks refuse, as the design says |
| The spoken words of all 107 lines of the committed episodes | the same |
| Every twelfth frame of the five episodes (1,920), their stills, the host sheets in both languages, and 2,000 frames of 1,000 odd scripts | the same, pixel for pixel |

Both example sets, 2026-12-22-man-united in English and in Chinese, were also recorded with the real voices and filmed with the engine: 2:53 at -13.8 LUFS and 2:59 at -15.4 LUFS. The English one is 0.2 above the range of -16 to -14 that the spec gives. The design says "about -15", and the engine sets one level for every show, so it stays as it is.
