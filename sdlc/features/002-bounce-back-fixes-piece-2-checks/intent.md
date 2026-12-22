<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-2@4cc7d06 -->
# Intent: Bounce Back piece 2 — checks that catch what the model invents

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The daily Bounce Back set is written by a model from `facts.json`, and the code checks are the only thing standing between that text and the book, the video and the pull request. Today a made-up large number, a beat naming a sound the show cannot make, and a `say` value the model adds on its own all reach the episode. Whoever makes the video then has to catch them by eye, or the mistake ships.

## Outcome
`write.py` catches invented numbers, unknown sound cues and stray `say` text before the episode is written, and the prompts ask the model not to invent numbers in the first place. The number check compares against every number the facts actually hold, the sound words the show can play are kept as `BEAT_WORDS` in `book.py`, and hand-written scripts still get their `say` read by `voice.py`.

## Done when
- `write.numbers(text)` reads whole amounts in figures and words — `Two million fans`, `2.5 million`, `£50m`, `a hundred goals`, `two hundred thousand`, `3亿`, `三亿五千万`, `2.3 goals` — returns a whole value as an `int`, finds no number in `hundreds of fans`, and every case in today's number tests keeps its result.
- New `write.known_numbers(facts)` holds the numbers of the section titles and lines and of each game's league, date, status, names, scores, records, leaders, recap title and recap, never the game ids, `fetched`, `from`, `to`, `source`, `rule` or `story` (a facts file holding only `fetched` `08:47Z` and a game id yields neither 47 nor the id), it also holds 50 for a `50m` in the facts, and `check` uses it in place of `numbers(source)` while the names check keeps its source.
- `clean` puts `beat` in lower case, and `check` reports "segment N line N beat must be one of ..." for a beat containing none of the sound words the show knows (`观众大笑` is a problem, `Big laugh` passes as `big laugh`).
- Both prompts tell the model not to exaggerate with numbers ("a million times", "a hundred percent"); `clean` removes `say` from every line and the prompt no longer shows it in the example, while `voice.py` still reads a `say` in a script written by hand.
- A table of cases covers `numbers`, and the Man United set treats "Two million fans cried." as a problem.
- The existing tests still pass.

## Not in scope
New sound words or new synthesis in `sfx.py`, changes to the look of the book, the animation or the video, new sources or sports, changes to the names check, and any new runtime dependency.

## Open questions
- The design keeps the sound words as `BEAT_WORDS` in `book.py` without importing `sfx`; I assume `sfx.cue` keeps its own copy and neither file is the other's import. — Assumed: the two lists stay separate, with `book.py` not importing `sfx`.
- "For `50m` in the facts it also has 50, because it may be metres": I assume this extra value applies only to a `m`/`mn` figure that could be a length, not to every `k`, `m` or `bn` amount. — Assumed: only the ambiguous `m`/`mn` case gains its bare figure.
- No existing intent was given to revise, so this is a new document; the only earlier intent in the repository is piece 1's, which is untouched. — Assumed: nothing from piece 1 changes here.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/bounce-back-fixes.md#rules-for-every-piece`
- `docs/bounce-back-fixes.md#facts-the-plan-must-not-guess`
- `docs/bounce-back-fixes.md#done`
- `docs/bounce-back-fixes.md#piece-2`

