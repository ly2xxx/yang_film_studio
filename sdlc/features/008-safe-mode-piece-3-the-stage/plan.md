<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-3@43f6108 -->
## Approach

Add `look.py` and `stage.py` by porting the approved shapes from `docs/safe-mode/mockup.py`, then add `book.py` and a hidden `book` subcommand. Keep the change inside `shows/tech-daily/safemode/`, reuse `timing.py`, `write.py`, `facts.json` and `script.json`, write only `script.md` and `safe-mode-<episode>.pdf`, and prove each step with new pytest files plus `ruff check shows`.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Running `PYTHONPATH=shows/tech-daily python -m safemode book <folder>` on an episode with a readable `script.json` writes `script.md` and `safe-mode-<episode>.pdf` in that folder and nothing else; a folder without a readable script ends with status 2 and a message. | 1, 2, 3, 4, 12 | 4 |
| The book has a title page with the logline, a host page, one or more pages per segment with its picture, hook, card and every line with mood, direction, sound and timecode (a long segment continuing on a new page), and a fact sheet with each source's name, address and lines; the title page says Norbert is an original character and whether the times are recorded or estimated. | 5, 6, 7, 8, 9, 10, 11 | 3 |
| `stage.py` and `look.py` draw Norbert and the stage from `mockup.py`'s shapes, colours, positions and free poses, including the sign "Comedy night (booked as maintenance window)", and `Show(script).frame(t)` returns 1280x720 frames at FPS 24: he walks on and off, talks, blinks, moves with the mood; captions light word by word (two lines at size 30, amber once said, then the beat), the audience is in silhouette, the hook band shows for a segment's first three seconds then a "Safe Mode" plate, the card slides in, and the rack lights blink on a laugh and turn red on a groan. | 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 25 | 1, 2 |
| A test draws the longest text each card allows, in wide letters, and finds no ink on or past the frame. | 23 | 1 |
| `test_safe_mode_stage.py` and `test_safe_mode_book.py` run under pytest without network, secrets or model files, and `ruff check shows` stays clean. | 24, 26, 27 | 1, 2, 3, 4 |
| The existing tests still pass. | 27 | 4 |

## Phase 1: Look and stage primitives
<!-- phase: 1 -->
<!-- targets: shows/tech-daily/safemode/look.py, shows/tech-daily/safemode/stage.py, shows/tech-daily/tests/test_safe_mode_stage.py -->
<!-- frozen: shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_write.py -->

**Goal:** A reviewer can call `look.background()`-style primitives and see Norbert, the basement set, the sign, the card window, the hook band and a host sheet drawn inside a 1280x720 frame.

