<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-4@5001f7a -->
## Summary
Bounce Back cards, animation, Markdown and PDF pages now select each segment by an added row `index` rather than by segment name, so duplicate names no longer mix text or card times. Chinese PDF and animation drawing applies a new `book.plain` fallback, list-card titles shrink to fit, `write.check` gains three width limits, both prompts state them, and PDF segment pages break before the footer.

## Behaviour
1. Given a script with two segments that share one `name`, when `book.timeline(script)` returns rows, then every row has an integer `"index"` equal to that segment’s zero-based position, and the rows for the two segments have different `"start"` values.
2. Given the same duplicate-name script, when `animate.Show(script)` builds `self.segments`, then the two segment entries have different `start` values.
3. Given the same duplicate-name script, when `book.markdown(script)` writes the two segments, then each segment’s Markdown contains only lines from rows whose `"index"` matches that segment’s position.
4. Given the same duplicate-name script, when `book.build_pdf(folder, script, facts, pictures, sheet)` builds the segment pages, then each segment page contains only lines from rows whose `"index"` matches that segment’s position.
5. Given `has` contains `·`, `S`, `e`, `s`, `k`, `o` and lacks `•` and `Š`, when `book.plain("Šeško •", has)` is called, then it returns `"Sesko ·"`.
6. Given `has` contains every character of `"Gyökeres"`, when `book.plain("Gyökeres", has)` is called, then it returns `"Gyökeres"` unchanged.
7. Given a string, list or dict value, when `book.plain(value, has)` processes it, then strings are converted recursively, lists keep their order, dicts keep their keys and only their values are converted, non-string scalars are unchanged, and empty strings, lists and dicts stay empty.
8. Given an accented letter absent from `has` whose NFKD plain letter is in `has`, when `book.plain(letter, has)` is called, then it returns the plain letter; given the accented letter is already in `has`, then it returns the letter unchanged.
9. Given a Chinese script and facts, when `book.main` builds the PDF, then every string passed to reportlab drawing has first gone through `book.plain` with the `CJK_FONT` character map.
10. Given a Chinese script and facts, when `animate.main` builds the cards, then every string used in the cards has first gone through `book.plain` with the `CJK_FONT` character map.
11. Given a Chinese script containing `"Šeško •"`, when `book.main` writes `script.md` and the PDF, then `script.md` and the existing `script.json` still contain `"Šeško •"`, while the PDF drawing receives `"Sesko ·"`.
12. Given a Chinese script, when `animate.main` runs, then `script.json` and `script.md` are not rewritten with the cleaned text and keep their original letters.
13. Given an English list card with bullet `•`, when `book.main` or `animate.main` draws it, then the bullet remains `•`; given a Chinese list card, when either draws it, then the bullet is `·`.
14. Given a list-card title, when `book.screen` draws it starting at font size 32, then it reduces the font size only until the measured title width is no greater than `x1 - x0 - 50`.
15. Given a 30-letter all-caps list-card title, when `book.screen` draws it on the list card, then its measured width is no greater than `x1 - x0 - 50`.
16. Given an otherwise valid script whose list-card title has `write.width` 30, when `write.check(script, facts)` runs, then no problem names that title as too wide; given width 31, then a problem starts with that title’s place, for example `segment 1 card:`.
17. Given an otherwise valid script whose list item has `write.width` 46, when `write.check(script, facts)` runs, then no problem names that item as too wide; given width 47, then a problem names that item’s place.
18. Given an otherwise valid script whose stat-card label has `write.width` 75, when `write.check(script, facts)` runs, then no problem names that label as too wide; given width 76, then a problem names that label’s place.
19. Given a script that exceeds an existing `write.check` limit not named in this piece, when `write.check(script, facts)` runs, then that existing problem is still reported.
20. Given `write.prompt(facts, topic, lang="en")` and `write.prompt(facts, topic, lang="zh", english=english)`, when each prompt is generated, then both state the list-title limit 30, list-item limit 46 and stat-label limit 75.
21. Given a segment page where the next line block’s `wrap_with` height would cross 16 mm from the bottom, when `book.build_pdf` draws that block, then it writes the footer first, starts a new page with the same segment heading, and draws the block on the new page.
22. Given one segment with four lines of 44 words, when `book.build_pdf` draws the segment pages, then no `drawString` or `drawRightString` call has a y coordinate below 9 mm from the page bottom.
23. Given the existing `shows/sports-daily/tests/test_flow.py` suite, when it runs after this change, then every pre-existing test still passes.

## Interfaces
- `shows/sports-daily/tools/book.py`
  - `timeline(script) -> list[dict]` (existing): every returned row now includes `"index": int`; the existing keys `"segment"`, `"line"`, `"start"` and `"seconds"` keep their current shapes.
  - `plain(value, has) -> object` (new): `value` is a JSON value; returns a cleaned `str` for a string, a same-order `list` for a list, a same-key `dict` for a dict, and the value unchanged for non-string scalars. `has` is the font face’s `charToGlyph` mapping keyed by code point.
  - `markdown(...)` (existing signature unchanged): selects a segment’s rows by `row["index"]`.
  - `screen(...)` (existing signature unchanged): the list-card branch shrinks the title from 32 until it fits `x1 - x0 - 50`.
  - `build_pdf(folder, script, facts, pictures, sheet) -> Path` (existing signature unchanged): selects rows by `row["index"]`, applies `plain` to drawing for `zh`, and breaks segment pages before the footer when the next block would cross 16 mm from the bottom.
  - `main(...) -> int` (existing signature unchanged): writes `script.md` with original letters, then builds the PDF with `plain` for `zh`.
- `shows/sports-daily/tools/animate.py`
  - `Show(script)` (existing signature unchanged): uses `row["index"]` to group rows, so duplicate segment names get distinct card starts.
  - `main(...)` (existing signature unchanged): applies `plain` to the script and facts for `zh` before drawing.
- `shows/sports-daily/tools/write.py`
  - `check(script: dict, facts: dict) -> tuple[list[str], list[str]]` (existing signature unchanged): enforces list-title width 30, list-item width 46 and stat-label width 75, and keeps all existing limits.
  - `prompt(facts: dict, topic: dict, lang: str = "en", english: dict | None = None) -> str` (existing signature unchanged): both the English and Chinese returned prompts state 30, 46 and 75.
- `shows/sports-daily/tests/test_flow.py`: the automated tests for every criterion above live here, in the existing pytest style, without network, model, secrets, ffmpeg or system fonts.

## Out of scope
New sports or sources, new voices, a new video format, and the look of Max or the stage. Touching `.github/workflows/vdlc-book.yml`, `sdlc.yml`, `sdlc-phase.yml`, `dependabot-monitor.yml`, or anything under `shows/sports-daily/episodes/`. Adding a runtime dependency, changing `requirements.txt`, changing existing function arguments or file formats beyond what piece 4 names, or weakening or deleting an existing test.

## Open questions
- The design says `index` is the segment’s position but does not say whether it is zero- or one-based; I assumed zero-based, matching the segment’s list position.
- The design says `plain` returns text the font can draw but does not say what to do with a character absent from `has` when its NFKD plain letter is also absent; I assumed such a character is left unchanged, because no removal or replacement rule is given.
- The design says `plain` applies to dictionary values; I assumed dictionary keys are never transformed and non-string scalar values pass through unchanged.
