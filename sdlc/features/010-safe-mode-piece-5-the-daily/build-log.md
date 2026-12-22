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
