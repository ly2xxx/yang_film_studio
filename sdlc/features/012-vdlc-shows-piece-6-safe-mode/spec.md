<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-6@a008e68 -->
## Summary
Safe Mode’s `.github/workflows/safe-mode.yml` becomes a thin caller of the shared `.vdlc-shows` engine pinned at `0327e7c7109b6de179155ee6084d97dfe882e709`, and the show moves its settings, feeds, prompts, checks, stage and look into the engine’s show-facing modules. The old `safemode/` package and show dependency files are removed after old/new outputs match, leaving the public Safe Mode contract and review-by-pull-request flow unchanged for the owner, maintainers, viewers and reviewers.

## Behaviour
1. Given `.github/workflows/safe-mode.yml`, when parsed, then its single job is named `show`, uses `ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709`, and passes `show: shows/tech-daily`.
2. Given `.github/workflows/safe-mode.yml`, when parsed, then it keeps the `issue`, `pick` and `note` workflow-dispatch inputs, the existing who-may-pick rule, the existing concurrency rule, and the 18:17 UTC schedule.
3. Given `.github/workflows/safe-mode.yml`, when its secrets are read, then it passes only `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` and `MAIL_SERVER` by name, not by `inherit`.
4. Given any `MAIL_*` secret is unset or wrong, when `.github/workflows/safe-mode.yml` is parsed, then no `run:` step reads or interpolates it, so the caller cannot fail on mail settings.
5. Given every `run:` block in `.github/workflows/safe-mode.yml`, when its script is searched, then no `${{ inputs.issue }}`, `${{ inputs.pick }}`, `${{ inputs.note }}` or other person- or model-written value appears.
6. Given a `safe-mode.yml` containing the fixed engine commit and an install command, when `bash shows/tech-daily/install.sh <install-command...>` runs, then it reads that commit from the workflow, places the engine in `.vdlc-engine`, and invokes the supplied command to install the engine’s requirements.
7. Given `.github/workflows/safe-mode-tests.yml`, when parsed, then its dependencies come through `bash shows/tech-daily/install.sh`, it no longer installs `shows/tech-daily/requirements.txt`, and it still runs `python -m pytest -q shows/tech-daily/tests`.
8. Given `.vdlc-engine` exists, when pytest starts from the repository, then `tests/conftest.py` puts `.vdlc-engine` on `sys.path` before show tests import `vdlc_shows`.
9. Given `.vdlc-engine` is absent, when pytest starts, then `tests/conftest.py` fails with a message that says to run `shows/tech-daily/install.sh`.
10. Given `shows/tech-daily/show.toml`, when loaded by `settings.load("shows/tech-daily")`, then it supplies Safe Mode, Norbert, `safe-mode`, English, 120–185 seconds, `min_words` 90, voice `bm_daniel`, `[aloud]` from `SPELLED` and `SAID`, and `[book.en]` from `SOURCES`, `ORIGINAL` and `NOTES`.
11. Given a feed fetch raises, when `feeds.read` runs, then it reports the failure through `vdlc_shows.report.warning` and returns items from the other feeds.
12. Given all feed bodies are empty, when `feeds.read` runs, then it returns `[]` and raises no exception.
13. Given one RSS item has no title, link or readable date, when `feeds.read` runs, then that item is omitted and the other items are returned.
14. Given `made` contains `2026-12-22 ai ars:some-story`, when `sources.items(made)` runs, then no item with key `ars:some-story` is returned and the other safe feed items are.
15. Given `made` is empty, when `sources.items(made)` runs, then all safe feed items are returned.
16. Given no model result and Ars Technica items with 90 words, when `sources.arrange(stories, items, made)` runs, then the Ars Technica items with at least 90 words appear newest first.
17. Given `made` contains an AI episode marker and a non-AI story is present, when `sources.arrange(stories, items, made)` runs, then the first non-AI story moves to the top.
18. Given a topic, when `sources.facts(topic)` runs, then it returns `sources` and `sections` and names the feed items that are no longer present.
19. Given a topic about AI and selected keys, when `sources.mark(topic, facts, day)` runs, then the result matches `<day> ai <keys>`; given a non-AI topic, then it matches `<day> other <keys>`.
20. Given items, when `prompts.topics(items)` runs, then its text matches the old Safe Mode topics prompt and issue opening word for word.
21. Given facts, language `en` and a source, when `prompts.script(facts, "en", source)` runs, then its text matches the old Safe Mode script prompt word for word.
22. Given each of the 3,000 saved good and bad shape-right scripts, when `checks.problems(script, facts, "en")` runs, then every verdict matches the old Safe Mode checker.
23. Given a card, when `checks.describe(card, "en")` runs, then its description matches the old Safe Mode description.
24. Given `checks.CARDS`, `checks.HOOK` and `checks.BORROWED`, when read, then `HOOK` is 40, `BORROWED` is present, and `CARDS` validates against the engine’s card shape at the fixed commit.
25. Given a hook written entirely in capitals, when `checks.problems(script, facts, "en")` runs on a shape-right script, then it returns a problem.
26. Given the three comparison episode scripts, when every twelfth frame is rendered through `stage.Show`, then every frame matches the old Safe Mode renderer pixel for pixel.
27. Given the two committed Safe Mode episode PDFs, when rebuilt, then each page matches the committed PDF pixel for pixel.
28. Given tonight’s saved feeds and the 300 topics-issue fixtures, when old and new code generate topics issues, prompts, fact sheets and markers, then every output matches.
29. Given the comparison outputs, when differences are listed, then the only differences are: the no-model list stops at 8 stories, Norbert’s name is no longer among the names to read, the end card is one line in `script.md`, and scripts say `"lang": "en"`.
30. Given the change is applied, when `shows/tech-daily` is inspected, then `safemode/`, `requirements.in`, `requirements.txt`, and `tests/test_safe_mode_{book,cli,episode,feeds,mail,numbers,topics,voice,write}.py` are absent, while the tests for moved code remain.
31. Given `shows/tech-daily` after deletion, when its modules import, then they use `from . import ...` and `vdlc_shows` only, never `safemode` or `sys.path` manipulation.
32. Given all files under `shows/tech-daily` except the pipeline workflows, when searched, then none names the other show (`sports-daily` or Bounce Back).
33. Given `shows/tech-daily/README.md` and `docs/safe-mode.md`, when read, then they describe the engine and `install.sh` flow and remove instructions for the deleted `safemode/` package while keeping the public description unchanged.
34. Given the repository after the change, when `python -m pytest -q` runs with dependencies installed by `install.sh`, then the suite passes.

