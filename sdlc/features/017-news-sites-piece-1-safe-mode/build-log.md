## Phase 1: Validated site file

Status: done. Files: `shows/tech-daily/sources.json`, `shows/tech-daily/sites.py`, `shows/tech-daily/README.md`, `shows/tech-daily/tests/test_safe_mode_sites.py`.

`sources.json` holds today's three sites with the addresses copied from `sources.py`. `sites.load` returns them in the file's order, or refuses the file with every problem in it. Nothing reads the file yet.

**Checks**

- `python -m pytest shows/tech-daily/tests/test_safe_mode_sites.py -v`: passed.
- `ruff check shows`: no findings.
- `sdlc_stage.py verify --phase 1`: passed.

**Deviations and notes**

- Each problem starts with `sources.json: ` and then the plan's sentence, because a failed run shows it without any other context. A bad value also says what is right: `Site TechCrunch has a bad key: it must be small letters and digits`.
- Repeated names are compared without capitals, so `ars technica` beside `Ars Technica` is refused.
- Two more refusals: a missing file, and a second top-level field beside `sites`.

## Phase 2: Read the active sites from the file

Status: done. Files: `shows/tech-daily/sources.py`, `shows/tech-daily/checks.py`, `shows/tech-daily/tests/test_safe_mode_sites.py`, `shows/tech-daily/tests/test_safe_mode_sources.py`, `shows/tech-daily/tests/test_safe_mode_script.py`.

Safe Mode reads the active sites of `sources.json`, in its order, with one reader for RSS and Atom feeds and one for Hacker News. The banner accepts every site of the file, a paused one too.

**Checks**

- `python -m pytest` on the plan's three test files: passed. All tests of the show: passed.
- `ruff check shows`: no findings.
- `sdlc_stage.py verify --phase 2`: passed.
- Beside the plan: the old and the new code read the same saved answers of the three sites, from today. Both gave the same 60 items, with the same keys, order, facts and prompts.

**Deviations and notes**

- The private helpers have other names than the plan's, and an RSS item and an Atom entry each have their own small reader. The behaviour is the same.
- An answer that is neither RSS nor Atom, or isn't readable, gives the plan's warning and then the reason: `could not read Ars Technica: the answer is neither RSS nor Atom`. An item without an id, or with a date that can't be read, gives `left out one Ars Technica item (…)`.
- Any error of a site is caught, not only the plan's list, as before: one site must never stop the run.
- The plan's banner examples have no colon after the source. A banner needs one (`Example RSS: …`), so the tests use it.
- The two tests for a fourth site, RSS and Atom, are one test with two cases.
- `_group` compares with the talk sites only to leave them out when it asks whether a story is a writer's column. That is what the grouping test checks.
- After the pipeline's review: an RSS item's link is the first one that is `alternate` or has no `rel`, as for Atom. The test has an item with another link before it.
- The review's other points stand as built. `sites.load` is stricter than the plan about blank texts, addresses and capitals, so that a slip is found in the pull request and not at night. TechCrunch's text is the paragraphs of its description, as the design says; today each has one. `arrange` gets only what `read` gave, which has no paused site.

## Phase 3: Talk-site prompts and the README’s News sites part

Status: done. Files: `shows/tech-daily/prompts.py`, `shows/tech-daily/README.md`, `shows/tech-daily/tests/test_safe_mode_sites.py`.

The two sentences about Hacker News are now made from the sites marked `talk`, and go when there are none. The README says what each field holds, and how to add or pause a site.

**Checks**

- `python -m pytest` on the plan's three test files: passed. The whole suite, with `sdlc_stage.py verify --phase 3 --full`: passed.
- `ruff check shows`: no findings.
- Beside the plan: with today's file, both prompts are the same as the old code's, letter for letter, on the saved answers of the three sites.

**Deviations and notes**

- A paused talk site stays in the two sentences, as the plan says: an old episode can be written again from its posts.
- The test for a fourth site compares the whole prompt with today's, which says more than the two sentences do.
- Every new README part was checked by hand against `sites.py`. The addresses of the three feeds were not changed.
