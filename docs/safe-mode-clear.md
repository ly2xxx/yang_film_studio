# Safe Mode, easier to follow

Viewers of the last two episodes got lost: a joke played on the article's headline, which nobody on screen had said; the part that broke was only ever
called "a tiny employee"; and both stories were personal columns with two or three facts. After this epic a banner says the story in one sentence all through
the set, Norbert's first two lines say who and what in plain words, and real news comes before columns.
It is built in 3 pieces, one SDLC feature each, in order. Each piece builds on the code the earlier ones merged: extend those files, never redesign them.

## Rules for every piece

- **Where**: only `shows/tech-daily/` (`checks.py`, `prompts.py`, `sources.py`, `stage.py`, `README.md`, `tests/`), and the pilot's copy in `docs/safe-mode/pilot/`. Python 3.12, `from __future__ import annotations`, short docstrings in plain English as in the files beside.
- **The engine stays as it is**: `ly2xxx/.vdlc-shows` at the commit that `safe-mode.yml` names. Its `scripts.tidy` drops every script field it doesn't know, so no new field: the banner is the script's `logline`.
- **Old episodes keep working**: committed episodes are filmed again on request (`/publish refilm`). Their loglines are long and name Norbert: such a script shows the "Safe Mode" plate, as today. No committed episode changes, except the pilot, which is the example in the prompt.
- **A refusal helps the model**: each problem from `checks.problems` is one sentence that says what to write, because the model gets it word for word and has three tries.
- **Tests**: pytest in the existing files `tests/test_safe_mode_*.py`, no network, no key. Keep every existing test unless a piece says what replaces it. Lint: `ruff check shows`. No test runs git: the show's own test run has no tags and no history.
- **Look and feel**: the approved mock-up. A cream strip with an amber block at its left, ink outline 4, corner radius 8, in the fonts and colours of `look.py`. Nothing else on the stage moves.
- **Never in scope**: the other show in `shows/`, the engine, the workflows, the voice, the cards, new news sources, reading an article's page.

## Facts the plan must not guess

Read from the code on 2026-12-26. Use these exactly.

- `checks.problems(script, facts, language) -> list[str]` runs only when the script's shape is right, so `script["logline"]` and every line's `text` are non-empty strings. The engine already refuses a number that isn't in the facts, in the logline too.
- `facts["sections"]` is a list of `{"title": "Ars Technica: <headline> (2026-12-25)", "lines": [str]}`. The source's name is the title up to the first `": "`. The names are the first entries of `sources.FEEDS`: `Ars Technica`, `TechCrunch`, `Hacker News`.
- `stage.Show(script)` gets only the script, never the facts. In `Show.frame` the branch `elif t > LEAD: _plate(img)` draws the plate whenever the hook band isn't up.
- The boxes in `stage.py` (`BAND`, `CAPTIONS`, `MONITOR`) are `(left, top, right, bottom)`, never a width and a height. The colours `CREAM`, `AMBER` and `INK` are names in `stage.py` already.
- `look.fit_lines(d, text, width, height, start, least=14, bold=False) -> (font, lines, step)`; `look.fit(d, text, width, start, least=14, bold=True) -> font`; `font(size, bold=True)`.
- `stage.py` imports its neighbours as `from . import look`; the show's folder is loaded as a package, so `from . import checks` works there.
- `sources.arrange(stories, items, made)` is called by the engine, twice when a story repeats. A story has `items`: numbers from 1 into the list `items`, and `sources`: the same items without their text. An item has `source`, `section`, `date` (ISO, with its zone) and `text` (list of str). Test items are dated 2026-12-21.
- The pilot exists twice, `shows/tech-daily/episodes/2026-12-22-pilot/script.json` and `docs/safe-mode/pilot/script.json`; a test compares their bytes, and that the pilot passes `scripts.check`; `tests/test_safe_mode_show.py` checks the pilot too. So a new rule and what makes the pilot pass it belong in the same phase. Its facts name Strava, Mumbai, Om Lahore and Yearbib.
- `tests/test_safe_mode_script.py` has `valid_script()` with the logline `"A short set."` and `valid_facts()` with one section titled `"Ars Technica: Strava asks $80 (2026-12-21)"` and the line `"Strava now costs $80 a year."`.

