<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-5@294d2c1 -->
## Summary
Bounce Back’s voice will spell the approved sports abbreviations as letters in English and in Latin runs inside Mandarin, and will verify Kokoro model files against pinned SHA-256 hashes before use. The daily workflow’s actions will be commit-pinned, a top-level ruff config and new lint workflow will check Python and workflows before merge, and tests will cover the spelling, model downloads and pins.

## Behaviour
1. Given text containing a whole uppercase token in `SPELLED`, when `voice.speakable(text)` runs, then it spells that token as `U F C`, `V eigh R`, `eigh T P`, `E R S`, `F I eigh`, `K O`, `O D I`, `I P L` or `F eigh` according to the token, preserving every other character.
2. Given a standalone whole uppercase `A`, when `voice.speakable("A")` runs, then it returns `eigh`.
3. Given lowercase or mixed-case input such as `ufc` or `Ufc`, or the empty string, when `voice.speakable` runs, then no approved token is spelled and the empty string remains empty.
4. Given `NBA`, `NFL`, `PSG`, `FIFA` or `UEFA`, when `voice.speakable` runs, then each remains unchanged and is neither lowercased nor spelled.
5. Given an approved token immediately next to Chinese characters, when `voice.speakable("看VAR回放")` runs, then it returns `看V eigh R回放`, proving the boundary works without `\b`.
6. Given a fake `tts` whose `tokenizer.phonemize` records its argument, when the function returned by `voice.mandarin(tts)` processes `看VAR回放` and `NBA`, then the recorded Latin runs are `V eigh R` and `NBA`.
7. Given a models folder where every name in `FILES` exists and matches `voice.SHA256`, when `voice.models()` runs, then no download occurs and the folder `Path` is returned.
8. Given a missing model file, when `voice.models()` runs, then it downloads to `<name>.part`, verifies the SHA-256, renames the verified file to `<name>`, and returns the folder `Path`.
9. Given an existing model file whose SHA-256 does not match `voice.SHA256`, when `voice.models()` runs, then it downloads the file again and replaces the bad file when the new download matches.
10. Given a downloaded model file whose SHA-256 does not match `voice.SHA256`, when `voice.models()` runs, then it deletes the downloaded file and raises `SystemExit` whose message names that file.
11. Given `.github/workflows/bounce-back.yml` and `.github/workflows/lint.yml`, when every `uses: actions/` line is read, then its ref is exactly one of `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0`, `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0`, `actions/cache@0057852bfaa89a56745cba8c7296529d2fc39830 # v4.3.0` or `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2`.
12. Given `.github/workflows/lint.yml`, when read, then it triggers on `pull_request` and on `push` to `main`, and sets `permissions: contents: read`.
13. Given `.github/workflows/lint.yml`, when read, then it runs `pip install ruff==0.17.8` and `ruff check shows`.
14. Given `.github/workflows/lint.yml`, when read, then it downloads `actionlint_1.7.7_linux_amd64.tar.gz`, verifies SHA-256 `023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757`, and runs `actionlint -shellcheck= -pyflakes=`.
15. Given top-level `ruff.toml`, when read, then `[lint]` contains `select = ["E4", "E7", "E9", "F"]` and `ignore = ["E731"]`.
16. Given the repository with the corrected `topics.markdown`, when `ruff check shows` runs with ruff 0.17.8, then it reports no findings.
17. Given all workflows after pinning, when `actionlint -shellcheck= -pyflakes=` runs, then it reports no findings.
18. Given `shows/sports-daily/tests/test_flow.py`, when the full pytest suite runs without network, secrets, a model, ffmpeg or system fonts, then all existing tests and the new spelling, model-download and action-pin tests pass.

## Interfaces
`shows/sports-daily/tools/voice.py` adds these exact names and values; existing signatures `models() -> Path`, `speakable(text: str) -> str` and `mandarin(tts)` stay unchanged.

```python
SPELLED: tuple[str, ...] = ("UFC", "VAR", "ATP", "ERS", "FIA", "KO", "ODI", "IPL", "FA")
SHA256: dict[str, str] = {
    "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}
```

`shows/sports-daily/tools/topics.py` keeps `def markdown(day: dt.date, topics: list[dict], lang: str = "all") -> str` unchanged; only the placeholderless f-string is corrected.

`ruff.toml` is added at repository root with exactly:

```toml
[lint]
select = ["E4", "E7", "E9", "F"]
ignore = ["E731"]
```

`.github/workflows/lint.yml` is added; it has no Python API. Its observable workflow contract is `on: pull_request`, `on: push: branches: [main]`, `permissions: contents: read`, the ruff and actionlint commands above, and only the four approved pinned `uses: actions/...` refs.

`.github/workflows/bounce-back.yml` keeps its existing jobs; every `uses: actions/...` ref is replaced with the matching approved pinned line above.

## Out of scope
New sports or sources, new voices, changes to the video format, and changes to Max or the stage look. New runtime dependencies, including any change to `shows/sports-daily/requirements.txt`. Changes to `.github/workflows/vdlc-book.yml`, `sdlc.yml`, `sdlc-phase.yml`, `dependabot-monitor.yml`, or anything under `shows/sports-daily/episodes/`. Changes to existing model filenames, release URL, voice names, CLI arguments, `script.json` or `timing.json` formats.

## Open questions
- The design says to test the spelling in a plain function both `speakable` and `mandarin` call but does not name it. Assumption: `speakable` is that function; no new public helper is introduced, and `mandarin` applies it to Latin runs.
- The new lint workflow’s `name`, job id and step names are not specified. Assumption: only the file path, triggers, permissions, commands and pinned refs are contractual.
- The content of `shows/sports-daily/README.md` was not supplied; the approved rules require updating it only when this piece changes something it describes. Assumption: update it only if it directly documents the model download or lint commands changed here.
