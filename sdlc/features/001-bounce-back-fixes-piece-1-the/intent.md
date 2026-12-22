<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#piece-1@ac0feba -->
# Intent: Bounce Back piece 1 — the run always finishes or says why

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The person who reads the morning pull request and the topics issue is the repository owner, @ly2xxx. Today a model answer that slips shape — a `null` where text belongs — loses the whole episode after the facts were collected, a hanging service can hold the runner until the job is cancelled before the books are built, and a failed tidy-up step stops the run before the pull request. A `/pick` can also vanish: every pick shares one concurrency group, so one waiting run replaces another, and nothing says so.

## Outcome
A run either reaches its pull request with the books or stops with a message that says why, and a `/pick` starts a run of its own instead of waiting behind or displacing another. The changes live in `shows/sports-daily/tools/write.py`, `shows/sports-daily/tools/episode.py` and `.github/workflows/bounce-back.yml`.

## Done when
- A set whose `logline` is `None` passes `write.clean` and then `write.check` with no problems, and `book.markdown(write.finish(...), facts)` renders it.
- A `title` of `20` becomes the text `"20"`, while a `title` of `None` is reported as the problem "title is missing" instead of raising.
- In the topics job, "Open the topics issue" only creates the label and the issue and writes `number`, and a new step after it, "Close the older topics issues", has `continue-on-error: true` and comments on and closes every other open `bounce-back-topics` issue, never the new one.
- In the episode job, the step "Collect the facts and write the sets" has `timeout-minutes: 50`, the job has `timeout-minutes: 120`, and `episode.tool`'s timeout is 600 seconds.
- The workflow's concurrency group is `bounce-back-${{ (github.event_name == 'issue_comment' || inputs.issue) && github.run_id || 'topics' }}` with `cancel-in-progress: false`.
- The existing tests still pass.

## Not in scope
- Any other piece of `docs/bounce-back-fixes.md`; this intent covers piece 1 only.
- New sports or sources, new voices, the video format, the look of Max or the stage.
- Changes to `.github/workflows/vdlc-book.yml`, `sdlc.yml`, `sdlc-phase.yml`, `dependabot-monitor.yml`, or anything under `shows/sports-daily/episodes/`.
- New runtime dependencies; `requirements.txt` does not change.
- Changes to functions, arguments or file formats beyond what the piece names.

## Open questions
- Which values `write.clean` coerces beyond the ones named: assumed only what the piece names changes (`title`, `logline`, each item of a list `end_card`, `away.name` and `home.name` of a score card); everything else keeps today's behaviour.
- Whether 600 seconds is the timeout of every `episode.tool` call or only of a write: assumed the function's timeout becomes 600 seconds wherever it is used.
- Whether older topics issues are still closed when "Open the topics issue" itself fails: assumed no — the job stops there as today, and only the close step itself is allowed to fail.
- What "the same comment and `state_reason` as today" means once that work moves into its own step: assumed the text `Superseded by #<new issue>.` and `state_reason=not_planned` are kept unchanged.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/bounce-back-fixes.md#rules-for-every-piece`
- `docs/bounce-back-fixes.md#facts-the-plan-must-not-guess`
- `docs/bounce-back-fixes.md#piece-1`

