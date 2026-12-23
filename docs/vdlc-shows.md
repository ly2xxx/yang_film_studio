# VDLC shows: one engine for both daily shows

**Status: approved on 23 December 2026.** Progress: [`sdlc/epics/003-vdlc-shows.md`](../sdlc/epics/003-vdlc-shows.md).

Bounce Back and Safe Mode do the same work with two separate sets of code. This plan moves the shared work into one engine, `ly2xxx/.vdlc-shows`, that both shows call, the way the films call `ly2xxx/.vdlc-films`. Both shows stay in this studio, with their hosts, jokes, prompts, news, stages, episodes, issues and hours: the engine is only their tools. The `vdlc-github` plugin gets a skill for it, beside the film ones, so a third show needs a folder and a small workflow file, not a new program. The run page also gets clear stages and a summary of what was made.

It is built in eight pieces, in order, after a small first fix (piece 0). Pieces 1 to 5 are built in `.vdlc-shows`, from a design document of its own that is written from the sections below. Every day in between, both shows keep running as they do now.

## What a person will see

**Today** a Bounce Back run shows two jobs, `topics` and `episode`, and its summary is one link to the topics issue. What it made is only in the pull request and the issue.

**With the engine** each stage has its own line, for both shows:

| Job | Does | Its summary shows |
| :-- | :-- | :-- |
| 1 · Find the stories | Reads the feeds, ranks the stories, opens the issue | The stories, with today's choice first |
| 2 · Write the script | Collects the facts, writes and checks each language, moves to story 2 or 3 if none passes | Tries, length, what the checks found |
| 3 · Record the voice (English) | One job for each language, side by side | Voice and length |
| 4 · Film the video (English) | One job for each language | Length, size, loudness |
| 5 · Make the script book (English) | One job for each language, while the video is filming | Pages |
| 6 · Open the pull request | Commits the episode, comments on the issue, sends the email | **What was made** |

A `/pick` starts at job 2. When a stage fails, its line is red and a last job, **Report what went wrong**, puts the reason on the issue. A video that fails still does not stop the book.

The last summary, filled in here with the real run of 22 December:

> ### Birthday Double / 生日夜，寿星加班
> *(cover picture)*
>
> Kylian Mbappé scores twice and sets up a third on his 28th birthday as Real Madrid beat Deportivo 3-0.
>
> | | English | Chinese |
> | :-- | :-- | :-- |
> | Video | `bounce-back-…-video-en` | `bounce-back-…-video-zh` |
> | Script book | PDF | PDF |
> | Script | passed on try 1 | passed on try 2 |
> | Read before posting | Comment, Double | 6 Chinese names |
>
> **Next:** review the pull request (89). For another story, reply `/pick 2` on the topics issue (85).
>
> **Skipped:** the email, because the `MAIL_*` secrets are not set.

Each entry links to its file. The videos and books become separate downloads with clear names, instead of one bundle. The same table opens the pull request.

Splitting the work repeats some setup in each job, but the two languages then run side by side. The estimate is 6 to 9 minutes for a Bounce Back run, against 6 today.

## Who holds what

| Repository | Holds |
| :-- | :-- |
| `.vdlc-shows` (new, public) | The Python package `vdlc_shows`, the reusable workflow `vdlc-github-show.yml`, a template for a show's workflow file, the tests |
| `yang_film_studio` | `shows/<show>/`: the settings, sources, prompts, host, stage and episodes. A short workflow file for each show: its hour, its label and the call to the engine |
| `vdlc-plugin` | The same `vdlc-github` plugin, with one more skill, `vdlc-github-show`, beside `vdlc-github-book`. `vdlc-github-setup` learns to set up shows too |

It has to be public because `yang_film_studio` is, and GitHub does not let a public repository call a private one's workflow.

A show is a folder with these files:

| File | Holds |
| :-- | :-- |
| `show.toml` | Name, host, prefix (`safe-mode`), languages, voices, how long a set is |
| `sources.py` | `items(done)`: the news to choose from. `facts(topic)`: the fact sheet |
| `prompts.py` | The host's character, and the prompts for the topics and the script |
| `checks.py` | Checks only this show needs, such as final scores |
| `stage.py` | `Show(script)` with `duration`, `frame(t)` and `stills()`, and `host_sheet()` |

