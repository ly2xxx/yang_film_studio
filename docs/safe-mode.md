# Safe Mode: a daily tech stand-up show

Safe Mode is a daily 2-3 minute cartoon stand-up set about one hot tech story, in English, for casual viewers anywhere. Its host is Norbert, an original character. Every evening it makes a script book (PDF) and a video, and opens a pull request for a person to review.
It works like Bounce Back (`shows/sports-daily`) but shares nothing with it. It is built in 5 pieces, one SDLC feature each, in order. Each piece builds on the code the earlier ones merged: extend those files, never redesign them.

## Rules for every piece

- **Separate**: all code is the package `shows/tech-daily/safemode/`, run as `PYTHONPATH=shows/tech-daily python -m safemode <command>`. Never import, read or change anything in `shows/sports-daily` or `bounce-back.yml`, or touch `vdlc-book.yml`. A sports tool may be the starting point for a copy: leave out Chinese, scores, games and team code. Inside the package use relative imports (`from . import feeds`): top-level names such as `book` and `write` belong to the other show's tests.
- **Norbert**: an anxious, literal, over-formal basement IT man who corrects everyone and has a house rule for everything. He reads the terms and conditions, calls the audience "users", and fears chairs, small talk and updates. He is never cruel, and the joke is mostly on him. He is not Moss, Sheldon or any other character or comedian: never use their names, looks or catchphrases.
- **Facts**: every number, name and claim comes from the feeds. Hacker News titles are what a reader posted, not proven facts. Never open an article's page: the sites' robots.txt refuses AI crawlers. Use only the feeds.
- **Safe for advertising**: no party politics, crime, deaths, war, or stories about minors; nothing about a person's body, family or private life; no swearing.
- **Look and feel**: `docs/safe-mode/stage.jpg` and `faces.jpg` are the target. An office basement borrowed for comedy night: painted block wall `#7E968C`, two beige racks `#D6C9AC` with amber lights, three network cables hung as bunting (orange `#F07F2E`, blue `#5496D6`, pink `#DE608C`). Ink `#211A26`, cream `#FAF4E4`, window blue `#2F5DA8`, amber `#F6BA38`. DejaVu Sans, sentence case. No green-on-black, no logos.
- **Tests**: pytest in `shows/tech-daily/tests/test_safe_mode_<area>.py` (unique file names, no `__init__.py`), each adding `shows/tech-daily` to `sys.path`. No network, no secrets, no model files: pass a fake `fetch`, or replace `llm.chat_json`. `ruff check shows` stays clean.
- **Never in scope**: other languages, posting to video sites, real people's voices or faces, committing `.mp4` or `.wav` files.

## Facts the plan must not guess

Read on 2026-12-22 from the live feeds and the code.

- Ars Technica, `https://feeds.arstechnica.com/arstechnica/index`: RSS 2.0, 20 `item`s with `title`, `link`, `pubDate` (RFC 822), several `category` (the first is the section: AI, Tech, Space, Science, Policy, Biz & IT, Culture, Health, Cars), `description` (one line), and `{http://purl.org/rss/1.0/modules/content/}encoded`: HTML whose `<p>`s are the opening, 63-276 words, ending with the paragraphs "Read full article" and "Comments", which are not text.
- TechCrunch, `https://techcrunch.com/feed/`: the same tags without `encoded`; `description` is one sentence. `guid` is `https://techcrunch.com/?p=<id>`.
- Hacker News, `https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=30`: JSON `{"hits": [{"objectID", "title", "url", "points", "num_comments", "created_at": "2026-12-21T23:34:20Z"}]}`; `url` is missing on text posts.
- The three rarely share title words, so code can't match them by title: the model groups them and code checks the grouping.
- `shows/sports-daily/tools/llm.py`: `chat_json(prompt, timeout=300) -> dict`, `available() -> bool`, `LlmError`; environment `OLLAMA_API_KEY`, `OLLAMA_HOST`; default model `deepseek-v4.1-flash:cloud`.
- Kokoro (`kokoro-onnx`): `Kokoro(model, voices).create(text, voice="bm_daniel", speed=0.98, lang="en-gb")` returns `(samples, 24000)`. The model files, their release address and `SHA256` are in `shows/sports-daily/tools/voice.py`.
- With `en-gb` it reads AI, API, GPU, USB, CEO, LLM, VPN, EU, UK, US, IT, iOS, ChatGPT, GPT-5, 5G and 4K rightly in capitals. It gets EV, EVs, LED, AWS, IPO, AR and SEC wrong: they must be spelled as letters.
- The pipeline's checks install only `shows/sports-daily/requirements.txt` and Ruff 0.17.8, so until piece 5 this show's pins must be the same versions as there.
- `.gitignore` leaves out `*.png`, `*.mp4` and `*.wav`.

