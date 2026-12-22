<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#piece-1@1f6fb99 -->
## Summary
Add a self-contained `shows/tech-daily/safemode/` package that reads the Ars Technica, TechCrunch and Hacker News feeds from the last 48 hours, filters and groups their items into eight story choices, writes a topics issue body with machine-readable data, and turns that body or a `/pick` comment into one selected topic. The package carries its own pinned requirements and an LLM client using `SAFE_MODE_MODEL`, with feed and topic tests that need no network or secrets.

## Behaviour
1. Given fake feeds with one item 47 hours old and one item 49 hours old relative to `now`, when `feeds.read(fetch=..., now=...)` returns, then only the 47-hour item is present.
2. Given one Ars item, one TechCrunch item and one Hacker News item, when `feeds.read` returns, then their keys are `ars:<last part of the link>`, `tc:<id>`, and `hn:<objectID>`, and each returned dict has the fields `key`, `source`, `section`, `title`, `date`, `url`, `text`, `points`, `comments`.
3. Given an Ars item whose encoded paragraphs end with “Read full article” and “Comments”, when `feeds.read` returns, then its `text` contains the opening paragraphs and neither closing line.
4. Given a TechCrunch item and a Hacker News item, when `feeds.read` returns, then the TechCrunch `text` is its one-sentence description and the Hacker News `text` is `["<points> points and <comments> comments on Hacker News"]`.
5. Given `fetch` raises for one of the three feeds and returns items for the other two, when `find` runs, then a warning is printed and the other feeds still contribute items.
6. Given `fetch` raises for all three feeds, when `find --out-dir out` runs, then warnings are printed and the topics issue body is written with an empty topic list.
7. Given Ars items whose first category is Culture, Health or Cars, when `feeds.read` returns, then those items are absent, while an Ars item whose first category is AI is present.
8. Given an item whose title or text contains a whole-word `UNSAFE` term, when `feeds.read` returns, then that item is absent; given “Kill switch”, “dead link”, “killer app” or “Dead by Daylight”, then the item is present.
9. Given an earlier `<!-- safe-mode-story <date> <ai|other> <key> … -->` marker contains key `K`, when `find` prepares items for grouping, then the item with key `K` is not included in any story.
10. Given fake Ars, TechCrunch and Hacker News feeds and a fake model, when `python -m safemode find --out-dir out` runs, then it writes the topics issue body to `out/topics.md`.
11. Given a fake model returns eight valid stories, when `topics.suggest(items)` returns, then each story has `items`, `title`, `why`, `angle`, `hook` and `joke`, and no more than eight stories are returned.
12. Given a model story with item numbers `[1, 1, 99]` where only item 1 exists, when `topics.suggest` returns, then that story contains only item `[1]`; if dropping leaves no valid items, then the story is absent.
13. Given two model stories list the same valid item number, when `topics.suggest` returns, then that item number appears in at most one returned story.
14. Given a model story whose title plus the text of its assigned items contains 89 words, when `topics.suggest` returns, then the story is absent; given 90 or more words, then the story is present.
15. Given a model story has no title and its first assigned item has title “A title”, when `topics.suggest` returns, then the returned story title is “A title”.
16. Given `llm.available()` is false and there are Ars items with 89 and 90+ words of title and text, when `topics.suggest(items)` returns, then each 90+ word Ars item becomes one story, ordered newest first.
17. Given the newest `safe-mode-story` marker has `ai` as its second field and at least one returned story is not about AI, when topics are ordered, then the first non-AI story moves to the top and the remaining stories keep their relative order; if no story is non-AI, then the order is unchanged.
18. Given topics containing feed item text, when `topics.markdown(day, topics)` returns, then the body ends with valid JSON inside `<!-- safe-mode-topics <date> … -->`, that JSON contains the topics’ titles and their items’ addresses and keys, and no feed item’s `text` appears.
19. Given a body file produced by `markdown`, when `python -m safemode pick --body-file F --pick 2 --out topic.json` runs, then `topic.json` contains the chosen topic and an `episode` equal to `<date>-<slug>`, with no feed item text.
20. Given the same body file, when `python -m safemode pick --body-file F --comment "/pick 2 a note" --out topic.json` runs, then it chooses topic 2, accepts the note, and writes the same `<date>-<slug>` form for `episode`.
21. Given the package entry point, when `python -m safemode --help` runs, then it lists exactly the `find` and `pick` subcommands.
22. Given `shows/tech-daily/tests/test_safe_mode_feeds.py` and `shows/tech-daily/tests/test_safe_mode_topics.py`, when pytest runs with no network and no secrets, then the feed and topic rules pass using a fake `fetch` or a replaced `llm.chat_json`.
23. Given the repository, when `ruff check shows` runs, then it exits successfully.
24. Given the existing test suite, when it runs, then the existing tests still pass.

