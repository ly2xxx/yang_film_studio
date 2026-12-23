# VDLC shows: status

Design: [`docs/vdlc-shows.md`](../../docs/vdlc-shows.md) · Base branch: `main` · State: complete

| Piece | Repository | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 0: A summary now | `yang_film_studio` | `011-vdlc-shows-piece-0-a-summary` | [118](https://github.com/ly2xxx/yang_film_studio/issues/118) | [123](https://github.com/ly2xxx/yang_film_studio/pull/123) | merged |
| 1: The base | `.vdlc-shows` | `001-vdlc-shows-piece-1-the-base` | [2](https://github.com/ly2xxx/.vdlc-shows/issues/2) | [7](https://github.com/ly2xxx/.vdlc-shows/pull/7) | merged |
| 2: Topics and scripts | `.vdlc-shows` | `002-vdlc-shows-piece-2-topics-and` | [15](https://github.com/ly2xxx/.vdlc-shows/issues/15) | [21](https://github.com/ly2xxx/.vdlc-shows/pull/21) | merged |
| 3: Voice, sound and video | `.vdlc-shows` | `003-vdlc-shows-piece-3-voice-sound` | [24](https://github.com/ly2xxx/.vdlc-shows/issues/24) | [29](https://github.com/ly2xxx/.vdlc-shows/pull/29) | merged |
| 4: Script book and report | `.vdlc-shows` | `004-vdlc-shows-piece-4-script-book` | [32](https://github.com/ly2xxx/.vdlc-shows/issues/32) | [37](https://github.com/ly2xxx/.vdlc-shows/pull/37) | merged |
| 5: The staged workflow | `.vdlc-shows` | `005-vdlc-shows-piece-5-the-staged` | [42](https://github.com/ly2xxx/.vdlc-shows/issues/42) | [48](https://github.com/ly2xxx/.vdlc-shows/pull/48) | merged |
| 6: Safe Mode uses the engine | `yang_film_studio` | `012-vdlc-shows-piece-6-safe-mode` | [134](https://github.com/ly2xxx/yang_film_studio/issues/134) | [138](https://github.com/ly2xxx/yang_film_studio/pull/138) | merged |
| 7: Bounce Back uses the engine | `yang_film_studio` | `013-vdlc-shows-piece-7-bounce-back` | [143](https://github.com/ly2xxx/yang_film_studio/issues/143) | [152](https://github.com/ly2xxx/yang_film_studio/pull/152) | merged |
| 8: The plugin skill | `vdlc-plugin` | | | [7](https://github.com/ly2xxx/vdlc-plugin/pull/7) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

All pieces are merged. Both shows stay in the studio and call the engine, as the films call `.vdlc-films`; the plugin holds the instructions for Claude to start, follow and set up a show. The engine has [its own design](https://github.com/ly2xxx/.vdlc-shows/blob/main/docs/vdlc-shows.md) and [status file](https://github.com/ly2xxx/.vdlc-shows/blob/main/sdlc/epics/001-vdlc-shows.md), which hold the detail of pieces 1 to 5.

What only a person or a real run can check:

- Bounce Back's first morning and Safe Mode's first evening on the engine, with the real model, voice, issue and pull request.
- A `/pick` reply on a topics issue of each show, and a run started by hand in each language.
- Bounce Back's script book in its new layout, read by the person who uses it.
- The skill `vdlc-github-show` in a Claude session that has version 0.5.0 of the plugin.

## Deviations and follow-ups

- **Piece 0:** The scripts keep `gh api`, where the plan assumed `gh issue create`. The file table is made with `find` and `numfmt`, so a small file shows as `4.3KB` and not `0.0MB`. Bounce Back's failure text now goes through `out/failure.md`. The tests run the real report command on a committed episode. The summary has not been seen on GitHub until the next run of each show.
- **Piece 1:** `check` and `mail` work on an invented show; no real show uses the engine yet. In the engine, a mail warning gives only the kind of error, because an error's own words can repeat a mail setting. Both shows still have the older code, which prints those words, until pieces 6 and 7.
- **Piece 2:** The engine gives the same verdict as the shows' own checks on the committed sets, good ones and ones with an invented number, and reads the same numbers in all 1,797 of their texts. One difference: it counts the 0.4 second pause between two segments, which Bounce Back's check leaves out. Piece 7 therefore sets Bounce Back's longest set to 188 seconds.
- **Piece 3:** Safe Mode's pilot and both Man United sets were recorded and filmed with the engine and the shows' own drawing code. Safe Mode's sound and mouth are the same as its own code makes, to the sample. All 165 committed lines are read in the same words; in two of Bounce Back's the voice now breathes after a closing quote. Each show keeps its own words for the voice, for the engine to read: an `[aloud]` table in `show.toml`, from `SPELLED`, `SAID`, `AS_WRITTEN` and the sports words of `READINGS` in its `voice.py`. Its stage then takes its times from `vdlc_shows.timing`.
- **Piece 4:** the engine made the books of all seven committed episodes. Safe Mode's two committed PDFs come out the same, pixel for pixel. Bounce Back's keep their text and pictures in Safe Mode's layout: the notes stand under their labels, pages have numbers, the end card is there, and a sound no longer has "SFX" before it unless its `beat` word says so. When a show starts to use the engine, its book's text goes to `[book.en]` and `[book.zh]` in `show.toml` (from `NOTES`, `ORIGINAL` and `SOURCES` in Safe Mode's `book.py`, from `TEXT` in Bounce Back's), and its `describe` to `checks.py`. Bounce Back's stage must read a segment's `card`; its scripts called it `graphic`.
- **Piece 5:** the daily run is one workflow in the engine, with a job for each stage and a page for each job. A show keeps only a short workflow, copied from `templates/show.yml`: its hour, its form, who may pick and the engine's commit. It was tried on GitHub with an invented show, and stand-ins for the model, the issue and the push, so Safe Mode's first evening is the first run with the real ones. The labels `<prefix>-topics`, the `/pick` replies, the variables and the secrets keep their names. The scripts, the PDF and the cover are in the pull request; the videos are downloads for 30 days, from the page of job 4 and the table of job 6.
- **Piece 6:** compared with the old code before that was deleted: 300 topics issues, the prompts, fact sheets and markers, 3,000 scripts' verdicts, 1,027 frames and both committed PDFs are the same. Meant to differ: a list made without the model stops at 8 stories and says so, Norbert's name is no longer among the names to read, and the end card is one line in `script.md`. The whole evening was rehearsed with stand-ins for GitHub, the model, the voice and `ffmpeg`; the first evening with the real ones is still to come. The first plan read short paths wrongly, so the design got whole paths and the plan was written again. To go back, revert pull request 138.
- **Piece 7:** what was compared with the old code is in the build log: 1,200 topics issues, prompts, fact sheets, markers, 3,000 scripts' verdicts, all 107 spoken lines and 1,920 frames. Meant to differ: the script book has Safe Mode's layout; the sound is at about -15 LUFS (-13.8 and -15.4 for the two sets filmed with the real voices); a list made without the model stops at 8 stories; a Chinese set without `names` is refused. The article texts were stand-ins, because their host can't be reached from where this was built. The pipeline's checks needed the shows' fonts, which its install command now gets ([147](https://github.com/ly2xxx/yang_film_studio/pull/147)). To go back, revert pull request 152.
- **Piece 8:** an ordinary pull request with the plugin's own tests, because that repository has no pipeline. The steps for a new show were followed by hand in an empty folder; no run was started with the skill, and it was not tried in a session of its own.
