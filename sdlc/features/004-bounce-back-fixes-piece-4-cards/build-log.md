# Build log

## Phase 1: Segment identity by index

Status: built. Files: `shows/sports-daily/tools/book.py`, `shows/sports-daily/tools/animate.py`, `shows/sports-daily/tests/test_flow.py`.

Each timeline row carries its segment's position, and the video, `script.md` and the PDF choose a segment's rows by it. Two segments with one name no longer share a start time or each other's lines.

- `python -m pytest shows/sports-daily/tests/test_flow.py -v`: 205 passed. The two new tests fail on the old code.

Deviations:
- Instead of a stand-in `RecordingPdf`, the tests build the real PDF and record what is drawn on each page. That also proves the PDF can be made.
- `animate.Show` filters the rows by index in its loop, as it did by name; no `by_index` table was needed.