**Changes:**
- `shows/tech-daily/safemode/look.py`: create the module with relative import `from . import write`. Define the approved colour constants `WALL = "#7E968C"`, `BEIGE = "#D6C9AC"`, `ORANGE = "#F07F2E"`, `BLUE = "#5496D6"`, `PINK = "#DE608C"`, `INK = "#211A26"`, `CREAM = "#FAF4E4"`, `WINDOW = "#2F5DA8"`, `AMBER = "#F6BA38"`. Define `POSES: dict[str, object] = {mood: <pose from mockup.norbert> for mood in write.MOODS}` plus `"neutral": <neutral pose>`; define `MIC_TALK` and `MIC_REST` as the microphone hand offsets from `mockup.norbert`.
- `look.font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont`: load `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf` or `/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf`.
- `look.drawable(value) -> str`: convert `None` to `""`; keep spaces; for every other character render it with a cached `font(24)` mask and drop it when its bytes equal the mask of `"\U0010FFFF"`, so emoji and Chinese never become boxes.
- `look.fit(draw: ImageDraw.ImageDraw, text: str, width: float, start: int, least: int = 14) -> ImageFont.FreeTypeFont`: try sizes from `start` down to `least`, return the first whose `draw.textlength(text, font=font(size)) <= width`; otherwise return `font(least)`.
- `look.norbert(img: Image.Image, cx: float, cy: float, mood: str, talking: bool, free, mic, walk: float, blink: bool) -> None`: port `docs/safe-mode/mockup.py`'s `norbert` body and shapes. `cx`/`cy` are the head centre. `free` selects arm offsets; `mic` places the microphone hand; `walk` shifts legs/arms; `blink` closes the eyes; `talking` opens the mouth. Keep all drawing inside the 1280x720 image.
- `look.host_sheet() -> Image.Image`: return a new `RGB` image of size `(1240, 1754)`, cream background, heading `"Norbert"`, one portrait drawn with `look.norbert`, and the sentence `"Norbert is an anxious, literal, over-formal basement IT man."`.
- `shows/tech-daily/safemode/stage.py`: create the module with relative imports `from . import look, write`. Define `SIGN = "Comedy night (booked as maintenance window)"`, `PLATE = "Safe Mode"`, `RED = (180, 34, 34)`, and `RACK_LIGHTS`, a list of lamp positions copied from `mockup.stage()`'s racks.
- `stage.background() -> Image.Image`: return a new `RGB` image of size `(1280, 720)`. Port `mockup.stage()`'s wall, two beige racks with amber lamps, three bunting cables in orange/blue/pink, the paper sign reading `SIGN`, and audience silhouettes in `look.INK` along the bottom. Do not invent new stage coordinates.
- `stage.card(img: Image.Image, card: dict) -> None`: draw the monitor and trolley from `mockup.monitor()` on the right, then a window with a `look.WINDOW` title bar, close box and a button. Iterate `card.items()` in insertion order and skip `"type"`; treat the first string value as the title bar, the last string value as the button, and all remaining string values as body lines. Use `look.drawable`, `look.fit` and wrapping; keep every mark inside the monitor screen and at least 24 px from every frame edge.
- `stage.hook_band(img: Image.Image, text: str) -> None`: draw an amber warning strip with a triangle near the top and fit `look.drawable(text)` inside it.
- `shows/tech-daily/tests/test_safe_mode_stage.py`: add `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))`, then import `from safemode import look, stage, write`. Use `tmp_path` only where a file is needed; no network, secrets or model files.

**Definition of done:**
- [ ] `test_safe_mode_stage.py`, test `test_drawable_drops_missing_glyphs`: `look.drawable("Safe Mode 😀 中文 ok")` contains `"Safe Mode"` and `"ok"`, and does not contain `"😀"` or `"中"`.
- [ ] `test_safe_mode_stage.py`, test `test_font_fit_reduces_size`: `look.fit(draw, "W" * 200, 200, 32, 14).size <= 32` and the fitted text measures no wider than 200 px.
- [ ] `test_safe_mode_stage.py`, test `test_norbert_draws_inside_the_frame`: draw `look.norbert` on a `(1280, 720)` cream image with `cx=430`, `cy=262`, `mood=next(iter(write.MOODS))`, `free=look.POSES[mood]`, both `blink` values and both `talking` values; assert the image changes away from cream and no exception is raised.
- [ ] `test_safe_mode_stage.py`, test `test_background_has_size_sign_and_audience`: `stage.background().size == (1280, 720)`, `stage.SIGN == "Comedy night (booked as maintenance window)"`, and the bottom 120 rows contain at least 100 pixels equal to `ImageColor.getrgb(look.INK)`.
- [ ] `test_safe_mode_stage.py`, test `test_card_at_limits_keeps_ink_inside_frame`: build `card = {"type": "card", **{key: "W" * int(limit) for key, limit in write.CARD_LIMITS.items()}}`, then `card["button"] = "W" * write.BUTTON_LIMIT`; draw it on a cream `(1280, 720)` image; assert every pixel on the four frame edges still equals `ImageColor.getrgb(look.CREAM)`.
- [ ] `test_safe_mode_stage.py`, test `test_hook_band_draws_amber_strip`: draw `stage.hook_band(img, "A hook")` on a cream image; assert at least one pixel in the top 120 rows equals `ImageColor.getrgb(look.AMBER)`.
- [ ] `test_safe_mode_stage.py`, test `test_host_sheet_is_a_page`: `look.host_sheet().size == (1240, 1754)` and the image is not blank.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_stage.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Show frames
<!-- phase: 2 -->
<!-- targets: shows/tech-daily/safemode/stage.py, shows/tech-daily/tests/test_safe_mode_stage.py -->
<!-- frozen: shows/tech-daily/safemode/look.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_write.py -->

