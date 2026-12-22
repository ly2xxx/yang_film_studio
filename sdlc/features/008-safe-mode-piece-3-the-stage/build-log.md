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