## Interfaces

### `.github/workflows/safe-mode.yml`
- `on.workflow_dispatch.inputs`: `issue`, `pick`, `note`.
- `jobs.show.uses`: `ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709`.
- `jobs.show.with.show`: `shows/tech-daily`.
- `jobs.show.secrets`: `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER` by name.

### `.github/workflows/safe-mode-tests.yml`
- Calls `bash shows/tech-daily/install.sh` for dependencies instead of `shows/tech-daily/requirements.txt`.
- Keeps the test command `python -m pytest -q shows/tech-daily/tests`.

### `shows/tech-daily/install.sh`
- Invocation: `bash shows/tech-daily/install.sh <install-command...>`.
- Reads the engine commit from `.github/workflows/safe-mode.yml`, materializes `.vdlc-engine`, and runs the supplied install command.

### `tests/conftest.py`
- No public callable. On pytest start: if `.vdlc-engine` exists, add it to `sys.path`; otherwise report that `shows/tech-daily/install.sh` must be run.

### `shows/tech-daily/show.toml`
- Values: Safe Mode; Norbert; `safe-mode`; English; 120–185 seconds; `min_words` 90; voice `bm_daniel`; `[aloud]` from `SPELLED` and `SAID`; `[book.en]` from `SOURCES`, `ORIGINAL` and `NOTES`.

### `shows/tech-daily/feeds.py`
- `def read(fetch=get, now: dt.datetime | None = None) -> list[dict]`
- Feed warnings use `vdlc_shows.report.warning(title, text)`.

### `shows/tech-daily/sources.py`
- `def items(made: list[str]) -> list[dict]`
- `def arrange(stories: list[dict], items: list[dict], made: list[str]) -> list[dict]`
- `def facts(topic: dict) -> dict`
- `def mark(topic: dict, facts: dict, day: str) -> str`

