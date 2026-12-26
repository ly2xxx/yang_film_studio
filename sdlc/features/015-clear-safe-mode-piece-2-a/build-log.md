## Phase 1: A plain opening and a named opener

Status: built. Files changed in `shows/tech-daily/`: `checks.py`, `prompts.py`, `tests/test_safe_mode_script.py`.

A script is sent back when the banner names a company or a product and neither of the first two lines does. The prompt has a new part, "A viewer who knows nothing": plain first lines, the real name before the funny one, and no joke that needs the article.

**Checks**

- `python -m pytest shows/tech-daily/tests -q`: 233 passed
- `ruff check shows`: exit 0
- `sdlc_stage.py verify --phase 1 --full`: exit 0

**Deviations and notes**

- Days, months and Christmas are never the name. "On Thursday Google…" would have asked Norbert to say "Thursday".
- After the pipeline's review: "US-based" and "AI-powered" are not names, and "Google-owned" gives "Google". A straight single quote counts as an opening quote, and the three letters are letters, not digits.
- The word check is `_words_only`, which this file already had, and a name may hold a digit or a hyphen, as in "GPT-5".
- `prompts.py` has no `CRAFT`: it is a part of `RULES`, and the tests read it there. They look for the design's words where the plan's phrases ("never Norbert", "unheard fact") aren't in the text it gives.
- `valid_script()` opens with a line that names Strava, so that tests with facts that know the name still pass. The smoke alarm's test gives the script the banner of the design; its own summary is no banner.
- The pilot passes `scripts.check` in `test_the_pilot_is_the_approved_one_and_passes`, so it has no second test here.
