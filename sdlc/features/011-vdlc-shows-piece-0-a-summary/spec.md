<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-0@a491c44 -->
## Summary
Update `.github/workflows/bounce-back.yml` and `.github/workflows/safe-mode.yml` so both jobs and every step have plain names, the topics job writes the issue link and `out/topics.md` to the run summary, and the episode job gains `Show what was made` to publish the report, file-size table and optional artifact download link. Extend the two existing test files to prove those behaviours offline, including the empty-download and failure-summary cases.

## Behaviour
1. Given either `.github/workflows/bounce-back.yml` or `.github/workflows/safe-mode.yml`, when the workflow is parsed, then `jobs.topics.name` is `1 · Find the stories` and `jobs.episode.name` is `2 · Make the episode`.
2. Given either workflow, when every step under `jobs.topics.steps` and `jobs.episode.steps` is read, then every step has a `name:` and no step is identified only by `uses:` or `run:`.
3. Given either workflow, when the step names are compared with the approved names, then the checkout step is `Get the repository`, setup-python is `Set up Python`, the topics pip-install step is `Install what the topics need`, the cache step is `Get the voice model`, the upload-artifact step is `Keep the videos and books to download` with `id: files`, and the former `Install` step is `Install the video tools and packages`; all other step names are unchanged.
4. Given either workflow’s `topics` job, when `Open the topics issue` runs, then `$GITHUB_STEP_SUMMARY` receives a line containing the issue URL, then a blank line, then the contents of `out/topics.md`.
5. Given either workflow’s `episode` job, when the steps are listed in order, then `Show what was made` is immediately after `Open the pull request` and immediately before `Report on the issue`.
6. Given `Show what was made` in either workflow, when its `env` is read, then `PR` is `${{ steps.pr.outputs.url }}` and `DOWNLOAD` is `${{ steps.files.outputs.artifact-url }}`.
7. Given `Keep the videos and books to download`, when its YAML is read, then it has `id: files`.
8. Given `Show what was made` runs with `out/report.md`, a `made.json` naming one or more episode folders, and at least one existing `.mp4`, `.pdf` or `script.md` in those folders, when it completes, then the summary contains, in order, the report text, the header `| File made | Size |`, one row for each existing matching file with its size written like `9.1MB`, and the line `**Download the videos and books** (kept for 30 days): <DOWNLOAD>` when `DOWNLOAD` is non-empty.
9. Given `Show what was made` runs with `DOWNLOAD` empty, when it completes, then the summary does not contain `**Download the videos and books**` and still contains the report and the file table.
10. Given an episode folder named by `made.json` has no `.mp4`, `.pdf` or `script.md`, when `Show what was made` writes the table, then the summary contains the `| File made | Size |` header and no data row for that missing file, and no text about the missing file appears.
11. Given Bounce Back’s `out/made.json` has more than one `books[].folder`, when `Show what was made` writes the table, then it lists matching files from each folder.
12. Given either workflow’s `Report on the issue`, when its `run` script is read, then it posts `out/report.md` and no longer invokes the show’s report command (`episode.py report` for Bounce Back, `python -m safemode report` for Safe Mode).
13. Given either workflow’s `Report a failure`, when it runs, then it writes to `$GITHUB_STEP_SUMMARY` the same text it writes to `out/failure.md` before it attempts to post that text on the issue.
14. Given `safe-mode.yml`’s `Report a failure` with an `ISSUE` that is empty or non-numeric, when it runs, then the failure text is still written to `$GITHUB_STEP_SUMMARY`, the `case "$ISSUE"` guard appears after that write, and no issue comment is attempted.
15. Given the top comment of `bounce-back.yml`, when it is read, then it no longer contains `there is no Chinese voice yet` and states that a Chinese voice exists.
16. Given `shows/sports-daily/tests/test_flow.py` and `shows/tech-daily/tests/test_safe_mode_daily.py` run offline, when their new checks execute, then they assert the job names and step names, the topics summary, the `Show what was made` report/table/download behaviour including the empty-`DOWNLOAD` case, and the failure summary.
17. Given `shows/tech-daily/tests/test_safe_mode_daily.py`, when `test_no_outside_text_stands_inside_a_script` runs, then it expects `len(scripts) == 15` and no script contains `${{`.
18. Given all existing tests, when run, then they still pass.

