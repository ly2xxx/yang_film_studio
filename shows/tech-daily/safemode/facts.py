"""The facts of one episode: the picked story's items, read again from the feeds. Only `sections` proves anything."""
from __future__ import annotations

import datetime as dt
import sys

RULE = "Every number, name and claim in the script comes from the sections below."
STORY = ("title", "why", "angle", "hook", "joke")


def _day(value: object) -> str:
    return str(value)[:10] if value else ""


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def picked_keys(topic: dict) -> list[str]:
    """The keys of the story's items, each once, in the pick's order."""
    listed = topic.get("sources")
    keys = [source.get("key") for source in (listed if isinstance(listed, list) else []) if isinstance(source, dict)]
    return list(dict.fromkeys(key for key in keys if isinstance(key, str) and key))


def collect(topic: dict, items: list[dict]) -> dict:
    """One section per picked item, as the feeds have it now. An item that has left the feeds is reported and left out."""
    by_key = {item["key"]: item for item in items if isinstance(item, dict) and item.get("key")}
    story = {key: topic.get(key, "") for key in STORY} | ({"note": topic["note"]} if "note" in topic else {})   # the model wrote it: no proof
    sources, sections = [], []
    for key in picked_keys(topic):
        item = by_key.get(key)
        if item is None:
            print(f"missing item: {key}", file=sys.stderr)
            continue
        sources.append({"title": item["title"], "url": item["url"]})
        sections.append({"title": f"{item['source']}: {item['title']} ({_day(item.get('date'))})", "lines": list(item.get("text") or [])})
    return {"fetched": _now(), "rule": RULE, "story": story, "sources": sources, "sections": sections}


def words(facts: dict) -> int:
    """How much the feeds say about the story."""
    return sum(len(line.split()) for section in facts["sections"] for line in section["lines"])
