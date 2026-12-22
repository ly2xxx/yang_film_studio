<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#piece-1@eb01a02 -->
## Approach
Add two private text helpers to `write.clean`, change `episode.tool`'s timeout to 600 seconds, split the topics issue step and add the close step, add the two episode timeouts and the per-pick concurrency group, and prove all of it by appending in-process pytest tests to `test_flow.py` that read the workflow as text.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A set whose `logline` is `None` passes `write.clean` and then `write.check` with no problems, and `book.markdown(write.finish(...), facts)` renders it. | 1, 2, 5 | Phase 1 |
| A `title` of `20` becomes the text `"20"`, while a `title` of `None` is reported as the problem "title is missing" instead of raising. | 3, 4, 6, 7 | Phase 1 |
| In the topics job, "Open the topics issue" only creates the label and the issue and writes `number`, and a new step after it, "Close the older topics issues", has `continue-on-error: true` and comments on and closes every other open `bounce-back-topics` issue, never the new one. | 8, 9 | Phase 2 |
| In the episode job, the step "Collect the facts and write the sets" has `timeout-minutes: 50`, the job has `timeout-minutes: 120`, and `episode.tool`'s timeout is 600 seconds. | 10, 12 | Phase 1 (`episode.tool`), Phase 2 (workflow) |
| The workflow's concurrency group is `bounce-back-${{ (github.event_name == 'issue_comment' || inputs.issue) && github.run_id || 'topics' }}` with `cancel-in-progress: false`. | 11 | Phase 2 |
| The existing tests still pass. | 13 | Phase 1 and Phase 2 |

## Phase 1: Coerce text and bound the tool