**Goal:** `stage.Show(script).frame(t)` renders the whole 24 FPS stage, including walking, talking, blinking, mood, captions, hook/plate, sliding card, rack lights, audience and sign, and `stills()` returns one frame per segment.

**Changes:**
- `shows/tech-daily/safemode/stage.py`: add `FPS: int = 24`, `LEAD: float = 1.4`, `WALK_OFF: float = 1.6`, `END_CARD: float = 3.0`, `CAPTION_SIZE: int = 30`.
- Add `Show.__init__(self, script: dict) -> None`: store `self.segments = list(script.get("segments") or [])`; call `timing.timeline(script)` via `from . import timing`; build `self.rows` by copying each row and setting `start = row["start"] + LEAD` and `speech = timing.speech_seconds(row["line"])`; set `self.end = max((row["start"] + row["seconds"] for row in self.rows), default=LEAD)`; set `self.duration = self.end + WALK_OFF + END_CARD`; set `self.mouth = None`; build `self._spans`, one dict per segment with keys `index`, `start`, `end`, `segment`, `rows`, where `start` is the first row's shifted start and `end` is the last row's shifted start plus `seconds`.
- Add `Show.frame(self, t: float) -> Image.Image`: start with `img = background()`. Draw rack lights when the active line's beat interval is running: `t >= row["start"] + row["speech"] + 0.35` and `t < row["start"] + row["seconds"]`; call `_rack_state(row["line"].get("beat", ""), t)` and `_draw_rack(img, state)`. Draw a segment card before Norbert: when a span contains `t`, create an RGBA layer, call `stage.card(layer, span["segment"]["card"])` when the segment has a `card`, and paste it at `x = round(300 * (1 - min(1.0, max(0.0, (t - span["start"]) / 0.6))))`, `y = 0`; at `t >= span["start"] + 0.6` the offset is `0`. Draw `look.norbert` with keyword arguments `img=img`, `cx=430`, `cy=262`, `mood=mood`, `talking=talking`, `free=look.POSES[mood]`, `mic=look.MIC_TALK if talking else look.MIC_REST`, `walk=walk`, `blink=blink`. Draw `_caption(img, row, t)` for the active row. Draw the hook/plate after Norbert: for a containing span, if `t < span["start"] + 3.0` call `hook_band(img, span["segment"].get("hook", ""))`, otherwise call `_plate(img)`.
- Frame state rules: `walk` is `max(0.0, 1.0 - t / LEAD)` for `t < LEAD`, `min(1.0, max(0.0, (t - self.end) / WALK_OFF))` for `t >= self.end` and `t < self.end + WALK_OFF`, `1.0` after that, and `0.0` otherwise. `mood` is the active row's `line.get("mood", "neutral")`, else the first or last row's mood, else `"neutral"`. `talking` is `True` during `row["start"] <= t < row["start"] + row["speech"]` when `self.mouth is None`; otherwise `bool(self.mouth[min(max(0, int(t * FPS)), len(self.mouth) - 1)])`; `False` outside speech. `blink` is `(t % 3.2) < 0.12`.
- Add `_caption_state(row: dict, t: float) -> tuple[list[list[tuple[str, bool]]], str | None]`: split `look.drawable(row["line"].get("text", ""))` with `timing.tokens`; wrap at `CAPTION_SIZE` into at most two lines, merging any overflow into the second line; mark word `i` said when `t - row["start"] >= row["speech"] * (i + 1) / max(1, len(words))`; set beat text to `look.drawable(row["line"].get("beat", ""))` only when `t - row["start"] >= row["speech"] + 0.35`, else `None`. `_caption` draws each word with `look.AMBER` when said and `look.CREAM` otherwise, at `CAPTION_SIZE`, and draws the beat text in `look.AMBER` after speech.
- Add `_rack_state(beat: str, t: float) -> str`: return `"red"` when `"groan"` is in `beat.lower()`, return `"on"` when `"laugh"` is in `beat.lower()` and `int(t * 4) % 2 == 0`, return `"off"` for a laugh otherwise, and return `""` for no beat.
- Add `_plate(img: Image.Image) -> None`: draw the small `PLATE` text in a window-blue rectangle near the hook position, using `look.drawable` and `look.font`.
- Add `Show.stills(self) -> list[Image.Image]`: return `[]` when `self.segments` is empty; for each span return `self.frame(min(span["start"] + 3.5, max(span["start"], span["end"] - 0.1)))`, so the picture is after the hook band when the segment is long enough.
- Extend `shows/tech-daily/tests/test_safe_mode_stage.py` with the tests below. Use a local helper that builds a script with `{"logline": "", "end_card": "", "segments": [{"name": "One", "hook": "A hook", "card": {"type": "card", "title": "T", "button": "B"}, "lines": [{"text": "Hello there.", "mood": mood, "direction": "waves", "beat": "audience laughs"}]}]}` where `mood = next(iter(write.MOODS))`.

