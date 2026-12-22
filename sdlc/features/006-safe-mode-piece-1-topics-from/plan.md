<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#piece-1@0f034fc -->
## Approach
Create a new self-contained `shows/tech-daily/safemode/` package that copies only the LLM client shape from the sports show, reads the three named feeds, filters and groups items, writes `out/topics.md`, and turns a body or `/pick` comment into `topic.json`; add the feed, topic and CLI tests that prove every rule without network or secrets, and leave all sports-show and workflow files untouched.

## Coverage
| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `PYTHONPATH=shows/tech-daily python -m safemode find --out-dir out` writes a topics issue body from the three feeds for the last 48 hours; one failing feed prints a warning and the others continue; Culture, Health, Cars and any item whose title or text matches the specified whole-word unsafe terms are left out. | 1–8, 10 | Phase 3 |
| The body ends with the `<!-- safe-mode-topics <date> … -->` JSON containing titles, addresses and keys but never the articles’ text. | 18 | Phase 2 |
| The stories are the model’s eight best choices with `items`, `title`, `why`, `angle`, `hook` and `joke`; unknown and repeated item numbers are dropped, an item belongs to one story only, stories with fewer than 90 words of title and text are dropped, a missing title becomes the first item’s title, and without the model each Ars item of 90 words becomes a newest-first story. | 11–16 | Phase 2 |
| Before grouping, items whose keys appear in an earlier `<!-- safe-mode-story … -->` marker are left out; if the newest marker says `ai`, the first story that is not about AI moves to the top. | 9, 17 | Phases 2–3 |
| `pick --body-file F --pick N` and `pick --body-file F --comment "/pick 2 a note" --out topic.json` both produce the chosen topic and an `episode` of `<date>-<slug>`; `safemode/__main__.py` exposes one subcommand per tool. | 19–21 | Phase 3 |
| `test_safe_mode_feeds.py` and `test_safe_mode_topics.py` cover the feed and topic rules with fake `fetch` or replaced `llm.chat_json`, no network or secrets, and `ruff check shows` stays clean. | 22–23 | Phases 1–3 |
| The existing tests still pass. | 24 | Phase 3 |

