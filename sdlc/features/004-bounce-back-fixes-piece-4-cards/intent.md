<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-4@68fe8fd -->
# Intent: Bounce Back piece 4 — cards and pages that hold their text

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The owner and viewers of the daily Bounce Back episode get cards and book pages built automatically from sports facts. Text can be clipped, drawn as an empty box or appear in the wrong segment, especially when a list title is long or Chinese falls back to the bundled font. That hides jokes and names and makes the published video, Markdown and book look unfinished, so the owner cannot trust the output without checking every card and page.

## Outcome
Every card and book page shows its text completely, with the right text in the right segment, in English and Chinese. `script.json` and `script.md` keep their original letters even when the PDF and animation use a drawable fallback. The change belongs with the existing Bounce Back card, animation and book tooling under `shows/sports-daily/tools/` and its tests.

## Done when
- In the video, Markdown and PDF, two segments with the same name get different card start times, and each PDF page contains only its own segment's lines.
- In Chinese, the PDF and animation draw only text the Chinese font can show or its approved fallback, including lists and dictionary values: `•` becomes `·`, accented Latin letters lose their accent when the plain letter is available, `Šeško •` becomes `Sesko ·`, `Gyökeres` stays unchanged, English list cards keep `•`, Chinese list cards use `·`, and `script.json`/`script.md` keep the originals.
- A list card's title shrinks until it fits the card as the title card does, a 30-letter all-caps list title is no wider than the card, and text checks reject list titles wider than 30 letters, list items wider than 46 and stat labels wider than 75 while the other limits stay and both prompts state the new limits.
- On PDF segment pages, before a block of lines would reach within 16 mm of the bottom, the footer is written and a new page starts with the segment heading; four lines of 44 words in one segment draw no text below 9 mm.
- The existing tests still pass.

## Not in scope
New sports or sources, new voices, a new video format, and the look of Max or the stage. Also not in scope: touching `vdlc-book.yml`, `sdlc.yml`, `sdlc-phase.yml`, `dependabot-monitor.yml`, or anything under `shows/sports-daily/episodes/`; adding a runtime dependency; changing existing functions, arguments or file formats beyond what piece 4 names.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/bounce-back-fixes.md#rules-for-every-piece`
- `docs/bounce-back-fixes.md#facts-the-plan-must-not-guess`
- `docs/bounce-back-fixes.md#done`
- `docs/bounce-back-fixes.md#piece-4`

