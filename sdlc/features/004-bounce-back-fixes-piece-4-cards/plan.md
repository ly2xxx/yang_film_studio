<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-4@26962fd -->
## Approach
Keep the change inside `shows/sports-daily/tools/book.py`, `animate.py`, `write.py` and the existing pytest file: add a zero-based `index` to timeline rows and use it everywhere a segment is selected, add a recursive `book.plain` font fallback that is applied only to Chinese drawing while files keep original letters, fit list-card titles and extend `write.check`/both prompts with the 30/46/75 limits, and break PDF segment pages before a block would cross 16 mm from the bottom.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| In the video, Markdown and PDF, two segments with the same name get different card start times, and each PDF page contains only its own segment’s lines. | 1, 2, 3, 4 | Phase 1 |
| In Chinese, the PDF and animation draw only text the Chinese font can show or its approved fallback, including lists and dictionary values: `•` becomes `·`, accented Latin letters lose their accent when the plain letter is available, `Šeško •` becomes `Sesko ·`, `Gyökeres` stays unchanged, English list cards keep `•`, Chinese list cards use `·`, and `script.json`/`script.md` keep the originals. | 5, 6, 7, 8, 9, 10, 11, 12, 13 | Phase 2 |
| A list card’s title shrinks until it fits the card as the title card does, a 30-letter all-caps list title is no wider than the card, and text checks reject list titles wider than 30 letters, list items wider than 46 and stat labels wider than 75 while the other limits stay and both prompts state the new limits. | 14, 15, 16, 17, 18, 19, 20 | Phase 3 |
| On PDF segment pages, before a block of lines would reach within 16 mm of the bottom, the footer is written and a new page starts with the segment heading; four lines of 44 words in one segment draw no text below 9 mm. | 21, 22 | Phase 4 |
| The existing tests still pass. | 23 | All phases (each Verify runs the full file) |