<!-- phase: 1 -->
<!-- targets: shows/sports-daily/tools/write.py, shows/sports-daily/tools/episode.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/requirements.txt, shows/sports-daily/requirements.in, shows/sports-daily/episodes/**, .github/workflows/bounce-back.yml -->

**Goal:** A `None` logline and a numeric title survive `clean`/`check` and a book renders, and `episode.tool` passes `timeout=600`.

**Changes:**
- `shows/sports-daily/tools/write.py`: add `def _text(value: object) -> str:` returning `"" if value is None else str(value)`. Add `def _text_score_card(value: object) -> None:` that recursively walks dicts and lists; for any dict whose `away` and `home` values are dicts with a `"name"` key, set `value["away"]["name"] = _text(value["away"]["name"])` and `value["home"]["name"] = _text(value["home"]["name"])`. In `clean(answer)`, after the existing bad-shape guard and normalisation, before returning, set `script["title"] = _text(script.get("title")).strip()`, set `script["logline"] = _text(script.get("logline")).strip()`, if `isinstance(script.get("end_card"), list)` set `script["end_card"] = [_text(item) for item in script["end_card"]]`, and call `_text_score_card(script)`. Do not change `clean`'s signature or `check`/`finish`.
- `shows/sports-daily/tools/episode.py`: in `def tool(name: str, *args: str) -> None`, change the existing `subprocess.run(..., check=True, timeout=1200)` call to `timeout=600`.
- `shows/sports-daily/tests/test_flow.py`: append tests only; do not modify or delete existing tests. Add a local helper `_score_card(script)` that recursively returns the first dict whose `away` and `home` values are dicts containing `"name"`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_a_none_logline_passes_and_makes_a_book`: proves spec 1 and 2. Pattern: `facts, script = facts_and_script()`, `script["logline"] = None`, `cleaned = write.clean(script)`, `problems, names = write.check(cleaned, facts)`, `assert problems == []`, `made = write.finish(cleaned, facts, tmp_path)`, `import book`, `text = book.markdown(made, facts)`, `assert isinstance(text, str) and text`. No teardown beyond pytest's `tmp_path`.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_a_number_title_becomes_text`: proves spec 3. Pattern: `facts, script = facts_and_script()`, `script["title"] = 20`, `assert write.clean(script)["title"] == "20"`.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_a_missing_title_is_a_problem_not_an_exception`: proves spec 4. Pattern: `facts, script = facts_and_script()`, `script["title"] = None`, `cleaned = write.clean(script)`, `problems, names = write.check(cleaned, facts)`, `assert "title is missing" in problems`.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_an_empty_logline_is_allowed`: proves spec 5. Pattern: `facts, script = facts_and_script()`, `script["logline"] = ""`, `problems, names = write.check(write.clean(script), facts)`, `assert problems == []`.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_end_card_items_and_score_card_names_become_text`: proves spec 6 and 7. Pattern: `facts, script = facts_and_script()`, `card = _score_card(script)`, `assert card is not None`, set `card["away"]["name"] = 20` and `card["home"]["name"] = 20`, set `script["end_card"] = [20]`, `cleaned = write.clean(script)`, `assert cleaned["end_card"] == ["20"]`, `card = _score_card(cleaned)`, `assert card["away"]["name"] == "20"`, `assert card["home"]["name"] == "20"`.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_the_episode_tool_times_out_after_ten_minutes`: proves spec 12. Pattern: `import episode`, `calls = []`, define `def fake_run(*args, **kwargs): calls.append((args, kwargs)); return None`, `monkeypatch.setattr(episode.subprocess, "run", fake_run)`, `episode.tool("write.py", "--help")`, `assert calls and calls[0][1]["timeout"] == 600`. Monkeypatch teardown is automatic.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Split the topics close, add time limits and per-pick concurrency

<!-- phase: 2 -->
<!-- targets: .github/workflows/bounce-back.yml, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/write.py, shows/sports-daily/tools/episode.py, shows/sports-daily/requirements.txt, shows/sports-daily/requirements.in, shows/sports-daily/episodes/** -->

**Goal:** The workflow text shows the new close step after opening, the episode job/step timeouts, and the exact per-pick concurrency group.

**Changes:**
- `.github/workflows/bounce-back.yml`: replace any top-level `concurrency:` mapping with exactly:
```yaml
concurrency:
  group: bounce-back-${{ (github.event_name == 'issue_comment' || inputs.issue) && github.run_id || 'topics' }}
  cancel-in-progress: false
```
- `.github/workflows/bounce-back.yml`: in the topics job, ensure `Open the topics issue` has `id: issue`; keep its label and issue creation commands; remove any loop that comments on or closes older issues; end its `run` with `echo "number=$number" >> "$GITHUB_OUTPUT"` where `number` is the value returned by `gh issue create ... --json number --jq .number`. The step must contain neither `Superseded by #` nor `not_planned`.
- `.github/workflows/bounce-back.yml`: immediately after `Open the topics issue`, insert exactly:
```yaml
      - name: Close the older topics issues
        continue-on-error: true
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          NEW: ${{ steps.issue.outputs.number }}
        run: |
          gh issue list --label bounce-back-topics --state open --limit 100 --json number --jq '.[].number' |
          while read -r number; do
            if [ "$number" != "$NEW" ]; then
              gh issue comment "$number" --body "Superseded by #$NEW."
              gh api -X PATCH "repos/${GITHUB_REPOSITORY}/issues/$number" -f state=closed -f state_reason=not_planned
            fi
          done
```
- `.github/workflows/bounce-back.yml`: add `timeout-minutes: 120` at the episode job level, and add `timeout-minutes: 50` to the step named `Collect the facts and write the sets`.
- `shows/sports-daily/tests/test_flow.py`: append tests only; do not modify or delete existing tests. Read the workflow with `from pathlib import Path` and `text = (Path(__file__).resolve().parents[3] / ".github/workflows/bounce-back.yml").read_text(encoding="utf-8")`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_the_topics_job_closes_older_issues_after_opening_the_new_one`: proves spec 8 and 9. Pattern: locate `open_at = text.index("- name: Open the topics issue")` and `close_at = text.index("- name: Close the older topics issues")`; assert `close_at > open_at`; `open_block = text[open_at:close_at]`; assert `"id: issue" in open_block`, `"GITHUB_OUTPUT" in open_block`, `"number=" in open_block`, `"Superseded by #" not in open_block`, `"not_planned" not in open_block`; `close_block = text[close_at:]`; assert `"continue-on-error: true" in close_block`, `"steps.issue.outputs.number" in close_block`, `"bounce-back-topics" in close_block`, `"Superseded by #" in close_block`, `"not_planned" in close_block`.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_the_episode_job_has_time_limits`: proves spec 10. Pattern: `step_at = text.index("- name: Collect the facts and write the sets")`; assert `"timeout-minutes: 50" in text[step_at:step_at + 600]`; assert `"timeout-minutes: 120" in text`.
- [ ] `shows/sports-daily/tests/test_flow.py`, test `test_the_workflow_concurrency_gives_each_pick_its_own_group`: proves spec 11. Pattern: assert the exact block `"concurrency:\n  group: bounce-back-${{ (github.event_name == 'issue_comment' || inputs.issue) && github.run_id || 'topics' }}\n  cancel-in-progress: false"` is in `text`.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The recursive `_text_score_card` helper could coerce a non-score dict that happens to have `away`/`home` names. Phase 1's `test_end_card_items_and_score_card_names_become_text` plus the existing `test_the_hand_written_set_passes_its_own_facts` catch a bad script shape.
- Lowering `episode.tool` from 1200 to 600 seconds could cut off a genuinely long voice or animation run. Phase 1's `test_the_episode_tool_times_out_after_ten_minutes` proves the argument; a real run that needs more than 600 seconds will fail, as the spec requires.
- The workflow text tests do not parse YAML, so a wrong indentation in the new close step could pass the substring checks but fail in Actions. Phase 2's exact block assertion for concurrency and the close step reduces this; the phase review must visually confirm indentation.
- The `Open the topics issue` step may use a different shell variable or issue-creation command than the plan assumes. Phase 2 keeps the existing label/issue commands and only requires `id: issue` plus the `$GITHUB_OUTPUT` number write; the test checks those.
- Phase 2's workflow path uses `Path(__file__).resolve().parents[3]`; if the test file moves, the test fails. The file is not expected to move.

## Open questions
- The exact script key holding the score card is not shown in the facts. The plan walks the script for dicts with `away`/`home` name objects instead of assuming a key; this keeps the build possible without the guess.
- `book.markdown`'s return type is not shown; the Phase 1 test assumes it returns a truthy string, as the intent's `book.markdown(write.finish(...), facts)` expression implies.
- The existing `Open the topics issue` shell body is not shown. The plan assumes its label/issue creation commands stay, its older-issue close loop is removed, and `id: issue` plus `echo "number=$number" >> "$GITHUB_OUTPUT"` are added.
- `shows/sports-daily/README.md` is not changed because the quoted README does not describe these specific behaviours. If the full README does, a follow-up README change is needed.
- `end_card` items and score-card names are converted to text but not stripped; only `title` and `logline` are stripped, matching the design.
- No tidy-up workflow step is changed; piece 1 does not name one.
- The 600-second timeout is treated as the timeout for every `episode.tool` call, not only writes.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/001-bounce-back-fixes-piece-1-the/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/001-bounce-back-fixes-piece-1-the`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

