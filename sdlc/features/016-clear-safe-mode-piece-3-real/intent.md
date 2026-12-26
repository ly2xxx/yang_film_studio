<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,intent.md,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#done,docs/safe-mode-clear.md#piece-3@96af033 -->
# Intent: Real news first in Safe Mode

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Safe Mode is a daily show, but its source window only reaches back two days, so a slow week can leave too few usable articles and an empty or thin evening. When personal columns or opinion are mixed in with real news, the freshest thing that actually happened can also lose the top slot. If the column check only counts capitalised `my`, `me`, `myself` and `mine`, a personal column written in small letters can pass as news and push the freshest real story down. That costs viewers a reliably current show and costs the owner a run that may fail to find a story.

## Outcome
The show prefers real news, then news up to four days old, and treats a personal column as a last resort, so an evening is not left empty when only a column is available. It recognises a writer's own column consistently, counting `my`, `me`, `myself` and `mine` in small letters as well as with a capital first letter, keeps the no-model fallback useful, and lets the prompt prefer dated real news with enough separate facts. The README and `sources.py` docstring describe the four-day window and the group order; the work belongs in `shows/tech-daily` (`sources.py`, `prompts.py`, `README.md`, and `tests/test_safe_mode_sources.py`).

## Done when
- `sources.read` keeps four days (`HOURS = 96`): 95-hour-old items are kept, 97-hour-old items are not, and the old 48-hour test is updated to 96.
- `sources.column(item)` is true only for a writer's own column: at least three of `I`, `my`, `me`, `myself`, `mine` outside quotation marks, with `I` only as a capital (including `I'm` and `I’ve`, but not initials before a full stop), and `my`, `me`, `myself` and `mine` counting in small letters as well as with a capital first letter at the start of a sentence; quotes, `AI`, and ordinary news do not count.
- With a fixed `now`, `sources.arrange` puts stories in fresh news (newest item at most `FRESH` = 48 hours old), older news, then columns (every non-Hacker News item is a column and there is at least one), preserving arrival order; a lone column is still listed, and without the model the list is still every Ars Technica item with enough text, newest first, then the same groups.
- After an episode about AI, `arrange` moves the first non-AI, non-column story to the top; if there is none, nothing moves, and a column is never lifted.
- `prompts.TOPICS` asks for real news (something that happened, was launched, decided, found, or went wrong), at least five separate facts per story, and leaves personal columns, opinion, reviews, predictions, best-of lists, and year-in-review for last only when there are fewer than three real stories; the prompt includes item dates. The README and `sources.py` docstring say four days with the group order, and lint (`ruff check shows`) passes.
- The existing tests still pass.

## Not in scope
- The other show in `shows/`, the engine, the workflows, the voice, the cards, new news sources, and reading an article's page.
- Other Safe Mode pieces and any changes to the stage, checks, script format, committed episodes, or the pilot.

## Open questions
- The idea says an episode "about AI" but does not say how that is recognised. Assumption: `sources.arrange` uses the show's existing story/topic signal for AI, with no new AI classifier.
- "A personal column only when there is nothing else" could sound absolute, while the prompt allows columns when there are fewer than three real stories. Assumption: columns always sort after all real news, and the prompt's "fewer than three real stories" is the model-facing version of "last resort"; no other column rule is added.
- This revision changes `sources.column` so `my`, `me`, `myself` and `mine` count in small letters as well as with a capital first letter; assumption: the rest of the column rule and the rest of the intent are unchanged.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/safe-mode-clear.md#rules-for-every-piece`
- `docs/safe-mode-clear.md#facts-the-plan-must-not-guess`
- `docs/safe-mode-clear.md#done`
- `docs/safe-mode-clear.md#piece-3`