**Definition of done:**
- [ ] `test_safe_mode_stage.py`, test `test_frame_size_and_fps`: `stage.FPS == 24` and `stage.Show(script).frame(0).size == (1280, 720)`.
- [ ] `test_safe_mode_stage.py`, test `test_norbert_position_mood_and_free_pose`: monkeypatch `look.norbert` to record keyword arguments; call `show.frame(show.rows[0]["start"] + 0.1)`; assert `cx == 430`, `cy == 262`, `mood == script["segments"][0]["lines"][0]["mood"]`, and `free is look.POSES[mood]`.
- [ ] `test_safe_mode_stage.py`, test `test_walk_on_standing_and_walk_off`: monkeypatch `look.norbert`; assert `walk > 0` at `t = 0.2`, `walk == 0.0` during the first line after `LEAD`, and `walk > 0` at `show.end + 0.1`.
- [ ] `test_safe_mode_stage.py`, test `test_blinks_true_and_false`: monkeypatch `look.norbert`; iterate `t` from `0` to `show.duration` in steps of `1 / stage.FPS`; assert both `blink=True` and `blink=False` were seen.
- [ ] `test_safe_mode_stage.py`, test `test_talking_during_speech_and_beat`: with `show.mouth is None`, monkeypatch `look.norbert`; assert `talking=True` at `row["start"] + 0.1` and `talking=False` at `row["start"] + row["speech"] + 0.5`.
- [ ] `test_safe_mode_stage.py`, test `test_hook_band_then_safe_mode_plate`: monkeypatch `stage.hook_band` and `stage._plate`; call `show.frame(span_start + 1.0)` and assert `hook_band` was called with the segment hook; clear both; call `show.frame(span_start + 3.0)`; assert `hook_band` was not called and `_plate` was called.
- [ ] `test_safe_mode_stage.py`, test `test_card_slides_in`: build a script with a card; compare `show.frame(span_start + 0.01)` and `show.frame(span_start + 0.7)`; find the leftmost changed pixel from `stage.background()` in the region `x >= 700`, `200 <= y <= 500`; assert the first left edge is greater than the settled left edge.
- [ ] `test_safe_mode_stage.py`, test `test_caption_state_lights_words_and_beat`: call `stage._caption_state(row, row["start"] + 0.05)` and assert all `said` are `False`, `len(lines) <= 2`, and `stage.CAPTION_SIZE == 30`; call at `row["start"] + row["speech"] + 0.5` and assert all words are said and the returned beat equals `look.drawable(row["line"]["beat"])`.
- [ ] `test_safe_mode_stage.py`, test `test_caption_without_beat_has_no_sound`: remove `beat` from the line; call `stage._caption_state` after speech; assert the second return value is `None`.
- [ ] `test_safe_mode_stage.py`, test `test_background_is_called_and_audience_is_drawn`: monkeypatch `stage.background` with a wrapper that counts calls; call `show.frame(0)`; assert the count is `1`; separately assert `stage.SIGN == "Comedy night (booked as maintenance window)"` and bottom-row ink pixels exist as in Phase 1.
- [ ] `test_safe_mode_stage.py`, test `test_rack_lights_laugh_and_groan`: assert `stage._rack_state("audience laughs", 0.0) != stage._rack_state("audience laughs", 0.25)` and `stage._rack_state("audience groans", 0.0) == "red"`.
- [ ] `test_safe_mode_stage.py`, test `test_stills_returns_one_image_per_segment_and_empty_list`: `len(stage.Show(two_segment_script).stills()) == 2`; every image is `(1280, 720)`; `stage.Show({"segments": []}).stills() == []`.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_stage.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Script book
<!-- phase: 3 -->
<!-- targets: shows/tech-daily/safemode/book.py, shows/tech-daily/tests/test_safe_mode_book.py -->
<!-- frozen: shows/tech-daily/safemode/look.py, shows/tech-daily/safemode/stage.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_write.py -->

