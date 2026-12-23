# VDLC shows: one engine for both daily shows

**Status: approved on 23 December 2026.** Progress: [`sdlc/epics/003-vdlc-shows.md`](../sdlc/epics/003-vdlc-shows.md).

Bounce Back and Safe Mode do the same work with two separate sets of code. This plan moves the shared work into one engine, `ly2xxx/.vdlc-shows`, that both shows depend on, the way the films depend on `ly2xxx/.vdlc-films`. The `vdlc-github` plugin gets a skill for it, beside the film ones, so a third show needs a folder and a small workflow file, not a new program. The run page also gets clear stages and a summary of what was made.

It is built in eight pieces, in order, after a small first fix (piece 0). Pieces 1 to 5 are built in `.vdlc-shows`, from a design document of its own that is written from the sections below. Every day in between, both shows keep running as they do now.

## What a person will see

**Today** a Bounce Back run shows two jobs, `topics` and `episode`, and its summary is one link to the topics issue. What it made is only in the pull request and the issue.

**After the move** each stage has its own line, for both shows:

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

For piece 0. Facts for pieces 6 and 7 are added once the engine exists.

- `.github/workflows/bounce-back.yml` and `safe-mode.yml` each have two jobs, `topics` and `episode`. Other parts of the files refer to the job ids, so these stay.
- `out/topics.md` is the issue's text: the stories, and how to pick another. `out/report.md` is the issue's comment: the links and the whole script. `episode.py report` (Bounce Back) and `python -m safemode report` (Safe Mode) write it, with `title.txt` and `pr.md`, from `out/made.json`. They read `REPO`, `BRANCH`, `ISSUE`, `RUN_URL` and `PR` from the environment.
- Bounce Back's `out/made.json` has `books`, each with a `folder`. Safe Mode's has one `folder`, which its later steps read as `$FOLDER`.
- `actions/upload-artifact` v4.6.2 gives the output `artifact-url`, a link to the download. It is empty if nothing was uploaded.
- `shows/tech-daily/tests/test_safe_mode_daily.py` finds a step by its name and counts the scripts: `len(scripts) == 15`. A `run:` step counts once it has a name on its own line, so the count is 15 since piece 0. No script there may hold `${{`, and no file of Safe Mode may name the other show.
- `shows/sports-daily/tests/test_flow.py` reads `bounce-back.yml` as text through `workflow()`. Both test files must stay green, and every other step keeps its name.
- Committed episodes to test with: `shows/sports-daily/episodes/2026-12-22-man-united` and `shows/tech-daily/episodes/2026-12-22-pilot`. Neither has the `check.json` that the report reads: `{"tries": 1, "seconds": 150, "names_to_read": []}` for Bounce Back, `{"problems": [], "names": [], "seconds": 180.0, "tries": 1}` for Safe Mode.

## Done

- **Piece 0** (both workflows): jobs named `1 · Find the stories` and `2 · Make the episode`, every step named. The run's summary has the stories (`Open the topics issue`), then the report, the table `| File made | Size |` and the download link (`Show what was made`), or the reason for a failure (`Report a failure`, from `out/failure.md`). In both test files, `steps(job)`, `script_of(job, name)` and `run_step(job, name, folder, **env)` run a step's own script with a stand-in `gh`.
- **Piece 1** (`.vdlc-shows`): a show's settings from `show.toml`, `check`, the reports, the model client and `mail`. Details in [the engine's design](https://github.com/ly2xxx/.vdlc-shows/blob/main/docs/vdlc-shows.md#done).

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

## Piece 6: Safe Mode moves

First, because it is smaller and has one language. The folder gets its five files, the workflow becomes the short call, and `safemode/` is deleted once the comparison passes. Then two evenings are watched before Bounce Back moves.

## Piece 7: Bounce Back moves

The same, with both languages and the match rules. `seconds` is `[120, 188]`: the engine counts the short pauses between segments, about 3 seconds a set, which `write.py` leaves out today. `tools/` is deleted once the comparison passes.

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
