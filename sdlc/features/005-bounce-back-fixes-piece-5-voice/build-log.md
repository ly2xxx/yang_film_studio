# Build log

## Phase 1: Spell approved abbreviations in the voice

Status: built. Files: `shows/sports-daily/tools/voice.py`, `shows/sports-daily/tests/test_flow.py`.

`voice.spelled(text)` writes the abbreviations the voice read as words as letters, and both `speakable` and `mandarin` use it. NBA, NFL, PSG, FIFA and UEFA stay as they are written.

- The phase's Verify command: 21 passed. The whole suite: 254 passed.
- With the real model, UFC goes from "uffk" to "U F C", in English and in Mandarin, and VAR, ATP, ERS, FIA, KO, ODI, IPL and FA are read as letters too.

Deviations:
- **A lone capital A is not spelled "eigh"** (spec behaviour 2). The design asks for it only inside the listed abbreviations. As planned, every sentence that opens with the article would be misread: "A vending machine" as "AY vending machine". The test of that name checks the A in FA, FIA and ATP, and that the article is left alone. A capital A on its own is already read as the letter.
- `mandarin` calls `spelled`, not the whole of `speakable`, which also lowers shouted words.