## Done

**Piece 1.** `checks.banner(logline) -> (source, sentence) | None` with `BANNER` and `SOURCES`. `checks._banner_problems(logline, facts)` holds the three refusals, and `problems` calls it. `stage.story_band` draws the banner, and `Show.banner` holds it. The prompt says what a logline is, at the end of `RULES`. The pilot's logline in both copies is a banner. In `test_safe_mode_script.py`, `valid_script()` has the logline "Ars Technica: Strava now costs $80 a year.", and `_logline_problems(logline, known=None)` gives the problems of the valid script with another logline.

**Piece 2.** `checks.first_name(sentence, facts)`, and `_opening_problems(script, facts)`, which `problems` calls. Days and months are no names, and "US-based" is none either. The prompt has the part `A VIEWER WHO KNOWS NOTHING` after `FACTS`; every part is inside `prompts.RULES`. `valid_script()` opens with the line `OPENING`, which names Strava.

**Piece 3.** `sources.read` keeps four days (`HOURS`), and `sources.column(item)` tells a personal column from news. `arrange` lists fresh news (`FRESH`), older news, then columns, and takes a `now` for tests. `TOPICS` asks for real news with at least five separate facts, and the items have their date.

## Piece 1: The story banner

All through the set, except while a hook is up, a banner at the top says the news in one sentence, with its source.
Two phases: first `checks.py`, `prompts.py`, both copies of the pilot, `README.md` and `test_safe_mode_script.py`; then `stage.py` and `test_safe_mode_stage.py`.

- **`checks.py`**: `BANNER = 120`, the most letters of the sentence; `SOURCES = ("Ars Technica", "TechCrunch", "Hacker News")`, which a test compares with `sources.FEEDS`; and `banner(logline: str) -> tuple[str, str] | None`: `(source, sentence)` when the logline is `"<one of SOURCES>: <sentence>"` with a sentence of 1 to `BANNER` letters, else None.
- **`problems` adds**: the logline must start with the name of a source in the facts' section titles, a colon and a space (the message names the ones allowed); a sentence over `BANNER` letters (the message gives its length); and a logline with the word "Norbert" in it: it is only the news.
- **`stage.py`**: `STORY_BAND = (170, 14, 1110, 96)`, left, top, right and bottom, and `story_band(img, source, sentence)`: the cream strip; in its left 150 pixels an amber block with "The story" at size 22 bold and the source below it at size 16 plain, both centred; the sentence to the right of it, bold, at most 25, wrapped with `look.fit_lines` in a height of 70, centred up and down, in ink. `Show.__init__` keeps `checks.banner(script["logline"])`, None too when a script has no logline. `frame` draws the band where it drew the plate; without a banner, the plate. The hook band and the end card stay.
- **`prompts.py`**: `RULES` says that "logline" is the banner on screen: the source's name as the section's title has it, a colon, then one plain sentence of at most 120 letters: who did what, with the company's or product's name and the number that matters. No joke, no Norbert, understandable without the article or its headline.
- **The pilot's logline**, in both copies: `Ars Technica: Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.` Nothing else in the pilot changes.
- **README**: a sentence on the banner.
- **Tests**: `banner` at 120 and 121 letters, without a source, with an unknown source; each new problem, with a sentence of its own; the band after the hook in each segment; the plate for a script with an old logline and for one without; 120 letters "W" and an ordinary sentence of 120 letters stay inside the strip and off the amber block; the pilot shows the band. Existing helpers get a logline that passes.

## Piece 2: A plain opening

The first two lines say who and what, and no joke needs something the viewer hasn't been told.
One phase: `checks.py`, `prompts.py` and `test_safe_mode_script.py`.

