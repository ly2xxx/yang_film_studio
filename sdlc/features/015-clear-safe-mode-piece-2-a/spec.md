<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#done,docs/safe-mode-clear.md#piece-2@0084561 -->
## Summary
Add a plain-opening rule to Safe Mode’s script checks: when the banner names a company or product, one of the set’s first two lines must name it as a whole word, and the refusal tells the model to name it there and say what happened plainly. Extend the Safe Mode prompt with the `A VIEWER WHO KNOWS NOTHING` part and the revised first-two-lines craft sentence. The pilot and existing tests continue to pass.

## Behaviour
1. Given `first_name` receives the banner `A Google smoke alarm says it has expired.` and facts whose section lines include `The alarm was a Google Nest Protect`, when it runs, then it returns `"Google"`.
2. Given `first_name` receives a banner whose first word is `Only` or `The` and no other qualifying word, when it runs, then it returns `""`.
3. Given `first_name` receives a banner containing `Microsoft's` inside the sentence and no other qualifying name, when it runs, then it returns `"Microsoft"`, including when the facts contain `Microsoft` only at the start of a sentence.
4. Given `first_name` receives a banner or section line word ending in `'s` or `’s`, when it runs, then the final possessive is dropped on both sides before the word is returned or matched.
5. Given `first_name` receives a banner that starts with a qualifying name and a section line contains that same name capitalized inside its sentence, when it runs, then it returns that name.
6. Given `first_name` receives a banner with more than one qualifying name, when it runs, then it returns the first qualifying name in banner order.
7. Given `first_name` receives a banner word whose only capitalized occurrence is at the start of the banner text or immediately after `.`, `!`, `?`, `:`, `…`, an opening quote or a bracket, when it runs, then that word is not returned as a name.
8. Given `first_name` receives a capitalized-inside candidate with fewer than 3 letters and no other qualifying name, when it runs, then it returns `""`.
9. Given `first_name` receives `Norbert` or `Norbert's` as the only candidate, when it runs, then it returns `""`.
10. Given `first_name` receives an empty `sentence`, when it runs, then it returns `""`.
11. Given `first_name` receives facts with no sections or no section lines and the banner has no qualifying name, when it runs, then it returns `""`.
12. Given `problems` receives a script with a qualifying banner name and the first line contains that name as a whole word in any case, when it runs, then it returns no opening-name problem.
13. Given `problems` receives a script with a qualifying banner name and the second flattened line contains that name as a whole word in any case, when it runs, then it returns no opening-name problem.
14. Given the first two lines are counted across the whole set and the name appears in the first line of the second segment after a one-line first segment, when `problems` runs, then it returns no opening-name problem.
15. Given a qualifying banner name appears only in the third flattened line, when `problems` runs, then it returns one opening-name problem that is a single sentence containing the name and telling the model to name it in the first two lines and to say what happened in plain words.
16. Given a line contains the qualifying banner name in a different case, when `problems` runs, then the whole-word match is accepted and no opening-name problem is returned.
17. Given the banner has no qualifying name, when `problems` runs, then no opening-name problem is added and the first two lines are not required to name anything.
18. Given the pilot script and its facts, when `problems` runs, then it returns no problems.
19. Given the 2026-12-25 smoke-alarm episode script with the logline `Ars Technica: A Google smoke alarm says it has expired.` and its facts, when `problems` runs, then it returns the opening-name problem for `Google` because the first two lines do not contain `Google`.
20. Given `prompts.RULES`, when the prompt is built, then `A VIEWER WHO KNOWS NOTHING` appears after `FACTS`.
21. Given the new prompt part, when read, then it says the viewer has not read the article or headline and knows only the banner and what Norbert has said so far; the first two lines say who did what and why it matters, naming the company or product, and a joke may end them.
22. Given the new prompt part, when read, then it says a thing gets its real name before a funny one, borrowed wording from the article or headline says whose it is, and the article’s writer is “a writer” or “they”, never Norbert and never an unsupported “he” or “she”.
23. Given the new prompt part, when read, then it says each segment opens with an unheard fact unless none is left, and the same fact is not retold except in the callback.
24. Given the new prompt part, when read, then it asks the model to read the whole set as that viewer before answering and rewrite every line that needs something not said yet.
25. Given `prompts.CRAFT`, when read, then it contains `The first two lines are plain, then a laugh about every ten seconds.` in place of `The first line is plain: what happened, for someone who knows no tech.`.
26. Given the existing Safe Mode test suite, when pytest runs without network access or secrets, then every existing test still passes.

## Interfaces
- In `shows/tech-daily/checks.py`:
  - `def first_name(sentence, facts) -> str`
    - `sentence` is the script’s `logline` banner text.
    - `facts` is the episode facts mapping and supplies section-line evidence from `facts["sections"][*]["lines"]`.
    - Returns the first qualifying banner name with a final `'s` or `’s` removed, or `""`.
  - `def problems(script, facts, language) -> list[str]`
    - Signature unchanged.
    - Adds the opening-name refusal when `first_name(script["logline"], facts)` is non-empty and neither of the first two flattened line `text` values contains that name as a whole word, case-insensitively.
- In `shows/tech-daily/prompts.py`:
  - `RULES`: add the part headed `A VIEWER WHO KNOWS NOTHING` after the existing `FACTS` part, containing the viewer, opening, naming, writer, segment, and reread/rewrite instructions from the approved design.
  - `CRAFT`: replace the existing first-line sentence with `The first two lines are plain, then a laugh about every ten seconds.`
- Automated coverage for the above belongs in the existing file `shows/tech-daily/tests/test_safe_mode_script.py`.

## Out of scope
No changes to the other show in `shows/`, the engine, workflows, voice, cards, new news sources, or reading an article’s page. No changes to `stage.py`, `sources.py`, `README.md`, the approved look, or the banner’s visual treatment. No editing of the pilot’s script or any committed episode, and no refilming; the pilot is only checked to keep passing. No new rules beyond the opening and naming behaviour described above.

## Open questions
- Exact refusal wording is not fixed by the intent. Assumption: the refusal is one sentence that contains the detected name and tells the model to use it in one of the first two lines and to say what happened in plain words.
