<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-4@c47679e -->
# Intent: Safe Mode Piece 4 — Voice and Video

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The Safe Mode pipeline can produce a checked script and a static book, but the episode is still silent and not viewable. A person who wants to review or publish it must voice the host, add room and beat sounds, render frames, and assemble a report by hand. That extra work keeps a complete episode from existing and makes review inconsistent.

## Outcome
A chosen episode folder in `shows/tech-daily/episodes/` can be turned into a finished, voiced video and a reviewer-ready report package while keeping the book current. The work lives in the existing `shows/tech-daily/safemode/` package. Norbert speaks in the approved voice, the video follows the approved stage, and the report tells a reviewer what to check before posting.

## Done when
- `PYTHONPATH=shows/tech-daily python -m safemode film <folder>` makes the book, records the voice, remakes the book with the recorded times, and produces `safe-mode-<episode>.mp4`; the mixed sound has exactly `round(show.duration * 24000)` samples and the mouth motion comes from the voice.
- `voice/` contains one WAV per spoken line and `timing.json` matches the script; the default voice is `bm_daniel` or `SAFE_MODE_VOICE`, and `speakable` changes what is read while captions keep the script's own words.
- The sound effects cover every `write.BEATS` value plus applause and cheer, add the new `error_chime` and `dial_up` sounds, and `room_tone` takes a sample count at 24000 Hz.
- `write --made <file>` writes `made.json` with `folder`, `episode` and a valid marker; a taken episode name gets `-2`, `-3` (never the old folder); `report --made ... --out-dir ...` writes `title.txt`, `pr.md` and `report.md` with the book link, video status, logline, length, tries, names to read and the marker as the last line, with `report.md` keeping the full set inside `<details>` and script text safely escaped.
- A voice or video failure prints `::warning title=Safe Mode video::<why>`, leaves the book, removes the failed voice files/timing or half-made video, and still exits 0; only a book that cannot be made exits 2. `--help` lists only `find` and `pick`.
- The new voice/episode tests use a fake `speak`; when ffmpeg is present one renders two seconds of video; `ruff check shows` is clean. The existing tests still pass.

## Not in scope
- Other languages, posting to video sites, real people's voices or faces, and committing `.mp4` or `.wav` files.
- Changes to `shows/sports-daily` or `bounce-back.yml`, or touching `vdlc-book.yml`.
- Additional show formats, voice cloning, automatic publishing beyond the report package, and the left-out air horn or shouting sounds.

## Open questions
- None. The approved Piece 4 design fixes the commands, artifacts and failure behavior.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/safe-mode.md#rules-for-every-piece`
- `docs/safe-mode.md#facts-the-plan-must-not-guess`
- `docs/safe-mode.md#done`
- `docs/safe-mode.md#piece-4`

