"""The news sites in sources.json: a person adds, pauses or changes one there, without touching code."""
from __future__ import annotations

import json
import re
from dataclasses import MISSING, dataclass, fields
from dataclasses import field as made
from pathlib import Path

from vdlc_shows.settings import SettingsError

TYPES, IDS = ("feed", "hacker-news"), ("link", "guid")
NAME = 24   # letters, so that it fits beside the banner


@dataclass(frozen=True)
class Site:
    name: str                             # on the banner and in the facts
    key: str                              # starts the key of each of its items; old episodes hold it, so it never changes. Two feeds of one website share it
    type: str                             # how the answer is read, one of TYPES
    url: str
    id: str = "link"                      # what tells its items apart: the last part of the link, or the number in the guid
    skip_sections: list[str] = made(default_factory=list)   # by an item's first category; capitals don't count, here and in skip_lines
    skip_lines: list[str] = made(default_factory=list)
    talk: bool = False                    # readers post there, so it proves nothing
    active: bool = True                   # a paused site isn't read, but the banners of its old episodes still work


FIELDS = {one.name: one for one in fields(Site)}
NEEDED = [name for name, one in FIELDS.items() if one.default is MISSING and one.default_factory is MISSING]


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _wrong(field: str, value: object) -> str:
    """What the value of a known field must be, or nothing when it is right."""
    if field == "name":
        return "" if _is_text(value) and len(value) <= NAME and ":" not in value else f"must be 1 to {NAME} letters without a colon"
    if field == "key":
        return "" if isinstance(value, str) and re.fullmatch(r"[a-z0-9]+", value) else "must be small letters and digits"
    if field == "url":
        return "" if isinstance(value, str) and re.fullmatch(r"https://[^\s/]+\S*", value) else "must be an address that starts with https://"
    if field in ("type", "id"):
        known = TYPES if field == "type" else IDS
        return "" if isinstance(value, str) and value in known else f"must be {' or '.join(known)}"
    if field in ("skip_sections", "skip_lines"):
        return "" if isinstance(value, list) and all(_is_text(one) for one in value) else "must be a list of texts"
    return "" if isinstance(value, bool) else "must be true or false"


def _one_website(one: dict, other: dict) -> bool:
    """Are they two feeds of one website, which tell their items apart in the same way?"""
    first, second = ((str(site.get("url")).lower().split("/")[2:3], site.get("type"), site.get("id", "link")) for site in (one, other))
    return first == second and one.get("url") != other.get("url")


def _problems(listed: list) -> list[str]:
    out, seen = [], {}
    for n, one in enumerate(listed, 1):
        if not isinstance(one, dict):
            out.append(f"Site #{n} is not an object with a name, a key, a type and a url")
            continue
        where = f"Site {one['name']}" if _is_text(one.get("name")) else f"Site #{n}"
        out += [f"{where} has unknown field {field}" for field in one if field not in FIELDS]
        out += [f"{where} is missing {name}" for name in NEEDED if name not in one]
        out += [f"{where} has a bad {field}: it {wrong}" for field, value in one.items() if field in FIELDS and (wrong := _wrong(field, value))]
        for field in ("name", "key"):
            if isinstance(value := one.get(field), str):
                before = seen.setdefault((field, value.lower()), [])
                if before and not (field == "key" and all(_one_website(one, other) for other in before)):
                    out.append(f"Site {field} {value} is repeated")
                before.append(one)
    if not any(isinstance(one, dict) and one.get("active", True) is True for one in listed):
        out.append("The file has no active site")
    return out


def load(path: Path) -> tuple[Site, ...]:
    """The sites in the file, in its order. A file with a mistake is refused, with every problem in it."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SettingsError([f"{path.name} is missing"]) from None
    except ValueError as error:   # UTF-8 too
        raise SettingsError([f"{path.name} is not JSON: {error}"]) from error
    if not isinstance(data, dict) or "sites" not in data:
        raise SettingsError([f"{path.name}: The file has no sites field"])
    if set(data) != {"sites"} or not isinstance(data["sites"], list):
        raise SettingsError([f"{path.name}: The sites field is not a list" if not isinstance(data["sites"], list) else f"{path.name}: The file holds more than its sites field"])
    if problems := _problems(data["sites"]):
        raise SettingsError([f"{path.name}: {problem}" for problem in problems])
    return tuple(Site(**site) for site in data["sites"])
