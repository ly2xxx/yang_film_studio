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
