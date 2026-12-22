# Bounce Back fixes

Bounce Back makes a stand-up episode about one sports story every morning, in English and Chinese.
A quality check of the code on 2026-12-22 found faults that can lose an episode, let an invented
number through, or spoil the video or the script book. This epic fixes them.
It is built in 5 pieces, one SDLC feature each, in order. Each piece builds on the code the earlier
ones merged: extend those files, never redesign them.

## Rules for every piece

- **Where**: the tools are in `shows/sports-daily/tools/`, the daily workflow is `.github/workflows/bounce-back.yml`. Change only what the piece names; keep every function, argument and file format that exists unless the piece says otherwise.
- **Never touch** `.github/workflows/vdlc-book.yml`, `sdlc.yml`, `sdlc-phase.yml`, `dependabot-monitor.yml`, or anything under `shows/sports-daily/episodes/`.
- **Nothing optional stops the show**: a failed email, video or tidy-up prints a `::warning` and the run goes on to the pull request.
- **Style**: plain functions, one-line docstrings that say why, lines up to about 160 characters, as in the files today. No new runtime dependency; `requirements.txt` does not change.
- **Tests**: pytest, all in `shows/sports-daily/tests/test_flow.py`, in the style of the tests there. No network, no model, no secrets, no ffmpeg and no system fonts. Never weaken or delete an existing test.
- **Workflow files** are tested by reading them as text (PyYAML is not installed). Every Verify command must work without actionlint.
- **README**: when a piece changes something `shows/sports-daily/README.md` describes, the same piece updates it.
- **Never in scope**: new sports or sources, new voices, video format, the look of Max or the stage.

## Facts the plan must not guess

Read from the code, or run, on 2026-12-22 at commit 0bfaec6.

- Tests import the tools as modules (`import episode, llm, mail, topics, write`; `import book`, `import voice`, `import story as facts_tool` inside a test). `facts_and_script()` returns the English Man United `(facts, script)`; `ZH` is the folder of the Chinese one. Both sets must keep passing `write.check`.
- `write.clean(answer)` returns the script dict; `write.check(script, facts)` returns `(problems, names)`; `write.numbers(text)` returns a set. `write.write(folder, topic, lang, english)` returns 0 or 1.
- `facts.json` has `from, to, fetched, source, rule, story, games, not_final, sections`. A section is `{"title": str, "lines": [str]}`. A game has `id, league, date, home, away, status, recap_title, recap`; a side has `name, short, score, record, leaders`.
- `topics.SENSITIVE` is a compiled pattern. `story.py` imports from `topics.py`, so `topics.py` must not import `story`.
- A story's `key` is `<sport>/<league>:<event id>`, or `<sport>/<league>:team:<id>`, `:athlete:<id>` or `:news:<id>` when it has no match.
- One test replaces `topics.done_stories.__defaults__` with one value, the episodes folder. A new parameter of `done_stories` must therefore be keyword-only.
- `book.timeline(script)` returns rows `{"segment": name, "line": dict, "start": float, "seconds": float}`; `animate.Show` adds to the same rows.
- `book.set_language("zh")` points `FONT`, `FONT_BOLD` and `FONT_ITALIC` at `book.CJK_FONT` (WenQuanYi Zen Hei). That font lacks `•` and the letters `ć č š ž ş ğ ř ő ț`; it has `·`, `é`, `ö`, `ø`, `ł` and `♪`. `reportlab.pdfbase.ttfonts.TTFont(name, file, subfontIndex=0).face.charToGlyph` is a dict keyed by code point.
- Tests that draw can use the fonts inside the installed reportlab package: `Path(reportlab.__file__).parent / "fonts"`, `Vera.ttf`, `VeraBd.ttf`, `VeraIt.ttf`. Set `book.LATIN_FONTS`, `book.FONT`, `book.FONT_BOLD` and `book.FONT_ITALIC` to them with monkeypatch.
- The sound words `sfx.cue` knows: rimshot, air horn, trombone, groan, gasp, shout, cheer, applause, roar, laugh.
- GitHub keeps one waiting run per concurrency group and drops an older waiting one. A step that passes its `timeout-minutes` fails, so `if: failure()` steps run; a job that passes its own is cancelled, so they don't.
- `animate.Show(script)` sets the language, takes `book.timeline(script)` as `self.rows` and adds `LEAD` to each `start`. `self.segments` is a list of `{"start": float, "card": Image, "hook": Image}`, one per script segment, in order.
- `book.build_pdf(folder, script, facts, pictures, sheet)` returns the PDF's path; `pictures` has one image path per segment and `sheet` is one more. It draws text with `pdf.c.drawString` and `drawRightString`, measured from the bottom of the page in points. `book.main` writes `script.md` first, then the pictures, then the PDF.
- `write.width(text)` counts a Chinese character as two letters. `check` names a problem by its place, for example `segment 1 card: ...`; a list card has `title` and `items`, a stat card `big` and `label`.
- `voice.speakable(text)` is for English; `voice.mandarin(tts)` returns a function that reads Latin runs with `tts.tokenizer.phonemize`, so it needs a model: test the spelling in a plain function both call. In Python's `re`, a Chinese character counts as a word character, so `\b` does not find VAR in 看VAR回放: use `(?<![A-Za-z])` and `(?![A-Za-z])`.
- `voice.models()` takes no argument; its folder is `$BOUNCE_BACK_MODELS`, else `~/.cache/bounce-back/kokoro`. It downloads with `urllib.request.urlretrieve(url, file)` to `<name>.part` and renames it. A test puts small files there and replaces `voice.SHA256`.
- `bounce-back.yml` uses `actions/checkout` twice, `actions/setup-python` twice, `actions/cache` once and `actions/upload-artifact` once. A test finds the workflows from `Path(__file__).resolve().parents[3] / ".github" / "workflows"`.