**Goal:** `book.make(folder)` turns a readable `script.json`, `facts.json` and optional `timing.json` into only `script.md` and `safe-mode-<folder-name>.pdf`, with the required title, host, segment and fact-sheet pages.

**Changes:**
- `shows/tech-daily/safemode/book.py`: create with relative imports `from . import look, stage, timing, write`. Define `PAGE = (1240, 1754)`, `MARGIN = 80`, and `make(folder: Path) -> Path`.
- `make` must read `<folder>/script.json` with `json.loads`; raise `ValueError("No readable script.json")` when the file is missing, invalid JSON, not a dict, or `segments` is not a list. Read `<folder>/facts.json`; raise `ValueError("No readable facts.json")` when missing, invalid JSON, not a dict, or `sources`/`sections` are not lists. Call `timing.apply_timing(folder, script)` before building anything; let its `ValueError` propagate. Validate and render everything before writing either output file.
- `make` returns `folder / f"safe-mode-{folder.name}.pdf"`. It writes `<folder>/script.md` and that PDF only. Use `tempfile.TemporaryDirectory()` outside the episode folder to hold stage stills as JPEGs; no temporary file may be left in `folder`.
- Build one `stage.Show(script)` and call `stills()` once. Build `rows = timing.timeline(script)` after timing is applied; group rows by `row["index"]` for line timecodes. Build a page layout list with kinds `"title"`, `"host"`, `"segment"` and `"facts"`.
- Title page: cream page, heading `Safe Mode`, episode name, `look.drawable(script.get("logline", ""))`, the exact sentence `Norbert is an original character.`, and either `Times are recorded.` when `timing.json` was applied or `Times are estimated.` when it was not.
- Host page: use `look.host_sheet()` as the page image. If its size differs from `PAGE`, paste it centred on a cream page without changing aspect ratio.
- Segment page: start every segment on a new page with the segment name, its stage still from `stills()[index]` resized into a 16:9 box inside the margins, `Hook: <hook>`, and `Card: <first string value>` plus the remaining card text. Then render each line as one atomic block: `timing.clock(row["start"])`, `look.drawable(line.get("text", ""))`, `mood: <mood>`, `direction: <direction>`, and `sound: <beat>` only when a `beat` key exists. If the next line block would exceed the bottom margin, start a continuation page for the same segment before that line; never split a line block across pages. Continuation pages repeat the segment name with `(continued)` and contain lines only.
- Fact sheet: start a new page after all segments. For every index in `facts["sources"]`, print the source `title`, source `url`, and every string in `facts["sections"][index].get("lines", [])`. Continue onto new fact pages at item boundaries if needed.
- Markdown: produce the same page sequence with `---` between pages. Title, host, segment and fact content must use the same strings and line blocks as the PDF; each segment page starts with `## <name>`, and every line block is one Markdown bullet plus indented mood/direction/sound lines. Use `look.drawable` for every script or fact string. Include a textual `[Stage picture]` marker on the first segment page; do not write an image file.
- PDF: render each layout page to an RGB `PIL.Image` of `PAGE`, paste the temporary JPEG stills, and save all pages with `pages[0].save(pdf_path, "PDF", save_all=True, append_images=pages[1:], resolution=150.0)`. Use only Pillow, already used by the package.
- `shows/tech-daily/tests/test_safe_mode_book.py`: add `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))`, import `from safemode import book, look, timing, write`, and use `tmp_path` for every case.

