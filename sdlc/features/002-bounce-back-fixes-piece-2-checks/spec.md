<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-2@839cba8 -->
## Summary

`write.py` will reject numbers that are not in the facts, sound cues that contain no known beat word, and model-added `say` text before an episode is written; both prompts will also warn against numeric exaggeration. The known sound words move to `book.BEAT_WORDS`, and hand-written scripts keep their existing `say` handling in `voice.py`.

## Behaviour

1. Given `write.numbers` is called, when the text is `Two million fans`, then the result is `{2000000}` with an `int` value; `2.5 million` gives `{2500000}`; `£50m` gives `{50000000}`; `50m` gives `{50000000}`; `a hundred goals` gives `{100}`; `two hundred thousand` gives `{200000}`; `3亿` gives `{300000000}`; `三亿五千万` gives `{350000000}`.
2. Given `write.numbers` is called, when the text is `2.3 goals`, then the result is `{2.3}` with a `float` value.
3. Given `write.numbers` is called, when the text is `hundreds of fans`, then the result is an empty set.
4. Given each pre-existing row of `test_numbers` and `test_chinese_numbers`, when `write.numbers` is called, then the result is unchanged from today.
5. Given facts whose section `title` and `lines`, and whose game `league`, `date`, `status`, home and away `name`, `short`, `score`, `record`, nested `leaders`, `recap_title` and `recap` each contain the number `2`, when `write.known_numbers(facts)` is called, then `2` is in the returned set.
6. Given facts whose only numbers are `47` in `fetched` as `08:47Z`, and whose `from`, `to`, `source`, `rule`, `story` and each game `id` contain other unique numbers, when `write.known_numbers(facts)` is called, then `47`, the game-id numbers and the `from`, `to`, `source`, `rule` and `story` numbers are not in the returned set.
7. Given facts whose only number is in a section or game selected by criterion 5, when `write.known_numbers(facts)` is called, then it returns the numbers from those selected strings, and an empty facts dict returns an empty set.
8. Given a fact string `50m`, when `write.known_numbers(facts)` is called, then the result contains both `50000000` and `50`; given `50k` or `50bn`, then the result contains `50000` or `50000000000` respectively and does not contain `50`.
9. Given a script line that uses `47`, and facts that contain `47` only in `fetched`, `from`, `to`, `source`, `rule`, `story` or a game `id`, when `write.check(script, facts)` is called, then it returns a number problem for `47`.
10. Given the English Man United `(facts, script)` from `facts_and_script()` with a line `Two million fans cried.` added, when `write.check(script, facts)` is called, then it returns a problem for `2000000`.
11. Given `book.BEAT_WORDS`, when it is read, then it is the tuple `("rimshot", "air horn", "trombone", "groan", "gasp", "shout", "cheer", "applause", "roar", "laugh")`, and `book.py` does not import `sfx`.
12. Given `write.clean` receives a line whose `beat` is `Big Laugh`, when the cleaned script is returned, then that line's `beat` is `big laugh`.
13. Given `write.check` receives a cleaned script whose line beat is `Big laugh`, when it checks the beats, then it returns no beat problem because `laugh` is in `BEAT_WORDS`.
14. Given `write.check` receives a line whose `beat` is `观众大笑` or an empty string, when it checks the beats, then it returns a problem whose text starts with `segment N line N beat must be one of ` and lists the allowed beat words.
15. Given `write.clean` receives an answer whose line dicts contain `say`, when the cleaned script is returned, then no returned line dict contains `say`.
16. Given `write.prompt(facts, topic, lang="en")` and `write.prompt(facts, topic, lang="zh")` are called, when each prompt is returned, then neither prompt contains `"say"` in its script example.
17. Given the English and Chinese prompts are generated, when they are returned, then each contains the phrases `a million times` and `a hundred percent` in an instruction not to exaggerate with numbers.
18. Given a hand-written script line with a `say` value, when `voice.py` prepares that line for speech in an offline test with synthesis captured, then the text passed for synthesis is the `say` value while the line's `text` stays available for captions and the book.
19. Given the pytest suite is run with no network, secrets or manual steps, when it completes, then every existing test passes and `test_numbers` is a parameterized table covering the cases in criteria 1 to 4.

## Interfaces

In `shows/sports-daily/tools/write.py`:

- Change `def numbers(text: str) -> set[int]` to `def numbers(text: str) -> set[int | float]`.
- Add `def known_numbers(facts: dict) -> set[int | float]`.
- Keep `def check(script: dict, facts: dict) -> tuple[list[str], list[str]]`; its number check uses `known_numbers(facts)` where it currently uses `numbers(source)`, while the names check keeps `source`.
- Keep `def clean(answer) -> dict`; it lowercases each line's `beat` and removes `say` from every line.
- Keep `def prompt(facts: dict, topic: dict, lang: str = "en", english: dict | None = None) -> str`; its example and number-exaggeration wording change.

In `shows/sports-daily/tools/book.py`:

- Add `BEAT_WORDS: tuple[str, ...] = ("rimshot", "air horn", "trombone", "groan", "gasp", "shout", "cheer", "applause", "roar", "laugh")`.
- Do not import `sfx` in `book.py`.

In `shows/sports-daily/tools/voice.py`:

- No interface changes. The existing `say` handling for hand-written scripts remains.

## Out of scope

- Adding new sound words or changing synthesis in `sfx.py`.
- Changing the look of the book, the animation or the video.
- Adding new sources or sports.
- Changing the names check.
- Changing `requirements.txt` or adding any runtime dependency.
- Changing piece 1 behaviour or the episode folders under `shows/sports-daily/episodes/`.

## Open questions

- `known_numbers` must include game `leaders`, but the shape under `leaders` is not shown. Assumption: collect every string value nested under `leaders`, not mapping keys.
- The design says game `names`; the facts show both `name` and `short`. Assumption: include both `name` and `short` for home and away.
- The design quotes `a million times` and `a hundred percent`. Assumption: both the English and Chinese prompts contain those exact English example phrases, so the test can assert them without guessing Chinese wording.
- `BEAT_WORDS` has no stated type or order. Assumption: use the tuple type and order shown in the Interfaces section.
- `numbers` can now return `2.3`, while the current annotation is `set[int]`. Assumption: both `numbers` and `known_numbers` return `set[int | float]`.
- The approved intent already assumes `BEAT_WORDS` stays separate from `sfx.cue`, the bare `50` applies only to `m`/`mn`, and piece 1 is untouched. These assumptions are carried over unchanged.
