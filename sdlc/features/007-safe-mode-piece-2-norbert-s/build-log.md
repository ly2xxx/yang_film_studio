# Build log

## Phase 1: Timing and number helpers

**Status:** built. **Files:** `shows/tech-daily/safemode/timing.py`, `shows/tech-daily/safemode/numbers.py`, `shows/tech-daily/tests/test_safe_mode_numbers.py`.

`timing.py` works out how long a set runs and copies the recorded lengths in when there are any. `numbers.py` reads the numbers in a text, in figures or words, and lists those the facts don't have.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_numbers.py -v`: 25 passed. `ruff check shows`: clean.

**Deviations:**
- `timeline` gives each segment's position and name, and the line itself, where the plan gives bare positions. The design asks for the same function as the other show's, and pieces 3 and 4 draw and voice the line. The keys and the start times are as planned.
- `invented` frees only 0, 1, 2 and 3. The plan's `value > 3` would also let an invented 2.5 pass.
- `invented` doesn't report the 4 of "4K" when 4,000 is known. A 4 elsewhere in the text is still reported.
- `apply_timing` stops with a `ValueError` when the recording has a different number of lines from the script, instead of putting a length on the wrong line.

## Phase 2: Facts collection

**Status:** built. **Files:** `shows/tech-daily/safemode/facts.py`, `shows/tech-daily/tests/test_safe_mode_write.py`.

`collect` reads the picked items again from the feeds by key and gives one section per item. An item that has left the feeds is named on stderr and left out.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_write.py -v`: 9 passed. `ruff check shows`: clean.

**Deviations:**
- Two small helpers were added for phase 4: `picked_keys(topic)`, each key once, and `words(facts)`, which counts the sections' lines only.
- A damaged `sources` value in the pick gives no sections instead of a crash.

## Phase 3: Script checker

**Status:** built. **Files:** `shows/tech-daily/safemode/write.py`, `shows/tech-daily/tests/test_safe_mode_write.py`.

`check(script, facts)` lists what the model must fix: shape, lengths, moods, beats, cards, the set's length, numbers the feeds don't have, and other shows' phrases. It also lists the capitalised words the facts don't have, for a person to read. A field of the wrong type is a problem, never a crash.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_write.py -v`: 52 passed. `ruff check shows`: clean. The approved pilot in `docs/safe-mode/pilot/` gives no problems, at 181 seconds.

**Deviations:**
- `end_card` must be a list. The plan would also accept one string, but the design's script has a list, and pieces 3 and 4 read it as one.
- A hook in capitals is a problem, because the design asks for sentence case.
- `BORROWED` also has both series' names without "the", and is compared without punctuation, so a comma or a curly quote can't hide a phrase.
- The day after an item's title ("2026-12-21") counts only as its year. Otherwise 12 and 21 would pass as facts.
- `names` leaves out common words that only open a sentence, words also said in lower case, and number words, so that the list is short enough to read.

## Phase 4: Prompt, CLI, pilot and final checks

**Status:** built. **Files:** `shows/tech-daily/safemode/write.py`, `shows/tech-daily/safemode/__main__.py`, `shows/tech-daily/episodes/2026-12-22-pilot/facts.json`, `shows/tech-daily/episodes/2026-12-22-pilot/script.json`, `shows/tech-daily/tests/test_safe_mode_write.py`.

`python -m safemode write` reads the pick, collects its facts and asks the model for a set up to three times, each time with the problems of the last. Only a set that passes is written, with its facts and a short report. The pilot is a byte-for-byte copy of the approved one and is the prompt's example.

**Checks:** `python -m pytest shows/tech-daily/tests -q`: 161 passed. `ruff check shows`: clean. `find`, `pick` and `write` were also run on the live feeds. There is no model key here, so the model's own writing is not tested.

**Deviations:**
- The producer's note reaches the model. `pick` keeps it beside the story, where the plan's `collect(topic, items)` would not see it.
- The pilot test allows other episode folders and refuses only a second pilot. The plan's test would fail as soon as a daily episode is added.
- A model service that fails is asked again after a pause, and with no key the command stops at once. The plan only covers bad answers.
- A retry also shows the model its last answer. Fields a script doesn't have are dropped before the check, so a made-up `speech` length can't fool the clock.
- A damaged or missing pick file ends with 2 and a message, as `pick` does.
- `write` has no help text, so `--help` lists `find` and `pick` as the frozen test expects. `argparse.SUPPRESS`, as planned, would print "==SUPPRESS==".
