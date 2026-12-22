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
