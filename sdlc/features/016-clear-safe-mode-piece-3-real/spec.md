<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#done,docs/safe-mode-clear.md#piece-3@7fdd192 -->
## Summary
Safe Mode will read four days of stories instead of two, count a writer’s own column consistently even when `my`, `me`, `myself` and `mine` are lower-case, and order stories as fresh news, older news, then columns. The prompt and docs will describe the four-day window and group order, with tests updated and added in the existing Safe Mode source tests.

## Behaviour
1. Given `shows/tech-daily/sources.py` is imported, when `HOURS` and `FRESH` are read, then `HOURS` is `96` and `FRESH` is `48`.
2. Given items dated 95 hours and 97 hours before `sources.read` runs, when `read` runs, then the 95-hour item is kept and the 97-hour item is not kept.
3. Given an item whose text outside `“…”` and `"…"` contains at least three occurrences of `my`, `me`, `myself` or `mine`, including lower-case forms and sentence-start capital forms, when `sources.column(item)` is called, then it returns `True`.
4. Given an item whose text outside quotation marks contains at least three qualifying first-person tokens including capital `I`, `I'm` or `I’ve`, when `sources.column(item)` is called, then it returns `True`.
5. Given an item whose only candidate tokens are lower-case `i`, the substring `AI`, or `I` before a full stop as an initial, when `sources.column(item)` is called, then those tokens do not count and it returns `False` if fewer than three other qualifying tokens remain.
6. Given the same candidate words occur only inside `“…”` or `"…"`, when `sources.column(item)` is called, then it returns `False`.
7. Given ordinary news text with fewer than three qualifying tokens outside quotation marks, when `sources.column(item)` is called, then it returns `False`.
8. Given an item with empty or missing `text`, when `sources.column(item)` is called, then it returns `False`.
9. Given a fixed `now` and a set of stories, when `sources.arrange(stories, items, made, now=now)` is called, then non-column stories whose newest item is at most 48 hours old come first as fresh news, non-column stories that are not fresh come next as older news, and column stories come last.
10. Given the same fixed `now`, when `sources.arrange` groups stories, then within each group the stories stay in the order they arrived.
11. Given a story whose newest item is exactly 48 hours old, when `sources.arrange` groups it, then it is fresh news; given its newest item is older than 48 hours and it is not a column, then it is older news.
12. Given a story qualifies as a column because every non-Hacker News item in it satisfies `sources.column(item)` and there is at least one such item, when `sources.arrange` groups it, then it is in the columns group.
13. Given a column is the only available story, when `sources.arrange` is called, then the column is still listed.
14. Given no model-selected stories, when `sources.arrange` is called, then the list still contains every Ars Technica item with enough text, newest first, and then the same three groups.
15. Given no stories and no items, when `sources.arrange` is called, then it returns an empty arrangement.
16. Given the previous episode was about AI and at least one non-AI, non-column story exists, when `sources.arrange` is called, then the first such story is moved to the top.
17. Given the previous episode was about AI and there is no non-AI, non-column story, when `sources.arrange` is called, then no story is moved and no column is lifted.
18. Given `prompts.TOPICS` is read, then it asks for real news: something that happened, was launched, decided, found or went wrong.
19. Given `prompts.TOPICS` is read, then it asks for at least five separate facts per story.
20. Given `prompts.TOPICS` is read, then it leaves personal columns, opinion, reviews, predictions, best-of lists and year-in-review for last, and only when there are fewer than three real stories.
21. Given the items included in the prompt, when the prompt is built, then each item includes its `date`.
22. Given `shows/tech-daily/README.md` and the `sources.py` docstring are read, then they state the four-day window and the group order: fresh news, older news, columns.
23. Given the existing Safe Mode source tests, when they run, then the old 48-hour read test has been updated to 96 hours and every existing test still passes.
24. Given `ruff check shows` is run, then it passes.

## Interfaces
### `shows/tech-daily/sources.py`
- `HOURS = 96`
- `FRESH = 48`
- `def column(item) -> bool:`
- `def arrange(stories, items, made, now=None):` — adds the optional `now` parameter; all other parameters and the existing return shape stay unchanged.
- The existing `read` function keeps its signature and uses `HOURS`.

### `shows/tech-daily/prompts.py`
- `TOPICS` — existing prompt text constant; update its text only. No name, parameter or return-type change.

### `shows/tech-daily/README.md`
- Update the source-window text from “the last two days’ news” to four days, including the group order.

### `shows/tech-daily/tests/test_safe_mode_sources.py`
- Update the existing `test_read_keeps_only_last_48_hours` so it asserts retention at 96 hours.
- Add tests for `sources.column`, `sources.arrange` with a fixed `now`, the lone-column case, the AI follow-up rule, and prompt dates.

## Out of scope
- The other show in `shows/`.
- The engine, workflows, voice, cards, new news sources, and reading an article’s page.
- Other Safe Mode pieces and any changes to the stage, checks, script format, committed episodes, or the pilot.
- A new AI classifier or any new AI-recognition mechanism.

## Open questions
- The idea says an episode “about AI” but does not say how that is recognised. Assumption: `sources.arrange` uses the show’s existing story/topic signal for AI, with no new AI classifier.
- “A personal column only when there is nothing else” could sound absolute, while the prompt allows columns when there are fewer than three real stories. Assumption: columns always sort after all real news, and the prompt’s “fewer than three real stories” is the model-facing version of “last resort”; no other column rule is added.
- This revision changes `sources.column` so `my`, `me`, `myself` and `mine` count in small letters as well as with a capital first letter at the start of a sentence. Assumption: the rest of the column rule and the rest of the intent are unchanged.
- The approved facts do not give a return annotation for `sources.arrange`; assumption: its existing return shape is unchanged and only the optional `now` parameter is added.
