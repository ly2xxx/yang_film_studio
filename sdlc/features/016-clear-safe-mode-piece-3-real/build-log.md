## Phase 1: Four-day window and real-news order

Status: built. Files changed in `shows/tech-daily/`: `sources.py`, `prompts.py`, `README.md`, `tests/test_safe_mode_sources.py`.

The show reads four days of news and lists it as fresh news, older news, then columns. A column is told as "I" and "my"; it is still listed, so that no evening is empty. The model is asked for real news with at least five separate facts, and sees each item's date.

**Checks**

- `python -m pytest shows/tech-daily/tests -q`: 253 passed
- `ruff check shows`: exit 0
- `sdlc_stage.py verify --phase 1 --full`: exit 0
- On the real feeds of 26 December: 2 of 58 items are columns, the smoke alarm and the laptop, and they come last.

**Deviations and notes**

- The plan replaces the whole of `TOPICS` with one paragraph. That would have removed the show's other rules and the answer's shape, so the paragraph was added instead, also with "prefer the newer of two equal stories".
- The items get the date without its time, which is all the model needs.
- One pattern counts all the words. After the pipeline's review, "My" with a capital counts only where a sentence or a quote starts, so a product called "My Phone" is no column, and the README says when a column can be made.
- `arrange` keeps its code for finding the last episode's subject, so there is no `_after_ai`. The tests use real markers instead of replacing the function.
- Missing and wrong dates have no rule: `read` drops such items before they get here.
