<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-5@d738797 -->
# Intent: Safe Mode Piece 5: The Daily Run

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The Safe Mode show still depends on someone starting and shepherding each evening’s topics and episode. That costs the owner time, makes missed or late episodes likely, and leaves failures buried in workflow logs instead of clearly reported.

## Outcome
Safe Mode runs every evening without manual work: it builds the topics list, creates an episode as a pull request, comments the report, sends the email, and reports failures where the owner can act on them. The Safe Mode package gains the mail command and the listed follow-up fixes, the repository gains the daily and test workflows, the pipeline installs both shows’ requirements, and the README explains how the show runs.

## Done when
- `.github/workflows/safe-mode.yml` runs on the evening schedule and from issue and `/pick` triggers, makes topics and an episode, opens the episode pull request, comments `report.md`, emails the result, and reports failures on the issue with the run link and the last 20 lines of `out/errors.txt`.
- `python -m safemode mail --subject <text> --body-file <file>` sends or safely skips when `MAIL_*` settings are missing or wrong, leaves out attachments past 17 MB in total and names them, and does not appear in `--help`.
- The follow-up fixes in `feeds.py`, `__main__.py`, `topics.py` and `write.py` behave as specified: contextual “kills” filtering, tolerant feed reading, “error: …” with exit 2 for missing or unwritable paths, the no-model note in topics, prompt construction outside the model `try`, and the empty-marker warning.
- `.github/workflows/safe-mode-tests.yml` runs this show’s tests on relevant pull requests, `sdlc.yml` and `sdlc-phase.yml` install both shows’ requirements and Ruff 0.17.8, and the README documents the show, evening run, picking, settings, manual run and rules.
- `test_safe_mode_mail.py` and `test_safe_mode_daily.py` cover the mail command and inspect the workflows as text for the cron, label, permissions, pins, secrets, safe interpolation and show isolation.
- The existing tests still pass.

## Not in scope
Other languages, posting to video sites, real people’s voices or faces, and committing `.mp4` or `.wav` files. No changes to `shows/sports-daily`, `bounce-back.yml` or `vdlc-book.yml`.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/safe-mode.md#rules-for-every-piece`
- `docs/safe-mode.md#facts-the-plan-must-not-guess`
- `docs/safe-mode.md#done`
- `docs/safe-mode.md#piece-5`

