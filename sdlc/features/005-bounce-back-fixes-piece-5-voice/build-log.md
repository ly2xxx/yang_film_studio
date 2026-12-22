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
