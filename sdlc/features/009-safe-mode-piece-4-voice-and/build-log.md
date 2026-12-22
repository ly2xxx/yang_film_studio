# Build log

## Phase 1: Sound effects library

**Status:** done

**Files:** `shows/tech-daily/safemode/sfx.py`, `shows/tech-daily/tests/test_safe_mode_voice.py`

`sfx.py` makes every sound from noise and oscillators: the room (laughs, groans, gasps, applause, cheers), the stings (rimshot, sad trombone) and the machines (`error_chime`, `dial_up`). `cue` finds the sound for a beat's words, and `room_tone` takes a number of samples.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_voice.py -v`: all passed. `ruff check shows`: clean.

**Deviations**

- `murmur` is left out: it is the crowd shouting guesses, and the design leaves the shouting out.
- `cue` keeps the plan's names. "groans, then laughs" plays both, a laugh lasts a little past its beat so it fades naturally, and applause and cheers share one sound.