Both shows' stages already have that `Show` interface. A 3D host can later replace a show's `stage.py` without a change to the engine.

## Rules for every piece

- **Move, don't rewrite.** Of the functions the two shows both have, 22 are the same, 2 are close and about 55 do the same job in different code. The engine starts from Safe Mode's version, the newer and smaller one, and takes Chinese, the language choice and the match rules from Bounce Back. Each moved function brings its tests.
- **Nothing a person relies on changes**: the hours (06:17 and 18:17 UTC), labels, `/pick`, branch names, `<!-- …-story -->` markers, episode folders, file names, the script book's look, the secrets and the variables.
- **The engine names no show**, and no show names the other. Each keeps its own issues, stories, look and hour. This changes one earlier decision: Safe Mode shared no code with Bounce Back; now both share the engine, and nothing else.
- Bounce Back stays in English, Chinese or both. Safe Mode stays in English.
- An episode still arrives as a pull request for a person to review. Missing or wrong mail settings never stop a run.
- Facts come only from the feeds. Every number is checked. No real person's likeness or voice. Videos and sound files are never committed.
- `.vdlc-films`, `vdlc-book.yml` and the films are not touched.
- **A fixed engine version.** Each show names the exact commit of the engine it uses. A change to the engine reaches a show through a pull request that runs that show's tests, so a mistake can't break both shows overnight.
- Each secret reaches only the job that uses it. Nothing a person or the model writes stands inside a `run:`.

## How we know nothing broke

Before a show switches, the old and the new code both run on the same saved input:

- the saved feeds give the same topics issue;
- the saved episodes, with their stored timing, give the same frames, pixel for pixel, and the same text in the script book;
- a good and a deliberately bad script get the same verdict from the checks;
- the whole run is rehearsed with stand-ins for GitHub and the model.

The show's old code is deleted in the last phase of the piece. To go back, revert that one pull request.

## The pieces

| Piece | Repository | Result |
| :-- | :-- | :-- |
| 0 | `yang_film_studio` | Today's two workflows get a summary of what was made, and named steps |
| 1 | `.vdlc-shows` | The base: settings, reports, model client, email |
| 2 | `.vdlc-shows` | Topics, picks, and the script with its checks |
| 3 | `.vdlc-shows` | Voice, sound and video |
| 4 | `.vdlc-shows` | Script book, cover picture, episode report |
| 5 | `.vdlc-shows` | The staged workflow |
| 6 | `yang_film_studio` | Safe Mode runs on the engine |
| 7 | `yang_film_studio` | Bounce Back runs on the engine |
| 8 | `vdlc-plugin` | The `vdlc-github-show` skill, in the `vdlc-github` plugin |

## Facts the plan must not guess

For pieces 6 and 7. The engine's commands, settings and names are in [its README](https://github.com/ly2xxx/.vdlc-shows#readme) and [its design](https://github.com/ly2xxx/.vdlc-shows/blob/main/docs/vdlc-shows.md#done).

