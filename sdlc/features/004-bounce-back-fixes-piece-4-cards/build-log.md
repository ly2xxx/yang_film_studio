# Build log

## Phase 1: Segment identity by index

Status: built. Files: `shows/sports-daily/tools/book.py`, `shows/sports-daily/tools/animate.py`, `shows/sports-daily/tests/test_flow.py`.

Each timeline row carries its segment's position, and the video, `script.md` and the PDF choose a segment's rows by it. Two segments with one name no longer share a start time or each other's lines.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 205 passed. The two new tests fail on the old code.

Deviations:
- Instead of a stand-in `RecordingPdf`, the tests build the real PDF and record what is drawn on each page. That also proves the PDF can be made.
- `animate.Show` filters the rows by index in its loop, as it did by name; no `by_index` table was needed.

## Phase 2: Chinese drawable text without changing files

Status: built. Files: `shows/sports-daily/tools/book.py`, `shows/sports-daily/tools/animate.py`, `shows/sports-daily/tests/test_flow.py`.

`book.plain` swaps a letter the font lacks for its plain form, and both `main` functions apply it to a Chinese script and its facts before drawing. `script.md` and `script.json` keep the original names; the Chinese list card uses `·`.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 210 passed.
- With the real WenQuanYi Zen Hei, every character of the Chinese Man United script, its facts and the book's own words can be drawn.

Deviations:
- `book.CJK_FONT` is a file path, so `book.drawable(value)` reads the font's letters from it and calls `plain`. `book.LANG` already holds the language, so no second value was added.
- As the design says, `book.main` and `animate.main` apply it, not `build_pdf` and `Pdf.para`. The PDF test therefore runs `book.main`.
- The plan's example `has` lacked `r` and a space; the test's has them.

## Phase 3: Fitted list titles and width limits

Status: built. Files: `shows/sports-daily/tools/book.py`, `shows/sports-daily/tools/write.py`, `shows/sports-daily/README.md`, `shows/sports-daily/tests/test_flow.py`.

A list card's title shrinks until it fits, with the same helper as the title card. `write.check` and both prompts limit a list's title to 30 letters, its items to 46 and a stat's label to 75.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 230 passed.

Deviations:
- The longest text the limits allow was drawn on every kind of card, and three more cuts showed. They are fixed here, because the piece's goal is that nothing is cut off: five large list items ran onto the card's border (the rows now close up); a 46-letter item in capitals was too wide at the smallest size (it may now go down to 14); a 75-letter label in capitals lost its fourth line (it now shrinks to three).
- The Man United set has no list card, so the tests write their own.
- The limits are in `write.CARD_LIMITS`.
