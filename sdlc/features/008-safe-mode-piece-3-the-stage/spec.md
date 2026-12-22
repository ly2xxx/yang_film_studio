<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-3@d911723 -->
## Summary

Adds the Safe Mode stage renderer and script book: a `book` subcommand turns an episode folder's readable `script.json` plus `facts.json` (and optional `timing.json`) into `script.md` and `safe-mode-<episode>.pdf`. It also adds `look.py` and `stage.py` so later pieces can render Norbert, the basement set, captions, cards, audience reactions and timed frames from one shared visual shape.

## Behaviour

1. Given the Safe Mode package, when `PYTHONPATH=shows/tech-daily python -m safemode --help` runs, then the help lists `find` and `pick` and does not list `book`.
2. Given a folder whose `script.json` is readable and whose `facts.json` is readable, when `PYTHONPATH=shows/tech-daily python -m safemode book <folder>` runs, then it exits 0, writes or overwrites `<folder>/script.md` and `<folder>/safe-mode-<folder-name>.pdf`, and leaves no other new or temporary file in `<folder>`.
3. Given a folder with a readable `script.json` but no readable `facts.json`, when `python -m safemode book <folder>` runs, then it exits 2, prints a non-empty message to stderr, and writes no book files.
4. Given a folder with no `script.json`, invalid JSON, or a JSON value without a `segments` list, when `python -m safemode book <folder>` runs, then it exits 2, prints a non-empty message to stderr, and writes no book files.
5. Given a readable script and a matching `timing.json`, when the book is made, then its title page says the times are recorded; given no `timing.json`, then its title page says the times are estimated.
6. Given a readable script, when the book is made, then its title page contains the script's `logline`, the sentence `Norbert is an original character`, and the recorded-or-estimated statement from criterion 5.
7. Given a readable script, when the book is made, then after the title page there is a host page made from `look.host_sheet()` before the first segment page.
8. Given each segment, when the book is made, then that segment starts on a new page containing its picture from `stage.Show(script).stills()`, its `hook`, its `card`, and every line's `text`, `mood`, `direction`, optional `beat` as the sound, and timecode from `timing.clock(start)` for the line's `timing.timeline(script)` row.
9. Given a segment whose picture and lines would overflow one page, when the book is made, then the segment continues on a following page only at a line boundary and no line is split across pages.
10. Given `facts.json` with sources and sections, when the book is made, then the fact sheet lists for each index the source's `title` and `url` and the matching `sections[index]["lines"]`.
11. Given a readable script whose `segments` list is empty, when the book is made, then it exits 0 and writes the title page, host page and fact sheet with no segment pages.
12. Given a readable script and a `timing.json` whose lines do not match the script's lines, when the book runs, then it exits 2, prints a non-empty message to stderr, and writes no book files.
13. Given a script, when `stage.Show(script).frame(t)` is called at `t = 0` and inside a line, then it returns a PIL image of size 1280x720 and `stage.FPS` is 24.
14. Given a line whose mood is `m`, when a frame is drawn during that line, then `look.norbert` is called with `cx=430`, `cy=262`, `mood=m`, and `free=POSES[m]`.
15. Given a non-empty script, when frames are drawn during the first `LEAD` seconds and during `WALK_OFF` seconds after the last line, then `look.norbert` receives a non-zero `walk`; during a standing line it receives `walk=0.0`.
16. Given a script, when frames are drawn across a long enough interval, then at least one frame calls `look.norbert` with `blink=True` and at least one frame calls it with `blink=False`.
17. Given `Show.mouth` is `None`, when a frame is drawn during a line's speech, then `look.norbert` is called with `talking=True`; during the following beat it is called with `talking=False`.
18. Given a segment with a hook starting at time `S`, when a frame is drawn at `S + 1.0`, then `stage.hook_band` is called with that hook; when a frame is drawn at `S + 3.0` or later, then `stage.hook_band` is not called and the `Safe Mode` plate is drawn.
19. Given a segment with a card, when a frame is drawn at the segment start and later in the same segment, then `stage.card` is called with that segment's card and the card's drawn position changes before settling at its final position.
20. Given a line with text, when frames are drawn across the line, then its caption is filtered through `look.drawable`, uses at most two lines at font size 30, lights words in amber `#F6BA38` only after they have been said, and after the speech shows the line's `beat`; a line without a `beat` key shows no beat.
21. Given any rendered frame, then the basement background is drawn by `stage.background()`, the audience is present in silhouette, and the paper sign reads `Comedy night (booked as maintenance window)`.
22. Given a line whose `beat` contains `laugh`, when frames are drawn during that beat, then the rack lights are not in the same state in every frame; given a `beat` containing `groan`, then the rack lights are drawn red.
23. Given a card with each text field at its `write.CARD_LIMITS` limit, the button at `write.BUTTON_LIMIT`, and wide `W` letters, when `stage.card` draws it, then no non-background ink touches or crosses the 1280x720 frame edge.
24. Given text containing letters DejaVu Sans lacks, when `look.drawable` is called, then those letters are dropped and no missing-glyph box is drawn for stage or book text.
25. Given a script with N segments, when `stage.Show(script).stills()` is called, then it returns N images, one per segment, and returns `[]` for an empty script.
26. Given `shows/tech-daily/tests/test_safe_mode_stage.py` and `shows/tech-daily/tests/test_safe_mode_book.py`, when pytest runs them without network, secrets or model files, then they pass.
27. Given the repository after this change, when `ruff check shows` runs, then it exits clean, and the existing tests still pass.

