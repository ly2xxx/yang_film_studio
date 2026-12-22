<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-5@0348f6e -->
## Approach
Add the approved abbreviation spelling and SHA-256 verification inside `voice.py`, add the exact top-level `ruff.toml` and fix the one placeholderless f-string in `topics.py`, then commit-pin both workflows and add `lint.yml`; tests stay in `test_flow.py` and prove each behaviour without new dependencies, network, models, ffmpeg or system fonts.

## Coverage
| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The voice reads every abbreviation in the approved list as separate letters, with A as “eigh” when it appears as a whole capitalised word, in English and in Latin runs inside Mandarin; NBA, NFL, PSG, FIFA and UEFA stay unchanged. | 1-6 | Phase 1 |
| Voice model files are checked against the approved SHA-256 hashes whether they are already present or newly downloaded; a bad existing file is downloaded again, and a bad download is deleted with the run stopping and naming that file. | 7-10 | Phase 2 |
| Every `uses: actions/` line in `bounce-back.yml` and the new lint workflow is pinned to a full 40-character commit with its tag in a comment, including the approved checkout, setup-python, cache and upload-artifact pins. | 11 | Phase 4 |
| A top-level ruff config applies the approved select and ignore rules, the existing `topics.markdown` f-string problem is corrected, and `ruff check shows` reports no findings. | 15-16 | Phase 3 |
| The new lint workflow runs on pull requests and pushes to main with read-only contents, pinned actions, pinned ruff 0.17.8, and SHA-verified actionlint 1.7.7 with shellcheck and pyflakes disabled; tests cover the abbreviation spelling, the good, bad and bad-existing model downloads, and the 40-character action pins in both workflows. | 1-14, 17-18 | Phases 1, 2, 4 |
| The existing tests still pass. | 18 | Phases 1-4 |

## Phase 1: Spell approved abbreviations in the voice
<!-- phase: 1 -->
<!-- targets: shows/sports-daily/tools/voice.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/requirements.txt, .github/workflows/vdlc-book.yml, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, .github/workflows/dependabot-monitor.yml -->

**Goal:** The voice spells the approved abbreviations in English and in Latin runs inside Mandarin, while leaving lowercase text and NBA/NFL/PSG/FIFA/UEFA unchanged.

**Changes:**
- `shows/sports-daily/tools/voice.py`: add the exact module constant:
  ```python
  SPELLED: tuple[str, ...] = ("UFC", "VAR", "ATP", "ERS", "FIA", "KO", "ODI", "IPL", "FA")
  ```
- `shows/sports-daily/tools/voice.py`: add `import re` if it is not already imported, then add private helpers after `SPELLED`:
  ```python
  _SPELL_PATTERN = re.compile(r"(?<![A-Za-z])(?:" + "|".join(SPELLED) + r"|A)(?![A-Za-z])")

  def _spell(token: str) -> str:
      return " ".join("eigh" if letter == "A" else letter for letter in token)
  ```
- `shows/sports-daily/tools/voice.py`: keep `def speakable(text: str) -> str` unchanged in signature. Preserve its existing transformations, and make the final returned string pass through:
  ```python
  return _SPELL_PATTERN.sub(lambda match: _spell(match.group(0)), <existing result>)
  ```
  Do not lowercase, remove, or otherwise change characters that the existing `speakable` already returns.
- `shows/sports-daily/tools/voice.py`: keep `def mandarin(tts)` unchanged in signature. Inside the returned `sounds(text: str) -> str`, for each Latin run currently passed to `tts.tokenizer.phonemize(run)`, pass `speakable(run)` instead. Do not apply this to Chinese runs and do not change the return shape.
- `shows/sports-daily/tests/test_flow.py`: append the tests below. Do not modify or delete existing tests.

