<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-5@1dc7e30 -->
## Summary
This adds Safe Mode’s daily automated run: a scheduled and triggerable workflow builds topics, creates an episode pull request, comments the report, sends mail, and reports failures where the owner can act. It also adds the hidden mail command, the specified follow-up fixes, the show’s test workflow, both-show requirements installation, and the README documentation.

## Behaviour
1. Given valid `MAIL_*` settings and a readable body file, when `python -m safemode mail --subject <text> --body-file <file>` runs, then it sends the message and exits 0.
2. Given `MAIL_*` settings are missing or wrong, when `python -m safemode mail --subject <text> --body-file <file>` runs, then it prints that the settings are missing or wrong and exits 0 without sending.
3. Given attachments whose combined size exceeds 17 MB, when `python -m safemode mail --subject <text> --body-file <file> --attach <file> ...` runs, then it leaves the over-limit attachments out and prints each omitted file’s name.
4. Given attachments whose combined size is at most 17 MB, when `python -m safemode mail --subject <text> --body-file <file> --attach <file> ...` runs, then it includes all attachments.
5. Given `python -m safemode --help`, when run, then its output does not list `mail`.
6. Given a mail body containing a `<details>` block with a script, when mail formats the body, then the script inside `<details>` is formatted too.
7. Given a feed item’s text has `kills` with no figure, number word, or listed people word within the next three words, when `feeds.read` reads the feeds, then the item is kept.
8. Given a feed item’s text has `kills` followed within three words by a figure, a number word, or a word in people/person/man/woman/men/women/worker/driver/passenger/user or its plural, when `feeds.read` reads the feeds, then the item is treated as unsafe.
9. Given feed text has `killed`, when `feeds.read` applies unsafe filtering, then `killed` is handled as it was before this change.
10. Given one Ars Technica or TechCrunch item is malformed, when `feeds.read` reads the feeds, then that item is omitted and the remaining items are returned.
11. Given any command receives a missing file or folder, or a path it cannot write, when it runs, then it prints text beginning `error: ` and exits 2.
12. Given topics where no story has a non-empty `why`, `angle`, `hook`, or `joke`, when `topics.markdown` renders them, then the output contains a note saying the list was made without the model.
13. Given topics where at least one story has a non-empty `why`, `angle`, `hook`, or `joke`, when `topics.markdown` renders them, then the output does not contain the no-model note.
14. Given prompt construction for `topics.suggest` raises an exception, when `topics.suggest` runs, then that exception is raised instead of being handled as a model-call failure.
15. Given prompt construction for `write._ask` raises an exception, when `write._ask` runs, then that exception is raised instead of being handled as a model-call failure.
16. Given `write.run` produces an empty marker, when it finishes, then it prints a line containing `::warning title=Safe Mode::`.
17. Given `write.run` produces a non-empty marker, when it finishes, then it does not print that warning.
18. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then its `name` is `Safe Mode`.
19. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then it contains the cron `17 18 * * *`.
20. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then it declares `workflow_dispatch` inputs `issue`, `pick`, and `note`.
21. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then it handles `/pick N` comments on issues, not pull requests, labelled `safe-mode-topics`.
22. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then a `/pick` is accepted only from the owner, members, or collaborators.
23. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then concurrency uses `safe-mode-topics` for topics and `safe-mode-<run id>` for a pick.
24. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `topics` has timeout 15 minutes and outputs `number` and `stories`.
25. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `episode` has timeout 120 minutes and runs after `topics` unless `stories` is 0, or alone for a pick.
26. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `topics` builds `out/done.txt` from pull request bodies whose branch starts with `safe-mode/` in this repository and from `github-actions[bot]` comments containing `<!-- safe-mode-story `.
27. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `topics` runs `find --out-dir out`.
28. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `topics` opens an issue titled `Safe Mode topics <date>`, labelled, and assigned to the owner.
29. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `topics` closes older topics issues after opening the new one.
30. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `topics` emails the topics list.
31. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `topics` sets `stories` to the count of `### ` headings in `topics.md`.
32. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `episode` reads the pick, installs ffmpeg, `fonts-dejavu-core`, and the show’s requirements.
33. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `episode` runs `write --root shows/tech-daily/episodes --made out/made.json` with a 50-minute timeout.
34. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `episode` restores the voice-model cache at `~/.cache/safe-mode/kokoro` with key `safe-mode-kokoro-v1.0`.
35. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `episode` runs `film`.
36. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `episode` uploads the MP4 and the PDF for 30 days.
37. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `episode` opens a pull request from `safe-mode/<episode>-<run number>.<attempt>`.
38. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `episode` comments `report.md` on the issue.
39. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then job `episode` emails the episode.
40. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then an evening run tries story 1, then 2, then 3, and a pick stays with its story.
41. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then a failure comments on the issue with the run link and the last 20 lines of `out/errors.txt`, each indented by four spaces.
42. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then `pick` and `write` send their errors to `out/errors.txt` and to the log.
43. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then only `OLLAMA_API_KEY` and `MAIL_*` are secrets, each only in the steps that use it.
44. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then `OLLAMA_HOST`, `SAFE_MODE_MODEL`, and `SAFE_MODE_VOICE` are variables.
45. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then each job has only the permissions it needs.
46. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then every action is pinned to the same commit as `bounce-back.yml`.
47. Given `.github/workflows/safe-mode.yml` read as text, when inspected, then no `${{ }}` value that a person or the model can fill appears inside a `run:`; those values go through `env`.
48. Given `.github/workflows/safe-mode-tests.yml` read as text, when inspected, then it runs on pull requests to `main` changing `shows/tech-daily/**` excluding `shows/tech-daily/episodes/**` except `shows/tech-daily/episodes/2026-12-22-pilot/**`, or changing `safe-mode*.yml`.
49. Given `.github/workflows/safe-mode-tests.yml` read as text, when inspected, then it has read-only permissions.
50. Given `.github/workflows/safe-mode-tests.yml` read as text, when inspected, then it installs ffmpeg and the DejaVu fonts and runs this show’s tests.
51. Given `.github/workflows/sdlc.yml` and `.github/workflows/sdlc-phase.yml` read as text, when inspected, then both set `install-command` to `uv pip install -r shows/sports-daily/requirements.txt && uv pip install -r shows/tech-daily/requirements.txt ruff==0.17.8`.
52. Given `shows/tech-daily/README.md`, when read, then it documents what the show is, the evening run, picking, settings, making one by hand, and the rules.
53. Given root `README.md`, when read, then it contains one line about Safe Mode.
54. Given `shows/tech-daily/tests/test_safe_mode_mail.py`, when run, then it covers the mail command’s send, skip, attachment limit, and help absence.
55. Given `shows/tech-daily/tests/test_safe_mode_daily.py`, when run, then it reads the two workflows as text and checks cron, label, permissions, pins, secrets, safe interpolation, and show isolation.
56. Given files under `shows/tech-daily` except `episodes`, and `safe-mode*.yml`, when searched, then none names `sports-daily` or `bounce-back`.
57. Given all tests in the repository, when run without network access, secrets, or manual steps, then the existing tests and the new tests pass.

