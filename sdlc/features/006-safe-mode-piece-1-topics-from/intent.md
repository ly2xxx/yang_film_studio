<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#piece-1@6329b0e -->
# Intent: Tech feed topics for Safe Mode

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The people making Safe Mode need a repeatable way to turn tonight’s technology feeds into a short, safe, source-grounded list of story choices. Doing it by hand costs time and makes it easy to miss unsafe items, repeat a story already used, or lose track of which feed items belong together. They also need one chosen story to be handed on to later parts of the pipeline without copying article text around.

## Outcome
Once this is done, `shows/tech-daily/safemode/` can read Ars Technica, TechCrunch and Hacker News from the last 48 hours, filter and group their items into tonight’s best tech stories, write a topics issue body with machine-readable data at the end, and turn an issue body or `/pick` comment into one selected topic. The package carries its own requirements pinned to the sports show’s versions and an LLM client using `SAFE_MODE_MODEL`, as the approved design requires.

## Done when
- `PYTHONPATH=shows/tech-daily python -m safemode find --out-dir out` writes a topics issue body from the three feeds for the last 48 hours; one failing feed prints a warning and the others continue; Culture, Health, Cars and any item whose title or text matches the specified whole-word unsafe terms are left out.
- The body ends with the `<!-- safe-mode-topics <date> … -->` JSON containing titles, addresses and keys but never the articles’ text.
- The stories are the model’s eight best choices with `items`, `title`, `why`, `angle`, `hook` and `joke`; unknown and repeated item numbers are dropped, an item belongs to one story only, stories with fewer than 90 words of title and text are dropped, a missing title becomes the first item’s title, and without the model each Ars item of 90 words becomes a newest-first story.
- Before grouping, items whose keys appear in an earlier `<!-- safe-mode-story … -->` marker are left out; if the newest marker says `ai`, the first story that is not about AI moves to the top.
- `pick --body-file F --pick N` and `pick --body-file F --comment "/pick 2 a note" --out topic.json` both produce the chosen topic and an `episode` of `<date>-<slug>`; `safemode/__main__.py` exposes one subcommand per tool.
- `test_safe_mode_feeds.py` and `test_safe_mode_topics.py` cover the feed and topic rules with fake `fetch` or replaced `llm.chat_json`, no network or secrets, and `ruff check shows` stays clean.
- The existing tests still pass.

## Not in scope
- The later Safe Mode pieces: writing the script, voicing it, designing the look, rendering a PDF or video, or publishing anything.
- Any change to `shows/sports-daily`, `bounce-back.yml`, or `vdlc-book.yml`.
- Opening article pages or using sources other than the three named feeds.
- Other languages, posting to video sites, real people’s voices or faces, and committing `.mp4` or `.wav` files.
- A broader editorial or legal review beyond the specified unsafe-term filter.

## Open questions
- The design does not say what happens if all three feeds fail; the assumption is that `find` reports the failures and writes an empty topic list rather than inventing stories.
- The exact model prompt and model-ranking judgement are left open; the assumption is that the model is asked for the eight best stories with the required fields and code enforces the stated item-count, word-count, key and safety rules.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/safe-mode.md#rules-for-every-piece`
- `docs/safe-mode.md#facts-the-plan-must-not-guess`
- `docs/safe-mode.md#piece-1`

