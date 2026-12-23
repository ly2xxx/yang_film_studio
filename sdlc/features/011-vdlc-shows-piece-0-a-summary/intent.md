<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-0@8338aed -->
# Intent: Piece 0, a summary on the run page

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Today the run page of Bounce Back and Safe Mode shows almost nothing: one line with the topics issue link, and nothing at all about the episode that was made. A person who wants to know which stories were found, what episode came out, how big the video and the books are, or where to download them has to open the issue, the pull request, the logs and the artifacts in turn. When a run fails, the reason is posted on the issue but the run page stays silent, so anyone watching the Actions tab learns nothing.

## Outcome
Both shows' runs describe themselves on their own run page. In `.github/workflows/bounce-back.yml` and `.github/workflows/safe-mode.yml`, the topics job's summary carries the link to the topics issue, a blank line, then the topics text itself. In the episode job, a summary written after the pull request is opened shows the report, a `| File made | Size |` table of the video, the book and the script made in the episode's folder, and — when there is something to download — the link to the run's kept artifacts; the issue report step then only posts that report. A failure writes its text to the summary too, so it is visible even if posting it fails. Job titles read `1 · Find the stories` and `2 · Make the episode`, every step carries a plain name, and both shows' test files cover all of this. Only those two workflows and the two test files change: the scripts under `tools/` and `safemode/` stay as they are.

## Done when
- Both jobs in both workflows are titled `1 · Find the stories` and `2 · Make the episode`, and every step in both jobs has a plain, readable name.
- The topics job's run summary shows the link to the topics issue, then a blank line, then the contents of `out/topics.md` — in both shows.
- The episode job's run summary shows the report, a `| File made | Size |` table listing each `.mp4`, `.pdf` and `script.md` in the episode's folder with sizes written like `9.1MB`, and a download line with the kept artifacts' link that disappears when there is no link.
- A run that fails writes the same failure text to the summary before posting it on the issue; in Safe Mode the issue-number check happens after that.
- The comment at the top of `bounce-back.yml` no longer claims there is no Chinese voice.
- The tests of `shows/sports-daily/tests/test_flow.py` and `shows/tech-daily/tests/test_safe_mode_daily.py` check the names, the topics summary, the step's script writing the report, table and download line (and leaving the line out), and the failure summary.
- The existing tests still pass.

## Not in scope
- Any change to `tools/` or `safemode/` scripts, or to how the report is produced.
- The shared engine, the moved functions and the fixed engine version — that is a later piece.
- Anything about the facts pieces 6 and 7 will add.
- `.vdlc-films`, `vdlc-book.yml`, the films, the episode folders and the committed episodes.
- A change to the hours, labels, `/pick`, branch names, story markers, file names, secrets or variables.

## Open questions
- The design places a failure's text on the summary, but only the episode job of each workflow has a step that reports a failure; the topics job has none. Assumed: only that existing failure step is extended, and no new failure reporting is added to the topics job.
- The design asks for a table of the files "in the episode's folders" without saying whether a missing file or an empty folder should be mentioned. Assumed: rows appear only for files that exist, and nothing is written about the ones that do not.
- The design renames the install step to `Install the video tools and packages` while also saying every other step keeps its name. Assumed: the renames it names — the two job titles, the new step names, and the install step — are the only renames, and all remaining step names are unchanged.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-shows.md#rules-for-every-piece`
- `docs/vdlc-shows.md#facts-the-plan-must-not-guess`
- `docs/vdlc-shows.md#done`
- `docs/vdlc-shows.md#piece-0`

