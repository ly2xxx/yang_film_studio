<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#piece-1@6529f86 -->
## Summary
This change makes `write.clean` coerce the named script fields so a `null` title or logline no longer loses an episode, adds the workflow time limits and a separate topics-issue closing step, and gives each `/pick` its own concurrency group. It is for the repository owner and anyone running the Bounce Back workflow, so a run either reaches the pull request with books or stops with a stated reason, and picks do not displace one another.

## Behaviour
1. Given the English `(facts, script)` from `facts_and_script()` with only `script["logline"]` changed to `None`, when `write.clean(script)` is called and the result is passed to `write.check(cleaned, facts)`, then `problems` is `[]`.
2. Given the cleaned script from criterion 1 and a `tmp_path` folder, when `book.markdown(write.finish(cleaned, facts, tmp_path), facts)` is called, then it completes without raising.
3. Given an otherwise valid answer with `title` set to the integer `20`, when `write.clean(answer)` is called, then `cleaned["title"] == "20"`.
4. Given an otherwise valid answer with `title` set to `None`, when `write.clean(answer)` is called and the result is passed to `write.check(cleaned, facts)`, then no exception is raised and `"title is missing"` is in `problems`.
5. Given an otherwise valid script with `logline` set to `""`, when `write.clean(script)` is called and the result is passed to `write.check(cleaned, facts)`, then `problems` is `[]`.
6. Given an otherwise valid answer with `end_card` set to `[20]`, when `write.clean(answer)` is called, then `cleaned["end_card"] == ["20"]`.
7. Given an otherwise valid answer whose score card has `away["name"]` and `home["name"]` set to `20`, when `write.clean(answer)` is called, then the cleaned score card has `away["name"] == "20"` and `home["name"] == "20"`.
8. Given `.github/workflows/bounce-back.yml` read as text, when the topics job's `Open the topics issue` step is inspected, then it exposes the new issue number as `steps.issue.outputs.number` and contains neither `Superseded by #` nor `not_planned`.
9. Given `.github/workflows/bounce-back.yml` read as text, when the topics job is inspected, then a step named `Close the older topics issues` appears after `Open the topics issue`, has `continue-on-error: true`, and contains `steps.issue.outputs.number`, `bounce-back-topics`, `Superseded by #`, and `not_planned`.
10. Given `.github/workflows/bounce-back.yml` read as text, when the episode job is inspected, then the step `Collect the facts and write the sets` has `timeout-minutes: 50` and the job has `timeout-minutes: 120`.
11. Given `.github/workflows/bounce-back.yml` read as text, when the top-level `concurrency` mapping is inspected, then `group` is `bounce-back-${{ (github.event_name == 'issue_comment' || inputs.issue) && github.run_id || 'topics' }}` and `cancel-in-progress` is `false`.
12. Given `subprocess.run` is monkeypatched to capture its arguments, when `episode.tool("write.py", "--help")` is called, then the captured call has `timeout=600`.
13. Given the pre-existing tests in `shows/sports-daily/tests/test_flow.py`, when `python -m pytest -q shows/sports-daily/tests` is run without network access, then all pre-existing tests pass.

## Interfaces
- `shows/sports-daily/tools/write.py`: `def clean(answer) -> dict`. No signature change. It coerces `title` and `logline` to text (`None` to `""`) and strips them, coerces each item of a list `end_card` to text, and coerces a score card's `away["name"]` and `home["name"]` to text. No other field changes.
- `shows/sports-daily/tools/episode.py`: `def tool(name: str, *args: str) -> None`. No signature change. Its `subprocess.run(..., check=True, timeout=...)` uses `timeout=600`.
- `.github/workflows/bounce-back.yml`: top-level `concurrency.group` is `bounce-back-${{ (github.event_name == 'issue_comment' || inputs.issue) && github.run_id || 'topics' }}`; `concurrency.cancel-in-progress` is `false`.
- `.github/workflows/bounce-back.yml`: topics job step `Open the topics issue` exposes the new issue number as `steps.issue.outputs.number`; new topics job step `Close the older topics issues` follows it with `continue-on-error: true`, uses `steps.issue.outputs.number` as the new issue number to exclude, and acts on open `bounce-back-topics` issues with comment `Superseded by #<new issue>.` and state reason `not_planned`.
- `.github/workflows/bounce-back.yml`: episode job step `Collect the facts and write the sets` has `timeout-minutes: 50`; the episode job has `timeout-minutes: 120`.

## Out of scope
- Any other piece of `docs/bounce-back-fixes.md`; this piece covers piece 1 only.
- New sports or sources, new voices, the video format, the look of Max or the stage.
- Changes to `.github/workflows/vdlc-book.yml`, `sdlc.yml`, `sdlc-phase.yml`, `dependabot-monitor.yml`, or anything under `shows/sports-daily/episodes/`.
- New runtime dependencies; `requirements.txt` does not change.
- Changes to functions, arguments or file formats beyond what piece 1 names.
- Weakening or deleting an existing test.

## Open questions
- The design names only `title`, `logline`, each item of a list `end_card`, and a score card's `away.name` and `home.name` for `write.clean`; assumed no other field is coerced.
- The design says `end_card` items and score-card names "become text" but does not spell out `None`; assumed the same text coercion as `title` and `logline` (`None` becomes `""`, other non-strings become their text form).
- The exact existing comment text and state reason are not in the quoted piece; assumed `Superseded by #<new issue>.` and `state_reason=not_planned`.
- The intent's problem mentions a failed tidy-up step, but approved piece 1 does not name a workflow step or change for it; assumed this piece makes no tidy-up workflow change.
- If `Open the topics issue` fails, the new close step is skipped; assumed only the close step has `continue-on-error: true`.
- The 600-second timeout is assumed to apply to every `episode.tool` call, not only a write call.