**Definition of done:**
- [ ] `test_speakable_spells_each_approved_abbreviation_as_letters`, spec behaviour 1: loop over `{"UFC": "U F C", "VAR": "V eigh R", "ATP": "eigh T P", "ERS": "E R S", "FIA": "F I eigh", "KO": "K O", "ODI": "O D I", "IPL": "I P L", "FA": "F eigh"}` and assert `voice.speakable(token) == expected`; also assert the sentence `"UFC VAR ATP ERS FIA KO ODI IPL FA"` becomes `"U F C V eigh R eigh T P E R S F I eigh K O O D I I P L F eigh"`. No teardown is needed.
- [ ] `test_speakable_spells_a_whole_capital_a_as_eigh`, spec behaviour 2: assert `voice.speakable("A") == "eigh"` and `voice.speakable("A VAR") == "eigh V eigh R"`. No teardown is needed.
- [ ] `test_speakable_leaves_lowercase_mixed_case_empty_and_approved_untouched`, spec behaviours 3-4: assert `voice.speakable("ufc") == "ufc"`, `voice.speakable("Ufc") == "Ufc"`, `voice.speakable("") == ""`, and `voice.speakable("NBA NFL PSG FIFA UEFA") == "NBA NFL PSG FIFA UEFA"`. No teardown is needed.
- [ ] `test_speakable_finds_tokens_beside_chinese_characters`, spec behaviour 5: assert `voice.speakable("看VAR回放") == "看V eigh R回放"`. No teardown is needed.
- [ ] `test_mandarin_phonemizes_spelled_latin_runs`, spec behaviour 6: define a local fake `tokenizer` with `seen: list[str]` and `def phonemize(self, text: str) -> str: self.seen.append(text); return text`; define a local fake `tts` whose `.tokenizer` is that object; call `read = voice.mandarin(tts)`; call `read("看VAR回放")` and `read("NBA")`; assert `tts.tokenizer.seen == ["V eigh R", "NBA"]`. No teardown is needed; the fake is local to the test.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py::test_speakable_spells_each_approved_abbreviation_as_letters shows/sports-daily/tests/test_flow.py::test_speakable_spells_a_whole_capital_a_as_eigh shows/sports-daily/tests/test_flow.py::test_speakable_leaves_lowercase_mixed_case_empty_and_approved_untouched shows/sports-daily/tests/test_flow.py::test_speakable_finds_tokens_beside_chinese_characters shows/sports-daily/tests/test_flow.py::test_mandarin_phonemizes_spelled_latin_runs shows/sports-daily/tests/test_flow.py::test_mandarin_is_read_as_spoken -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Verify voice model hashes
<!-- phase: 2 -->
<!-- targets: shows/sports-daily/tools/voice.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/requirements.txt, shows/sports-daily/tools/topics.py, .github/workflows/vdlc-book.yml, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, .github/workflows/dependabot-monitor.yml -->

**Goal:** `voice.models()` returns the model folder only when each model file matches the approved SHA-256, repairs a bad existing file, and deletes a bad download before raising `SystemExit` naming that file.

**Changes:**
- `shows/sports-daily/tools/voice.py`: add `import hashlib` if it is not already imported. Add the exact module constant:
  ```python
  SHA256: dict[str, str] = {
      "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
      "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
  }
  ```
- `shows/sports-daily/tools/voice.py`: add private helper:
  ```python
  def _sha256(path: Path) -> str:
      digest = hashlib.sha256()
      with path.open("rb") as file:
          for chunk in iter(lambda: file.read(1024 * 1024), b""):
              digest.update(chunk)
      return digest.hexdigest()
  ```
- `shows/sports-daily/tools/voice.py`: keep `def models() -> Path` unchanged in signature. Replace its body with this logic, keeping the existing `FILES` names and existing URL construction:
  ```python
  folder = Path(os.environ.get("BOUNCE_BACK_MODELS", Path.home() / ".cache" / "bounce-back" / "kokoro"))
  folder.mkdir(parents=True, exist_ok=True)
  for name in FILES:
      target = folder / name
      if target.exists() and _sha256(target) == SHA256[name]:
          continue
      part = folder / f"{name}.part"
      urllib.request.urlretrieve(<existing URL for name>, part)
      if _sha256(part) != SHA256[name]:
          part.unlink(missing_ok=True)
          raise SystemExit(f"{name} failed its SHA-256 check")
      part.replace(target)
  return folder
  ```
  Keep `urllib.request.urlretrieve(url, file)` as the download call. A bad existing file is not skipped by the `continue`; it is downloaded again and `part.replace(target)` replaces it when the download matches. A bad download deletes `<name>.part` and raises `SystemExit` whose message contains `<name>`.
- `shows/sports-daily/tests/test_flow.py`: append the tests below and add `import hashlib` at the top if it is not already imported. Do not modify or delete existing tests.

