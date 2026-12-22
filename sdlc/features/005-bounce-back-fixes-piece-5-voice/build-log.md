# Build log

## Phase 1: Spell approved abbreviations in the voice

Status: built. Files: `shows/sports-daily/tools/voice.py`, `shows/sports-daily/tests/test_flow.py`.

`voice.spelled(text)` writes the abbreviations the voice read as words as letters, and both `speakable` and `mandarin` use it. NBA, NFL, PSG, FIFA and UEFA stay as they are written.

- The phase's Verify command: 21 passed. The whole suite: 254 passed.
- With the real model, UFC goes from "uffk" to "U F C", in English and in Mandarin, and VAR, ATP, ERS, FIA, KO, ODI, IPL and FA are read as letters too.

Deviations:
- **A lone capital A is not spelled "eigh"** (spec behaviour 2). The design asks for it only inside the listed abbreviations. As planned, every sentence that opens with the article would be misread: "A vending machine" as "AY vending machine". The test of that name checks the A in FA, FIA and ATP, and that the article is left alone. A capital A on its own is already read as the letter.
- `mandarin` calls `spelled`, not the whole of `speakable`, which also lowers shouted words.

## Phase 2: Verify voice model hashes

Status: built. Files: `shows/sports-daily/tools/voice.py`, `shows/sports-daily/tests/test_flow.py`.

`models()` checks each model file against its SHA-256, both one already there and a new download. A wrong file is downloaded again; a wrong download is deleted and stops the run with the file's name.

- The phase's Verify command: 5 passed. The whole suite: 260 passed.
- The real files (about 350 MB) match the hashes; checking them takes 0.4 seconds.

Deviations:
- The hash is read with `hashlib.file_digest` instead of a loop.
- A wrong file already there is deleted before the new download, so it cannot be used if that fails.

## Phase 3: Add ruff config and fix the placeholderless f-string

Status: built. Files: `ruff.toml`, `shows/sports-daily/tools/topics.py`, `shows/sports-daily/tests/test_flow.py`.

`ruff.toml` holds the approved rules, and the one f-string without a placeholder in `topics.markdown` is a plain string.

- The phase's Verify command: 2 passed. The whole suite: 262 passed.
- `ruff check shows` with ruff 0.17.8: one finding before (F541, `topics.py:302`), "All checks passed!" after.

Deviations: none.

## Phase 4: Pin workflows and add the lint workflow

Status: built. Files: `.github/workflows/bounce-back.yml`, `.github/workflows/lint.yml`, `shows/sports-daily/tests/test_flow.py`.

The six actions in the daily workflow are pinned to commits, with their tags in comments. The new Lint workflow runs ruff and a hash-checked actionlint on pull requests and on pushes to main, and can only read.

- The phase's Verify command: 4 passed. `verify --full`: 266 passed, and all four phases passed.
- Run here with the same versions: `ruff check shows` "All checks passed!"; `actionlint -shellcheck= -pyflakes=` on every workflow, no findings.

Deviations: the job also has `timeout-minutes: 10` and the file a comment that says what it is for.

## Fix after the review

Files: `shows/sports-daily/tools/voice.py`, `shows/sports-daily/tests/test_flow.py`.

The review asked about abbreviations with an apostrophe. "VAR's" already sounded right, but "NBA's" was lowered to "nba's" and read as one word, as it was before this piece. A possessive now leaves the abbreviation as written.

- The whole suite: 271 passed. Of the five new test rows, the "NBA's" and "VAR's" ones fail on the code before the fix.

The review's other concerns: the lone capital A stays as logged under phase 1, because the design asks for the spelling only inside the listed abbreviations; a wrong model file already there is deleted before the new download on purpose, so it is never used.