## Done

- **Piece 1** (merged): `write.clean` returns `title`, `logline`, the `end_card` lines and score-card team names as text, through the private helpers `_text(value)` and `_text_score_card(value)` in `write.py`. `episode.tool` stops after 600 seconds. In `bounce-back.yml`, "Close the older topics issues" is a step of its own, writing the sets has 50 minutes, the job 120, and each pick its own concurrency group. The test file has `workflow()`, which returns the text of `bounce-back.yml`, and `_score_card(script)`.
- **Piece 2** (merged): `write.numbers(text)` returns whole amounts as `int` and decimals as `float` ("two point five" and 两点五 are 2.5). `write.known_numbers(facts)` gives the numbers `check` accepts. `book.BEAT_WORDS` lists the sounds; `clean` lowers `beat` and drops `say`, and `check` reports a beat that is written but has none of the words. `write._example(script, keys)` prepares a set for a prompt. `voice._speech_text(line)` is what the voice reads.
- **Fix after piece 2** (merged): `write.invented(text, known)` gives the numbers of a text that the facts do not have, and `check` uses it. 三点一 passes when either reading, a time or 3.1, is known. "half a million" and "seven and a half million" are read as amounts.
- **Piece 3** (merged): `topics.sensitive(text)` ignores ordinary sports phrases; `gather`, `story.report` and `story.match` use it. `topics._merge_events` leaves one story per match, and `topics._event_id(story)` reads the match from a key. `done_stories(text, episodes, *, today=None)` keeps a match for ever and other news for `NEWS_DAYS` (7). `made["date"]` is in the pull request's marker.
- **Piece 4** (merged): `book.timeline` rows carry `index`. `book.plain(value, has)` and `book.drawable(value)` give a Chinese script in letters its font has; `book.main` and `animate.main` use them. `book.tokens` keeps an accented name as one word. `book._fit_font` shrinks card titles; `write.CARD_LIMITS` holds the limits for a list's title and items and a stat's label. `book.segment_heading` and `book.line_height` let a long segment go on on a new page.
- **Piece 5** (merged): `voice.spelled(text)` writes the abbreviations in `SPELLED` as letters, for `speakable` and `mandarin`; `AS_WRITTEN` stay as they are. `voice.models()` checks each file against `SHA256`. `ruff.toml` and `.github/workflows/lint.yml` run ruff and actionlint on pull requests and on main; the daily workflow's actions are pinned to commits.