## Interfaces
- **`shows/tech-daily/safemode/mail.py`** (new): `html(markdown_text: str) -> str`; `main(argv: list[str] | None = None) -> int`; `send(args: argparse.Namespace, user: str, password: str, to: str) -> None`. CLI: `python -m safemode mail --subject <text> --body-file <file> [--attach <file> ...]`; `--attach` may appear more than once.
- **`shows/tech-daily/safemode/__main__.py`**: `main(argv: list[str] | None = None) -> int` recognises the hidden `mail` command and otherwise preserves existing dispatch; `_find(out_dir: Path) -> int` and `_pick(body_file: Path, number: int | None, comment: str | None, out: Path) -> int` keep their signatures.
- **`shows/tech-daily/safemode/feeds.py`**: `read(fetch=get, now=None) -> list[dict]` keeps its signature; no new exported names.
- **`shows/tech-daily/safemode/topics.py`**: `suggest(items)` and `markdown(day, topics)` keep their signatures; no new exported names.
- **`shows/tech-daily/safemode/write.py`**: `run(pick, root)` keeps its signature; `_ask` keeps its existing signature and changes only where its prompt is built.
- **`.github/workflows/safe-mode.yml`** (new): `name: Safe Mode`; jobs `topics` and `episode`; job outputs `number` and `stories`; `workflow_dispatch` inputs `issue`, `pick`, `note`; concurrency groups `safe-mode-topics` and `safe-mode-<run id>` for a pick.
- **`.github/workflows/safe-mode-tests.yml`** (new): the pull-request test workflow described in Behaviour.
- **`.github/workflows/sdlc.yml`**, **`.github/workflows/sdlc-phase.yml`**: `install-command: uv pip install -r shows/sports-daily/requirements.txt && uv pip install -r shows/tech-daily/requirements.txt ruff==0.17.8`.
- **`shows/tech-daily/README.md`**, **`README.md`**: documentation as described in Behaviour.
- **`shows/tech-daily/tests/test_safe_mode_mail.py`**, **`shows/tech-daily/tests/test_safe_mode_daily.py`** (new): the mail and workflow-inspection tests described in Behaviour.

## Out of scope
Other languages, posting to video sites, real people’s voices or faces, and committing `.mp4` or `.wav` files. No changes to `shows/sports-daily`, `.github/workflows/bounce-back.yml`, or `.github/workflows/vdlc-book.yml`. No workflow triggers, commands, settings, or behaviours beyond those listed for piece 5.

## Open questions
- The exact `MAIL_*` environment variable names and what counts as “wrong” are not in the supplied facts. Assumption: `shows/tech-daily/safemode/mail.py` copies them from `shows/sports-daily/tools/mail.py` and uses the existing `send(args, user, password, to)` shape.
- The `workflow_dispatch` input types/defaults for `issue`, `pick`, and `note` are not supplied. Assumption: they are string inputs with those exact names, with requiredness matching the workflow’s use.
- The label applied to the opened “Safe Mode topics <date>” issue is not named. Assumption: it is `safe-mode-topics`, the same label used by the `/pick` trigger.
- Exact per-job permission scopes are not supplied. Assumption: least-privilege permissions, with `safe-mode-tests.yml` read-only.
- The exact signature of `write._ask` is not in the supplied facts. Assumption: its existing signature is unchanged; only the placement of prompt construction changes.
- Exact wording of the no-model note and the mail missing/wrong-settings message is not supplied. Assumption: the note contains `without the model`, and the mail message says the `MAIL_*` settings are missing or wrong.
