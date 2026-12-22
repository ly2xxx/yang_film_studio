# Build log

## Phase 1: Number reader

Status: built. Files: `shows/sports-daily/tools/write.py`, `shows/sports-daily/tests/test_flow.py`.

`write.numbers` now reads whole amounts in figures, English words and Chinese numerals, and keeps decimals as one number. Every row of the old number tests keeps its result.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 109 passed.
- Old and new reading compared on every line of the committed episodes: the only differences are decimals (49.1 instead of 49 and 1) and numbers that were wrongly joined across a full stop ("forty. ONE more!" was 41).

Deviations:
- The plan's word recipe adds words up, so "nineteen thirty-six" would be 55, and it has no ordinals. Both are rows of the existing tests, so the existing word reader was extended instead of replaced.
- "two point five" and 两点五 are read as 2.5. Before, 2.5 and "two point five" both gave 2 and 5; now that 2.5 is one number, a true line in words would have been rejected.

## Phase 2: Known facts numbers

Status: built. Files: `shows/sports-daily/tools/write.py`, `shows/sports-daily/tests/test_flow.py`.

`write.known_numbers(facts)` collects the numbers from the facts a reader sees, and `check` compares the set with those. Game ids, fetch times and the story's own pitch no longer make an invented number look true.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 117 passed.
- `write.py check` on both Man United episodes: 0 problems.

Deviations: none.

## Phase 3: Beat vocabulary and validation

Status: built. Files: `shows/sports-daily/tools/book.py`, `shows/sports-daily/tools/write.py`, `shows/sports-daily/tests/test_flow.py`.

`book.BEAT_WORDS` lists the sounds the show can make. `clean` puts a beat in lower case, and `check` reports a beat that names none of them, so a sound cue no longer ends in silence.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 123 passed.
- The test also asks `sfx.cue` for every word in the list, so the list and the sounds cannot drift apart.

Deviations: a line without a `beat` stays without one, in `clean` and in `check`. The plan's code would add an empty beat to every line and then report it, but a beat is optional and the hand-written sets leave it out. A beat that is written as `""` is reported, as the spec says.

## Phase 4: Remove generated `say`, warn on exaggeration, keep hand-written `say`

Status: built. Files: `shows/sports-daily/tools/write.py`, `shows/sports-daily/tools/voice.py`, `shows/sports-daily/tests/test_flow.py`.

`clean` removes `say` from every line and neither prompt shows it any more, in the example or in the English set a Chinese one adapts. Both prompts tell the model not to exaggerate with numbers, and the voice still reads a `say` that a person wrote.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 127 passed.
- `verify --full`: the whole suite and all four phases passed.

Deviations: none. The README describes `say` only for a line a person edits, which is still right, so it did not change.