**Definition of done:**
- [ ] `test_safe_mode_book.py`, test `test_make_writes_only_md_and_pdf`: create `tmp_path / "episode-1"` with a minimal readable `script.json` and `facts.json`; call `book.make(folder)`; assert the return path is `folder / "safe-mode-episode-1.pdf"`, `script.md` and that PDF exist, the PDF starts with `b"%PDF"`, and `{p.name for p in folder.iterdir()} == {"script.json", "facts.json", "script.md", "safe-mode-episode-1.pdf"}`.
- [ ] `test_safe_mode_book.py`, test `test_title_host_segment_and_fact_sheet_content`: use a script with `logline`, one segment with `hook`, `card` and a line with `text`, `mood`, `direction` and `beat`, and facts with one source and one section line; assert `script.md` contains the logline, `Norbert is an original character.`, `Times are estimated.`, a host heading before the segment heading, the segment hook, card text, line text, mood, direction, beat, `timing.clock(row_start)`, source title, source url and fact line.
- [ ] `test_safe_mode_book.py`, test `test_times_recorded_when_timing_matches`: write a matching `timing.json` with one entry per line, call `book.make`, and assert `script.md` contains `Times are recorded.` and not `Times are estimated.`.
- [ ] `test_safe_mode_book.py`, test `test_timing_mismatch_is_refused_without_book_files`: write `timing.json` with a different number of lines; assert `pytest.raises(ValueError)` from `book.make`; assert neither `script.md` nor the PDF exists.
- [ ] `test_safe_mode_book.py`, test `test_missing_or_bad_facts_is_refused_without_book_files`: remove `facts.json` or write invalid JSON; assert `pytest.raises(ValueError)`; assert no book files.
- [ ] `test_safe_mode_book.py`, test `test_bad_script_is_refused_without_book_files`: parametrize no `script.json`, invalid JSON, `{}` without `segments`, and `{"segments": {}}`; assert `pytest.raises(ValueError)`; assert no book files.
- [ ] `test_safe_mode_book.py`, test `test_empty_segments_writes_title_host_and_facts_only`: use `{"segments": []}`; `book.make` succeeds; `script.md` contains the title, host and fact sheet, contains no `## ` segment heading, and the PDF exists.
- [ ] `test_safe_mode_book.py`, test `test_long_segment_continues_at_line_boundary`: build a segment with 60 short lines; call `book.make`; read the PDF bytes and assert the regex count of `rb"/Type\s*/Page\b"` is greater than 3; assert every line's text appears whole in `script.md` and that any `---` page break in the segment occurs before a bullet, not inside one.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_book.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Book command integration and regression
<!-- phase: 4 -->
<!-- targets: shows/tech-daily/safemode/__main__.py, shows/tech-daily/tests/test_safe_mode_book.py -->
<!-- frozen: shows/tech-daily/safemode/book.py, shows/tech-daily/safemode/look.py, shows/tech-daily/safemode/stage.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_write.py -->

