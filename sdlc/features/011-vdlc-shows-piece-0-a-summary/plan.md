<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-0@f51c759 -->
## Approach
Add the two run-page summaries, naming and failure visibility to the two existing workflows, and prove each change through the two existing pytest files. Phase 1 fixes the topics summary and the Bounce Back comment; Phase 2 adds all job/step names, the artifact `id`, and the report-only `Show what was made` step; Phase 3 adds the file table and optional download line; Phase 4 adds the failure summary and moves Safe Mode’s issue-number guard.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Both jobs in both workflows are titled `1 · Find the stories` and `2 · Make the episode`, and every step in both jobs has a plain, readable name. | 1, 2, 3 | Phase 2 |
| The topics job’s run summary shows the link to the topics issue, then a blank line, then the contents of `out/topics.md` — in both shows. | 4 | Phase 1 |
| The episode job’s run summary shows the report, a `\| File made \| Size \|` table listing each `.mp4`, `.pdf` and `script.md` in the episode’s folder with sizes written like `9.1MB`, and a download line with the kept artifacts’ link that disappears when there is no link. | 5, 6, 7, 8, 9, 10, 11, 12 | Phases 2, 3 |
| A run that fails writes the same failure text to the summary before posting it on the issue; in Safe Mode the issue-number check happens after that. | 13, 14 | Phase 4 |
| The comment at the top of `bounce-back.yml` no longer claims there is no Chinese voice. | 15 | Phase 1 |
| The tests of `shows/sports-daily/tests/test_flow.py` and `shows/tech-daily/tests/test_safe_mode_daily.py` check the names, the topics summary, the step’s script writing the report, table and download line (and leaving the line out), and the failure summary. | 16, 17 | Phases 1, 2, 3, 4 |
| The existing tests still pass. | 18 | Phases 1, 2, 3, 4 |

## Phase 1: Topics summary and corrected comment

