<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-5@932303a -->
# Intent: Bounce Back piece 5 — voice, pinned downloads and linters

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Bounce Back listeners hear the voice read sports abbreviations such as UFC and VAR as ordinary words, so the show sounds wrong and the team has to catch and correct it before publishing. The voice model download also trusts whatever file is already on disk or arrives from the network, so a corrupt model can break an episode or pass unnoticed. The daily workflow’s actions float on tags and lint problems are found late, leaving the show exposed to supply-chain drift and avoidable review noise.

## Outcome
Bounce Back’s voice reads the approved abbreviations as letters in English and in Latin text inside Mandarin, its voice model files are verified, and the repository’s Python and workflow changes are checked by ruff and actionlint before merge. The work is centred on `shows/sports-daily/tools/voice.py`, a small correction in `shows/sports-daily/tools/topics.py`, `bounce-back.yml`, a top-level ruff configuration, and a new lint workflow.

## Done when
- The voice reads every abbreviation in the approved list as separate letters, with A as “eigh” when it appears as a whole capitalised word, in English and in Latin runs inside Mandarin; NBA, NFL, PSG, FIFA and UEFA stay unchanged.
- Voice model files are checked against the approved SHA-256 hashes whether they are already present or newly downloaded; a bad existing file is downloaded again, and a bad download is deleted with the run stopping and naming that file.
- Every `uses: actions/` line in `bounce-back.yml` and the new lint workflow is pinned to a full 40-character commit with its tag in a comment, including the approved checkout, setup-python, cache and upload-artifact pins.
- A top-level ruff config applies the approved select and ignore rules, the existing `topics.markdown` f-string problem is corrected, and `ruff check shows` reports no findings.
- The new lint workflow runs on pull requests and pushes to main with read-only contents, pinned actions, pinned ruff 0.17.8, and SHA-verified actionlint 1.7.7 with shellcheck and pyflakes disabled; tests cover the abbreviation spelling, the good, bad and bad-existing model downloads, and the 40-character action pins in both workflows.
- The existing tests still pass.

## Not in scope
New sports or sources, new voices, changes to the video format, and changes to Max or the stage look. New runtime dependencies, including any change to `requirements.txt`. Changes to `vdlc-book.yml`, `sdlc.yml`, `sdlc-phase.yml`, `dependabot-monitor.yml`, or anything under `shows/sports-daily/episodes/`.

## Open questions
- “Both workflows” is assumed to mean `bounce-back.yml` and the new lint workflow, since those are the only workflows this piece changes; the other workflows and every episode folder stay untouched.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/bounce-back-fixes.md#rules-for-every-piece`
- `docs/bounce-back-fixes.md#facts-the-plan-must-not-guess`
- `docs/bounce-back-fixes.md#done`
- `docs/bounce-back-fixes.md#piece-5`