**Goal:** The hidden `python -m safemode book <folder>` command returns 0 and writes the two book files on a valid folder, returns 2 with a non-empty stderr message on every refused folder, and the existing suite and ruff stay green.

**Changes:**
- `shows/tech-daily/safemode/__main__.py`: add `from . import book`. In `main(argv)`, add a subparser named `book` with `help=argparse.SUPPRESS`, `dest` set by the existing subparsers, and one positional `folder` argument with `type=Path`. Do not list `book` in `--help`; do not change the existing `find` and `pick` help text.
- Dispatch in `main` before the existing commands: `if args.command == "book": try: book.make(args.folder) except (OSError, ValueError) as error: print(str(error) or "No readable script.json", file=sys.stderr); return 2; return 0`.
- Extend `shows/tech-daily/tests/test_safe_mode_book.py` with CLI tests. Import `main` from `safemode.__main__`; use `capsys` for stderr; use `pytest.raises(SystemExit)` for `--help`.

**Definition of done:**
- [ ] `test_safe_mode_book.py`, test `test_help_still_lists_only_find_and_pick`: run `with pytest.raises(SystemExit): main(["--help"])`; read stdout; assert `"find"` and `"pick"` are present, and `"book"` and `"write"` are absent.
- [ ] `test_safe_mode_book.py`, test `test_book_command_writes_and_returns_zero`: create a valid episode folder; assert `main(["book", str(folder)]) == 0`; assert `script.md` and `safe-mode-<folder-name>.pdf` exist.
- [ ] `test_safe_mode_book.py`, test `test_book_command_refuses_bad_folders_with_status_two`: parametrize missing `script.json`, invalid `script.json`, `{}` without `segments`, missing `facts.json`, and a mismatched `timing.json`; for each assert `main(["book", str(folder)]) == 2`, `capsys.readouterr().err != ""`, and no `script.md` or PDF exists.
- [ ] `test_safe_mode_book.py`, test `test_book_command_overwrites_existing_book`: pre-create `script.md` and the PDF with old bytes; run `main`; assert both files changed and still only the four episode files exist.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_book.py -v
python -m pytest shows/tech-daily/tests/test_safe_mode_stage.py -v
python -m pytest -q
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks

- Porting `mockup.py` shapes may drift from the approved look. Phase 1's colour, sign, audience and card-edge tests catch the visible parts; Phase 2's frame tests catch Norbert position and free-pose wiring.
- `Show` time handling can be off by `LEAD`, `WALK_OFF` or the 0.35 s beat gap. Phase 2's walk, talking, hook/plate, caption-beat and stills tests would catch it.
- Card field names are not quoted in the facts. The plan avoids guessing by iterating `write.CARD_LIMITS` and card insertion order; Phase 1's limit test and Phase 3's real-script test catch layout failures.
- The book could leave a temp file or write partial output. Phase 3's exact folder-set test and refusal tests catch it.
- The PDF writer could add a dependency or embed unsupported text. Phase 3 uses Pillow, already used, and `look.drawable` is applied before drawing.
- Adding the `book` subparser could expose it in `--help` or break the existing CLI test. Phase 4's help test and the frozen existing test catch it.

## Open questions

- None blocking. The plan assumes `write.CARD_LIMITS` is a mapping of field names to integer limits and `write.MOODS` is iterable; it reads both at runtime rather than hard-coding their contents.
- Assumption: `look.host_sheet()` returns a `(1240, 1754)` PIL image so it can be the host page directly; `book.make` still pastes and centres any other size.
- Assumption: Pillow's multi-page PDF save is available, because it is already used by the package and no new dependency is permitted; stage stills are cached as JPEGs in a `TemporaryDirectory` outside the episode folder.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/008-safe-mode-piece-3-the-stage/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/008-safe-mode-piece-3-the-stage`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