## Phase 1: Segment identity by index
<!-- phase: 1 -->
<!-- targets: shows/sports-daily/tools/book.py, shows/sports-daily/tools/animate.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/write.py, shows/sports-daily/requirements.txt, shows/sports-daily/episodes/** -->

**Goal:** Duplicate segment names no longer merge timeline rows, card starts, Markdown sections or PDF segment pages.

**Changes:**
- `shows/sports-daily/tools/book.py`
  - `timeline(script: dict) -> list[dict]`: enumerate `script["segments"]` as `for index, segment in enumerate(script["segments"])`; add `"index": index` to every row. Keep the existing `"segment"`, `"line"`, `"start"` and `"seconds"` keys and keep timing arithmetic unchanged except that starts accumulate across segments in list order, never by segment name.
  - `markdown(script: dict, facts: dict | None) -> str`: for each segment position `index`, select rows where `row["index"] == index`; do not compare `row["segment"]` with a name.
  - `build_pdf(folder: Path, script: dict, facts: dict | None, pictures: list[Path], sheet: Path) -> Path`: for each segment position `index`, select rows where `row["index"] == index`; keep the existing segment heading and page layout otherwise.
- `shows/sports-daily/tools/animate.py`
  - `Show.__init__(self, script: dict)`: after `self.rows = book.timeline(script)`, group rows by `row["index"]` into `by_index: dict[int, list[dict]]`. Build `self.segments` by enumerating `script["segments"]` in order and using `by_index.get(index, [])` for each segment’s start. Keep the existing card/hook image creation and `LEAD` addition; only replace any lookup keyed by segment name with the index-keyed list.
- `shows/sports-daily/tests/test_flow.py`
  - Add a module-level test helper `RecordingPdf` with `__init__(self, path)`, `para(self, text, x, y, width, size=10.5, face="Sans", leading=None, colour=(0, 0, 0))`, `image(self, path, x, y_top, width)`, `footer(self, text)`, `page(self)`, `save(self)`, `c`, and `__getattr__` returning a no-op callable, so `build_pdf` can be observed without drawing a real PDF.
  - Add `test_duplicate_segment_names_get_distinct_timeline_and_card_starts` and `test_duplicate_segment_names_keep_markdown_and_pdf_pages_apart`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_duplicate_segment_names_get_distinct_timeline_and_card_starts`: prove spec behaviours 1 and 2. Copy `facts_and_script()`, replace `script["segments"]` with two deep copies of its first segment, set both names to `"Same"`, and set their first line text to `"Alpha unique line."` and `"Beta unique line."`. Assert `book.timeline(script)` returns rows whose `"index"` values are `{0, 1}`, all `isinstance(..., int)`, and the two segments’ first rows have different `"start"` values. Set `book.LATIN_FONTS`, `book.FONT`, `book.FONT_BOLD`, `book.FONT_ITALIC` and `animate.font` to the installed reportlab `Vera.ttf`, `VeraBd.ttf`, `VeraIt.ttf` paths, as existing drawing tests do; construct `animate.Show(script)` and assert `len(show.segments) == 2` and `show.segments[0]["start"] != show.segments[1]["start"]`. Monkeypatch and `tmp_path` clean up automatically.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_duplicate_segment_names_keep_markdown_and_pdf_pages_apart`: prove spec behaviours 3 and 4. Use the same duplicate-name script. Assert `book.markdown(script, facts)` contains `"Alpha unique line."` exactly once and `"Beta unique line."` exactly once. Monkeypatch `book.Pdf` to `RecordingPdf`; call `book.build_pdf(tmp_path, script, facts, [tmp_path / "p.jpg"], tmp_path / "sheet.jpg")`; assert no recorded page text list contains both unique lines. Use `tmp_path` and monkeypatch auto-teardown; the fake image paths need not exist because `RecordingPdf.image` returns its input `y_top`.
- [ ] The full existing `shows/sports-daily/tests/test_flow.py` suite still passes unchanged except for newly added tests.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Chinese drawable text without changing files
<!-- phase: 2 -->
<!-- targets: shows/sports-daily/tools/book.py, shows/sports-daily/tools/animate.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/write.py, shows/sports-daily/requirements.txt, shows/sports-daily/episodes/** -->

**Goal:** Chinese PDF and animation drawing use only drawable text while `script.json` and `script.md` keep their original letters.

**Changes:**
- `shows/sports-daily/tools/book.py`
  - Add `import unicodedata` at the top if absent.
  - Add module-level language state `_LANGUAGE: str = "en"`. In `set_language(lang: str | None) -> None`, set `_LANGUAGE = lang or "en"` before or after setting `FONT`, `FONT_BOLD`, `FONT_ITALIC`; do not change the function signature or return.
  - Add `plain(value: object, has: dict[int, object]) -> object` exactly:
    - `str`: return a cleaned string.
    - `list`: return `[plain(item, has) for item in value]`.
    - `dict`: return `{key: plain(item, has) for key, item in value.items()}`; never transform keys.
    - All other values: return unchanged.
    - For a string character `ch`: if `ord(ch) in has`, keep `ch`; else if `ch == "•"` and `ord("·") in has`, use `"·"`; else `for candidate in unicodedata.normalize("NFKD", ch)` choose the first candidate where `not unicodedata.combining(candidate)` and `ord(candidate) in has`; if no candidate is drawable, keep `ch`.
  - In `build_pdf(...)`, before drawing any text, set `draw_script = plain(script, CJK_FONT.face.charToGlyph)` and `draw_facts = plain(facts, CJK_FONT.face.charToGlyph)` when `_LANGUAGE == "zh"`; otherwise use the originals. Select timeline rows from `draw_script` by `row["index"]`. Also guard `Pdf.para` and `Pdf.footer` by applying the same `plain` to their `text` argument when `_LANGUAGE == "zh"`, so every `drawString`/`drawRightString` text passes through `plain`.
  - Keep `main(...)` writing `script.md` from the original loaded script before any drawing conversion; do not write cleaned text to `script.md` or `script.json`.
- `shows/sports-daily/tools/animate.py`
  - In `main(argv: list[str] | None = None) -> int`, after loading `script` and `facts`, create `draw_script = book.plain(script, book.CJK_FONT.face.charToGlyph)` and `draw_facts = book.plain(facts, book.CJK_FONT.face.charToGlyph)` when the selected language is `"zh"`; otherwise use the originals. Pass the draw copies to `Show` and any drawing helpers. Do not write `script.json` or `script.md`.
  - Preserve English behaviour: do not call `plain` for English, so `•` remains `•`.
- `shows/sports-daily/tests/test_flow.py`
  - Add `test_plain_cleans_bullet_and_accents_recursively`, `test_chinese_pdf_is_drawn_plain_and_markdown_keeps_original_letters`, and `test_chinese_animation_cleans_drawn_script_without_rewriting_files`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_plain_cleans_bullet_and_accents_recursively`: prove spec behaviours 5–8 and 13. Build `has = {ord(c): 1 for c in "·SeskoGyökeres"}`; assert `book.plain("Šeško •", has) == "Sesko ·"`, `book.plain("Gyökeres", has) == "Gyökeres"`, `book.plain("é", {ord("e"): 1}) == "e"`, `book.plain("é", {ord("é"): 1}) == "é"`, `book.plain({"a": ["Šeško •", 3, ""], "b": {"c": "Gyökeres"}}, has) == {"a": ["Sesko ·", 3, ""], "b": {"c": "Gyökeres"}}`, `book.plain([], has) == []`, and `book.plain({}, has) == {}`. Also assert `book.plain("•", {ord("•"): 1}) == "•"` for the English bullet.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_chinese_pdf_is_drawn_plain_and_markdown_keeps_original_letters`: prove spec behaviours 9 and 11. Load `script.json` and `facts.json` from the existing Chinese `ZH` folder without modifying that folder; set one segment line’s `"text"` to `"Šeško •"`. Call `book.set_language("zh")`, monkeypatch `book.Pdf` to `RecordingPdf`, and call `book.build_pdf(tmp_path, script, facts, [tmp_path / "p.jpg"], tmp_path / "sheet.jpg")`. Assert some recorded text contains `"Sesko ·"` and none contains `"Šeško •"`. Assert `book.markdown(script, facts)` still contains `"Šeško •"`. No files under `shows/sports-daily/episodes/` are written; `tmp_path` and monkeypatch auto-clean.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_chinese_animation_cleans_drawn_script_without_rewriting_files`: prove spec behaviours 10, 12 and 13. Copy `script.json`, `facts.json` and a small existing `script.md` from `ZH` into `tmp_path / ZH.name`, change a line’s `"text"` to `"Šeško •"`, record bytes of `script.json` and `script.md`, monkeypatch `animate.Show` with a fake class recording its `script` argument and exposing no-op `stills`, `mix` and `render`, and call `animate.main([str(folder)])`. Assert the fake received `"Sesko ·"` and not `"Šeško •"`, and that both original files are byte-for-byte unchanged. Monkeypatch and `tmp_path` auto-clean.
- [ ] Full existing Chinese and English tests still pass; no file under `shows/sports-daily/episodes/` is modified.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Fitted list titles and width limits
<!-- phase: 3 -->
<!-- targets: shows/sports-daily/tools/book.py, shows/sports-daily/tools/write.py, shows/sports-daily/tests/test_flow.py, shows/sports-daily/README.md -->
<!-- frozen: shows/sports-daily/tools/animate.py, shows/sports-daily/requirements.txt, shows/sports-daily/episodes/** -->

**Goal:** List-card titles fit the card and both generated prompts and `write.check` enforce title 30, item 46 and stat-label 75 while keeping every old limit.

**Changes:**
- `shows/sports-daily/tools/book.py`
  - Add private `def _fit_font(draw: ImageDraw.ImageDraw, text: str, width: float, start: int = 32, bold: bool = True, minimum: int = 1) -> ImageFont.FreeTypeFont:` that starts at `start`, calls `font(size, bold)`, and decreases `size` until `draw.textlength(text, font=fnt) <= width` or `size == minimum`; return the final font.
  - In `screen(img: Image.Image, g: dict) -> None`, in the list-card branch, keep the existing coordinates and branch detection; replace the fixed title font with `_fit_font(ImageDraw.Draw(img), str(g["title"]), x1 - x0 - 50, start=32, bold=True)`. If the title-card branch already has a shrink loop, factor it into `_fit_font` without changing its output.
- `shows/sports-daily/tools/write.py`
  - `check(script: dict, facts: dict) -> tuple[list[str], list[str]]`: keep the signature and all existing checks. In the existing list-card validation, add `width(title) > 30` with a problem beginning `segment {i + 1} card:`; add `width(item) > 46` for each item with a problem beginning `segment {i + 1} card:`; in the existing stat-card validation, add `width(label) > 75` with a problem beginning `segment {i + 1} card:`. Use the existing problem-list ordering and do not replace old messages.
  - `prompt(facts: dict, topic: dict, lang: str = "en", english: dict | None = None) -> str`: keep the signature. In both the English and Chinese returned prompt text add an explicit sentence containing the numerals `30`, `46` and `75` for list-title, list-item and stat-label limits.
- `shows/sports-daily/README.md`: add or update one short sentence in the tool/card-rule notes stating list-card titles are fitted to the card and `write.check` limits list titles to 30, items to 46 and stat labels to 75.
- `shows/sports-daily/tests/test_flow.py`: add `test_list_title_font_shrinks_to_fit_card`, `test_check_uses_list_and_stat_width_limits_and_keeps_existing_limits`, and `test_both_prompts_state_the_new_width_limits`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_list_title_font_shrinks_to_fit_card`: prove spec behaviours 14 and 15. Set `book.LATIN_FONTS`, `book.FONT`, `book.FONT_BOLD` and `book.FONT_ITALIC` to the installed reportlab Vera fonts. Create `img = Image.new("RGB", (1200, 800), "white")` and `draw = ImageDraw.Draw(img)`. Call `fnt = book._fit_font(draw, "A" * 30, 500, start=32, bold=True)` and assert `draw.textlength("A" * 30, font=fnt) <= 500`. Also take a real list card from `facts_and_script()` (first segment card containing `"items"`), monkeypatch `book._fit_font` to record its arguments and return `book.font(10)`, call `book.screen(img, card)`, and assert the recorded `start` is `32` and `text` is the card title. Monkeypatch and `tmp_path` auto-clean.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_check_uses_list_and_stat_width_limits_and_keeps_existing_limits`: prove spec behaviours 16–19. Deep-copy `facts_and_script()`, find the first list card (`"items"` present) and stat card (`"label"` present). For the list card, set `title = "A" * 30` and `items = ["B" * 46]`; assert no returned problem starts with that segment’s `segment {n} card:` and contains a new width message. Then set `title = "A" * 31` and assert a problem starts with `segment {n} card:` and names the title; set one item to `"B" * 47` and assert a problem starts with `segment {n} card:` and names the item. For the stat card, set `label = "C" * 75` and assert no new width problem; set `label = "C" * 76` and assert a problem starts with `segment {n} card:` and names the label. Do not modify existing tests; the existing limit test already in `test_flow.py` proves spec 19 by still passing.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_both_prompts_state_the_new_width_limits`: prove spec behaviour 20. Use `facts, _ = facts_and_script()` and the existing topic dict shape used by `write.write` (at minimum `{"title": "Test", "reason": "Test"}`); assert `"30" in write.prompt(facts, topic, lang="en")`, `"46" in ...`, `"75" in ...`, and the same three numerals are in `write.prompt(facts, topic, lang="zh", english=write.prompt(facts, topic, lang="en"))`.
- [ ] `shows/sports-daily/README.md` mentions the fitted list title and the 30/46/75 limits.
- [ ] Full existing `test_flow.py` suite still passes, including the hand-written English and Chinese sets.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: PDF segment pages break before the footer
<!-- phase: 4 -->
<!-- targets: shows/sports-daily/tools/book.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/animate.py, shows/sports-daily/tools/write.py, shows/sports-daily/README.md, shows/sports-daily/requirements.txt, shows/sports-daily/episodes/** -->

**Goal:** A segment block that would cross 16 mm from the page bottom writes the footer, starts a new page with the segment heading, and never draws text below 9 mm.

**Changes:**
- `shows/sports-daily/tools/book.py`
  - Add `from reportlab.lib.units import mm` if absent.
  - In `build_pdf(...)`, before drawing each line block on a segment page, compute the block height with the existing `wrap_with` and the same `size`, `face`, `leading`, `width` values that will be passed to `Pdf.para`: `lines = wrap_with(lambda s: pdf.c.stringWidth(s, face, size), text, width)` and `height = (leading if leading is not None else size) * len(lines)`. If `y - height < 16 * mm`, call `pdf.footer(footer_text)`, then `pdf.page()`, then redraw the same segment heading on the new page using the existing heading-drawing code, reset `y` to the segment page’s top, and draw the block there. Do not break inside a block; break only before it.
  - Factor the segment heading draw into a local `draw_heading()` closure so the initial page and every new segment page use exactly the same heading call.
- `shows/sports-daily/tests/test_flow.py`
  - Add `test_pdf_segment_breaks_before_footer_and_draws_above_nine_mm`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_pdf_segment_breaks_before_footer_and_draws_above_nine_mm`: prove spec behaviours 21 and 22. Deep-copy `facts_and_script()`, keep one segment, set its `"name"` to `"Same"`, and replace its `"lines"` with four deep copies of its first line whose `"text"` is `" ".join(["word"] * 44)`. Set `book.LATIN_FONTS`, `book.FONT`, `book.FONT_BOLD` and `book.FONT_ITALIC` to the installed reportlab Vera fonts. Create one valid image for `pictures` and one for `sheet` with `Image.new("RGB", (100, 100), "white").save(tmp_path / "p.jpg")` and `... / "sheet.jpg"`. Monkeypatch `reportlab.pdfgen.canvas.Canvas.drawString` and `drawRightString` to append `("text", text, y)` before calling the original; monkeypatch `book.Pdf.footer` and `book.Pdf.page` to append `("footer", text)` and `("page",)` before calling the originals. Call `book.build_pdf(tmp_path, script, facts, [picture], sheet)`. Assert every recorded text event has `y >= 9 * mm`; assert at least one `("footer", ...)` is immediately followed by `("page",)` and then a text event containing `"Same"`. Use `tmp_path` and monkeypatch auto-clean.
- [ ] Full existing `test_flow.py` suite still passes, including all earlier phase tests.
- [ ] No file under `shows/sports-daily/episodes/` is modified.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Phase 1 can change video timing or Markdown/PDF selection if any remaining name-based lookup is missed; `test_duplicate_segment_names_get_distinct_timeline_and_card_starts` and `test_duplicate_segment_names_keep_markdown_and_pdf_pages_apart` catch it.
- Phase 2 can accidentally clean `script.md`/`script.json` or alter English bullets; `test_chinese_pdf_is_drawn_plain_and_markdown_keeps_original_letters`, `test_chinese_animation_cleans_drawn_script_without_rewriting_files` and `test_plain_cleans_bullet_and_accents_recursively` catch it.
- Phase 2 can apply `plain` twice or miss a direct `drawString`; the `Pdf.para`/`Pdf.footer` guard and the recorded PDF text assertions catch it.
- Phase 3 can reject the existing hand-written English or Chinese set, or shrink the title too far; the full file’s existing hand-written-set tests plus `test_list_title_font_shrinks_to_fit_card` and `test_check_uses_list_and_stat_width_limits_and_keeps_existing_limits` catch it.
- Phase 4 can loop on an over-tall block, break after the footer instead of before, or draw below 9 mm; `test_pdf_segment_breaks_before_footer_and_draws_above_nine_mm` catches it.
- README wording is not automatically tested; the Phase 3 review checks the one-sentence update.

## Open questions
- The design does not say whether `"index"` is zero- or one-based; the plan assumes zero-based, matching list position.
- The design does not say what `plain` does when an accented character is absent and its NFKD plain letter is also absent; the plan leaves the original character unchanged.
- The design does not say dictionary keys change; the plan converts dictionary values only and leaves non-string scalars unchanged.
- The plan adds a private `_LANGUAGE` module value in `book.py` because `set_language` is the only language-state hook shown; if the file already exposes equivalent language state, use that instead of adding a second value.
- The plan uses the existing card branches and coordinates in `book.screen`; it does not introduce a new card `type` or a new public function.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/004-bounce-back-fixes-piece-4-cards/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/004-bounce-back-fixes-piece-4-cards`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