## Phase 1: Feed reader and LLM client
<!-- phase: 1 -->
<!-- targets: shows/tech-daily/requirements.in, shows/tech-daily/requirements.txt, shows/tech-daily/safemode/__init__.py, shows/tech-daily/safemode/llm.py, shows/tech-daily/safemode/feeds.py, shows/tech-daily/tests/test_safe_mode_feeds.py -->
<!-- frozen: shows/sports-daily/**, .github/workflows/bounce-back.yml, .github/workflows/vdlc-book.yml -->

**Goal:** A test can call `feeds.read(fetch=..., now=...)` and get only recent, safe feed items with the exact requested keys and fields.

**Changes:**
- `shows/tech-daily/requirements.in`: add exactly `pillow`, `reportlab`, `numpy`, `scipy`, `soundfile`, `kokoro-onnx`, `markdown`, one per line.
- `shows/tech-daily/requirements.txt`: pin the relevant packages from `shows/sports-daily/requirements.txt` to the same versions: `attrs==26.1.0`, `cffi==2.1.1`, `charset-normalizer==3.5.3`, `cloudpickle==3.1.3`, `dlinfo==2.0.0`, `espeakng-loader==0.2.4`, `flatbuffers==26.12.11`, `joblib==1.6.0`, `kokoro-onnx==0.6.1`, `markdown==3.11.4`, `numpy==2.5.5`, `onnxruntime==1.32.0`, `packaging==26.4`, `phonemizer==3.6.0`, `pillow==13.0.0`, `protobuf==7.37.1`, `pycparser==3.12`, `reportlab==5.1.3`, `scipy==1.18.1`, `soundfile==0.14.0`, `typing-extensions==4.16.0`. Do not add `misaki` or its Chinese-only transitive packages.
- `shows/tech-daily/safemode/__init__.py`: module docstring only: `"""Safe Mode tech topics package."""`.
- `shows/tech-daily/safemode/llm.py`: copy the sports client shape with `json`, `os`, `urllib.request`; `DEFAULT_MODEL = "deepseek-v4.1-flash:cloud"`; `class LlmError(RuntimeError)`; `def available() -> bool` returning `bool(os.environ.get("OLLAMA_API_KEY"))`; `def chat_json(prompt: str, timeout: int = 300) -> dict` using `OLLAMA_API_KEY`, `OLLAMA_HOST` default `https://ollama.com`, and `SAFE_MODE_MODEL` default `DEFAULT_MODEL`; POST to `{host}/api/chat` with `{"model": model, "messages": [{"role": "user", "content": prompt}], "stream": false, "format": "json"}`, retry once on unreadable JSON, and raise `LlmError` if the key is absent or both JSON reads fail.
- `shows/tech-daily/safemode/feeds.py`: define `ARS_URL = "https://feeds.arstechnica.com/arstechnica/index"`, `TC_URL = "https://techcrunch.com/feed/"`, `HN_URL = "https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=30"`, `HOURS = 48`, `SECTION_DROP = {"culture", "health", "cars"}`.
- `shows/tech-daily/safemode/feeds.py`: define `UNSAFE_TERMS = ("election", "elections", "electoral", "ballot", "ballots", "poll", "polls", "senate", "congress", "parliament", "president", "prime minister", "democrat", "democrats", "republican", "republicans", "politician", "politicians", "crime", "criminal", "criminals", "arrest", "arrested", "arrests", "police", "court", "trial", "prison", "jailed", "jail", "death", "deaths", "died", "dies", "dying", "fatal", "fatality", "fatalities", "murder", "murders", "suicide", "suicides", "war", "wars", "warfare", "invasion", "invaded", "missile", "missiles", "bomb", "bombs", "bombing", "bombings", "airstrike", "airstrikes", "child", "children", "minor", "minors", "teen", "teens", "teenager", "teenagers")` and `UNSAFE = re.compile(r"\b(?:" + "|".join(UNSAFE_TERMS) + r")\b", re.IGNORECASE)`.
- `shows/tech-daily/safemode/feeds.py`: define `def get(url: str) -> bytes` using `urllib.request.Request(url, headers={"User-Agent": "safe-mode-topics/1.0"})`, `urllib.request.urlopen(request, timeout=30)`, and `response.read()`.
- `shows/tech-daily/safemode/feeds.py`: define `def read(fetch=get, now=None) -> list[dict]`. Inside, set `now = now or dt.datetime.now(dt.timezone.utc)`, normalise naive `now` to UTC, set `cutoff = now - dt.timedelta(hours=48)`, and try each feed separately. On any `Exception` from `fetch` or its parser, print `warning: could not read <source>: <error>` to `sys.stderr` and continue. Return `[]` when all feeds fail.
- `shows/tech-daily/safemode/feeds.py`: each returned item is exactly `{"key": str, "source": str, "section": str, "title": str, "date": str, "url": str, "text": list[str], "points": int, "comments": int}`. `date` is ISO 8601 UTC text. `points` and `comments` are `0` for Ars and TechCrunch. Keys are `ars:<last path segment of link>`, `tc:<p query value from guid, else last link segment>`, `hn:<objectID>`. Sources are `Ars Technica`, `TechCrunch`, `Hacker News`.
- `shows/tech-daily/safemode/feeds.py`: parse Ars RSS with `xml.etree.ElementTree`, taking the first `<category>` as `section` and the `content` namespace encoded field as HTML paragraphs. Use an `html.parser.HTMLParser` subclass to collect `<p>` text, skip exact paragraphs `Read full article` and `Comments`, and fall back to the whole stripped encoded text if no `<p>` is found. Parse TechCrunch as the same RSS, using its one-sentence `<description>` as a single `text` entry. Parse Hacker News JSON `hits`, using `title`, `url` or `""` when absent, `points`, `num_comments`, and `created_at`, with `text = [f"{points} points and {comments} comments on Hacker News"]`.
- `shows/tech-daily/safemode/feeds.py`: drop items older than `cutoff`; drop items whose lower-cased `section` is in `SECTION_DROP`; drop items whose title or joined `text` matches `UNSAFE`; keep `Kill switch`, `dead link`, `killer app`, and `Dead by Daylight`.
- `shows/tech-daily/tests/test_safe_mode_feeds.py`: add `shows/tech-daily` to `sys.path` with `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))`, use `# noqa: E402` on the following `safemode` imports, and define a `FakeFetch` callable mapping URLs to fake XML/JSON payloads and a `fail` set that raises `OSError`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_feeds.py`, test `test_read_keeps_only_last_48_hours`: proves spec 1. Build fake Ars RSS with one item 47 hours before a fixed aware `now` and one 49 hours before; call `feeds.read(fetch=fake, now=now)`; assert only the 47-hour title is returned.
- [ ] `shows/tech-daily/tests/test_safe_mode_feeds.py`, test `test_keys_and_fields_for_three_sources`: proves spec 2. Provide one Ars item, one TechCrunch item and one Hacker News hit; assert keys `ars:<last segment>`, `tc:<id>`, `hn:<objectID>` and assert each dict contains exactly the required field names with `text` as `list[str]`.
- [ ] `shows/tech-daily/tests/test_safe_mode_feeds.py`, test `test_ars_text_drops_closing_lines`: proves spec 3. Give Ars encoded HTML with `<p>Opening one.</p><p>Read full article</p><p>Comments</p>`; assert `Opening one.` is in `text` and neither closing line is.
- [ ] `shows/tech-daily/tests/test_safe_mode_feeds.py`, test `test_techcrunch_and_hacker_news_text`: proves spec 4. Assert TechCrunch `text == ["One sentence."]` and Hacker News `text == ["12 points and 3 comments on Hacker News"]`.
- [ ] `shows/tech-daily/tests/test_safe_mode_feeds.py`, test `test_feed_failure_warns_and_continues`: proves reader-level spec 5. Make `FakeFetch` raise for the TechCrunch URL only, call `feeds.read` with `capsys`, assert a warning containing `TechCrunch`, and assert Ars and Hacker News items are still present.
- [ ] `shows/tech-daily/tests/test_safe_mode_feeds.py`, test `test_all_feeds_failure_returns_empty`: proves reader-level spec 6. Make all three URLs raise, call `feeds.read` with `capsys`, assert `[]` and three warning lines.
- [ ] `shows/tech-daily/tests/test_safe_mode_feeds.py`, test `test_ars_section_filter`: proves spec 7. Feed Ars items whose first category is `Culture`, `Health`, `Cars` and `AI`; assert only the `AI` item survives.
- [ ] `shows/tech-daily/tests/test_safe_mode_feeds.py`, test `test_unsafe_whole_words_and_approved_examples`: proves spec 8. Use `election` as an unsafe whole word and `electioneering` as a safe non-match; assert `Kill switch`, `dead link`, `killer app`, and `Dead by Daylight` survive.
- [ ] `ruff check shows` exits successfully.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_feeds.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Topics, fallback, markers and issue body
<!-- phase: 2 -->
<!-- targets: shows/tech-daily/safemode/topics.py, shows/tech-daily/tests/test_safe_mode_topics.py -->
<!-- frozen: shows/sports-daily/**, .github/workflows/bounce-back.yml, .github/workflows/vdlc-book.yml, shows/tech-daily/requirements.in, shows/tech-daily/requirements.txt, shows/tech-daily/safemode/__init__.py, shows/tech-daily/safemode/llm.py, shows/tech-daily/safemode/feeds.py, shows/tech-daily/tests/test_safe_mode_feeds.py -->

**Goal:** `topics.suggest`, `topics.markdown` and marker helpers prove the grouping, fallback, ordering and no-article-text rules with a replaced model.

**Changes:**
- `shows/tech-daily/safemode/topics.py`: import `datetime as dt`, `json`, `re`, and `from . import llm`; define `MIN_WORDS = 90`, `MAX_STORIES = 8`.
- `shows/tech-daily/safemode/topics.py`: define `def suggest(items: list[dict]) -> list[dict]`. Returned story dicts are `{"items": list[int], "title": str, "why": str, "angle": str, "hook": str, "joke": str, "sources": list[dict]}`. `sources` records contain only `key`, `source`, `section`, `title`, `date`, `url`, `points`, `comments` and never `text`.
- `shows/tech-daily/safemode/topics.py`: number input items 1-based in the order passed. Build a prompt containing JSON items with `n`, `source`, `section`, `title`, joined `text`, and `url`, and ask for `{"stories":[{"items":[...],"title":"...","why":"...","angle":"...","hook":"...","joke":"..."}]}` with at most eight stories and item numbers 1–6 about the same story. Call `llm.chat_json(prompt)` only when `llm.available()` is true; catch any exception and fall back.
- `shows/tech-daily/safemode/topics.py`: clean model stories in order. For each raw story, convert each `items` value with `int`, keep only numbers in `1..len(items)`, drop duplicates inside that story and numbers already used by an accepted story, and skip the story if no numbers remain. Mark numbers used only when the story is accepted. Fill an empty title with the first assigned item’s title. Drop when `len((title + " " + " ".join(all assigned item text)).split()) < 90`. Stop after eight accepted model stories.
- `shows/tech-daily/safemode/topics.py`: fallback when `llm.available()` is false or `chat_json` fails. For every item with `source == "Ars Technica"` and at least 90 words of title plus text, create one story with `items == [1-based input index]`, `title == item title`, empty `why`/`angle`/`hook`/`joke`, and one source record. Sort fallback stories by `date` descending; do not cap this fallback path.
- `shows/tech-daily/safemode/topics.py`: define `def done_keys(text: str) -> set[str]` and `def newest_kind(text: str) -> str | None` by matching `<!--\s*safe-mode-story\s+(\d{4}-\d{2}-\d{2})\s+(ai|other)\s+([^>]*?)\s*-->` case-insensitively. `done_keys` unions all whitespace-split keys. `newest_kind` returns the `ai|other` field of the marker with the greatest date, breaking ties by last occurrence.
- `shows/tech-daily/safemode/topics.py`: define `def order_for_marker(topics: list[dict], newest: str | None) -> list[dict]`. If `newest != "ai"`, return a copy unchanged. Otherwise treat a story as about AI when any `sources` entry has `section.lower() == "ai"`; move the first non-AI story to index 0 and keep all other relative order. If all stories are AI, return unchanged.
- `shows/tech-daily/safemode/topics.py`: define `def slug(text: str) -> str` as lower-case ASCII/non-alphanumeric replacement with `-`, collapse runs, strip `-`, cap at 60 characters, and fall back to `"topic"`.
- `shows/tech-daily/safemode/topics.py`: define `def markdown(day: dt.date, topics: list[dict]) -> str`. Render a short Markdown list using only story `title`, `why`, `angle`, `hook`, `joke` and source metadata, then end the returned text with exactly one final line `<!-- safe-mode-topics <date> <json> -->`. The JSON is `{"date": day.isoformat(), "topics": [...]}` where each public topic has `items`, `title`, `why`, `angle`, `hook`, `joke`, and `sources`; each source has `key`, `source`, `section`, `title`, `date`, `url`, `points`, `comments`. Use `json.dumps(..., ensure_ascii=False, separators=(",", ":"))`. Never copy any source `text` into the body or JSON.
- `shows/tech-daily/safemode/topics.py`: define `def read_topics(body: str) -> tuple[dt.date, list[dict]]`. Find the last `<!-- safe-mode-topics <date> <json> -->` marker, parse the date with `dt.date.fromisoformat`, parse the JSON object, require a `topics` list, and raise `ValueError` if missing or invalid.
- `shows/tech-daily/safemode/topics.py`: define `def parse_pick(comment: str) -> tuple[int, str]` using `^\s*/pick\s+(\d+)(?:\s+(.*))?$`; return the 1-based number and stripped note, and raise `ValueError` on no match.
- `shows/tech-daily/tests/test_safe_mode_topics.py`: add `shows/tech-daily` to `sys.path` the same way, use `# noqa: E402`, and create an `item(...)` helper returning the full feed item dict with a controllable ISO `date`, `section`, `source`, `title`, and `text` list. Use `monkeypatch.setattr(llm, "available", lambda: True)` and `monkeypatch.setattr(llm, "chat_json", fake)` for model tests.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_topics.py`, test `test_suggest_returns_eight_stories_with_fields`: proves spec 11. Fake model returns eight valid stories; assert length 8 and every story has `items`, `title`, `why`, `angle`, `hook`, `joke`.
- [ ] `shows/tech-daily/tests/test_safe_mode_topics.py`, test `test_suggest_drops_unknown_and_repeated_numbers`: proves spec 12. Fake one story with `items == [1, 1, 99]` and one existing item; assert returned `items == [1]`; fake another story with only `[99]` and assert it is absent.
- [ ] `shows/tech-daily/tests/test_safe_mode_topics.py`, test `test_suggest_keeps_item_in_one_story`: proves spec 13. Fake two stories both using item `1`; assert item `1` appears in at most one returned story.
- [ ] `shows/tech-daily/tests/test_safe_mode_topics.py`, test `test_suggest_drops_short_stories_and_keeps_90_words`: proves spec 14. Fake one story whose title plus assigned text is 89 words and one that is 90 words; assert only the 90-word story is returned.
- [ ] `shows/tech-daily/tests/test_safe_mode_topics.py`, test `test_suggest_fills_missing_title_from_first_item`: proves spec 15. Fake a story with empty title assigned to item whose title is `A title`; assert returned title is `A title`.
- [ ] `shows/tech-daily/tests/test_safe_mode_topics.py`, test `test_suggest_fallback_uses_ars_items_newest_first`: proves spec 16. Disable `llm.available`; provide Ars items with 89 and 90+ words and different dates; assert only the 90+ item becomes a story and multiple qualifying items are newest-first.
- [ ] `shows/tech-daily/tests/test_safe_mode_topics.py`, test `test_done_keys_and_ai_first`: proves specs 9 and 17. Give marker text containing key `K`; assert `done_keys` contains `K`; give stories whose sources are AI and non-AI and `newest_kind == "ai"`; assert the first non-AI story moves to index 0 while the rest keep relative order, and assert an all-AI list is unchanged.
- [ ] `shows/tech-daily/tests/test_safe_mode_topics.py`, test `test_markdown_ends_with_json_without_text`: proves spec 18. Build a topic whose source has `text == ["SECRET_ARTICLE_TEXT"]`; call `markdown(day, topics)`; assert the last line starts `<!-- safe-mode-topics 2026-12-22 `, parse its JSON, assert story title and source `url`/`key`, assert `SECRET_ARTICLE_TEXT` is not in the body, and recursively assert no `text` key exists in the JSON.
- [ ] `shows/tech-daily/tests/test_safe_mode_topics.py`, test `test_read_topics_and_parse_pick`: proves helper round-tripping for phase 3. Render markdown, read it back to the same date and topics; parse `/pick 2 a note` to `(2, "a note")` and reject `/wrong`.
- [ ] `ruff check shows` exits successfully.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_topics.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: CLI `find` and `pick`
<!-- phase: 3 -->
<!-- targets: shows/tech-daily/safemode/__main__.py, shows/tech-daily/tests/test_safe_mode_cli.py -->
<!-- frozen: shows/sports-daily/**, .github/workflows/bounce-back.yml, .github/workflows/vdlc-book.yml, shows/tech-daily/requirements.in, shows/tech-daily/requirements.txt, shows/tech-daily/safemode/__init__.py, shows/tech-daily/safemode/llm.py, shows/tech-daily/safemode/feeds.py, shows/tech-daily/safemode/topics.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_topics.py -->

**Goal:** `python -m safemode find` writes `out/topics.md`, `python -m safemode pick` writes the selected topic and `episode`, and `--help` lists exactly `find` and `pick`.

**Changes:**
- `shows/tech-daily/safemode/__main__.py`: use relative imports `from . import feeds, topics`; import `argparse`, `datetime as dt`, `json`, `sys`, and `pathlib.Path`.
- `shows/tech-daily/safemode/__main__.py`: define `def main(argv: list[str] | None = None) -> int`. Build `argparse.ArgumentParser(prog="safemode")` with required subparsers named `find` and `pick`. `find` takes `--out-dir` defaulting to `"out"`. `pick` takes required `--body-file`, a required mutually exclusive `--pick` (type `int`) or `--comment` (str), and required `--out`.
- `shows/tech-daily/safemode/__main__.py`: implement `_find(out_dir: Path) -> int`. Create `out_dir` with `mkdir(parents=True, exist_ok=True)`. Read `out_dir / "done.txt"` if it exists, else use empty text. Parse `done = topics.done_keys(text)` and `newest = topics.newest_kind(text)`. Call `items = feeds.read(fetch=feeds.get)` so tests can monkeypatch `feeds.get`. Filter `[item for item in items if item["key"] not in done]`. Call `stories = topics.suggest(items)`, then `stories = topics.order_for_marker(stories, newest)`. Set `day = dt.datetime.now(dt.timezone.utc).date()`. Write `topics.markdown(day, stories)` to `out_dir / "topics.md"` and return `0`.
- `shows/tech-daily/safemode/__main__.py`: implement `_pick(body_file: Path, number: int | None, comment: str | None, out: Path) -> int`. Read `body_file` as UTF-8; call `date, stories = topics.read_topics(body)`. If `comment` is not None, call `number, note = topics.parse_pick(comment)`; otherwise `note = ""`. If `number` is not an int or `1 <= number <= len(stories)` is false, print `error: pick must be between 1 and <len>` to `sys.stderr` and return `2`. Build `chosen = _without_text(stories[number - 1])` recursively dropping every key named `text`. Set `episode = f"{date.isoformat()}-{topics.slug(str(chosen.get('title', '')))}"`. Build `payload = {"episode": episode, "topic": chosen}` and add `"note": note` only when `note` is non-empty. Write `json.dumps(payload, ensure_ascii=False, indent=2) + "\n"` to `out` and return `0`.
- `shows/tech-daily/safemode/__main__.py`: define `_without_text(value)` to recurse through dicts/lists and drop keys named `text`; return the cleaned value.
- `shows/tech-daily/safemode/__main__.py`: catch `ValueError` from body/comment parsing in `main`, print `error: <message>` to `sys.stderr`, and return `2`. End with `if __name__ == "__main__": raise SystemExit(main())`.
- `shows/tech-daily/tests/test_safe_mode_cli.py`: add `shows/tech-daily` to `sys.path` with `# noqa: E402`, import `main` and `safemode.llm`, `safemode.feeds`, `safemode.topics`, and use `tmp_path` for all outputs.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_cli.py`, test `test_find_writes_topics_with_fake_feeds_and_model`: proves spec 10 and the find command part of intent 1. Monkeypatch `feeds.get` to return fake Ars/TechCrunch/Hacker News payloads with recent dates; monkeypatch `llm.available` to true and `llm.chat_json` to one story with a 90-word title and item `[1]`; call `main(["find", "--out-dir", str(tmp_path)])`; assert `(tmp_path / "topics.md").read_text()` ends with a `safe-mode-topics` marker.
- [ ] `shows/tech-daily/tests/test_safe_mode_cli.py`, test `test_find_one_feed_failure_warns_and_continues`: proves spec 5 through `find`. Make `feeds.get` raise only for the TechCrunch URL, disable the model with `llm.available = lambda: False`, provide one qualifying Ars item, call `main([...])` with `capsys`, assert a warning containing `TechCrunch` and assert `topics.md` was still written.
- [ ] `shows/tech-daily/tests/test_safe_mode_cli.py`, test `test_find_all_feeds_fail_writes_empty_topics`: proves spec 6 through `find`. Make all three URLs raise, call `main(["find", ...])` with `capsys`, assert three warnings and assert the marker JSON contains `"topics":[]`.
- [ ] `shows/tech-daily/tests/test_safe_mode_cli.py`, test `test_find_drops_done_keys_and_ai_first`: proves specs 9 and 17 through `find`. Write `tmp_path/done.txt` with `<!-- safe-mode-story 2026-12-22 ai ars:done -->`; fake feeds include `ars:done`; fake model returns an AI story first and a non-AI story second with enough words; call `main`; assert the done key is absent and the first JSON topic is the non-AI story.
- [ ] `shows/tech-daily/tests/test_safe_mode_cli.py`, test `test_pick_by_number`: proves spec 19. Build a two-story body with `topics.markdown`, write it to `tmp_path/body.md`, call `main(["pick", "--body-file", ..., "--pick", "2", "--out", str(tmp_path / "topic.json")])`; assert `topic` is story 2, `episode == "<date>-<slug>"`, and no `text` key remains.
- [ ] `shows/tech-daily/tests/test_safe_mode_cli.py`, test `test_pick_by_comment`: proves spec 20. Use the same body, call `main(["pick", "--body-file", ..., "--comment", "/pick 2 a note", "--out", ...])`; assert topic 2, `note == "a note"`, and the same `<date>-<slug>` episode form.
- [ ] `shows/tech-daily/tests/test_safe_mode_cli.py`, test `test_help_lists_exactly_find_and_pick`: proves spec 21. Run `subprocess.run([sys.executable, "-m", "safemode", "--help"], cwd=repo_root, env={**os.environ, "PYTHONPATH": str(repo_root / "shows/tech-daily")}, text=True, capture_output=True)`; assert return code 0 and `"{find,pick}"` appears in stdout.
- [ ] `ruff check shows` exits successfully.
- [ ] Existing tests still pass, proven by the sports test command below.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_cli.py -v
python -m pytest shows/sports-daily/tests/test_flow.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- RSS/HTML parsing can drop paragraphs or mis-handle namespaces; Phase 1 `test_ars_text_drops_closing_lines` and `test_keys_and_fields_for_three_sources` catch this.
- The unsafe-term tuple may over-filter or under-filter; Phase 1 `test_unsafe_whole_words_and_approved_examples` catches the stated examples and whole-word boundary.
- Model output can contain invalid numbers, duplicates or too-short stories; Phase 2 `test_suggest_drops_unknown_and_repeated_numbers`, `test_suggest_keeps_item_in_one_story` and `test_suggest_drops_short_stories_and_keeps_90_words` catch this.
- The done-marker and AI-first ordering can be applied in the wrong place; Phase 2 `test_done_keys_and_ai_first` and Phase 3 `test_find_drops_done_keys_and_ai_first` catch this.
- `find` may accidentally call `feeds.read()` without the replaceable `feeds.get`; Phase 3 `test_find_one_feed_failure_warns_and_continues` catches this.
- `markdown` may leak article text through a source record; Phase 2 `test_markdown_ends_with_json_without_text` catches this.
- `pick` may preserve a `text` key from a hand-edited body; Phase 3 `test_pick_by_number` checks recursive removal.
- Requirements pins could drift from the sports show; Phase 1 copies the exact sports versions, and `ruff check shows` verifies no import/style breakage.

## Open questions
- The exact `UNSAFE` term list is not supplied. Assumption: the tuple in Phase 1 covers the named categories and keeps the approved exceptions; any later editorial change should edit only that tuple.
- The approved design does not name the output file for `find`. Assumption: `find --out-dir out` writes `out/topics.md`.
- The approved design does not say where earlier `safe-mode-story` markers are read from. Assumption: `find` reads `out/done.txt` when present; absence means no done keys and no newest kind.
- “Addresses” in the issue-body JSON is implemented as the feed item’s `url` field. A Hacker News text post with no `url` keeps `url == ""` and no URL is synthesised.
- A story is treated as “about AI” when any assigned source has `section == "AI"`.
- `topic.json` shape is assumed to be `{"episode": "<date>-<slug>", "topic": {...}}` plus an optional `"note"` from a `/pick` comment, with every `text` key recursively removed.
- `requirements.txt` intentionally excludes `misaki` and Chinese-only transitive packages because `requirements.in` adds only the seven packages named by the spec.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/006-safe-mode-piece-1-topics-from/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/006-safe-mode-piece-1-topics-from`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

