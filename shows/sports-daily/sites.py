"""The news sites in sources.json, and the leagues of ESPN: a person adds, pauses or changes one there, without touching code."""
from __future__ import annotations

import json
import re
from dataclasses import MISSING, dataclass, fields
from pathlib import Path

from vdlc_shows.settings import SettingsError


@dataclass(frozen=True)
class League:
    name: str                   # in the list and in the facts
    path: str                   # ESPN's name for it, sport/league; it starts the key of each of its stories
    american: bool = False      # few places, after everything else
    never_first: bool = False   # huge in some countries, unknown in others: worth a pick, wrong for the daily episode
    scores: bool = True         # it has matches of its own, and isn't only news about other leagues' matches
    table: bool = True          # its table is this season's


@dataclass(frozen=True)
class Espn:
    name: str
    key: str
    type: str               # how it is read, one of TYPES
    api: str                # the address before the scores, the news, the tables and the teams
    articles: str           # the address before an article's number
    leagues: tuple[League, ...]   # in the order that counts when an article is in two of them
    active: bool = True


@dataclass(frozen=True)
class Feed:
    name: str                             # the league of its stories in the list
    key: str                              # starts the key of each of its stories; old episodes hold it, so it never changes
    type: str
    url: str
    id: str = "link"                      # what tells its items apart: the last part of the link, or the number in the guid
    skip_sections: tuple[str, ...] = ()   # in small letters, like skip_lines
    skip_lines: tuple[str, ...] = ()
    american: bool = False
    active: bool = True                   # a paused site isn't read for new stories


Site = Espn | Feed
TYPES, IDS = {"espn": Espn, "feed": Feed}, ("link", "guid")   # what a site of each type holds


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value) and value == value.strip()


def _wrong(field: str, value: object) -> str:
    """What the value of a known field must be, or nothing when it is right."""
    if field == "name":
        return "" if _is_text(value) else "must be text that isn't empty"
    if field == "key":
        return "" if isinstance(value, str) and re.fullmatch(r"[a-z0-9]+", value) else "must be small letters and digits"
    if field == "path":
        return "" if isinstance(value, str) and re.fullmatch(r"[a-z0-9-]+/[a-z0-9.-]+", value) else "must be a sport and a league, such as soccer/eng.1"
    if field == "url":
        return "" if isinstance(value, str) and re.fullmatch(r"https://[^\s/]+\S*", value) else "must be an address that starts with https://"
    if field == "id":
        return "" if isinstance(value, str) and value in IDS else f"must be {' or '.join(IDS)}"
    if field in ("skip_sections", "skip_lines"):
        return "" if isinstance(value, list) and all(_is_text(one) for one in value) else "must be a list of texts"
    if field in ("api", "articles"):
        return "" if isinstance(value, str) and re.fullmatch(r"https://[^\s/]+(/[^\s/]+)*", value) else "must be an address that starts with https:// and has no / at its end"
    if field == "leagues":
        return "" if isinstance(value, list) and value else "must be a list with at least one league"
    return "" if isinstance(value, bool) else "must be true or false"


def _fields(where: str, one: dict, kind: type) -> list[str]:
    known = {field.name: field for field in fields(kind)}
    return ([f"{where} has unknown field {name}" for name in one if name not in known]
            + [f"{where} is missing {name}" for name, field in known.items() if field.default is MISSING and name not in one]
            + [f"{where} has a bad {name}: it {wrong}" for name, value in one.items() if name in known and name != "type" and (wrong := _wrong(name, value))])


def _twice(what: str, one: dict, names: tuple[str, ...], seen: set) -> list[str]:
    out = []
    for name in names:
        if isinstance(value := one.get(name), str):
            if (name, value.lower()) in seen:
                out.append(f"{what} {name} {value} is repeated")
            seen.add((name, value.lower()))
    return out


def _problems(listed: list) -> list[str]:
    out, seen, leagues = [], set(), set()
    for n, one in enumerate(listed, 1):
        if not isinstance(one, dict):
            out.append(f"Site #{n} is not an object with a name, a key and a type")
            continue
        where = f"Site {one['name']}" if _is_text(one.get("name")) else f"Site #{n}"
        if not isinstance(one.get("type"), str) or one["type"] not in TYPES:
            out += [f"{where} is missing {name}" for name in ("name", "key", "type") if name not in one]   # the type decides which others it needs
            out += [f"{where} has a bad type: it must be {' or '.join(TYPES)}"] if "type" in one else []
            continue
        out += _fields(where, one, TYPES[one["type"]]) + _twice("Site", one, ("name", "key"), seen)
        found: set = set()
        for number, league in enumerate(one["leagues"] if one["type"] == "espn" and isinstance(one.get("leagues"), list) else [], 1):
            spot = f"{where} league {league['name']}" if isinstance(league, dict) and _is_text(league.get("name")) else f"{where} league #{number}"
            if not isinstance(league, dict):
                out.append(f"{spot} is not an object with a name and a path")
                continue
            out += _fields(spot, league, League) + _twice(f"{where} league", league, ("name", "path"), found)
        leagues |= found
        if one["type"] == "feed":
            if one.get("key") == "espn":
                out.append(f"{where} has a bad key: espn belongs to ESPN")
            if ("name", str(one.get("name")).lower()) in leagues:
                out.append(f"{where} has the name of a league")
    espn = [one.get("active", True) is True for one in listed if isinstance(one, dict) and one.get("type") == "espn"]
    if sum(espn) > 1:
        out.append("The espn site is repeated: put the leagues in one, or pause the other")
    if listed and not espn:
        out.append('The file has no site of the type espn: pause it with "active": false instead')
    if not any(isinstance(one, dict) and one.get("active", True) is True for one in listed):
        out.append("The file has no active site")
    return out


def _site(one: dict) -> Site:
    ready = {field: tuple(League(**item) if field == "leagues" else item.lower() for item in value) if isinstance(value, list) else value for field, value in one.items()}
    return TYPES[one["type"]](**ready)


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
    return tuple(_site(one) for one in data["sites"])
