<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#done,docs/safe-mode-clear.md#piece-3@e348d34 -->
## Summary
Safe Mode keeps four days of source items instead of two and orders real news before personal columns, with fresh news first. The model prompt, README and `sources.py` docstring explain the four-day window and group order.

## Behaviour
1. Given `sources.HOURS`, when inspected, then it is `96`.
2. Given a feed item 95 hours old relative to the read reference time, when `sources.read` reads it, then the item is kept.
3. Given a feed item 97 hours old relative to the read reference time, when `sources.read` reads it, then the item is not kept.
4. Given an item with at least three qualifying first-person occurrences outside both `“…”` and `"…"` — `I` in uppercase (including `I'm` and `I’ve`) and `My`, `Me`, `Myself`, or `Mine` with a capital first letter — when `sources.column(item)` is called, then it returns `True`.
5. Given an item where the candidate first-person occurrences are only inside `“…”` or `"…"`, when `sources.column(item)` is called, then it returns `False`.
6. Given an item whose only candidate `I` occurrences are initials before a full stop, when `sources.column(item)` is called, then it returns `False`.
7. Given an item whose text contains `AI`, when `sources.column(item)` is called, then it returns `False`.
8. Given an item whose text is ordinary news, when `sources.column(item)` is called, then it returns `False`.
9. Given an item with empty text, when `sources.column(item)` is called, then it returns `False`.
10. Given an item with fewer than three qualifying first-person occurrences, when `sources.column(item)` is called, then it returns `False`.
11. Given a fixed `now` and input stories covering fresh non-column news (newest item at most `FRESH = 48` hours old), older non-column news, and column stories (at least one non-Hacker-News item exists and every non-Hacker-News item returns `True` from `sources.column`), when `sources.arrange(stories, items, made, now)` is called, then it returns the fresh-news group, then the older-news group, then the columns group, preserving input order inside each group.
12. Given a column story alone, when `sources.arrange` is called, then the column is still present in the returned list.
13. Given empty `stories` and empty `items`, when `sources.arrange` is called, then it returns an empty list without raising.
14. Given the existing no-model path, when `sources.arrange` is called, then it still lists every Ars Technica item with enough text newest first, and applies the same fresh-news, older-news, columns ordering.
15. Given the existing AI signal in the data passed to `sources.arrange` says the previous episode was about AI, and there is a first non-AI, non-column story, when `sources.arrange` is called, then that story is first and the other stories keep their relative order.
16. Given the existing AI signal says the previous episode was about AI, and there is no non-AI, non-column story, when `sources.arrange` is called, then no story is moved.
17. Given the existing AI signal says the previous episode was about AI, and a column is the first candidate, when `sources.arrange` is called, then the column is not moved to the top.
18. Given `prompts.TOPICS`, when inspected, then it asks for real news (something that happened, was launched, decided, found, or went wrong) and at least five separate facts per story.
19. Given `prompts.TOPICS`, when inspected, then it leaves personal columns, opinion, reviews, predictions, best-of lists, and year-in-review for last and only when there are fewer than three real stories.
20. Given the prompt text built with dated items, when inspected, then each item's `date` is included.
21. Given `shows/tech-daily/README.md` and the `sources.py` module docstring, when read, then both describe the four-day window and the fresh-news, older-news, columns order.
22. Given the repository, when `ruff check shows` is run, then it passes.
23. Given the existing test suite with the 48-hour read test updated to 96, when run without network, secrets, or manual steps, then all tests pass.

## Interfaces
- `shows/tech-daily/sources.py`
  - `HOURS = 96`: existing module constant changed from `48`.
  - `FRESH = 48`: new module constant.
  - `column(item) -> bool`: new function. `item` is the existing item shape (`source`, `section`, `date`, `text`).
  - `arrange(stories, items, made, now=None) -> list`: existing function with the optional `now` parameter added; all other parameter names, roles and the existing return list shape stay as today.
  - `read(...)`: existing signature and return type unchanged; it uses `HOURS` for the kept window.
  - Module docstring: updated text, no callable interface.
- `shows/tech-daily/prompts.py`
  - `TOPICS`: existing prompt constant; text changed. No new callable.
- `shows/tech-daily/README.md`
  - Prose text updated.
- `shows/tech-daily/tests/test_safe_mode_sources.py`
  - Update `test_read_keeps_only_last_48_hours` to assert the 96-hour window; add the source tests for the behaviour above. No production interface is added for tests.

## Out of scope
- The other show in `shows/`, the engine `ly2xxx/.vdlc-shows`, workflows, voice, and cards.
- New news sources or reading an article's page.
- Other Safe Mode pieces and any changes to `checks.py`, `stage.py`, the script format, committed episodes, or the pilot.
- New AI classification, new enum values, or a new `arrange` return shape or fields.

## Open questions
- The design does not show the exact AI signal used by `arrange`. Assumption: use the show's existing story/topic signal for AI already present in the data `arrange` receives; add no new AI classifier, field, or enum.
- The design says columns are last resort in ordering but the prompt allows them when fewer than three real stories exist. Assumption: columns always sort after all real news in `arrange`; the prompt's "fewer than three real stories" is the model-facing version of that rule, and no other column rule is added.
- The facts do not give the element type of `arrange`'s return list. Assumption: its existing return shape is unchanged; only the order and the optional `now` parameter change.
- The design does not specify how `arrange` treats an item with a missing or unparsable `date`. Assumption: no new missing-date policy is introduced; tests use valid ISO dates with zones, and existing handling stays as it is.
