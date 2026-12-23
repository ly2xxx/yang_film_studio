<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-7@07d6ca2 -->
# Intent: Bounce Back on the shared engine

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Bounce Back and Safe Mode now do the same job in two places: of their shared functions, 22 are identical, 2 are close and about 55 do the same work in different code. The owner pays for every change twice, and a fix in one show can drift from the other. Moving Bounce Back onto the engine removes that duplicate maintenance while keeping Bounce Back's Chinese, language choice and match rules.

## Outcome
Bounce Back runs from `shows/sports-daily/` on the shared engine at the pinned commit, as Safe Mode does, in English and Chinese. Its own settings, feeds, prompts, checks, stage and look live in that folder, with no file naming the other show; what a person relies on — the 06:17 UTC hour, labels, `/pick`, branch names, story markers, episode folders, file names, the script book's look, the secrets and the variables — stays the same.

## Done when
- `.github/workflows/bounce-back.yml` is the short call at 06:17 UTC with today's form (language All/English/Chinese with All first; issue, pick, note), who may pick, concurrency, one job `show` whose `with` carries `show: shows/sports-daily` and the form's four values, each secret by name, and the engine's full commit.
- `shows/sports-daily/` holds `show.toml`, `sources.py`, `prompts.py`, `checks.py`, `stage.py`, `look.py` and `install.sh`, following Safe Mode's files of the same names; `install.sh` reads the commit from the workflow, puts the engine in `.vdlc-engine` and installs its packages, and `bounce-back-tests.yml` uses it, installs the fonts and no ffmpeg.
- The five committed episodes pass the new checks: `script.json` calls `graphic` `card`, has no `games` in a segment, and has `lang` and `end_card`; `timing.json` calls `file` `voice_file`; no other line changes.
- The intended differences hold: the script book has Safe Mode's layout with today's text and pictures; the video's sound is about -15 LUFS; a list made without the model stops at 8 stories; a Chinese set without `names` is refused.
- A hand comparison, noted in `build-log.md`, matches the old code on topics issues, prompts, fact sheets, markers, 3,000 scripts' verdicts, the spoken words of every committed line, and every twelfth frame of the five episodes; no test keeps the old code, a corpus or a fixture folder.
- The existing tests still pass.

## Not in scope
- Changes to the engine or to Safe Mode beyond the piece-7 call; Safe Mode stays in English.
- Changes to `.vdlc-films`, `vdlc-book.yml`, the films, the hours, labels, `/pick`, branch names, markers, episode folders, file names, the script book's look, the secrets or the variables, beyond what the design names.
- New stories, a new look or a new hour for either show, or keeping Bounce Back's old code, requirements files or fixtures.
- Changing the pipeline's own workflows: they already call `install.sh`.
- A test or corpus that keeps checking new output against the old code.

## Open questions
- “Who may pick” is not spelled out for Bounce Back's workflow: assume today's rule is kept unchanged.
- The design says the hand comparison is noted in `build-log.md`: assume that is this piece's feature `build-log.md`.
- “Today's words” in `prompts.py` leaves the exact wording open: assume Bounce Back's existing text moves unchanged except where the design names a change.
- The design lists three phases but the idea is one line: assume the build follows those three phases in the order given.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-shows.md#rules-for-every-piece`
- `docs/vdlc-shows.md#facts-the-plan-must-not-guess`
- `docs/vdlc-shows.md#done`
- `docs/vdlc-shows.md#piece-7`

