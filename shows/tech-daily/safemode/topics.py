"""Turn the feeds' items into tonight's stories, write them as an issue, and read a pick back."""
from __future__ import annotations

import datetime as dt
import json
import re
import sys

from . import llm

MIN_WORDS = 90   # fewer words of facts than this don't fill a set
MAX_STORIES = 8
MAX_ITEMS = 6
PITCH = ("why", "angle", "hook", "joke")
SOURCE = ("key", "source", "section", "title", "date", "url", "points", "comments")   # what is kept of an item: never its text
DONE = re.compile(r"<!--\s*safe-mode-story\s+(\d{4}-\d{2}-\d{2})\s+(ai|other)\s+([^>]*?)\s*-->", re.I)
TOPICS = re.compile(r"<!-- safe-mode-topics (\d{4}-\d{2}-\d{2}) (.*) -->")

PROMPT = """You pick stories for "Safe Mode", a daily 2-3 minute cartoon stand-up comedy show about technology.
The comic is Norbert, an original character: an anxious, literal, over-formal IT man from an office basement who corrects
everyone and has a house rule for everything. The joke is mostly on him. The viewers are casual, all over the world, and
many know no tech. One story per episode. The goal is a short that makes people stop scrolling, laugh and comment.

Below are today's news items (JSON), each with its number "n". Items about the same news belong together in one story.
Choose the {stories} stories with the most comedy potential and buzz, best first. Prefer what a casual viewer gets in one line:
a price, a promise, an absurd number, a famous company embarrassed, a gadget nobody asked for, something they use every day.
At most three stories may be mainly about AI, when there are others. Leave out party politics, crime, deaths, war,
stories about minors, and anyone's private life.

Rules
- Each story needs at least one item with a few paragraphs of text: the comic can only use facts from its items.
- "items" holds 1 to {items} numbers, all about the same news. Never put an item in two stories.
- Use only what the items say; never add a number, a name or a claim. A Hacker News title is only what somebody posted.
- Jokes are about the situation, the numbers and Norbert, never mean about a person.

Answer JSON: {{"stories": [{{"items": [1, 5], "title": "<short punchy title>", "why": "<one sentence: why people care today>",
"angle": "<the comedy premise, one sentence>", "hook": "<on-screen hook, at most 7 words, sentence case>",
"joke": "<one sample joke Norbert could say>"}}]}}

Items:
{news}
"""


def _words(title: str, items: list[dict]) -> int:
    return len(" ".join([title, *(text for item in items for text in item["text"])]).split())


def _story(numbers: list[int], items: list[dict], title: str, pitch: dict) -> dict:
    return {"items": numbers, "title": title} | {key: _text(pitch.get(key)) for key in PITCH} | {
        "sources": [{key: items[n - 1][key] for key in SOURCE} for n in numbers]}


def _text(value: object) -> str:
    return " ".join(str(value).split()) if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""


def _numbers(value: object, most: int) -> list[int]:
    """The item numbers the model gave that exist, each once."""
    out = []
    for n in value if isinstance(value, list) else []:
        try:
            number = int(n)
        except (TypeError, ValueError):
            continue
        if 1 <= number <= most and number not in out:
            out.append(number)
    return out


def _chosen(answer: object, items: list[dict]) -> list[dict]:
    """The model's stories that hold up: known items, each in one story, with enough facts."""
    raw = answer.get("stories") if isinstance(answer, dict) else None
    out, used = [], set()
    for story in raw if isinstance(raw, list) else []:
        if not isinstance(story, dict):
            continue
        numbers = [n for n in _numbers(story.get("items"), len(items)) if n not in used][:MAX_ITEMS]
        if not numbers:
            continue
        mine = [items[n - 1] for n in numbers]
        title = _text(story.get("title")) or mine[0]["title"]
        if _words(title, mine) < MIN_WORDS:
            continue
        used.update(numbers)
        out.append(_story(numbers, items, title, story))
        if len(out) == MAX_STORIES:
            break
    return out