### `shows/tech-daily/prompts.py`
- `def topics(items: list[dict]) -> str`
- `def script(facts: dict, language: str, source) -> str`

### `shows/tech-daily/checks.py`
- `CARDS`: engine card shape from the fixed commit.
- `HOOK`: `40`.
- `BORROWED`: present.
- `def problems(script: dict, facts: dict, language: str) -> list[str]`
- `def describe(card: dict, language: str) -> str`

### `shows/tech-daily/stage.py`
- Existing exported signatures remain: `background(lights: str = "", t: float = 0.0, laughing: float = 0.0) -> Image.Image`, `card(img: Image.Image, card: dict) -> None`, `hook_band(img: Image.Image, text: str) -> None`, and `class Show` with `__init__(self, script: dict)`, `frame(self, t: float) -> Image.Image`, and `stills(self) -> list[Image.Image]`.
- Timing comes from `vdlc_shows.timing`, not `safemode.timing`.

### `shows/tech-daily/look.py`
- `def host_sheet() -> Image.Image`
- Existing drawing helpers remain unchanged except timing imports.

### `shows/tech-daily/voice.py` and `shows/tech-daily/book.py`
- `voice.py` supplies `SPELLED` and `SAID`.
- `book.py` supplies `SOURCES`, `ORIGINAL` and `NOTES`.

## Out of scope
- Building or changing the `.vdlc-shows` engine; this piece consumes only commit `0327e7c7109b6de179155ee6084d97dfe882e709`.
- Piece 7, migrating Bounce Back to the engine, or changing Bounce Back’s language choices or show behaviour.
- Changing the public contract: 06:17 and 18:17 UTC hours, labels, `/pick`, branch names, `<!-- …-story -->` markers, episode folders, file names, script-book look, secrets or variables.
- Touching `.vdlc-films`, `vdlc-book.yml`, the films, or the pipeline’s own workflows.
- Adding real-person likeness or voice, committing videos or sound files, or relaxing the facts-only and checked-number rules.
- Freezing any file named in the approved piece-6 design.
- Rewriting prompts, checks, feeds, stage or look beyond moving them to the engine-facing files.

## Open questions
- The exact TOML keys and table layout for `show.toml`, including `[aloud]` and `[book.en]`, are not shown in Facts from the code; assumed the engine template at the fixed commit, with the values listed in Interfaces.
- Exact Python types beyond the parameter names for `sources.items`, `arrange`, `facts`, `mark`, `prompts.topics`, `prompts.script`, `checks.problems` and `checks.describe` are not shown; assumed the engine call contract, with `feeds.read`’s `list[dict]` item shape and `str` prompt, marker and description returns. Confirm against the engine README at the fixed commit.
- `voice.py` and `book.py` are named but not in the phase file list; assumed they move to `shows/tech-daily/voice.py` and `shows/tech-daily/book.py` so `show.toml` can reference their constants after `safemode/` is deleted.
- `tests/conftest.py` is the approved path; assumed repository-root `tests/conftest.py` covering `shows/tech-daily/tests`. If the intent was `shows/tech-daily/tests/conftest.py`, the behaviour is the same.
- `safe-mode-tests.yml`’s exact install command and whether `pytest` is installed by `install.sh` or a separate step are not specified; assumed the workflow supplies an install command to `install.sh` that includes the test dependencies.
- The exact who-may-pick and concurrency clauses are not in Facts from the code; assumed unchanged from the current `safe-mode.yml`.
- Piece 6 names 18:17 UTC while the intent keeps 06:17 and 18:17 UTC; assumed 18:17 is the engine caller and 06:17 remains unchanged if it lives in the same workflow or another unchanged trigger.
- The three episodes for frame comparison are not named; assumed the approved comparison fixtures. Both PDFs are assumed the two committed Safe Mode episode PDFs, as in the intent.
- Missing or wrong mail settings are engine behaviour at the fixed commit; this repository only verifies that the caller does not read mail secrets in `run:` blocks.
- The two watched evenings are a manual acceptance gate, not an automated test; assumed the owner records and accepts them before Piece 7.
