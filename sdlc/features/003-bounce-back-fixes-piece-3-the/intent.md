<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-3@ab78317 -->
# Intent: The right stories

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The daily show's topic list and fact sheets drop parts of match reports because the sensitive-word check fires on ordinary sports wording; a report can lose a paragraph, or a recap can vanish, over phrases like "at the death" or "court". The same match can also arrive from two league feeds and be offered twice, while a club that was news once is never suggested again. Viewers get thinner or repeated stories, and the reviewer has to reject the duplicates by hand.

## Outcome
Match reports are filtered like the rest of the news, each match is one story even when several feeds carry it, and a club can be news again after a week. The daily list and fact sheets then keep the game's own words, one match appears once, and old news does not block today's. The change belongs in the show's existing `topics.py`, `story.py` and `episode.py`.

## Done when
- A match report leaves out a paragraph about an arrest but keeps a line such as "shooting 31 percent from the field".
- A scoreboard recap or recap title that is sensitive is treated as if there were no recap at all.
- Two feeds carrying event 77 give one story with both headlines (preferring the version that has a score), and it is done after either its league key or its event key is marked.
- A story without a match is done for 7 days only: a club's news marked 14 days ago is offered again and one marked 2 days ago is not; a marker without a date still counts as done.
- The existing tests still pass.

## Not in scope
- New sensitive terms beyond the ordinary sports phrases this piece lists, or a change to the existing sensitive list itself.
- New sports or sources, new voices, the video format, or the look of Max and the stage.
- Changes to the file formats, the protected workflows, or anything under `shows/sports-daily/episodes/`.
- Rework of pieces 1 and 2 beyond keeping their behavior.
- Weakening or deleting existing tests.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/bounce-back-fixes.md#rules-for-every-piece`
- `docs/bounce-back-fixes.md#facts-the-plan-must-not-guess`
- `docs/bounce-back-fixes.md#done`
- `docs/bounce-back-fixes.md#piece-3`