## Piece 1: The run always finishes or says why

A slip in the model's answer, a hanging service or a failed tidy-up no longer loses the episode silently, and no `/pick` is dropped.

- `write.clean`: `title` and `logline` become text (`None` becomes `""`), stripped; each item of a list `end_card` becomes text; a score card's `away.name` and `home.name` become text. An empty title is still the problem "title is missing". An empty logline is allowed.
- `bounce-back.yml`, topics job: the step "Open the topics issue" only creates the label and the issue and writes `number`. A new step after it, "Close the older topics issues", with `continue-on-error: true`, comments on and closes every other open `bounce-back-topics` issue, never the new one (compare with `steps.issue.outputs.number`), with the same comment and `state_reason` as today.
- `bounce-back.yml`, episode job: the step "Collect the facts and write the sets" gets `timeout-minutes: 50`, and the job's `timeout-minutes` becomes 120. `episode.tool`'s timeout becomes 600 seconds.
- `bounce-back.yml`, workflow concurrency group: `bounce-back-${{ (github.event_name == 'issue_comment' || inputs.issue) && github.run_id || 'topics' }}`, with `cancel-in-progress: false`. Each pick has its own group, so picks run side by side and a comment that is not a pick cancels nothing; daily runs still wait for each other.
- Tests: `clean` then `check` on a set with `logline: None` gives no problems, and `book.markdown(write.finish(...), facts)` works on it; `title: 20` becomes `"20"`; `title: None` is a problem and not an exception; the workflow text has the new step with `continue-on-error`, both time limits and the group.

## Piece 2: Checks that catch what the model invents

A made-up large number, an unknown sound or an unread "say" text no longer passes. All in `write.py`.

- `numbers(text)` reads whole amounts, in figures and words: `Two million fans` {2000000}, `2.5 million` {2500000}, `£50m` {50000000} (`k`, `m`, `mn`, `bn` directly after a figure), `a hundred goals` {100}, `two hundred thousand` {200000}, `3亿` {300000000}, `三亿五千万` {350000000}, `2.3 goals` {2.3}. `hundreds of fans` has no number. A whole value is an `int`. Every case in today's number tests keeps its result.
- New `known_numbers(facts)`: the numbers of the section titles and lines, and of each game's league, date, status, names, scores, records, leaders, recap title and recap. Never the game ids, `fetched`, `from`, `to`, `source`, `rule` or `story`. For `50m` in the facts it also has 50, because it may be metres. `check` uses it in place of `numbers(source)`; the names check keeps its source.
- Beats: `clean` puts `beat` in lower case. `check` reports "segment N line N beat must be one of ..." when a beat contains none of the sound words in the Facts. Keep the words as `BEAT_WORDS` in `book.py`, without importing `sfx`.
- `say`: `clean` removes it from every line, and `prompt` leaves it out of the example. `voice.py` still reads it in a script written by hand.
- Both prompts tell the model not to exaggerate with numbers ("a million times", "a hundred percent").
- Tests: a table for `numbers`; "Two million fans cried." is a problem in the Man United set; with facts that hold only `fetched` 08:47Z and a game id, `known_numbers` has neither 47 nor the id; `观众大笑` is a problem; `Big laugh` passes as `big laugh`; `say` is gone after `clean` and from the Chinese prompt.

## Piece 3: The right stories

Match reports are filtered like the rest of the news, one match is one story, and a club can be news again.

