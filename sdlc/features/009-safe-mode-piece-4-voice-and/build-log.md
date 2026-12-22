# Build log

## Phase 1: Sound effects library

**Status:** done

**Files:** `shows/tech-daily/safemode/sfx.py`, `shows/tech-daily/tests/test_safe_mode_voice.py`

`sfx.py` makes every sound from noise and oscillators: the room (laughs, groans, gasps, applause, cheers), the stings (rimshot, sad trombone) and the machines (`error_chime`, `dial_up`). `cue` finds the sound for a beat's words, and `room_tone` takes a number of samples.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_voice.py -v`: all passed. `ruff check shows`: clean.

**Deviations**

- `murmur` is left out: it is the crowd shouting guesses, and the design leaves the shouting out.
- `cue` keeps the plan's names. "groans, then laughs" plays both, a laugh lasts a little past its beat so it fades naturally, and applause and cheers share one sound.

## Phase 2: Voice recording and speakable text

**Status:** done

**Files:** `shows/tech-daily/safemode/voice.py`, `shows/tech-daily/tests/test_safe_mode_voice.py`

`voice.record(folder, script)` says every line sentence by sentence, writes a WAV for each line, and writes `timing.json` when they are all there. `speakable` turns the script's words into what the voice should read. The model's files are fetched once, checked by SHA-256, and kept in `~/.cache/safe-mode/kokoro` or `SAFE_MODE_MODELS`.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_voice.py -v`: 52 passed. `ruff check shows`: clean. The pilot was recorded with the real model: 19 lines in 52 seconds, a show of about three minutes.

**Deviations**

- The breath between sentences follows how the sentence ends (0.24 to 0.55 s), as in the tool the design starts from. The plan has 0.08 s everywhere, which would lose the comic's pauses.
- `kokoro()` makes the speaker once for the whole recording. The plan's `speak` would load the 350 MB model again for every sentence.
- `SPEED` has the four moods. "$80/year" is read "80 dollars a year", and "£50m–£60m" as a range.
- `clear(folder)` takes away an earlier recording, so `timing.json` never belongs to another voice.
- A voice at another rate than 24000 Hz is refused. The sound could not be mixed.

## Phase 3: Video mixing and rendering

**Status:** done

**Files:** `shows/tech-daily/safemode/video.py`, `shows/tech-daily/tests/test_safe_mode_episode.py`

`mix` puts the voice on each line, the room on each beat and applause at both ends, in exactly the show's length, and sets the show's mouth from the voice. `render` pipes the frames and the sound through ffmpeg. `film` makes `safe-mode-<episode>.mp4` from a recorded folder.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_episode.py -v`: 8 passed, with a real two-second render. `ruff check shows`: clean. The whole pilot was rendered with the real voice: 4,366 frames, 3:02, 11 MB, in 89 seconds. Nine of its frames were looked at.

**Deviations**

- The mouth follows how loud the recorded voice is, frame by frame, as the design says ("from the voice alone"). The plan opens it for the whole of every sentence.
- The sound has the applause the design's walk-on and walk-off ask for. It is raised to about -16 LUFS with a soft limit, near the level video sites play at. Without that it was -21.5 and sounded quiet beside other videos.
- ffmpeg gets `-map` and no `-shortest`: the sound and the picture have the same length already.
- `film` applies `timing.json` itself, and refuses a folder without one.

## Phase 4: Episode film, report, `--made`, and hidden CLI

**Status:** done

**Files:** `shows/tech-daily/safemode/episode.py`, `shows/tech-daily/safemode/__main__.py`, `shows/tech-daily/safemode/write.py`, `shows/tech-daily/tests/test_safe_mode_episode.py`

`film <folder>` makes the book, the voice, the book again with the recorded times, and the video. A voice or a video that fails is reported and the book still goes out. `write --made` says where the episode is and holds its marker, and `report` turns that into `title.txt`, `pr.md` and `report.md`. A taken episode name gets `-2`, `-3`.

**Checks:** the phase's Verify block and the whole suite (`sdlc_stage.py verify --full`). `ruff check shows`: clean. Ten deliberate faults in copies of the code were each caught by a test. All 54 item keys in the live feeds go into the marker whole.

**Deviations**

- `write.run` writes `made.json` itself. The plan's command asks for a free name again after the folder exists, so `made.json` would name `-2`, a folder that isn't there.
- The marker has the episode's day and `ai` or `other`, as `topics.DONE` reads it. The plan's would hold the whole episode name and `True`, so no made story would be recognised, and stories would repeat.
- "Names to read" are `check.json`'s names that the facts don't have, which is what a person must check. The plan lists the news sites.
- The script book's link goes to the PDF on the episode's branch when the run gives `REPO` and `BRANCH`. The video is in the run's artifacts, because videos are never committed.
- `report.md` holds the whole set inside `<details>`, as the design asks, with the summary above it.
- `film` clears an earlier voice and video first, and after a failed voice makes the book again with estimated times.
- `@` gets an invisible space after it. An HTML entity, as in the plan, still makes a mention on GitHub.
- The commands have no help text instead of `argparse.SUPPRESS`, as `write` and `book` are already hidden. Errors go through the shared handler: a message and 2.