<!-- phase: 1 -->
<!-- targets: .github/workflows/bounce-back.yml, .github/workflows/safe-mode.yml, shows/sports-daily/tests/test_flow.py, shows/tech-daily/tests/test_safe_mode_daily.py -->
<!-- frozen: shows/sports-daily/tools/*, shows/tech-daily/safemode/* -->

**Goal:** A reviewer can see that both `Open the topics issue` steps write the issue link, a blank line, then `out/topics.md`, and that Bounce Back’s top comment now says a Chinese voice exists.

**Changes:**
- `.github/workflows/bounce-back.yml` and `.github/workflows/safe-mode.yml`, in `Open the topics issue`:
  - Keep the existing `gh issue create` invocation and its labels/body exactly as they are.
  - Ensure its stdout URL is held in a shell variable named `ISSUE_URL`; derive `NUMBER=${ISSUE_URL##*/}` and keep writing the existing `steps.issue.outputs.number` value to `$GITHUB_OUTPUT`.
  - Replace the existing single summary line with exactly this block, with no `${{` anywhere inside it:
    ```bash
    {
      printf 'The topics issue: %s\n\n' "$ISSUE_URL"
      cat out/topics.md
    } >> "$GITHUB_STEP_SUMMARY"
    ```
- `.github/workflows/bounce-back.yml`, top comment block: remove the substring `there is no Chinese voice yet` and state in its place that a Chinese voice is available, for example `# A Chinese voice is available.` Do not change any other comment text.
- `shows/tech-daily/tests/test_safe_mode_daily.py`:
  - Add imports `os`, `subprocess`, `textwrap`.
  - Add helper:
    ```python
    def script_of(job: str, name: str) -> str:
        body = steps(job)[name].split("\n        run: ", 1)[1]
        if body.startswith("|"):
            body = body[1:]
        return textwrap.dedent(body).strip("\n")
    ```
  - Add `test_the_topics_reach_the_summary(tmp_path)`:
    - Create `tmp_path/out/topics.md` containing `STORY ONE\n`.
    - Create `tmp_path/bin/gh` as an executable shell script that prints `https://github.com/owner/repo/issues/7\n`.
    - Put `tmp_path/bin` first on `PATH`, set `GITHUB_STEP_SUMMARY` to `tmp_path/summary.md`, set `GITHUB_OUTPUT` to `tmp_path/gh-output`, set `GITHUB_REPOSITORY=owner/repo`.
    - Run `script_of(TOPICS, "Open the topics issue")` with `bash -e -o pipefail`, `cwd=tmp_path`, `check=True`.
    - Assert the summary contains `https://github.com/owner/repo/issues/7`, contains `\n\nSTORY ONE`, and has the URL on the first line.
- `shows/sports-daily/tests/test_flow.py`:
  - Add `import os`, `import re`, `import subprocess`, `import textwrap`, and `from pathlib import Path`.
  - Add a local `steps(job: str) -> dict[str, str]` helper with the same body and regex as Safe Mode’s helper.
  - Add `script_of(job: str, name: str) -> str` with the same body as Safe Mode’s helper.
  - Add `test_the_topics_reach_the_summary(tmp_path)` using `workflow()` to slice `TOPICS` from `"\n  topics:\n"` to `"\n  episode:\n"`; run the same fake-`gh` pattern and assert the same URL, blank line and `STORY ONE` order.
  - Add `test_the_comment_no_longer_denies_a_chinese_voice()`: read `workflow()`, assert `"there is no Chinese voice yet" not in text`, and assert `"Chinese voice" in text`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_the_topics_reach_the_summary`: proves spec 4 for Safe Mode by running the extracted `Open the topics issue` script with a fake `gh`, asserting the fake issue URL and `out/topics.md` appear in that order separated by a blank line; `tmp_path` isolation removes all files.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_the_topics_reach_the_summary`: proves spec 4 for Bounce Back with the same fake-`gh` execution and order assertions.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_the_comment_no_longer_denies_a_chinese_voice`: proves spec 15 by asserting the old sentence is absent and `Chinese voice` is present.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py shows/tech-daily/tests/test_safe_mode_daily.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Job names, step names, and report-only episode summary

<!-- phase: 2 -->
<!-- targets: .github/workflows/bounce-back.yml, .github/workflows/safe-mode.yml, shows/sports-daily/tests/test_flow.py, shows/tech-daily/tests/test_safe_mode_daily.py -->
<!-- frozen: shows/sports-daily/tools/*, shows/tech-daily/safemode/* -->

**Goal:** A reviewer can see both workflows name their jobs and every step, add `id: files` and `id: pr`, and insert `Show what was made` so it runs the report command and appends `out/report.md`, while `Report on the issue` only posts that file.

**Changes:**
- In both `.github/workflows/bounce-back.yml` and `.github/workflows/safe-mode.yml`:
  - Under `jobs.topics`, add/replace `name: 1 · Find the stories`.
  - Under `jobs.episode`, add/replace `name: 2 · Make the episode`.
  - Ensure every step has a `name:` line. Apply exactly: checkout `Get the repository`; setup-python `Set up Python`; topics pip install `Install what the topics need`; cache `Get the voice model`; upload-artifact `Keep the videos and books to download` plus `id: files`; former `Install` becomes `Install the video tools and packages`. All other existing step names stay unchanged.
  - Ensure `Open the pull request` has `id: pr`; do not change its command.
  - Move the existing report command from `Report on the issue` verbatim to the top of the new `Show what was made` step. For Safe Mode this is `python -m safemode report`; for Bounce Back use the exact existing `episode.py report` invocation.
  - Insert this step immediately after `Open the pull request` and immediately before `Report on the issue`:
    ```yaml
          - name: Show what was made
            env:
              PR: ${{ steps.pr.outputs.url }}
              DOWNLOAD: ${{ steps.files.outputs.artifact-url }}
            run: |
              # the moved report command from Report on the issue goes here, verbatim
              cat out/report.md >> "$GITHUB_STEP_SUMMARY"
    ```
  - In `Report on the issue`, delete only the report-command invocation; keep the existing `gh issue comment ... --body-file out/report.md` invocation and surrounding shell unchanged.
- `shows/tech-daily/tests/test_safe_mode_daily.py`:
  - Change `assert len(scripts) == 13` to `assert len(scripts) == 15`.
  - Add `run_show(tmp_path: Path, made: dict, download: str) -> str`:
    - Create `tmp_path/out`; write `out/report.md` as `REPORT\n`; write `out/made.json` as `json.dumps(made)`.
    - Create `tmp_path/bin/python` and `tmp_path/bin/python3`, each an executable shell script: if `"$1" = "-"`, `exec sys.executable "$@"`; otherwise `exit 0`.
    - Set env `GITHUB_STEP_SUMMARY=tmp_path/summary.md`, `DOWNLOAD=download`, `PR=https://example.test/pr/1`, `REPO=owner/repo`, `BRANCH=b`, `ISSUE=7`, `RUN_URL=https://example.test/run/1`, and prepend `tmp_path/bin` to `PATH`.
    - Run `script_of(EPISODE, "Show what was made")` with `bash -e -o pipefail`, `cwd=tmp_path`, `check=True`, and return the summary text.
  - Add `test_both_jobs_and_every_step_have_a_plain_name`: assert `"    name: 1 · Find the stories\n" in TOPICS`, `"    name: 2 · Make the episode\n" in EPISODE`, every key in `steps(TOPICS) | steps(EPISODE)` does not start with `uses:` or `run:`, and all new names from the Changes list are present.
  - Add `test_show_what_was_made_shows_the_report`: call `run_show(tmp_path, {"folder": "episodes/missing"}, "")` and assert the returned summary is exactly `REPORT\n`.
  - Add `test_show_what_was_made_sits_between_the_pull_request_and_the_issue`: assert order `Open the pull request`, `Show what was made`, `Report on the issue` in `list(steps(EPISODE))`; assert `Show what was made` contains `PR: ${{ steps.pr.outputs.url }}` and `DOWNLOAD: ${{ steps.files.outputs.artifact-url }}`; assert `Keep the videos and books to download` contains `id: files`.
  - Add `test_report_on_the_issue_only_posts_the_report`: assert `"out/report.md"` is in `steps(EPISODE)["Report on the issue"]` and `"safemode report"` is not.
- `shows/sports-daily/tests/test_flow.py`:
  - Add equivalent `run_show`, `test_both_jobs_and_every_step_have_a_plain_name`, `test_show_what_was_made_shows_the_report`, `test_show_what_was_made_sits_between_the_pull_request_and_the_issue`, and `test_report_on_the_issue_only_posts_the_report`; in the report-step test assert `"episode.py report"` is absent.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_both_jobs_and_every_step_have_a_plain_name`: proves specs 1, 2 and 3 for Safe Mode by parsing the job text and asserting job names, named steps, and exact new step names.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_both_jobs_and_every_step_have_a_plain_name`: proves specs 1, 2 and 3 for Bounce Back with the same parsing.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_show_what_was_made_shows_the_report`: proves the report half of spec 8 and the placement of spec 5 by running the extracted step with a fake Python report command and a prewritten `out/report.md`, asserting the summary is `REPORT\n`.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_show_what_was_made_shows_the_report`: same proof for Bounce Back.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_show_what_was_made_sits_between_the_pull_request_and_the_issue`: proves specs 5, 6 and 7 by order, `env` strings, and `id: files`.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_show_what_was_made_sits_between_the_pull_request_and_the_issue`: same proof for Bounce Back.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_report_on_the_issue_only_posts_the_report`: proves spec 12 for Safe Mode by asserting `out/report.md` is posted and `safemode report` is gone from `Report on the issue`.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_report_on_the_issue_only_posts_the_report`: proves spec 12 for Bounce Back by asserting `episode.py report` is gone from `Report on the issue`.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_no_outside_text_stands_inside_a_script`: proves spec 17 by expecting exactly 15 scripts and no `${{` in any script.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py shows/tech-daily/tests/test_safe_mode_daily.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Episode file table and optional download line

<!-- phase: 3 -->
<!-- targets: .github/workflows/bounce-back.yml, .github/workflows/safe-mode.yml, shows/sports-daily/tests/test_flow.py, shows/tech-daily/tests/test_safe_mode_daily.py -->
<!-- frozen: shows/sports-daily/tools/*, shows/tech-daily/safemode/* -->

**Goal:** A reviewer can see `Show what was made` append the report, the `| File made | Size |` table built from `made.json`, and the download line only when `DOWNLOAD` is non-empty.

**Changes:**
- In both workflows, replace the `Show what was made` run body after the moved report command with exactly this shell block, preserving the report command above it:
  ```bash
  {
    cat out/report.md
    printf '\n| File made | Size |\n| :-- | --: |\n'
    python - <<'PY'
  import json
  from pathlib import Path

  made = json.loads(Path("out/made.json").read_text(encoding="utf-8"))
  folders = []
  if isinstance(made.get("books"), list):
      folders = [book["folder"] for book in made["books"] if book.get("folder")]
  elif made.get("folder"):
      folders = [made["folder"]]

  seen = set()
  for folder in folders:
      root = Path(folder)
      if not root.is_dir():
          continue
      for path in sorted(root.iterdir()):
          if not path.is_file():
              continue
          if path.suffix not in {".mp4", ".pdf"} and path.name != "script.md":
              continue
          key = str(path.resolve())
          if key in seen:
              continue
          seen.add(key)
          size = path.stat().st_size / 1_000_000
          print(f"| {path.name} | {size:.1f}MB |")
  PY
    if [ -n "${DOWNLOAD:-}" ]; then
      printf '\n**Download the videos and books** (kept for 30 days): %s\n' "$DOWNLOAD"
    fi
  } >> "$GITHUB_STEP_SUMMARY"
  ```
  Do not add `${{` inside the script; `PR` and `DOWNLOAD` stay in `env`.
- `shows/tech-daily/tests/test_safe_mode_daily.py`:
  - Add `test_show_what_was_made_writes_the_report_table_and_download(tmp_path)`:
    - Copy `SHOW / "episodes" / "2026-12-22-pilot"` to `tmp_path/episodes/2026-12-22-pilot`.
    - Write `check.json` with `{"problems": [], "names": [], "seconds": 180.0, "tries": 1}`.
    - Write `clip.mp4` with `9_100_000` bytes, `book.pdf` with `2_000_000` bytes, `script.md` with `script\n`.
    - Call `run_show(tmp_path, {"folder": "episodes/2026-12-22-pilot"}, "https://example.test/artifacts/1")`.
    - Assert summary starts with `REPORT`, contains `| File made | Size |`, `| clip.mp4 | 9.1MB |`, `| book.pdf | 2.0MB |`, `| script.md | 0.0MB |`, and `**Download the videos and books** (kept for 30 days): https://example.test/artifacts/1`.
  - Add `test_show_what_was_made_leaves_out_an_empty_download(tmp_path)`:
    - Create `tmp_path/episodes/empty` with only `facts.json`.
    - Call `run_show(tmp_path, {"folder": "episodes/empty"}, "")`.
    - Assert `| File made | Size |` is present, no `clip.mp4`, `book.pdf` or `script.md` row is present, and `**Download the videos and books**` is absent.
- `shows/sports-daily/tests/test_flow.py`:
  - Add `test_show_what_was_made_writes_the_report_table_and_download(tmp_path)` using `shows/sports-daily/episodes/2026-12-22-man-united`; add `check.json` with `{"tries": 1, "seconds": 150, "names_to_read": []}`, add a stand-in `.mp4`, and assert the copied episode’s existing `.pdf` and `script.md` appear with one-decimal `MB` sizes plus the download line.
  - Add `test_show_what_was_made_leaves_out_an_empty_download(tmp_path)` with an empty episode folder.
  - Add `test_show_what_was_made_lists_every_book_folder(tmp_path)`: create `episodes/a` with `a.mp4` and `episodes/b` with `b.pdf`; call `run_show(tmp_path, {"books": [{"folder": "episodes/a"}, {"folder": "episodes/b"}]}, "")`; assert both `| a.mp4 |` and `| b.pdf |` rows appear.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_show_what_was_made_writes_the_report_table_and_download`: proves spec 8 and 9 for the populated case by running the extracted step and asserting the report, exact header, exact `9.1MB` row, and exact download line.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_show_what_was_made_leaves_out_an_empty_download`: proves spec 9 and 10 for Safe Mode by asserting the header remains, no missing-file text appears, and the download line is absent.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_show_what_was_made_writes_the_report_table_and_download`: proves spec 8 and 9 for Bounce Back with the copied Man United episode and a stand-in `.mp4`.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_show_what_was_made_leaves_out_an_empty_download`: proves spec 9 and 10 for Bounce Back.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_show_what_was_made_lists_every_book_folder`: proves spec 11 by asserting files from both `books[].folder` entries.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py shows/tech-daily/tests/test_safe_mode_daily.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Failure text in the summary before posting

<!-- phase: 4 -->
<!-- targets: .github/workflows/bounce-back.yml, .github/workflows/safe-mode.yml, shows/sports-daily/tests/test_flow.py, shows/tech-daily/tests/test_safe_mode_daily.py -->
<!-- frozen: shows/sports-daily/tools/*, shows/tech-daily/safemode/* -->

**Goal:** A reviewer can see each `Report a failure` step append `out/failure.md` to `$GITHUB_STEP_SUMMARY` before it tries to comment on the issue, and Safe Mode’s numeric `ISSUE` guard runs after that append.

**Changes:**
- In both workflows, in `Report a failure`:
  - Keep the existing text generation into `out/failure.md`.
  - Immediately after that file is written, add exactly:
    ```bash
    cat out/failure.md >> "$GITHUB_STEP_SUMMARY"
    ```
  - In `.github/workflows/safe-mode.yml`, move the existing guard:
    ```bash
    case "$ISSUE" in
      ''|*[!0-9]*) exit 0;;
    esac
    ```
    to immediately after the `cat` line and before `gh issue comment`. If the guard currently precedes the failure-text generation, move the generation and the `cat` above the guard, then keep the guard, then the comment attempt.
  - Keep `if: failure()` and the existing `gh issue comment ... --body-file out/failure.md` attempt.
- `shows/tech-daily/tests/test_safe_mode_daily.py`:
  - Extend `test_a_failure_is_reported_as_plain_text(tmp_path)`:
    - Keep the existing assertions for `if: failure()` and `tail -n 20 out/errors.txt | sed 's/^/    /'`.
    - Add `assert 'cat out/failure.md >> "$GITHUB_STEP_SUMMARY"' in script_of(EPISODE, "Report a failure")`.
    - Assert the index of that `cat` line is less than the index of `case "$ISSUE"` and less than the index of `gh issue comment`.
    - Create `tmp_path/out/errors.txt` with `boom\n`; create a fake `gh` that writes a marker file and prints nothing; set `GITHUB_STEP_SUMMARY`, `ISSUE=""`, and the other existing failure env names; run the extracted script with `bash -e -o pipefail`, `cwd=tmp_path`, `check=True`.
    - Assert the summary contains `boom`, `out/failure.md` exists, and the fake-`gh` marker does not exist.
- `shows/sports-daily/tests/test_flow.py`:
  - Add `test_a_failure_is_written_to_the_summary_before_it_is_posted(tmp_path)`:
    - Extract `Report a failure`; assert `cat out/failure.md >> "$GITHUB_STEP_SUMMARY"` appears before `gh issue comment`.
    - Create `out/errors.txt` with `boom\n`, fake `gh` writing a marker, set `ISSUE=7`, run the script, assert the summary contains `boom` and the marker exists.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_a_failure_is_reported_as_plain_text`: proves specs 13 and 14 by executing the Safe Mode failure step with `ISSUE=""`, asserting the summary contains the failure text, no issue comment is attempted, and the `case "$ISSUE"` guard appears after the summary write.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_a_failure_is_written_to_the_summary_before_it_is_posted`: proves spec 13 for Bounce Back by executing with a fake `gh` and asserting the summary carries the failure text before the post marker is written.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py shows/tech-daily/tests/test_safe_mode_daily.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- YAML indentation or step order could break parsing: Phase 2’s order tests and both workflows’ existing text-based tests catch this.
- The script count could differ from `15`: Phase 2 changes `test_no_outside_text_stands_inside_a_script` to the approved `15`, and that test fails immediately if the workflow shape is wrong.
- Moving the report command could stop `out/report.md` being produced: Phase 2 asserts the command is in `Show what was made` and absent from `Report on the issue`; Phase 3 executes the step with a prewritten report.
- Table formatting or size rounding could drift from `9.1MB`: Phase 3 asserts exact rows and sizes.
- The empty-download case could accidentally keep the download line: Phase 3 runs the extracted step with `DOWNLOAD=""` and asserts the line is absent.
- Safe Mode’s failure guard could run before the summary write: Phase 4 asserts ordering and executes with `ISSUE=""` to prove no post is attempted.
- A test fake could hide a real command change: the plan keeps static assertions for the moved report command, env names, and failure ordering alongside execution tests.

## Open questions
- The exact report-command line in each `Report on the issue` is not shown; assumed it is moved verbatim into `Show what was made`. If the moved command depends on shell variables set only in `Report on the issue`, those variables must move with it.
- `Open the pull request` is assumed to expose a `url` output for `steps.pr.outputs.url`; if it does not, the builder must use the action’s actual URL output, which is not shown in the supplied facts.
- The final script count is taken from spec behaviour 17 as `15`; Phase 2 asserts that exact number.
- Sizes are assumed decimal MB (`1 MB = 1,000,000 bytes`) rounded to one decimal, and the `File made` cell is assumed to be the basename.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/011-vdlc-shows-piece-0-a-summary/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/011-vdlc-shows-piece-0-a-summary`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

