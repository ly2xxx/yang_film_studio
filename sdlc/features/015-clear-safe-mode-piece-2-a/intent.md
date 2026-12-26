<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#done,docs/safe-mode-clear.md#piece-2@4ca5c5e -->
# Intent: Clear Safe Mode Piece 2 — A Plain Opening

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
A viewer who starts Safe Mode without reading the article or its headline can meet a joke about an unnamed thing, or a comparison borrowed from the article that assumes context they do not have. The opening then costs them the joke and costs the show clarity, because the first lines have not yet said who did what or why it matters.

## Outcome
Safe Mode is written for a viewer who knows only the banner and what Norbert has said so far. The first two lines across the set say who did what and why it matters, naming the company or product; a joke may end them. A thing gets its real name before a funny one, borrowed article or headline wording says whose it is, the article’s writer is “a writer” or “they” and never Norbert or an unsupported “he” or “she”, and each segment opens with an unheard fact unless none is left; the same fact is not retold except in the callback. The prompt asks the model to read the whole set as that viewer before answering and rewrite any line that needs something not said yet. The change belongs in the Safe Mode show’s `checks.py` and `prompts.py`; a banner name that the opening never uses is refused with a message that says what to write.

## Done when
- The prompt has an `A VIEWER WHO KNOWS NOTHING` part after `FACTS`, and the `CRAFT` sentence becomes “The first two lines are plain, then a laugh about every ten seconds.”
- The check finds a company or product name from the banner under the approved rules: at least 3 letters, capitalized inside the sentence rather than at its start or after `.`, `!`, `?`, `:`, `…`, an opening quote or bracket; it may also come from a section’s lines; a final `'s` or `’s` is dropped; “Norbert” is never the name; and no qualifying name returns nothing.
- When a banner has such a name, the set is refused unless one of its first two lines uses that name as a whole word in any case; the refusal tells the model to name it there and to say what happened in plain words. A banner with no name adds no such refusal, and the first two lines are counted across the whole set.
- The approved examples pass: “Google” is found in `A Google smoke alarm says it has expired.` when the facts say the alarm was a Google Nest Protect; sentence-starting “Only” and “The” are never names; `Microsoft's` is found as `Microsoft` even when the facts only start a sentence with it; a name in line 1 or 2 passes, in line 3 is refused, and matching is case-insensitive; the pilot passes.
- The 2026-12-25 smoke-alarm episode with the logline `Ars Technica: A Google smoke alarm says it has expired.` gets the refusal because its first two lines never say Google.
- The existing tests still pass.

## Not in scope
- The other show in `shows/`, the engine, the workflows, the voice, the cards, new news sources, or reading an article’s page.
- Changes to `stage.py`, `sources.py`, `README.md`, the approved look, or the banner’s visual treatment.
- Editing the pilot’s script or any committed episode, or refilming old episodes; the pilot is only checked to keep passing.
- New rules beyond the opening and naming behaviour described above.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/safe-mode-clear.md#rules-for-every-piece`
- `docs/safe-mode-clear.md#facts-the-plan-must-not-guess`
- `docs/safe-mode-clear.md#done`
- `docs/safe-mode-clear.md#piece-2`