## Interfaces
`shows/tech-daily/safemode/feeds.py`
```python
def read(fetch=get, now=None) -> list[dict]
```
Returns feed item dicts with the fields `key`, `source`, `section`, `title`, `date`, `url`, `text`, `points`, `comments`; `text` is `list[str]`.

`shows/tech-daily/safemode/topics.py`
```python
def suggest(items: list[dict]) -> list[dict]
def markdown(day: dt.date, topics: list[dict]) -> str
def slug(text: str) -> str
```
`suggest` returns story dicts with the fields `items` (`list[int]`), `title`, `why`, `angle`, `hook`, `joke`.

`shows/tech-daily/safemode/llm.py`
```python
DEFAULT_MODEL = "deepseek-v4.1-flash:cloud"

class LlmError(RuntimeError)
def available() -> bool
def chat_json(prompt: str, timeout: int = 300) -> dict
```
Uses `OLLAMA_API_KEY`, `OLLAMA_HOST`, and `SAFE_MODE_MODEL` instead of the sports show’s model variable.

`shows/tech-daily/safemode/__main__.py`
```python
def main(argv: list[str] | None = None) -> int
```
Subcommands: `find --out-dir DIR` and `pick --body-file FILE (--pick N | --comment TEXT) --out FILE`.

`shows/tech-daily/requirements.in` adds `pillow`, `reportlab`, `numpy`, `scipy`, `soundfile`, `kokoro-onnx`, `markdown`.

`shows/tech-daily/requirements.txt` pins those packages and their required transitive packages to the same versions as `shows/sports-daily/requirements.txt`.

## Out of scope
- Any later Safe Mode piece: writing the script, voicing it, designing the look, rendering a PDF or video, or publishing anything.
- Any change to `shows/sports-daily`, `bounce-back.yml`, or `vdlc-book.yml`.
- Opening article pages or using any source other than the three named feeds.
- Other languages, posting to video sites, real people’s voices or faces, and committing `.mp4` or `.wav` files.
- A broader editorial or legal review beyond the specified `UNSAFE` whole-word filter.

## Open questions
- The approved design names `find --out-dir out` but not the output file name; assumption: `find` writes `out/topics.md`, matching the sports show’s topic file.
- The approved design names earlier `safe-mode-story` markers but not where `find` reads them from; assumption: `find` reads `out/done.txt` when that file exists, and treats its absence as no done markers.
- The exact `UNSAFE` term list is not present in the supplied facts; assumption: `UNSAFE` is a whole-word pattern covering only the named categories (party politics, crime, deaths, war, minors), with the approved examples remaining safe.
- The design does not define how to decide a story is “about AI”; assumption: a story is about AI when any assigned item has `section == "AI"`.
- The design does not say what address to use for a Hacker News text post whose `url` is missing; assumption: keep the item without an article URL and do not synthesise one.
- The exact `topic.json` schema beyond “the chosen topic and an `episode`” is not shown; assumption: the selected story object returned by `suggest` plus `episode`, with no feed item `text`.
