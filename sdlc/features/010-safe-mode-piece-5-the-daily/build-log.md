# Build log

## Phase 1: Follow-up fixes

**Status:** done

**Files:** `feeds.py`, `topics.py`, `write.py` and `__main__.py` in `shows/tech-daily/safemode/`; `test_safe_mode_feeds.py`, `test_safe_mode_topics.py`, `test_safe_mode_cli.py` and `test_safe_mode_write.py` in `shows/tech-daily/tests/`

"kills" is unsafe only near a figure, a number word or people. One odd news item no longer loses its whole feed. A missing file gives a message and 2 in every command. The issue says when the list was made without the model, a mistake in a prompt is no longer blamed on the model, and a story that can't be marked as made is reported.

**Checks:** the phase's Verify block: all passed. `ruff check shows`: clean. Faults put on purpose into copies of these files were each caught.

**Deviations**

- The rule for "kills" is one more entry in `UNSAFE`, not a second function, so one search still decides. It does not look past the title into the next paragraph.
- `__main__.py` imports what needs Pillow, NumPy and reportlab only in the commands that use it. The evening's list and the answer to a wrong `/pick` then need no installed package. A test proves it.
- The error message is `error: <file>: No such file or directory`, without Python's `[Errno 2]`.
- The prompt stays where it is in `topics.suggest`, just above the `try`, instead of in a function of its own.

## Phase 2: The hidden mail command

**Status:** done

**Files:** `shows/tech-daily/safemode/mail.py`, `shows/tech-daily/safemode/__main__.py`, `shows/tech-daily/tests/test_safe_mode_mail.py`

`python -m safemode mail` sends the evening's list or a finished episode, in plain text and formatted, with the files that fit. Without the `MAIL_*` settings it says it skipped the email; with wrong ones it prints a warning. Both end with 0.

**Checks:** the phase's Verify block: all passed, with a stand-in for the mail server. `ruff check shows`: clean. No real email was sent: there are no settings here.

**Deviations**

- The settings are `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` and `MAIL_SERVER`, the names the repository's secrets already have, over SSL. The plan guessed `MAIL_HOST` and `MAIL_USER`, and its open questions say to use the real names.
- The text is formatted with the `markdown` package, which is in the show's requirements, not with a converter of our own. The hidden markers are left out of the email.
- `mail` is a subcommand like the others, without help text.
- A subject on two lines is put on one. A file that isn't there is left out.

## Phase 3: The two workflows

**Status:** done

**Files:** `.github/workflows/safe-mode.yml`, `.github/workflows/safe-mode-tests.yml`, `shows/tech-daily/tests/test_safe_mode_daily.py`

`safe-mode.yml` runs every day at 18:17 UTC: `topics` opens the issue, and `episode` turns the first story that passes into a pull request. `/pick N` or Run workflow makes another one. `safe-mode-tests.yml` runs the show's tests on pull requests that change it.

**Checks:** the phase's Verify block: all passed. actionlint: clean. All pinned commits are the ones in `bounce-back.yml`. The workflow's own scripts were run in order in a fresh copy of the repository, with the live feeds and stand-ins for GitHub and the model:

- an evening whose first story fails its checks three times and whose second passes, with the real voice and video: the issue, the commit (no video or sound file in it), the pull request and the report came out;
- an evening where no story passes, and a `/pick 99`: the reason reached the issue as plain text;
- a `/pick` with a shell command in its note: it stayed text.

It has not run on GitHub yet, and the real model has not written for it.

**Deviations**

- The scripts use `gh`, as in the workflow the design starts from. The plan has them in JavaScript with `actions/github-script`, an action that is not among the pinned ones.
- The command's option is `--pick`, not `--number`.
- Run workflow makes a picked story when it is given an issue, as the design says. The plan looks at the pick, so an issue without a number would have started a new evening.
- The pins are compared with `bounce-back.yml` by hand, not in a test: this show's tests should not fail when the other show updates an action.
- Reading a pick needs no installed package, so a wrong `/pick` is answered at once.

## Phase 4: Pipeline install and READMEs

**Status:** done

**Files:** `.github/workflows/sdlc.yml`, `.github/workflows/sdlc-phase.yml`, `README.md`, `shows/tech-daily/README.md`, `shows/tech-daily/tests/test_safe_mode_daily.py`

The pipeline's checks install both shows' packages. The show's README says what it is, how the evening goes, how to pick, the settings, how to make one by hand, and the rules. The root README has a line that links to it.

**Checks:** the phase's Verify block and the whole suite (`sdlc_stage.py verify --full`): all passed. `ruff check shows` and actionlint: clean.

**Deviations**

- The README's headings are its own, not the plan's list. The test checks that it names every setting and command instead.
- It also says that a person must check names and claims, and that the feeds' terms need checking before the show earns money.