- `topics.py` gets `sensitive(text) -> bool`: `SENSITIVE` on the text after these ordinary sports phrases are removed: sudden death, death over(s), at the death, on/off/down/across (the) court, home/full/half/centre court, court one or a number, shooting guard/from/percentage/night/slump/streak or a number, three-point/free-throw/field-goal/outside/poor/hot/cold/jump shooting, charged down/forward/upfield/toward(s).
- `story.report(summary)` leaves out paragraphs that are `sensitive`. `story.match` blanks a sensitive `recap_title`. In `topics.gather`, a sensitive scoreboard recap or recap title is replaced by the values used when there is none.
- In `gather`, before team news joins its latest game, stories with the same sport (the part of `path` before `/`) and event id become one. Keep the one that has a score, else the first; join the news without repeating a headline, add up `mentions`, and keep its own key.
- `done_stories` also adds `event:<id>` for each marked key that ends in an event id, so the same match in another league's feed is done too.
- A story without a match is done for 7 days only. `episode.report` writes `<!-- bounce-back-story KEY DATE -->` with the topic's `date` (kept in `made` as `date`; no date when the topic has none). `done_stories(text, episodes, *, today=None)` leaves out `:team:`, `:athlete:` and `:news:` keys dated more than 7 days before `today`; a marker without a date, or no `today`, counts as done. `find` passes its day.
- Tests: an arrest paragraph is gone from `report` and "shooting 31 percent from the field" stays; two feeds with event 77 give one story with both headlines, and it is done after either key; Chelsea marked 14 days ago is suggested and 2 days ago is not.

## Piece 4: Cards and pages that hold their text

Nothing is cut off, drawn as an empty box or shown in the wrong segment, in the video or the book.

- `book.timeline` rows get `"index"`: the segment's position. `animate.Show`, `book.markdown` and `book.build_pdf` choose a segment's rows by `index`, not by name.
- `book.plain(value, has)` returns a string, or a list or dict of them, that the font can draw: `•` becomes `·`, and a letter not in `has` loses its accent (NFKD) if the plain letter is in `has`. `book.main` (for the PDF) and `animate.main` apply it to the script and the facts when the language is `zh`, with the characters of `CJK_FONT`. `script.json` and `script.md` keep the original letters. The list card's bullet is `•` in English and `·` in Chinese.
- `book.screen`, list card: the title shrinks from 32 until it fits `x1 - x0 - 50`, as the title card does.
- `write.check` limits, in letters as `width` counts them: list title 30, each list item 46, stat label 75. The other limits stay. Both prompts state them.
- `book.build_pdf`, segment pages: before each line's block, work out its height with `wrap_with`; if it would pass 16 mm from the bottom, write the footer, start a new page with the segment's heading, and go on there.
- Tests: two segments with one name give different card start times and each book page only its own lines; `plain("Šeško •", has)` is `"Sesko ·"` and `Gyökeres` is unchanged; a 30-letter list title in capitals is no wider than the card; with four lines of 44 words in one segment no text is drawn below 9 mm.

## Piece 5: Voice, pinned downloads and linters

The voice spells the abbreviations it gets wrong, downloads are checked, and linters run on every change.

- `voice.py`: `SPELLED = ("UFC", "VAR", "ATP", "ERS", "FIA", "KO", "ODI", "IPL", "FA")`, which the voice reads as words today. `speakable` writes each as separate letters with `eigh` for A (`V eigh R`, `F eigh`, `U F C`); only the whole word in capitals. `mandarin` does the same for Latin text. NBA, NFL, PSG, FIFA and UEFA stay as they are.
- `voice.py`: `SHA256` maps each name in `FILES` to its hash: `kokoro-v1.0.onnx` 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5, `voices-v1.0.bin` bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d. `models()` checks files already there and new ones: a wrong file already there is downloaded again; a wrong download is deleted and stops with `SystemExit` naming the file.
- `bounce-back.yml`: pin each action to its commit with the tag in a comment: `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0`, `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0`, `actions/cache@0057852bfaa89a56745cba8c7296529d2fc39830 # v4.3.0`, `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2`.
- `ruff.toml` at the top: `[lint] select = ["E4", "E7", "E9", "F"]`, `ignore = ["E731"]`. Correct what it reports (today one f-string without a placeholder in `topics.markdown`).
- New `.github/workflows/lint.yml`, on pull requests and pushes to main, `permissions: contents: read`: `pip install ruff==0.17.8` and `ruff check shows`; then actionlint 1.7.7 from its GitHub release (`actionlint_1.7.7_linux_amd64.tar.gz`, sha256 023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757, checked before use), run as `actionlint -shellcheck= -pyflakes=`. The same pinned actions.
- Tests: `speakable` on each abbreviation, inside a sentence, and on `NBA`; `models()` with a fake download in a temporary folder: good, bad, and bad already there; every `uses: actions/` line in both workflows has a 40-character commit.