**Definition of done:**
- [ ] `test_models_keeps_good_files_without_downloading`, spec behaviour 7: in `tmp_path`, write bytes `f"good {name}".encode()` for every `name in voice.FILES`; set `monkeypatch.setenv("BOUNCE_BACK_MODELS", str(tmp_path))`; set `monkeypatch.setattr(voice, "SHA256", {name: hashlib.sha256(data).hexdigest() for name, data in contents.items()})`; replace `voice.urllib.request.urlretrieve` with a function that raises `AssertionError("download was called")`; assert `voice.models() == tmp_path`; assert no `tmp_path.glob("*.part")`. `monkeypatch` restores the environment and `urlretrieve`; `tmp_path` is cleaned by pytest.
- [ ] `test_models_downloads_missing_file_to_part_then_renames`, spec behaviour 8: use the same `contents` and `SHA256` monkeypatch; leave all model files missing; patch `voice.urllib.request.urlretrieve(url, file)` to append `Path(file)` to `seen` and write `contents[Path(file).name.removesuffix(".part")]` to `file`; assert `voice.models() == tmp_path`; assert `[path.name for path in seen] == [f"{name}.part" for name in voice.FILES]`; assert every final `<name>` has the good bytes and no `*.part` remains. `monkeypatch` restores the environment and `urlretrieve`; `tmp_path` is cleaned by pytest.
- [ ] `test_models_replaces_a_bad_existing_file`, spec behaviour 9: write good bytes for all but `bad_name = voice.FILES[0]`; write `b"bad"` to `tmp_path / bad_name`; patch `urlretrieve` to write the good `contents[bad_name]`; assert `voice.models() == tmp_path`; assert `(tmp_path / bad_name).read_bytes() == contents[bad_name]`; assert no `*.part` remains. `monkeypatch` restores the environment and `urlretrieve`; `tmp_path` is cleaned by pytest.
- [ ] `test_models_deletes_a_bad_download_and_names_it`, spec behaviour 10: use `bad_name = voice.FILES[0]` and leave model files missing; patch `urlretrieve` to write `b"bad"` to `file`; use `pytest.raises(SystemExit) as caught: voice.models()`; assert `bad_name in str(caught.value)`; assert `not (tmp_path / f"{bad_name}.part").exists()` and `not (tmp_path / bad_name).exists()`. `monkeypatch` restores the environment and `urlretrieve`; `tmp_path` is cleaned by pytest.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py::test_models_keeps_good_files_without_downloading shows/sports-daily/tests/test_flow.py::test_models_downloads_missing_file_to_part_then_renames shows/sports-daily/tests/test_flow.py::test_models_replaces_a_bad_existing_file shows/sports-daily/tests/test_flow.py::test_models_deletes_a_bad_download_and_names_it -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Add ruff config and fix the placeholderless f-string
<!-- phase: 3 -->
<!-- targets: ruff.toml, shows/sports-daily/tools/topics.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/voice.py, shows/sports-daily/requirements.txt, .github/workflows/bounce-back.yml, .github/workflows/vdlc-book.yml, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, .github/workflows/dependabot-monitor.yml -->

**Goal:** The repository has the exact approved ruff configuration and `topics.markdown` contains no placeholderless f-string, so the approved `ruff check shows` command has its known finding removed.

**Changes:**
- `ruff.toml`: add exactly:
  ```toml
  [lint]
  select = ["E4", "E7", "E9", "F"]
  ignore = ["E731"]
  ```
- `shows/sports-daily/tools/topics.py`: keep `def markdown(day: dt.date, topics: list[dict], lang: str = "all") -> str` unchanged. In that function, remove the leading `f` from the one string literal that contains no `{...}` replacement field (the current ruff F541 finding). Do not change any other string or logic.
- `shows/sports-daily/tests/test_flow.py`: append the tests below and add `import ast` and `import tomllib` at the top if they are not already imported. Do not modify or delete existing tests.

