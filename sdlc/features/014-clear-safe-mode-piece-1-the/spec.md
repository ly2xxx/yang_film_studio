<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#piece-1@61c3ccb -->
## Summary

Safe Mode episodes gain a story banner driven by the script’s `logline`, so viewers can see the one-sentence news story and its source at the top after the hook. Invalid loglines are refused with actionable checks messages, old episodes keep the Safe Mode plate, and the pilot demonstrates the banner.

## Behaviour

1. Given a `logline` that is exactly one of the names in `checks.SOURCES`, then `": "`, then a sentence whose length is 1 through 120 characters, when `checks.banner(logline)` is called, then it returns `(source, sentence)`.
2. Given a `logline` whose source is missing or is not exactly one of `checks.SOURCES`, when `checks.banner(logline)` is called, then it returns `None`.
3. Given a `logline` whose source is allowed and whose sentence is empty or has 121 characters, when `checks.banner(logline)` is called, then it returns `None`.
4. Given `checks.SOURCES`, when compared with the first entries of `sources.FEEDS` in order, then they are equal.
5. Given an otherwise-valid script and facts, when the script’s `logline` does not start with any source name from the facts’ section titles followed by `": "`, then `checks.problems` returns one corrective sentence that names those allowed source names and says to start the logline with one of them, a colon and a space.
6. Given an otherwise-valid script and facts, when the script’s `logline` starts with an allowed source, contains no `Norbert`, and its sentence has 121 letters, then `checks.problems` returns one corrective sentence that says the sentence is too long and includes its length, 121.
7. Given an otherwise-valid script and facts, when the script’s `logline` contains the word `Norbert`, then `checks.problems` returns one corrective sentence that says the logline must be only the news and must not contain `Norbert`.
8. Given a script whose `logline` makes `checks.banner` return a banner, when `Show.frame` is called at a time after the hook (`t > LEAD`) in any segment, then it draws the story band at `STORY_BAND` and does not draw the Safe Mode plate.
9. Given the story band is drawn, when its parts are checked, then it has a cream strip, an amber block in its left 150 pixels containing `"The story"` at size 22 bold and the source below it at size 16 plain, both centred, and the sentence to the right in ink, bold, at most size 25, wrapped with `look.fit_lines` in a height of 70 and centred vertically.
10. Given a script whose logline is rejected by `checks.banner` (including an old long or `Norbert` logline), or a script with no `logline`, when `Show.frame` is called after the hook, then it draws the existing Safe Mode plate and no story band.
11. Given the story band will draw a 120-character sentence of `"W"`s or an ordinary 120-character sentence, when the sentence is laid out, then all of it lies inside the cream strip and to the right of the amber block.
12. Given a Safe Mode episode, when the hook band is rendered, then its existing appearance and timing are unchanged.
13. Given a Safe Mode episode, when the end card is rendered, then its existing appearance is unchanged.
14. Given the two pilot script files at `shows/tech-daily/episodes/2026-12-22-pilot/script.json` and `docs/safe-mode/pilot/script.json`, when they are read, then their bytes are identical, their `logline` is exactly `Ars Technica: Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.`, and the script passes `scripts.check`.
15. Given the pilot script’s `logline`, when `checks.banner` is called on it, then it returns `("Ars Technica", "Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.")` and the pilot’s `Show` draws the story band after the hook.
16. Given the two pilot script files, when diffed against their previous versions, then only the `logline` value changes; and given every other committed episode file under `shows/tech-daily/episodes/`, when diffed against the previous commit, then it is unchanged.
17. Given `shows/tech-daily/prompts.py`, when `RULES` is read, then it states that the logline is the on-screen banner: the source name as the section title, a colon, one plain sentence of at most 120 letters, who did what with the company’s or product’s name and the number that matters, no joke, no `Norbert`, and understandable without the article or its headline.
18. Given `shows/tech-daily/README.md`, when read, then it contains a sentence describing the story banner as the script’s `logline`.
19. Given the repository, when `ruff check shows` is run, then it exits with status 0.
20. Given the existing `shows/tech-daily/tests/test_safe_mode_*.py` tests, when run offline without secrets, then all tests pass.

## Interfaces

### `shows/tech-daily/checks.py`

- `BANNER = 120`
- `SOURCES = ("Ars Technica", "TechCrunch", "Hacker News")`
- `banner(logline: str) -> tuple[str, str] | None` — returns `(source, sentence)` only for a logline of the form `f"{source}: {sentence}"` where `source` is one of `SOURCES` and the sentence length is 1–120; otherwise `None`.
- `problems(script, facts, language) -> list[str]` — signature unchanged; the returned list gains the three corrective sentences described in Behaviour.

### `shows/tech-daily/stage.py`

- `STORY_BAND = (170, 14, 1110, 96)`
- `story_band(img, source, sentence) -> None` — draws the banner described in Behaviour.
- `Show(script)` and `Show.frame` keep their existing signatures. `Show.__init__` stores the result of `checks.banner(script["logline"])` for use by `frame`, using `None` when the script has no `logline`. `frame` draws `story_band` where it currently draws the Safe Mode plate when a banner exists, and draws the plate otherwise.

### `shows/tech-daily/prompts.py`

- `RULES` (existing constant) — text updated as described in Behaviour.

### `shows/tech-daily/README.md`

- Add one sentence describing the story banner as the script’s `logline`.

### Pilot files

- `shows/tech-daily/episodes/2026-12-22-pilot/script.json`
- `docs/safe-mode/pilot/script.json`

Change only their `logline` field to:

`Ars Technica: Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.`

## Out of scope

- The other show under `shows/`.
- The engine, `ly2xxx/.vdlc-shows`, and the workflows that call it.
- The voice, the cards, new news sources, and reading an article’s page.
- A new script field; the banner is the existing script `logline`.
- Committed episode changes except the pilot’s `logline` in both copies.
- Changes to the hook band, the end card, or the existing Safe Mode plate shown by old episodes.
- Changes to existing check behaviour beyond the three refusals named above.

## Open questions

None