### The script's shapes, for pieces 2 to 5

- `script.json`: `docs/safe-mode/pilot/script.json` shows every field. A `card` names its kind in `type`. A line's `beat` is words, never a number: what the room does or the sound that plays, such as "audience laughs", "big laugh", "rimshot". It must contain one of `BEATS`: laugh, applause, cheer, groan, gasp, rimshot, trombone, error chime, dial-up. A line without a beat has no `beat` key.
- `facts.json`: `docs/safe-mode/pilot/facts.json`. `story` is the pick's `title`, `why`, `angle`, `hook`, `joke` and `note`: the model wrote it, so it proves nothing and its numbers are never "known". Only `sections` are.
- `timing.py`: `tokens(text) -> list[str]` (the words, for the captions); `beat_seconds(beat: str) -> float` (0 for "", 2.2 for big, applause and cheer, 1.9 for trombone and dial-up, 1.6 for laugh and groan, else 1.2); `speech_seconds(line) -> float` (the line's `speech` when voiced, else words / 2.6); `line_seconds(line)` (speech + 0.35 + beat); `timeline(script) -> list[dict]` of `{"index", "segment", "line", "start", "seconds"}`, with 0.4 between segments; `apply_timing(folder, script)` copies `speech`, `voice_file` and `parts` from `timing.json`, if there is one, into the lines; `clock(seconds) -> "1:05"`. `shows/sports-daily/tools/book.py` has the same functions.

### The drawing's shapes, for pieces 3 and 4

- `docs/safe-mode/mockup.py` drew `stage.jpg` and `faces.jpg`. `look.py` and `stage.py` start from its shapes, colours, positions and `free` poses. A plan never gives other coordinates: it names the function in `mockup.py` to start from (`norbert`, `stage`, `monitor`).
- Points of an arm are `(elbow, hand)` offsets from the centre of the head: `norbert(img, cx, cy, mood="happy", talking=False, free=POSES[mood], mic=MIC_TALK, walk=0.0, blink=False)`. `POSES` has one for each mood; `MIC_REST` holds the microphone lower.
- Fonts: `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf` and `DejaVuSans-Bold.ttf`, both in the tests' runner. No italics. A letter they lack (an emoji, Chinese) is dropped, so it never shows as a box: `drawable(value)` in `look.py` does that for every text in a script or a fact sheet.
- `Show(script)` has `rows` (`timeline`'s, with `start` moved by `LEAD` and `speech`), `segments`, `end`, `duration`, `mouth` (`None`, or one bool a frame, which piece 4 sets from the voice) and `frame(t)`. `FPS` 24, `LEAD` 1.4 s of walking on, `WALK_OFF` 1.6 s, `END_CARD` 3.0 s with the script's `end_card`. A line's `parts`, when voiced, are `{"words", "start", "end"}`: that many words between those seconds of the line.
- He stands at x 430, his head at y 262. The hook band shows for a segment's first 3 seconds, then a small "Safe Mode" plate. The card slides in with the segment. Captions are at most two lines at size 30, a page at a time, amber once said; after the line they show its beat.

### The voice and the report, for pieces 4 and 5

- Heard on 2026-12-22 from `bm_daniel`, `en-gb`. `speakable` changes these and leaves every other capital alone:
  - Money: "$80" is read "dollar eighty", so it becomes "80 dollars". "$1.5 billion" becomes "1.5 billion dollars", "$3.99" "3 dollars 99", "£50m" "50 million pounds", "€20" "20 euros", "$1" "1 dollar".
  - Letters, `SPELLED`: EV, LED, AWS, IPO, AR, SEC, FAQ, AGI, each with an optional plural s ("E Vs"). The letter A alone is read "uh", so it is written "eigh": "eigh W S".
  - Words, `SAID`: ZIP "zip", SaaS "sass", DDoS "dee doss", NVIDIA "Nvidia", 24/7 "24 7".
  - A dash between figures is "to" ("2-3", "2–3"); a dash with spaces, and an em dash, is a pause; "…" is "...". A hyphen inside a word or a name (Wi-Fi, GPT-5) stays.
- `timing.json` counts each part's `words` with `timing.tokens` on the script's own sentence, not on what is read aloud.
- `made.json`, from `write --made`: `{"folder", "episode", "marker"}`. `marker` is `<!-- safe-mode-story <date> <ai|other> <item keys> -->`, what `topics.DONE` reads: the episode's date, `topics.about_ai(topic)` and `facts.picked_keys(topic)`. The report has a video when `<folder>/safe-mode-<episode>.mp4` exists.
- `pr.md` and `report.md`: the script book's link, the video (in the run's artifacts, or a line saying there is none), the logline, the length, the tries, the names to read before posting, and `marker` as the last line. `report.md` has the whole set inside `<details>`. The environment gives `REPO`, `BRANCH`, `ISSUE`, `RUN_URL` and `PR`, all optional. Text from the script is written so that it can't start a comment, a tag or an `@` mention.

## Done

- **Piece 1** (merged): `shows/tech-daily/` has `requirements.in`, `requirements.txt` and the package `safemode`. `feeds.py`: `read(fetch=get, now=None)`, `UNSAFE`, `ARS_URL`, `TC_URL`, `HN_URL`. `topics.py`: `suggest(items)`, `markdown(day, topics)`, `read_topics(body)`, `parse_pick(comment)`, `done_keys(text)`, `newest_kind(text)`, `about_ai(story)`, `order_for_marker(topics, newest)`, `slug(text)`. `llm.py`: `available()`, `chat_json(prompt, timeout=300)`. `__main__.py`: `main(argv)` with `find` (reads `<out-dir>/done.txt`, writes `<out-dir>/topics.md`) and `pick`, which writes `{"episode", "topic": {"items", "title", "why", "angle", "hook", "joke", "sources": [{"key", "source", "section", "title", "date", "url", "points", "comments"}]}, "note"}` (`note` only when given). A story's item keys are its `sources`' `key`s; `items` are only that evening's numbers. Tests: `test_safe_mode_feeds.py`, `test_safe_mode_topics.py`, `test_safe_mode_cli.py`.
- **Piece 2** (merged): `python -m safemode write --pick topic.json --root shows/tech-daily/episodes` writes `facts.json`, `script.json` and `check.json` in `<root>/<episode>`; it ends with 1 and leaves no folder when no set passes, and with 2 for a damaged pick. `facts.py`: `collect(topic, items)`, `picked_keys(topic)`, `words(facts)`. `timing.py`: `tokens`, `beat_seconds`, `speech_seconds`, `line_seconds`, `timeline(script)` (`index` is the segment's position, `segment` its name, `line` the line itself), `apply_timing(folder, script)` (gives the script, or `None` without `timing.json`; `ValueError` when the lines do not match), `clock`. `timing.json` is `{"lines": [{"speech", "voice_file", "parts"}]}`, one entry a line, in order. `numbers.py`: `numbers(text)`, `invented(text, known)`. `write.py`: `check(script, facts)`, `length(script)`, `build_prompt`, `run(pick, root)`, `MOODS`, `BEATS`, `CARD_LIMITS`, `SIDE_LIMITS`, `ITEM_LIMIT`, `BUTTON_LIMIT`, `HOOK_LIMIT`. The pilot is `shows/tech-daily/episodes/2026-12-22-pilot/`. `--help` lists only `find` and `pick`, and a test holds it to that. Tests: `test_safe_mode_numbers.py`, `test_safe_mode_write.py`.
- **Piece 3** (merged): `python -m safemode book <folder>` writes `script.md` and `safe-mode-<episode>.pdf` from `script.json`, `facts.json` and, if there, `timing.json`; a folder it can't use ends with 2 and leaves the last book alone. `book.py`: `make(folder) -> Path`, `markdown(episode, script, facts, recorded)`. `look.py`: the colours, `font(size, bold=True)`, `drawable(value)`, `fit`, `wrap`, `fit_lines`, `POSES`, `MIC_TALK`, `MIC_REST`, `norbert(img, cx, cy, mood, talking, free, mic, walk, blink)`, `host_sheet()`. `stage.py`: `W`, `H`, `FPS`, `LEAD`, `WALK_OFF`, `END_CARD`, `background(lights, t, laughing)`, `card`, `hook_band` and `Show(script)` with `rows` (each with `start`, `speech`, `beat`, `line`), `segments`, `end`, `duration`, `mouth`, `frame(t)` and `stills()`. A frame takes about 18 ms. A `mouth` shorter than the show leaves him quiet after it. Tests: `test_safe_mode_stage.py`, `test_safe_mode_book.py`.

## Piece 1: Topics from the tech feeds

`python -m safemode find --out-dir out` lists tonight's best tech stories, and `pick` chooses one.

- `requirements.in` and `requirements.txt` in `shows/tech-daily`: pillow, reportlab, numpy, scipy, soundfile, kokoro-onnx, markdown, pinned to the sports show's versions. `safemode/llm.py`: as the sports one, with `SAFE_MODE_MODEL`. `safemode/__main__.py`: one subcommand per tool.
- `feeds.py`: `read(fetch=get, now=None) -> list[dict]` returns items `{"key", "source", "section", "title", "date", "url", "text": [str], "points", "comments"}` of the last 48 hours. Keys: `ars:<last part of the link>`, `tc:<id>`, `hn:<objectID>`. `text` is the paragraphs (Ars), the sentence (TechCrunch) or `"<points> points and <comments> comments on Hacker News"`. One feed failing prints a warning and the others go on. Leave out the sections Culture, Health and Cars, and any item whose title or text matches `UNSAFE` (party politics, crime, deaths, war, minors; whole words). "Kill switch", "dead link", "killer app" and "Dead by Daylight" stay.
- `topics.py`: `suggest(items) -> list[dict]` numbers the items and asks the model for the 8 best stories, each with `items` (1-6 numbers about the same story), `title`, `why`, `angle`, `hook`, `joke`. Code drops unknown and repeated numbers, keeps an item in one story only, and drops a story with fewer than 90 words of title and text. A missing title becomes the first item's. Without the model, each Ars item of 90 words is a story, newest first.
- A story is done when any of its item keys is in an earlier marker `<!-- safe-mode-story <date> <ai|other> <key> <key>… -->`: done items are left out before grouping. If the newest marker says `ai`, the first story that isn't about AI moves to the top.
- `markdown(day, topics)` is the issue body, ending with the data as JSON in `<!-- safe-mode-topics <date> … -->`: titles, addresses and keys, never the articles' text. `pick --body-file F --pick N | --comment "/pick 2 a note" --out topic.json` reads it back. `episode` is `<date>-<slug>`.
- Tests: `test_safe_mode_feeds.py`, `test_safe_mode_topics.py`.

## Piece 2: Norbert's sets

`python -m safemode write` turns a picked story into a checked script.

- `facts.py`: `collect(topic, items) -> dict` takes the `topic` in `pick`'s file and gives `{"fetched", "rule", "story", "sources": [{"title", "url"}], "sections": [{"title", "lines"}]}`, one section per item, titled `<source>: <title> (<day>)`, read again from the feeds by key. An item no longer in the feeds is reported and left out; under 90 words in all it stops and says which are gone.
- `timing.py`: `tokens`, `beat_seconds`, `speech_seconds`, `line_seconds`, `timeline`, `apply_timing`, `clock`, at 2.6 words a second.
- `numbers.py`: `numbers(text) -> set`. Figures with `,`, decimals, `k/m/bn/trillion`, currency; words up to trillions; every ordinal from first to ninety-ninth; "half a million"; "4K" and "50m" count both as written and scaled. `invented(text, known)`; 0-3 are free. Named `numbers.py` inside the package only: import it as `from . import numbers`.
- `write.py`: `check(script, facts) -> (problems, names)`; `names` are capitalised words not found in the facts, for a person to read, never a problem. Script: `title`, `logline`, `end_card` (1-3 lines), 6-9 `segments` of `name`, `hook` (sentence case, at most 40 letters), `card`, `lines` (1-4 of `text`, `mood`, optional `direction`, `beat`). Moods: happy, excited, shock, deadpan. 120-185 seconds. Every text a viewer sees, the logline and buttons included, is checked for numbers. A field of the wrong type is a problem to report, never a crash.
- Cards, in letters: `title` (`title` 28, `subtitle` 80), `stat` (`title` 28, `big` 7, `label` 60), `list` (`title` 28, 2-4 `items` of 30), `versus` (`title` 28, `left` and `right`: `name` 14, `value` 7). Any may have a `button` (14), a joke answer such as "Oh no".
- `BORROWED`: a script with "bazinga", "have you tried turning it off and on", "that's my spot", Moss, Sheldon or either series' name is a problem.
- The prompt has the rules above, Norbert, and the craft: a plain first line for someone who knows no tech, a laugh every ten seconds, act-outs, one bit of crowd work, a callback, at most two technical words, each explained by a joke, and a yes/no question to end. He never gives his rules numbers: the check would refuse them. Hacker News is "someone online", never proof. Up to 3 tries, with the problems sent back.
- `shows/tech-daily/episodes/2026-12-22-pilot/`: `facts.json` and `script.json` are exact copies of the two files in `docs/safe-mode/pilot/`, which the user approved. Never write another pilot. It passes `check` with no problems, and is the prompt's example: Norbert speaks in the first person, to the room.
- `python -m safemode write --pick topic.json --root shows/tech-daily/episodes` writes `facts.json`, `script.json` and `check.json` (`problems`, `names`, `seconds`, `tries`) in `<root>/<episode>`; with no passing set it leaves no folder and ends with 1.
- Tests: `test_safe_mode_numbers.py`, `test_safe_mode_write.py`.

## Piece 3: The stage and the script book

`python -m safemode book <folder>` makes the script book of the episode in that folder, from `script.json`, `facts.json` and, if it is there, `timing.json`. The episode's name is the folder's name. A folder without a readable script ends with 2 and a message. Like `write`, it isn't in `--help`.

- `look.py`: the colours, `font(size, bold)`, `fit(draw, text, width, start, least=14)`, `norbert(img, cx, cy, mood, talking, free, mic, walk, blink)` and `host_sheet()`. Norbert: long face, neat ginger side parting with one hair up, big square glasses, pale blue shirt buttoned to the top, plum knitted vest with zigzags, orange lanyard and staff badge, brown trousers. Excited raises one finger; deadpan half closes his eyes.
- `stage.py`: `background()`; `card(img, card)`: a window with a blue title bar, a close box and the button, on a beige monitor on a trolley, right of Norbert; `hook_band(img, text)`: an amber warning strip with a triangle; `Show(script).frame(t) -> Image` at 1280x720: he walks on, talks, blinks, moves with the mood, and walks off; captions light up word by word; the audience is in silhouette; the rack lights all blink on a laugh and turn red on a groan. `stills()` gives one frame a segment. The paper sign says "Comedy night (booked as maintenance window)".
- All text stays inside its window: a test draws the longest text each card allows, in wide letters, and finds no ink on or past the frame.
- `book.py`: `make(folder) -> Path` writes `script.md` and `safe-mode-<episode>.pdf` in the folder and nothing else (its pictures go through a temporary folder, into the PDF as JPEG): a title page with the logline, the host page, one or more pages per segment (picture, hook, card, every line with mood, direction, sound and timecode; a long segment goes on to a new page), and a fact sheet with each source's name, address and lines. The title page says that Norbert is an original character and whether the times are recorded or estimated. The pilot's PDF is not committed.
- Tests: `test_safe_mode_stage.py`, `test_safe_mode_book.py`.

## Piece 4: Voice and video

Norbert gets a voice, and the episode becomes an MP4 and a report for a person to read.

- `python -m safemode film <folder>` makes the book, then the voice, then the book again with the recorded times, then the video. If the voice fails, `voice/` and `timing.json` are removed and there is no video. If the video fails, its half-made file is removed. Each failure prints `::warning title=Safe Mode video::<why>`, and the command still ends with 0, because the book is there. It ends with 2 only when the book can't be made.
- `sfx.py`: `RATE` 24000, `cue(beat, seconds)` with a sound for every one of `write.BEATS`, `applause`, `cheer`, `room_tone(samples)`. It starts from `shows/sports-daily/tools/sfx.py`, without the air horn and the shouting. New: `error_chime()` (two soft falling notes, not any system's own sound) and `dial_up()` (a made-up modem). `room_tone` takes a number of samples, never seconds.
- `voice.py`: `record(folder, script, speak=None)` writes `voice/<segment>-<line>.wav` and `timing.json`. `speak(text, speed) -> (samples, rate)` is Kokoro unless a test passes a fake; `kokoro_onnx` is imported only there. Voice `bm_daniel` or the environment's `SAFE_MODE_VOICE`. `speakable(text)` is what he reads; the captions keep the script's own words. Speeds, breaths and `trim` start from `shows/sports-daily/tools/voice.py`.
- `video.py`: `mix(show, folder)` gives the sound, exactly `round(show.duration * 24000)` samples, and sets `show.mouth` from the voice alone. `render(show, sound, out, stop=None)` pipes frames to ffmpeg up to `stop` seconds: H.264 and AAC, 1280x720, 24 frames a second. `film(folder, script) -> Path` makes `safe-mode-<episode>.mp4`.
- `episode.py`: `film(folder)` and `report(made, out_dir)`. `python -m safemode report --made out/made.json --out-dir out` writes `title.txt`, `pr.md` and `report.md`.
- `write` gets `--made <file>`, and a taken episode name gets `-2`, `-3`, never the old folder. None of the new commands are in `--help`.
- Tests: `test_safe_mode_voice.py`, `test_safe_mode_episode.py`, with a fake `speak`; one renders two seconds of video if ffmpeg is there.

## Piece 5: The daily run

Every evening an episode arrives as a pull request, with no one doing anything.

- `.github/workflows/safe-mode.yml`, "Safe Mode": cron `17 18 * * *` (12 hours from Bounce Back's 06:17 UTC), Run workflow (`issue`, `pick`, `note`), and `/pick N` comments by the owner, members or collaborators on issues labelled `safe-mode-topics`. Two jobs like `bounce-back.yml`: `topics` opens the issue, closes older ones and emails the list; `episode` makes story 1, else 2, else 3, then the book and the video, opens a pull request from `safe-mode/<episode>-<run>` and comments on the issue. The marker goes in both the pull request and that comment, and both are read next time. Actions pinned to the commits `bounce-back.yml` uses. Untrusted text reaches the shell only through `env`. Its own concurrency group and cache key.
- The review's follow-ups for piece 1, listed in `sdlc/epics/002-safe-mode.md`, are fixed, each with a test.
- `mail.py`: with `MAIL_*` missing or wrong it warns and carries on. The script inside `<details>` is converted too.
- `.github/workflows/safe-mode-tests.yml`: this show's tests on pull requests to `main` that change `shows/tech-daily/**`, read-only.
- `sdlc.yml` and `sdlc-phase.yml`: `install-command` installs both shows' requirements, and Ruff as now.
- `shows/tech-daily/README.md`: what the show is, the daily run, picking, settings, making one by hand, the rules. One line in the root `README.md`.
- Tests: `test_safe_mode_daily.py`: the cron, the label, the pins, permissions, and that no file of this show names `sports-daily` or `bounce-back`.
