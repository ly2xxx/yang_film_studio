<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-6@f6bfb54 -->
# Intent: Safe Mode uses the shared engine

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The show owner and maintainers carry nearly the same show machinery twice: 22 functions are identical, 2 are close and about 55 do the same job in different code. Safe Mode still has its own `safemode/` package, dependency files and tests, so every show-level fix must be made and checked twice and the two shows can drift in feeds, prompts, checks, timing and publishing. That costs maintenance time and risks changing what viewers and reviewers see when only the shared plumbing should move.

## Outcome
Safe Mode remains in `shows/tech-daily` as a thin show that calls the shared `.vdlc-shows` engine at the fixed commit `0327e7c7109b6de179155ee6084d97dfe882e709` for the work every show needs. Its public contract is unchanged — hour, labels, `/pick`, branch names, `<!-- …-story -->` markers, episode folders, file names, script-book look, secrets and variables — the run page shows the engine’s stages, and an episode still arrives as a pull request for a person to review; missing or wrong mail settings never stop a run. The show supplies its own settings, feeds, prompts, checks, stage and look; the engine names no show, no Safe Mode file names the other show, and Safe Mode’s old `safemode/` package and requirements are gone.

## Done when
- `.github/workflows/safe-mode.yml` is the short caller from the engine’s `templates/show.yml` at commit `0327e7c7109b6de179155ee6084d97dfe882e709`: 18:17 UTC, the existing `issue`, `pick`, `note` form, the same who-may-pick and concurrency rules, one `show` job with `show: shows/tech-daily`, each secret passed only by name, and nothing a person or the model writes inside a `run:`. `shows/tech-daily/install.sh` reads that commit from the workflow, installs the engine into `.vdlc-engine` with the command it is given, and is used by `safe-mode-tests.yml`; `tests/conftest.py` puts `.vdlc-engine` on `sys.path` or says to run `install.sh`.
- `show.toml` and `sources.py`, `prompts.py`, `checks.py`, `stage.py` and `look.py` give the engine Safe Mode’s exact settings and behavior: Norbert, `safe-mode`, English, 120 to 185 seconds, `min_words` 90, voice `bm_daniel`, `[aloud]` from `SPELLED` and `SAID`, and `[book.en]` from `SOURCES`, `ORIGINAL` and `NOTES`; feeds with `read(now=None)` and warnings through `report.warning`; `items` leaving out made stories, `facts` naming what has left the feeds, `arrange` without the model using Ars Technica items with 90 words newest first and moving the first other story to the top after an AI episode, and `mark` writing `<day> ai|other <keys>`; both prompts and the issue opening word for word; the cards, `HOOK` 40, `BORROWED`, no hook in capitals and `describe`; timing from `vdlc_shows.timing` and `host_sheet`.
- Before the old code is deleted, the comparison holds: 300 topics issues, prompts, fact sheets and markers match; 3,000 good and bad scripts get the same verdict; every twelfth frame of three episodes and both committed PDFs match pixel for pixel; only the intended differences remain (the no-model list stops at 8 stories, Norbert’s name is no longer among the names to read, the end card is one line in `script.md`, and scripts say `"lang": "en"`); then `safemode/`, `requirements.in`, `requirements.txt` and the tests of code now owned by the engine are deleted, the moved functions keep their tests, and the show README and `docs/safe-mode.md` are updated.
- Two scheduled evenings of Safe Mode are watched before Piece 7 begins.
- The existing tests still pass.

## Not in scope
- Building or changing the engine itself; this piece consumes its fixed commit only.
- Piece 7 or migrating Bounce Back to the engine; Bounce Back’s language choices and show behavior are untouched.
- Changing the public contract: 06:17 and 18:17 UTC hours, labels, `/pick`, branch names, `<!-- …-story -->` markers, episode folders, file names, script-book look, secrets or variables.
- Touching `.vdlc-films`, `vdlc-book.yml`, the films, or the pipeline’s own workflows.
- Adding real-person likeness or voice, committing videos or sound files, or relaxing the facts-only and checked-number rules.
- Freezing any file named in the approved piece-6 design.

## Open questions
- The two watched evenings do not name who watches them; assumed the owner watches the scheduled runs and accepts them before Piece 7.
- The comparison says “both committed PDFs”; assumed these are the two Safe Mode episode PDFs committed with the pilot, not every PDF in the repository.
- The show README and `docs/safe-mode.md` are to be updated without a specified wording; assumed they keep the same public description and only replace instructions for the removed `safemode/` package.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-shows.md#rules-for-every-piece`
- `docs/vdlc-shows.md#facts-the-plan-must-not-guess`
- `docs/vdlc-shows.md#done`
- `docs/vdlc-shows.md#piece-6`

