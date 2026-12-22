# Build log

## Phase 1: Look and stage primitives

**Status:** done

**Files:** `shows/tech-daily/safemode/look.py`, `shows/tech-daily/safemode/stage.py`, `shows/tech-daily/tests/test_safe_mode_stage.py`

`look.py` holds the colours, the fonts, the text helpers (`drawable`, `fit`, `wrap`, `fit_lines`), the four poses, `norbert` and `host_sheet`, all from `docs/safe-mode/mockup.py`. `stage.py` holds the room, the rack lights, the audience, the card's window on its monitor and the hook band.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_stage.py -v`: 30 passed. `ruff check shows`: clean. The pictures were compared by eye with `docs/safe-mode/stage.jpg` and `faces.jpg`.

**Deviations**

- The plan reads `write.CARD_LIMITS` as a card's field names and draws "the first text" as the title and "the last" as the button. In the code it is one set of limits for each card type, and a card is a title, stat, list or versus. `card` draws those four as the approved picture and the design do. The test takes each type with every text at its limit, in wide letters, in short words and in letters that hang below the line. It checks that no text is cut and that nothing is drawn on or past the window's frame, which is stricter than the plan's check of the picture's edges.
- The plan's test asks `fit` to make 200 wide letters fit 200 pixels at size 14 or more. That can't be done, and `fit` never goes under `least`. The test checks both halves of the design's rule instead.
- `host_sheet()` is the approved 1280x520 sheet of the four moods, not a 1240x1754 page with one portrait: the design's `faces.jpg` is this sheet.
- `drawable` takes a text, a list or an object, as the design says, not only a text. DejaVu Sans can draw a few emoji in outline. They are dropped too, as the spec's example wants.
- The audience is the mock-up's own dark colour, not `INK`.
- `background` takes the state of the rack lights and of the audience, for phase 2.
- No "neutral" pose: a script has four moods, and the design names no fifth.

## Phase 2: Show frames

**Status:** done

**Files:** `shows/tech-daily/safemode/stage.py`, `shows/tech-daily/tests/test_safe_mode_stage.py`

`Show(script)` holds the shifted timeline (`rows`), `segments`, `end`, `duration` and `mouth`, and draws any moment with `frame(t)`: Norbert walks on, talks, blinks, moves from mood to mood and walks off, with the card, the hook, the captions, the audience, the rack lights and the end card. `stills()` gives one frame a segment.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_stage.py -v`: 52 passed. `ruff check shows`: clean. Twelve moments of the pilot were looked at. A frame takes about 18 ms.

**Deviations**

- The plan keeps Norbert at exactly (430, 262) with exactly the mood's arm. He sways and nods up to 6 pixels round that spot, his arm moves from one mood to the next in 0.3 s, and his raised finger wags while he talks: the design asks that he "moves with the mood". The tests hold him to the spot, and to the mood's own pose between lines.
- With no recorded voice the mouth opens and shuts while he talks, instead of staying open.
- The plan puts the overflow of a long caption on its second line, which would run off the picture. A long line is shown a page at a time, as the design says. A test finds each word of the pilot on screen while it is said.
- `walk` is a phase that grows with time, so the legs step. It is 0 while he stands.
- The rack lights turn red for "sad trombone" and "error chime" too, which are the other two losing sounds. On a laugh they go on and off twice a second and no faster, because faster flashing can harm some viewers.
- `stills()` takes each segment 1.25 s in, with the hook up, as in the approved picture. The plan takes it after the hook is gone.
- The plan names no end card on screen, but `END_CARD` is its time. It shows the script's `end_card`.
- The tests use the shapes a script really has (card types, a list for `end_card`).

## Phase 3: Script book

**Status:** done

**Files:** `shows/tech-daily/safemode/book.py`, `shows/tech-daily/tests/test_safe_mode_book.py`

`book.make(folder)` reads the script, the facts and the recorded times, and writes `script.md` and `safe-mode-<episode>.pdf`: the title page, the host page, a page or more for each segment and the fact sheet. Both files are ready in memory before either is written, so a refused episode leaves nothing new and keeps its last book.

**Checks:** `python -m pytest shows/tech-daily/tests/test_safe_mode_book.py -v`: 24 passed. `ruff check shows`: clean. The pilot's ten pages were looked at. Twelve deliberate faults in copies of the code, across the three modules, were each caught by a test.

**Deviations**

- The plan draws whole pages as pictures and saves them with Pillow. The PDF is made with reportlab, which the design names and the show already installs, so its words can be searched, copied and printed sharply. Only the drawings are pictures (JPEG, made in memory, so there is no temporary folder).
- The host page has the approved sheet of four moods with notes on how to play him, not one full-page picture.
- A file that is valid JSON but not a script or fact sheet is refused with a message too, where the plan would end in a traceback.
- `script.md` has no "[Stage picture]" marker and no `---` between pages. It holds the same text as the PDF, in the same order.
- The tests read what is written on each page and where, and check that nothing runs off a page or over other text. The plan only counts pages.

## Phase 4: Book command integration and regression

**Status:** done

**Files:** `shows/tech-daily/safemode/__main__.py`, `shows/tech-daily/tests/test_safe_mode_book.py`

`python -m safemode book <folder>` makes the script book and prints the PDF's path. A folder it can't use ends with 2, a message, and no files. Like `write`, it isn't in `--help`.

**Checks:** the phase's Verify block and the whole suite (`sdlc_stage.py verify --full`). `ruff check shows`: clean.

**Deviations**

- The parser gets no help text instead of `help=argparse.SUPPRESS`, the way `write` is already hidden: with SUPPRESS, argparse prints "==SUPPRESS==" in the list.
- Errors go through the handler the other commands use, so a message starts with "error:".