- **`prompts.py`**: `RULES` gets a part `A VIEWER WHO KNOWS NOTHING`, after `FACTS`, that says: the viewer hasn't read the article or its headline and knows only the banner and what Norbert has said so far. The first two lines say who did what and why it matters, naming the company or the product; a joke may end them. A thing gets its real name before a funny one: "the carbon monoxide sensor", then "the tiny employee who sniffs the air". Never use a phrase, a comparison or a joke of the article or its headline without saying whose it is. What happened to the article's writer happened to "a writer", "they": never to Norbert, and never "he" or "she" unless the facts say so. A segment starts with a fact the viewer hasn't heard, whenever the sections have one left; the same fact isn't told twice, except in the callback. Before answering, read the set as that viewer, and rewrite every line that needs something not said yet. The present sentence "The first line is plain: what happened, for someone who knows no tech." in `CRAFT` becomes "The first two lines are plain, then a laugh about every ten seconds.", keeping the words "a laugh about every ten seconds".
- **`checks.py`**: `first_name(sentence, facts) -> str`: the banner's first word of 3 letters or more that is a name, or "". A name has a capital first letter inside a sentence: it is neither the first word of the text nor right after `.`, `!`, `?`, `:`, `…` or an opening quote or bracket. It counts when it stands so in the banner itself, or in a section's `lines` (the banner may start with it). A final `'s` or `’s` is dropped on both sides. "Norbert" is never the name.
- **`problems` adds**: when there is such a name, one of the set's first two lines must have it as a whole word, in any case; else the message says to name it there and to say what happened in plain words. The first two lines are counted over the whole set, so they can be in two segments.
- **Tests**: "Google" from `A Google smoke alarm says it has expired.` with facts that say "The alarm was a Google Nest Protect"; "Only" and "The" at the start of a sentence are never names; `Microsoft's`, inside the banner, is found as `Microsoft` though the facts have it only at the start of a sentence; the name in line 1, in line 2, in line 3 (a problem) and in another case; a banner without a name asks nothing; the pilot passes; the prompt has the new part. The smoke alarm episode of 2026-12-25 with the logline `Ars Technica: A Google smoke alarm says it has expired.` gets this problem, as its first two lines never say Google.

## Piece 3: Real news first

Fresh news comes first, then news up to four days old, and a personal column only when there is nothing else, so that no evening is empty.
One phase: `sources.py`, `prompts.py`, `README.md` and `test_safe_mode_sources.py`.

- **`sources.py`**: `HOURS = 96`: `read` keeps four days, because in a slow week two days hold one or two articles with enough text. `FRESH = 48`.
- `column(item) -> bool`: a writer's own column: at least 3 of the words I, my, me, myself, mine in its text outside quotation marks (`“…”` and `"…"`). "my", "me", "myself" and "mine" count in small letters, and also at the start of a sentence ("My"). "I" counts only as a capital, also in "I'm" and "I’ve", and not before a full stop, as in initials. So "Before you do, let me tell you about my smoke alarm. In September, my smoke alarm announced that it was about to expire." is a column.
- `arrange(stories, items, made, now=None)` first puts the stories in three groups, each in the order they came: fresh news, whose newest item is at most `FRESH` hours old; older news; columns, where every item that isn't from Hacker News is a column and there is at least one. Then, after an episode about AI, the first story that isn't about AI and isn't a column moves to the top; if there is none, nothing moves. Without the model the list is still each Ars Technica item with enough text, newest first, and then the same groups.
- **`prompts.py`**: `TOPICS` says: choose real news, something that happened, was launched, decided, found or went wrong; each story needs at least five separate facts that a set can use; leave personal columns, opinion, reviews, predictions, best-of lists and looks back at the year for last, and only when there are fewer than three real stories. The items get their `date`, so that the model can prefer newer ones.
- **README**: "the last two days' news" becomes four days, with the order of the groups. The docstring of `sources.py` too.
- **Tests**: 95 and 97 hours in `read`; `column` for the laptop's and the smoke alarm's text, for the same words inside quotes, for "AI" and for ordinary news; the three groups with a fixed `now`; a column is still listed when it is alone; the rule after an AI episode never lifts a column; the prompt has the dates. The existing test for 48 hours moves to 96.