**Definition of done:**
- [ ] `test_ruff_config_has_the_approved_select_and_ignore`, spec behaviour 15: read `Path(__file__).resolve().parents[3] / "ruff.toml"`; parse with `tomllib.loads`; assert the parsed object equals `{"lint": {"select": ["E4", "E7", "E9", "F"], "ignore": ["E731"]}}`. No teardown is needed.
- [ ] `test_topics_markdown_has_no_placeholderless_f_string`, spec behaviour 16: read `Path(topics.__file__).read_text(encoding="utf-8")`; parse with `ast.parse`; collect every `ast.JoinedStr` whose `.values` contains no `ast.FormattedValue`; assert the list is empty. This proves the only known `ruff check shows` finding in `topics.markdown` is gone; Phase 4 adds the workflow that runs the real `ruff check shows` command. No teardown is needed.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py::test_ruff_config_has_the_approved_select_and_ignore shows/sports-daily/tests/test_flow.py::test_topics_markdown_has_no_placeholderless_f_string -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Pin workflows and add the lint workflow
<!-- phase: 4 -->
<!-- targets: .github/workflows/bounce-back.yml, .github/workflows/lint.yml, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/voice.py, shows/sports-daily/tools/topics.py, ruff.toml, shows/sports-daily/requirements.txt, .github/workflows/vdlc-book.yml, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, .github/workflows/dependabot-monitor.yml, shows/sports-daily/episodes/** -->

**Goal:** Both workflows use only the approved 40-character action pins, and the new lint workflow runs on pull requests and main pushes with read-only contents, pinned ruff 0.17.8 and SHA-verified actionlint 1.7.7.

**Changes:**
- `.github/workflows/bounce-back.yml`: keep all existing jobs and steps. Replace every `uses: actions/...` line with the matching approved line below. The current file has `actions/checkout` twice, `actions/setup-python` twice, `actions/cache` once and `actions/upload-artifact` once, so every occurrence gets its matching pin:
  ```yaml
  uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0
  uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0
  uses: actions/cache@0057852bfaa89a56745cba8c7296529d2fc39830 # v4.3.0
  uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2
  ```
- `.github/workflows/lint.yml`: add this exact workflow:
  ```yaml
  name: Lint

  on:
    pull_request:
    push:
      branches: [main]

  permissions:
    contents: read

  jobs:
    lint:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0
        - uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0
          with:
            python-version: "3.12"
        - name: Ruff
          run: |
            pip install ruff==0.17.8
            ruff check shows
        - name: actionlint
          run: |
            curl -fsSL -o actionlint.tar.gz https://github.com/rhysd/actionlint/releases/download/v1.7.7/actionlint_1.7.7_linux_amd64.tar.gz
            echo "023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757  actionlint.tar.gz" | sha256sum -c -
            tar -xzf actionlint.tar.gz actionlint
            ./actionlint -shellcheck= -pyflakes=
  ```
- `shows/sports-daily/tests/test_flow.py`: append the tests below and add `import re` at the top if it is not already imported. Do not modify or delete existing tests.

**Definition of done:**
- [ ] `test_every_action_in_bounce_back_and_lint_is_an_approved_pinned_commit`, spec behaviour 11: define `approved = {"actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0", "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0", "actions/cache@0057852bfaa89a56745cba8c7296529d2fc39830 # v4.3.0", "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2"}`; for each of `bounce-back.yml` and `lint.yml`, read `Path(__file__).resolve().parents[3] / ".github" / "workflows" / name`; for every line containing `uses: actions/`, take the text after `uses:` stripped, assert it is in `approved`, and assert `re.fullmatch(r"actions/[a-z-]+@[0-9a-f]{40} # v[0-9.]+", ref)` matches. No teardown is needed.
- [ ] `test_lint_workflow_has_pull_request_push_main_and_read_only_contents`, spec behaviour 12: read `.github/workflows/lint.yml` as text; assert it contains `pull_request:`, contains `push:`, contains `branches: [main]`, and contains `permissions:\n  contents: read`. No teardown is needed.
- [ ] `test_lint_workflow_runs_ruff_and_sha_verified_actionlint`, spec behaviours 13-14: read `.github/workflows/lint.yml` as text; assert it contains `pip install ruff==0.17.8`, contains `ruff check shows`, contains `https://github.com/rhysd/actionlint/releases/download/v1.7.7/actionlint_1.7.7_linux_amd64.tar.gz`, contains `023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757`, and contains `./actionlint -shellcheck= -pyflakes=`. No teardown is needed.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py::test_every_action_in_bounce_back_and_lint_is_an_approved_pinned_commit shows/sports-daily/tests/test_flow.py::test_lint_workflow_has_pull_request_push_main_and_read_only_contents shows/sports-daily/tests/test_flow.py::test_lint_workflow_runs_ruff_and_sha_verified_actionlint -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The abbreviation regex could spell inside words or miss tokens next to Chinese characters; Phase 1’s exact cases for uppercase, lowercase, empty, NBA/NFL/PSG/FIFA/UEFA and `看VAR回放` catch this.
- `mandarin` could phonemize a Chinese run or pass the unspelled Latin run; Phase 1’s fake-tokenizer test records the exact strings `V eigh R` and `NBA`.
- `models()` could leave a `.part` file, fail to replace a bad existing file, or fail to name a bad download; Phase 2’s four tests assert the final file bytes, absence of `*.part`, and the `SystemExit` message.
- The ruff config could be altered or the placeholderless f-string could be missed; Phase 3’s exact TOML assertion and AST check catch both. Any further ruff finding would be caught by Phase 4’s lint workflow.
- A workflow edit could miss a duplicate action line or use a short tag; Phase 4’s test reads every `uses: actions/` line in both workflows and requires one of the four approved 40-character pins.
- `actionlint` is not run in the phase Verify blocks because the repository has no actionlint binary and Verify cannot use the network; the new lint workflow runs the exact `actionlint -shellcheck= -pyflakes=` command in CI, and Phase 4’s tests assert that command and its hash are present.

## Open questions
- The exact placeholderless f-string line in `topics.markdown` was not supplied. Assumption: it is the only F541 finding and removing its `f` prefix is the whole code change; Phase 3’s AST test catches any remaining placeholderless f-string in that file.
- `shows/sports-daily/README.md` was not supplied. Assumption: it is not changed, because this piece’s approved outcome does not name it and the supplied files do not show that it documents the model-download or lint commands changed here.
- The lint workflow’s `name`, job id and step names are not specified. Assumption: only the file path, triggers, permissions, commands and pinned refs are contractual.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/005-bounce-back-fixes-piece-5-voice/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/005-bounce-back-fixes-piece-5-voice`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

