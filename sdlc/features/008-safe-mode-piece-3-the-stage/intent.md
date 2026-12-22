<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-3@f810471 -->
# Intent: Safe Mode piece 3: the stage and the script book

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The people making Safe Mode can check a script's facts but cannot see or hand around the episode: the script exists as JSON, with no stage picture and no readable book. Reviewing pace, mood, beats and sources means reading raw data and imagining Norbert and the set, which costs review time and risks later pieces drawing a different Norbert or stage. The show needs a printable script book and a shared stage renderer before voice and video.

## Outcome
Once done, an episode folder with a readable `script.json` and its `facts.json` can be turned into a printable script book (`script.md` and `safe-mode-<episode>.pdf`) and into stage frames showing Norbert, the basement set and the episode's cards, captions and audience reactions. A folder without a readable script fails with status 2 and a message. The work stays inside the Safe Mode package (`shows/tech-daily/safemode/`), uses the approved safe-for-advertising look and the existing facts, and gives later voice and video pieces one shared visual and timing shape.

## Done when
- Running `PYTHONPATH=shows/tech-daily python -m safemode book <folder>` on an episode with a readable `script.json` writes `script.md` and `safe-mode-<episode>.pdf` in that folder and nothing else; a folder without a readable script ends with status 2 and a message.
- The book has a title page with the logline, a host page, one or more pages per segment with its picture, hook, card and every line with mood, direction, sound and timecode (a long segment continuing on a new page), and a fact sheet with each source's name, address and lines; the title page says Norbert is an original character and whether the times are recorded or estimated.
- `stage.py` and `look.py` draw Norbert and the stage from `mockup.py`'s shapes, colours, positions and free poses, including the sign "Comedy night (booked as maintenance window)", and `Show(script).frame(t)` returns 1280x720 frames at FPS 24: he walks on and off, talks, blinks, moves with the mood; captions light word by word (two lines at size 30, amber once said, then the beat), the audience is in silhouette, the hook band shows for a segment's first three seconds then a "Safe Mode" plate, the card slides in, and the rack lights blink on a laugh and turn red on a groan.
- A test draws the longest text each card allows, in wide letters, and finds no ink on or past the frame.
- `test_safe_mode_stage.py` and `test_safe_mode_book.py` run under pytest without network, secrets or model files, and `ruff check shows` stays clean.
- The existing tests still pass.

## Not in scope
- Voice generation, `timing.json` creation, animation to `.mp4`, audio `.wav`, and posting to video sites; those are later pieces.
- Any change to `shows/sports-daily`, `bounce-back.yml`, `vdlc-book.yml`, or another show's files.
- New facts, article fetching, or opening article pages; the book uses the existing `facts.json` and feed sections.
- New character or stage designs, extra coordinates, or extra visual styles; the stage starts from `mockup.py`'s named shapes, colours, positions and poses.
- Committing the pilot's PDF, generated pictures, `.mp4` files or `.wav` files.
- Other languages, real people's voices or faces, logos, and green-on-black.

## Open questions
- Where the book's logline comes from is not fixed; assumption: use the `logline` already in `script.json` and make no new model call.
- How a long segment splits across pages, and which frame is used as its picture, is not fixed; assumption: start each segment on a new page, continue only at a line boundary when its picture and lines would overflow, and use a representative frame after the hook band.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/safe-mode.md#rules-for-every-piece`
- `docs/safe-mode.md#facts-the-plan-must-not-guess`
- `docs/safe-mode.md#done`
- `docs/safe-mode.md#piece-3`