- The engine is used at commit `0327e7c7109b6de179155ee6084d97dfe882e709`, called as `ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@<commit>`. Its inputs are `show`, `language`, `issue`, `pick`, `note`; its secrets `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`. An empty `pick` is 1. It isn't a package to install: it is found through `PYTHONPATH` or `sys.path`, and its packages are in its `requirements.txt` (PyYAML too).
- `shows/<show>/install.sh <how to install>` gets what a show's tests need. `sdlc.yml` and `sdlc-phase.yml` run `bash shows/sports-daily/install.sh uv pip install && bash shows/tech-daily/install.sh uv pip install ruff==0.17.8`. Until piece 7's first phase, Bounce Back's only installs its `requirements.txt`. Both shows' tests run in one process there and share `.vdlc-engine`, so both workflows name the same commit. `.vdlc-engine/` is already in `.gitignore`, and pytest leaves folders with a dot alone.
- `settings.load(folder)` gives the show; `show.module("stage")` a file of its folder, always the same module. Those files may import each other (`from . import look`) and `vdlc_shows`, never through `sys.path`.
- The engine calls `sources.items(made)` with what each marker says after `<prefix>-story `, such as `2026-12-22 ai ars:some-story` or `soccer/eng.1:401879204 2026-12-22`; `arrange(stories, items, made)`; `facts(topic)`, which gives `sources` and `sections`; `mark(topic, facts, day)`; `prompts.topics(items)`, `prompts.script(facts, language, source)`; `checks.problems(script, facts, language)` only for a script whose shape is right; `checks.describe(card, language)`.
- In `checks.CARDS` a number is a text's most letters, `(2, 4, 30)` a list of 2 to 4 texts of 30, a table an object, and a `?` after a name makes it optional.
- `vdlc_shows.report`: `warning(title, text)` and `say(text)`. `vdlc_shows.topics`: `story(numbers, items, title, pitch)`, `words(title, items)`, `STORIES`, `MAX_ITEMS`. `vdlc_shows.timing`: `FPS`, `LEAD`, `WALK_OFF`, `END_CARD`, `timeline`, `tokens`, `speech_seconds`, `beat_seconds`.
- Committed episodes to test with: `shows/sports-daily/episodes/2026-12-22-man-united` and `shows/tech-daily/episodes/2026-12-22-pilot`. The pilot is an exact copy of `docs/safe-mode/pilot/`, and the example in the prompt.
- No file of a show may name the other show, except the pipeline's own workflows.
- Bounce Back's story keys are `<path>:<event>`, `<path>:team:<id>`, `<path>:athlete:<id>` and `<path>:news:<id>`. Its first episode, `2026-12-22`, has several stories and an older shape: today's checks refuse it, and that stays so. The other four must pass.

## Done

- **Piece 0** (both workflows): jobs named `1 · Find the stories` and `2 · Make the episode`, every step named. The run's summary has the stories (`Open the topics issue`), then the report, the table `| File made | Size |` and the download link (`Show what was made`), or the reason for a failure (`Report a failure`, from `out/failure.md`). In both test files, `steps(job)`, `script_of(job, name)` and `run_step(job, name, folder, **env)` run a step's own script with a stand-in `gh`.
- **Pieces 1 to 5** (`.vdlc-shows`): the engine, from a show's settings to the staged workflow. Details in [its design](https://github.com/ly2xxx/.vdlc-shows/blob/main/docs/vdlc-shows.md#done).
- **Piece 6** (Safe Mode): `.github/workflows/safe-mode.yml` calls the engine at one full commit. `shows/tech-daily/` holds `show.toml`, `sources.py`, `prompts.py`, `checks.py`, `stage.py`, `look.py` and `install.sh`, which gets the engine that the workflow names into `.vdlc-engine`, for the tests and for work by hand. `tests/conftest.py` puts it on `sys.path`. `safemode/` and the show's packages files are gone.

## Piece 0: A summary now

The run page says what was found and what was made, without waiting for the engine. Only the two workflows and their two test files change; the scripts in `tools/` and `safemode/` do not. In both workflows:

- **Job names**, for display only: `1 · Find the stories` and `2 · Make the episode`.
- **Every step has a plain name.** New names: `Get the repository`, `Set up Python`, `Install what the topics need`, `Get the voice model` (the cache), `Keep the videos and books to download` (the upload, with `id: files`). `Install` becomes `Install the video tools and packages`.
- **The first job's summary**: `Open the topics issue` writes a line with the link to the issue, a blank line, then `out/topics.md`. It replaces today's single line.
- **The second job's summary**: a new step, `Show what was made`, between `Open the pull request` and `Report on the issue`. Its `env` has `PR` (the pull request's address) and `DOWNLOAD` (`steps.files.outputs.artifact-url`). It runs the report command, then writes to the summary, in this order: `out/report.md`; a table `| File made | Size |` with each `.mp4`, `.pdf` and `script.md` in the episode's folders, sizes as `9.1MB`; and `**Download the videos and books** (kept for 30 days): <DOWNLOAD>`, left out when `DOWNLOAD` is empty. `Report on the issue` then only posts `out/report.md`.
- **A failure**: `Report a failure` writes the same text to the summary, before it posts it, so it shows even if the post fails. In Safe Mode the check that the issue is a number comes after that.
- The comment at the top of `bounce-back.yml` says there is no Chinese voice. There is one: correct it.