def suggest(items: list[dict]) -> list[dict]:
    """Tonight's stories, best first: the model's choice, or without it each Ars Technica item with enough text, newest first."""
    if items and llm.available():
        news = [{"n": n, "source": item["source"], "section": item["section"], "title": item["title"], "text": " ".join(item["text"]), "url": item["url"]}
                for n, item in enumerate(items, 1)]
        prompt = PROMPT.format(stories=MAX_STORIES, items=MAX_ITEMS, news=json.dumps(news, ensure_ascii=False, indent=0))
        try:
            stories = _chosen(llm.chat_json(prompt), items)
            if stories:
                return stories
            print("warning: the model chose no story with enough facts; listing the newest", file=sys.stderr)
        except Exception as error:
            print(f"warning: the model did not answer ({error}); listing the newest", file=sys.stderr)
    alone = [(item["date"], n) for n, item in enumerate(items, 1) if item["source"] == "Ars Technica" and _words(item["title"], [item]) >= MIN_WORDS]
    return [_story([n], items, items[n - 1]["title"], {}) for _, n in sorted(alone, key=lambda pair: pair[0], reverse=True)]


def done_keys(text: str) -> set[str]:
    """The items of every story already made."""
    return {key for _, _, keys in DONE.findall(text) for key in keys.split()}


def newest_kind(text: str) -> str | None:
    """"ai" or "other": what the last episode was about; None when there is none."""
    made = [(day, n, kind.lower()) for n, (day, kind, _) in enumerate(DONE.findall(text))]
    return max(made)[2] if made else None


def about_ai(story: dict) -> bool:
    return any(source["section"].lower() == "ai" for source in story["sources"])


def order_for_marker(topics: list[dict], newest: str | None) -> list[dict]:
    """After an episode about AI, the first story about something else moves to the top."""
    first = next((n for n, story in enumerate(topics) if not about_ai(story)), 0) if newest == "ai" else 0
    return topics[first:first + 1] + topics[:first] + topics[first + 1:]


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60].strip("-") or "topic"


def _public(story: dict) -> dict:
    return {key: story[key] for key in ("items", "title", *PITCH)} | {"sources": [{key: source[key] for key in SOURCE} for source in story["sources"]]}


def _link(source: dict) -> str:
    title = re.sub(r"([\[\]<>])", r"\\\1", source["title"])
    return f"{source['source']}: " + (f"[{title}](<{source['url']}>)" if source["url"].startswith(("https://", "http://")) else title)


def markdown(day: dt.date, topics: list[dict]) -> str:
    """The issue's text. Its last line holds the stories as data, without any article's text."""
    out = ["Tonight's stories for a **Safe Mode** stand-up episode, best first.", "",
           "**For another story, reply to this issue with `/pick <number>`**, and a note to steer the jokes if you like: `/pick 2 focus on the price`.", ""]
    if topics and not any(story[key] for story in topics for key in PITCH):
        out += ["*This list was made without the model: the newest stories with enough facts, and no jokes. Check that the secret `OLLAMA_API_KEY` works.*", ""]
    for n, story in enumerate(topics, 1):
        out += [f"### {n}. {story['title']}", ""]
        out += [f"- **{label}:** {story[key]}" for label, key in (("Why it's hot", "why"), ("Comedy angle", "angle"), ("Hook", "hook"), ("Sample joke", "joke")) if story[key]]
        out += [f"- **Sources:** {' · '.join(_link(source) for source in story['sources'])}", ""]
    if not topics:
        out += ["*No story tonight: the feeds had nothing with enough facts, or could not be read.*", ""]
    data = json.dumps({"date": day.isoformat(), "topics": [_public(story) for story in topics]}, ensure_ascii=False, separators=(",", ":"))
    return "\n".join([*out, f"<!-- safe-mode-topics {day.isoformat()} {data.replace('--', '-' + chr(92) + 'u002d')} -->"])   # "--" would end the comment


def read_topics(body: str) -> tuple[dt.date, list[dict]]:
    """The day and the stories from an issue's text."""
    found = TOPICS.findall(body)
    if not found:
        raise ValueError("this issue has no Safe Mode topics data")
    day, data = found[-1]
    answer = json.loads(data)   # its error is a ValueError too
    topics = answer.get("topics") if isinstance(answer, dict) else None
    if not isinstance(topics, list) or not all(isinstance(story, dict) for story in topics):
        raise ValueError("this issue's Safe Mode data is damaged: it has no list of stories")
    return dt.date.fromisoformat(day), topics


def parse_pick(comment: str) -> tuple[int, str]:
    """(number, note) from "/pick 2 focus on the price"."""
    found = re.match(r"\s*/pick\s+#?(\d+)(?:\s+(.*))?$", comment, re.S)
    if not found:
        raise ValueError("write /pick <number>, for example /pick 2")
    return int(found[1]), " ".join((found[2] or "").split())
