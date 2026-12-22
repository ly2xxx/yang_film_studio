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