Tests, in both files: every step of both jobs has a name; the topics reach the summary; the script of `Show what was made`, taken from the workflow and run by `bash` in a temporary folder with a copy of the committed episode and a stand-in `.mp4`, writes the report, the table and the download line, and leaves the line out when `DOWNLOAD` is empty; a failure's text reaches the summary.

## Piece 1: The base

`python -m vdlc_shows <command> --show shows/<show>`. `settings.py` reads and checks `show.toml`; `check` says what is missing in a show's folder. `report.py`: tables for the terminal and the job summary, as in `.vdlc-films`. `llm.py` and `mail.py` move. A small invented show in `tests/fixtures/` stands in for a real one in every engine test.

## Piece 2: Topics and scripts

`find`, `pick` and `write`: the topics issue, the marker of stories already made, the pick with its note and language, the tries, the length, and the number checks in English and Chinese. What is true only for sport or only for technology stays in the show's `checks.py` and `sources.py`.

## Piece 3: Voice, sound and video

`voice` and `film`: Kokoro in both languages with each one's way of reading numbers aloud, the timing, the crowd sounds of both shows, the mix, and the encoding from any `Show`. Safe Mode's sound is set to about -15 LUFS and Bounce Back's to no fixed level; both get Safe Mode's, the one change on purpose to a finished video. One shared cache for the voice model.

## Piece 4: Script book and report

`book` and `report`: the PDF and `script.md` in both languages, `cover.jpg` from the first still, and the **What was made** table for the summary, the pull request, the issue and the email.

## Piece 5: The staged workflow

`vdlc-github-show.yml` with the jobs above. The hours, the comment trigger, the label and the permission to pick stay in the show's own workflow file, from `templates/show.yml`. The jobs hand files on as artifacts kept for a day; videos and books are kept for 30. Tested as text, and rehearsed from start to end.

## Piece 6: Safe Mode uses the engine

Safe Mode stays in `shows/tech-daily` and calls the engine for the work every show needs, in three phases: the call, the news and the words, the stage. What was built is under Done; what was compared with the old code, and every deviation, is in `sdlc/features/012-vdlc-shows-piece-6-safe-mode/build-log.md`.

## Piece 7: Bounce Back uses the engine

Bounce Back stays in `shows/sports-daily` and calls the engine as Safe Mode does, in English and Chinese. Safe Mode's files of the same names in `shows/tech-daily/` are the pattern for all of them.

- **`.github/workflows/bounce-back.yml`** becomes the short call: 06:17 UTC only, today's form (`language` a choice of All, English and Chinese with All first; `issue`, `pick`, `note`), who may pick, concurrency, one job `show` whose `with` has `show: shows/sports-daily` and the form's four values, each secret by name, the engine's full commit.
- **`install.sh`** reads that commit from the workflow, puts the engine in `.vdlc-engine` and installs its packages with the command it is given. `bounce-back-tests.yml` uses it, installs the fonts `fonts-dejavu-core fonts-liberation fonts-wqy-zenhei` and no ffmpeg.
- **`show.toml`** holds the values themselves: Bounce Back, Max, `bounce-back`, `["en", "zh"]`, seconds `[120, 188]`, voices `am_puck` and `zm_yunxi`, `[aloud]` from `voice.py`, `[book.en]` and `[book.zh]` from `TEXT` in `book.py`.
- **`sources.py`**: the news, the order and the facts of `topics.py` and `episode.py`. `facts` has the match's own section, `The match`: league, date, score, status.
- **`prompts.py`**: `INTRO`, `topics`, `script`, with today's words; `source` is the English set that the Chinese one adapts.
- **`checks.py`**: `CARDS` (title, stat, list, score), `HOOK` 34, a stat's `big` at most 8 characters, the jogging joke once, `describe` in both languages.
- **`stage.py`, `look.py`**: today's pictures from `book.py` and `animate.py`, the same pixel for pixel, with times from `vdlc_shows.timing`.
- **The five episodes** in `shows/sports-daily/episodes/`: in `script.json`, `graphic` is called `card`, a segment has no `games`, and `lang` and `end_card` are there; in `timing.json`, `file` is `voice_file`. No other line changes.