## Interfaces
No production Python function, class, CLI command, JSON field or return type changes.

**`.github/workflows/bounce-back.yml` and `.github/workflows/safe-mode.yml`**
- `jobs.topics.name` (string): `1 · Find the stories`.
- `jobs.episode.name` (string): `2 · Make the episode`.
- Step `name:` values to add or change:
  - checkout step: `Get the repository`
  - setup-python step: `Set up Python`
  - topics pip-install step: `Install what the topics need`
  - cache step: `Get the voice model`
  - upload-artifact step: `Keep the videos and books to download`, plus `id: files`
  - former `Install` step: `Install the video tools and packages`
  - new episode step: `Show what was made`, placed immediately after `Open the pull request` and immediately before `Report on the issue`
- All other step names stay as they are.
- `Show what was made` `env`:
  - `PR` (string): `${{ steps.pr.outputs.url }}`
  - `DOWNLOAD` (string): `${{ steps.files.outputs.artifact-url }}`; this is empty when nothing was uploaded.
- `Report on the issue` keeps its existing post of `out/report.md` and stops running the report command.
- `Report a failure` writes the same failure text to `$GITHUB_STEP_SUMMARY` before the issue post; in `safe-mode.yml` the `case "$ISSUE" in ''|*[!0-9]*) exit 0;; esac` guard moves after the summary write.
- Existing `out/made.json` shapes are read, not changed: Bounce Back uses `books[].folder`; Safe Mode uses `.folder`.

**Tests**
- `shows/tech-daily/tests/test_safe_mode_daily.py`: keep `steps(job: str) -> dict[str, str]`; update `test_no_outside_text_stands_inside_a_script` to expect 15 scripts and no `${{`; extend `test_a_failure_is_reported_as_plain_text` and add tests for the names, topics summary, `Show what was made` and empty-download case.
- `shows/sports-daily/tests/test_flow.py`: keep `workflow()`; add equivalent tests using the workflow text.
- Test fixture for `Show what was made`: use a temporary copy of `shows/tech-daily/episodes/2026-12-22-pilot` with `check.json` `{"problems": [], "names": [], "seconds": 180.0, "tries": 1}` and a stand-in `.mp4`; the Bounce Back equivalent uses `shows/sports-daily/episodes/2026-12-22-man-united` with `check.json` `{"tries": 1, "seconds": 150, "names_to_read": []}`.

## Out of scope
- Any change to `tools/` or `safemode/` scripts, or to how `out/report.md` is produced.
- The shared engine, moved functions and fixed engine version.
- Facts for pieces 6 and 7.
- `.vdlc-films`, `vdlc-book.yml`, films, episode folders and committed episodes.
- Changes to hours, labels, `/pick`, branch names, `<!-- …-story -->` markers, file names, secrets or variables.
- New failure reporting in the topics job; only the existing `Report a failure` step in the episode job is extended.
- Any change to artifact contents, upload paths or retention beyond adding the step name and `id: files`.

## Open questions
- Size unit and rounding are not specified; assumed decimal MB (`1 MB = 1,000,000 bytes`) rounded to one decimal place and suffixed `MB`, matching the `9.1MB` example.
- The `File made` cell format is not specified; assumed the file’s basename as it appears in the episode folder, not a full path.
- The exact replacement wording for the Chinese-voice comment is not specified; assumed the comment simply stops claiming `there is no Chinese voice yet` and states that a Chinese voice exists.
- The exact Bounce Back report command arguments are not shown; assumed `Show what was made` reuses the command currently in `Report on the issue`.
- New test function names are not specified by the approved design; assumed implementers may name them freely while using the existing helper signatures and covering the behaviours above.