## Interfaces

All new modules live in `shows/tech-daily/safemode/` and use relative imports, for example `from . import timing`.

`shows/tech-daily/safemode/look.py`:

```python
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont
def drawable(value) -> str
def fit(draw: ImageDraw.ImageDraw, text: str, width: float, start: int, least: int = 14) -> ImageFont.FreeTypeFont
def norbert(img: Image.Image, cx: float, cy: float, mood: str, talking: bool, free, mic, walk: float, blink: bool) -> None
def host_sheet() -> Image.Image
```

`look.py` also holds the approved look colours as module constants: `#7E968C`, `#D6C9AC`, `#F07F2E`, `#5496D6`, `#DE608C`, `#211A26`, `#FAF4E4`, `#2F5DA8`, `#F6BA38`.

`shows/tech-daily/safemode/stage.py`:

```python
FPS: int = 24
LEAD: float = 1.4
WALK_OFF: float = 1.6
END_CARD: float = 3.0

def background() -> Image.Image
def card(img: Image.Image, card: dict) -> None
def hook_band(img: Image.Image, text: str) -> None

class Show:
    rows: list[dict]
    segments: list[dict]
    end: float
    duration: float
    mouth: list[bool] | None

    def __init__(self, script: dict) -> None
    def frame(self, t: float) -> Image.Image
    def stills(self) -> list[Image.Image]
```

`shows/tech-daily/safemode/book.py`:

```python
def make(folder: Path) -> Path
```

`make` returns the PDF path, `<folder>/safe-mode-<folder-name>.pdf`.

`shows/tech-daily/safemode/__main__.py`:

```python
def main(argv: list[str] | None = None) -> int
```

`main` gains a hidden `book` subcommand with a positional `folder` argument of type `Path` and dispatches it to `book.make(folder)`. Like `write`, `book` is not listed in `--help`.

New tests are `shows/tech-daily/tests/test_safe_mode_stage.py` and `shows/tech-daily/tests/test_safe_mode_book.py`, with no `__init__.py`.

## Out of scope

- Voice generation, creating `timing.json`, animation to `.mp4`, audio `.wav`, and posting to video sites.
- Changing `shows/sports-daily`, `bounce-back.yml`, `vdlc-book.yml`, or another show's files.
- New facts, article fetching, opening article pages, or changing feed reading; the book uses the existing `facts.json` and feed sections.
- New character or stage designs, extra coordinates, or extra visual styles; the stage starts from `mockup.py`'s named shapes, colours, positions and poses.
- Committing the pilot's PDF, generated pictures, `.mp4` files or `.wav` files.
- Other languages, real people's voices or faces, logos, and green-on-black.
- Changing requirement pins or adding new dependencies.

## Open questions

- Where the book's logline comes from is not fixed; assumption: use `script.json`'s `logline` and make no new model call. If `logline` is absent, assume empty text.
- How a long segment splits across pages, and which frame is its picture, is not fixed; assumption: start each segment on a new page, continue only at a line boundary when its picture and lines would overflow, and use a representative frame after the hook band.
- The approved design names `look.host_sheet()` without giving its return type or page content; assumption: it returns a PIL image used for the host page.
- A missing or unreadable `facts.json` is not specified; assumption: exit 2 with a message and write no book files, because the book includes a fact sheet.
- A `timing.json` that exists but does not match the script is not specified; assumption: exit 2 with a message and write no book files, following `timing.apply_timing` raising `ValueError`.
- An empty `segments` list is not specified; assumption: the book succeeds with title, host and fact-sheet pages but no segment pages, and `Show.stills()` returns `[]`.
- Exact blink cadence, card slide duration, the red used for groan lights, and the constant names for the look colours are not specified; assumption: these are internal implementation choices, and tests check the observable states above rather than exact timing or names.