Meant to differ: the script book has Safe Mode's layout, with today's text and pictures; the video's sound is at about -15 LUFS; a list made without the model stops at 8 stories; a Chinese set without `names` is refused.

**Compared once, by hand**, with the old code and saved ESPN answers, noted in `build-log.md`: topics issues, prompts, fact sheets, markers, 3,000 scripts' verdicts, the spoken words of every committed line, every twelfth frame of the five episodes. No test keeps the old code, a corpus or a fixture folder.

Phases, each with exactly these targets:

1. The call: `.github/workflows/bounce-back.yml`, `.github/workflows/bounce-back-tests.yml`, `shows/sports-daily/install.sh`, `shows/sports-daily/tests/conftest.py`, `shows/sports-daily/tests/test_bounce_back_daily.py`, `shows/sports-daily/tests/test_flow.py`. In this phase `install.sh` also installs `shows/sports-daily/requirements.txt`, and `test_flow.py` loses only its tests of the old workflow.
2. The news and the words: `shows/sports-daily/show.toml`, `shows/sports-daily/sources.py`, `shows/sports-daily/prompts.py`, `shows/sports-daily/checks.py`, `shows/sports-daily/tests/test_bounce_back_sources.py`, `shows/sports-daily/tests/test_bounce_back_script.py`, `shows/sports-daily/episodes/**`, `shows/sports-daily/tests/test_flow.py`, which goes here: it tests the old code on the old shape of the episodes.
3. The stage, and the old code goes: `shows/sports-daily/stage.py`, `shows/sports-daily/look.py`, `shows/sports-daily/install.sh`, `shows/sports-daily/tests/test_bounce_back_stage.py`, `shows/sports-daily/tests/test_bounce_back_show.py`, `shows/sports-daily/README.md`; deleted: `shows/sports-daily/tools/**`, `shows/sports-daily/requirements.in`, `shows/sports-daily/requirements.txt`.

A file of an earlier phase may change again if a later test needs it: never freeze a file named here. The pipeline's own workflows don't change: they already call `install.sh`.

## Piece 8: The plugin skill

In the existing `vdlc-github` plugin, following the film pattern. No second plugin: people who have it get the new skill with an update.

| | Films | Shows |
| :-- | :-- | :-- |
| Engine | `.vdlc-films` | `.vdlc-shows` |
| Set up a repository | `vdlc-github-setup` | `vdlc-github-setup`, extended |
| Run and report | `vdlc-github-book` | `vdlc-github-show` (new) |

- `plugins/vdlc-github/skills/vdlc-github-show/SKILL.md`: starts a run or a pick, follows the stages, reports what was made, and says plainly what failed or was skipped.
- `vdlc-github-setup` asks whether the repository is for films, shows or both. For a show it adds the folder and the workflow from the template, then checks the secret, the label and the Actions setting. What it does for films stays the same.
- The plugin's version goes to 0.5.0, its description and README cover films and shows, and `tests/test_manifest.py` expects three skills.

This repository has no SDLC pipeline, so it is an ordinary pull request with the plugin's own tests.

## What only the owner can do

1. Create `ly2xxx/.vdlc-shows`, public.
2. Add the `OLLAMA_API_KEY` secret there, for the SDLC pipeline that builds pieces 1 to 5.
3. Allow GitHub Actions to open pull requests there.

The shows' own secrets stay in `yang_film_studio`.

## Not in this plan

A 3D host, a third show, new voices, posting to video sites, and changes to the films engine.
