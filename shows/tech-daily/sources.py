"""Where Safe Mode's stories come from: the last four days' technology news of the sites in sources.json.
They are listed as fresh news, older news, then columns.

Only their feeds are read, never an article's page: the sites ask crawlers to stay away from those.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path

from vdlc_shows import settings, topics
from vdlc_shows.report import say, warning

from . import sites
from .sites import Site

MIN_WORDS = settings.load(Path(__file__).parent).min_words
SITES = sites.load(Path(__file__).parent / "sources.json")
HOURS = 96   # in a slow week, two days hold only one or two articles with enough text
FRESH = 48   # news up to this old comes before the rest
ME = re.compile(r"\b(?:I(?!\.)|my|me|myself|mine|(?<![\w,;] )(?:My|Me|Myself|Mine))\b")   # "the My Phone app" is a name
QUOTED = re.compile(r"“[^”]*”|\"[^\"]*\"")
OWN = 3      # so many of those words outside quotes make it a writer's own column
ENCODED, ATOM = "{http://purl.org/rss/1.0/modules/content/}encoded", "{http://www.w3.org/2005/Atom}"
# A comedy show leaves these alone: party politics, crime, deaths, war and minors. Whole words, so "deadline" stays.
KILLS = (r"kills(?=(?:[^\w\n]+\w+){0,2}?[^\w\n]+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|dozens?|hundreds?|thousands?|millions?"
         r"|people|persons?|m[ae]n|wom[ae]n|workers?|drivers?|passengers?|users?)\b)")   # "kills two", never "kills battery life"
UNSAFE_TERMS = (
    "election", "elections", "electoral", "ballot", "ballots", "senate", "senator", "senators", "congress", "parliament", "prime minister",
    "democrat", "democrats", "republican", "republicans", "politician", "politicians", "trump", "white house",
    "presidential", "us president", "u.s. president", "president of the united states", "lawmaker", "lawmakers", "supreme court", "on trial",
    "crime", "crimes", "criminal", "criminals", "arrest", "arrested", "arrests", "police", "prison", "jailed", "jail", "indicted", "indictment",
    "rape", "abuse", "abused", "assault", "assaulted", "trafficking", "shooting", "shootings", "gunman",
    "death", "deaths", "died", "dies", "dying", "killed", KILLS, "fatal", "fatality", "fatalities", "murder", "murdered", "murders",
    "suicide", "suicides", "war", "wars", "warfare", "invasion", "invaded", "missile", "missiles", "bomb", "bombs", "bombing", "bombings",
    "airstrike", "airstrikes", "child", "children", "kids", "a minor(?! [a-z])", "minors", "underage", "teen", "teens", "teenager", "teenagers")
UNSAFE = re.compile(r"\b(?:" + "|".join(term.replace(".", r"\.") for term in UNSAFE_TERMS) + r")\b", re.IGNORECASE)


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "safe-mode-topics/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


class _Paragraphs(HTMLParser):
    """The text of each <p>, and all the text for an excerpt that has none."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.paragraphs: list[str] = []
        self.everything = ""
        self.open = False

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.paragraphs.append("")
            self.open = True

    def handle_endtag(self, tag):
        if tag == "p":
            self.open = False

    def handle_data(self, data):
        self.everything += data
        if self.open:
            self.paragraphs[-1] += data


def _paragraphs(html: str) -> list[str]:
    parser = _Paragraphs()
    parser.feed(html)
    parser.close()
    found = [" ".join(p.split()) for p in parser.paragraphs or [parser.everything]]
    return [p for p in found if p]


def _last_part(link: str) -> str:
    return urllib.parse.urlsplit(link).path.rstrip("/").rsplit("/", 1)[-1]


def _utc(when: dt.datetime) -> dt.datetime:
    return when.replace(tzinfo=dt.timezone.utc) if when.tzinfo is None else when.astimezone(dt.timezone.utc)


def _item(key: str, source: str, section: str, title: str, when: dt.datetime, url: str, text: list[str], points: int = 0, comments: int = 0) -> dict:
    return {"key": key, "source": source, "section": section, "title": " ".join(title.split()), "date": _utc(when).isoformat(), "url": url,
            "text": text, "points": points, "comments": comments}


def _rss_item(element: ET.Element) -> dict:
    said = {name: (element.findtext(tag) or "").strip() for name, tag in (("title", "title"), ("section", "category"), ("guid", "guid"), ("date", "pubDate"))}
    links = [(one.text or "").strip() for one in element.iter("link") if one.get("rel", "alternate") == "alternate"]
    return said | {"link": links[0] if links else "", "html": element.findtext(ENCODED) or element.findtext("description") or "", "when": parsedate_to_datetime}


def _atom_entry(element: ET.Element) -> dict:
    title, category = element.find(ATOM + "title"), element.find(ATOM + "category")
    said = title.text or "" if title is not None else ""
    if title is not None and title.get("type") == "html":
        said = " ".join(_paragraphs(said))
    links = [one.get("href") or "" for one in element.iter(ATOM + "link") if one.get("rel", "alternate") == "alternate"]
    return {"title": said.strip(), "link": links[0].strip() if links else "", "section": (category.get("term") or "").strip() if category is not None else "",
            "guid": (element.findtext(ATOM + "id") or "").strip(), "date": (element.findtext(ATOM + "published") or element.findtext(ATOM + "updated") or "").strip(),
            "html": element.findtext(ATOM + "content") or element.findtext(ATOM + "summary") or "", "when": dt.datetime.fromisoformat}


def _id(site: Site, guid: str, link: str) -> str:
    """What tells an item from the site's others: the number in its guid (?p=123), if the site says so and there is one, else the last part of its link."""
    number = urllib.parse.parse_qs(urllib.parse.urlsplit(guid).query).get("p", [""])[0] if site.id == "guid" else ""
    if not (found := number or _last_part(link)):
        raise ValueError("its link has no last part to know it by")
    return found


def _small(texts: list[str]) -> set[str]:
    return {text.lower() for text in texts}


def _feed(data: bytes, site: Site) -> list[dict]:
    """The items of an RSS or an Atom feed. One without a title, a link or a readable time, or an odd one, is left out alone."""
    root = ET.fromstring(data)
    if root.tag not in ("rss", ATOM + "feed"):
        raise ValueError("the answer is neither RSS nor Atom")
    tag, read_one = ("item", _rss_item) if root.tag == "rss" else (ATOM + "entry", _atom_entry)
    out = []
    for element in root.iter(tag):
        one = read_one(element)
        if not one["title"] or not one["link"]:
            continue
        try:
            text = [line for line in _paragraphs(one["html"]) if line.lower() not in _small(site.skip_lines)]
            out.append(_item(f"{site.key}:{_id(site, one['guid'], one['link'])}", site.name, one["section"], one["title"], one["when"](one["date"]), one["link"], text))
        except Exception as error:
            warning("Safe Mode news", f"left out one {site.name} item ({type(error).__name__}: {error})")
    return out


def _hacker_news(data: bytes, site: Site) -> list[dict]:
    out = []
    for hit in json.loads(data)["hits"]:
        try:
            points, comments = int(hit.get("points") or 0), int(hit.get("num_comments") or 0)
            when = dt.datetime.fromisoformat(hit["created_at"].replace("Z", "+00:00"))
            if hit["objectID"] and isinstance(hit["title"], str) and hit["title"].strip():
                out.append(_item(f"{site.key}:{hit['objectID']}", site.name, "", hit["title"], when, hit.get("url") or "",
                                 [f"{points} points and {comments} comments on {site.name}"], points, comments))
        except (AttributeError, KeyError, TypeError, ValueError):   # one broken entry must not lose the others
            continue
    return out


READERS = {"feed": _feed, "hacker-news": _hacker_news}   # one for each of sites.TYPES


def read(now: dt.datetime | None = None) -> list[dict]:
    """The safe items of the last four days. A site that fails is reported, and the others go on."""
    cutoff = _utc(now or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(hours=HOURS)
    out, given = [], set()   # an article in two feeds of one website has the same key: the first feed gives it
    for site in SITES:
        if not site.active:
            continue
        try:
            found = READERS[site.type](get(site.url), site)
        except Exception as error:
            warning("Safe Mode news", f"could not read {site.name}: {error}")
            continue
        fresh = [item for item in found if item["key"] not in given]
        given |= {item["key"] for item in fresh}
        out += [item for item in fresh if dt.datetime.fromisoformat(item["date"]) >= cutoff and item["section"].lower() not in _small(site.skip_sections)
                and not UNSAFE.search("\n".join([item["title"], *item["text"]]))]
    return out


# ---------------------------------------------------------------- what the engine asks for

def items(made: list[str]) -> list[dict]:
    """Tonight's news without the stories already made. A marker says "2026-12-22 ai ars:some-story tc:301"."""
    done = {key for marker in made for key in marker.split()[2:]}
    found = read()
    say("- News read: " + ", ".join(f"{site.name} {sum(item['source'] == site.name for item in found)}" for site in SITES if site.active))
    return [item for item in found if item["key"] not in done]


def _keys(topic: dict) -> list[str]:
    """The keys of the story's items, each once, in the pick's order."""
    listed = topic.get("sources")
    keys = [source.get("key") for source in (listed if isinstance(listed, list) else []) if isinstance(source, dict)]
    return list(dict.fromkeys(key for key in keys if isinstance(key, str) and key))


def facts(topic: dict) -> dict:
    """One section for each of the story's items, as the feeds have it now. One that has left the feeds is named and left out."""
    by_key = {item["key"]: item for item in read()}
    found = [by_key[key] for key in _keys(topic) if key in by_key]
    if gone := [key for key in _keys(topic) if key not in by_key]:
        say(f"- No longer in the feeds: {', '.join(f'`{key}`' for key in gone)}")
    return {"sources": [{"title": item["title"], "url": item["url"]} for item in found],
            "sections": [{"title": f"{item['source']}: {item['title']} ({item['date'][:10]})", "lines": item["text"]} for item in found]}


def _about_ai(story: dict) -> bool:
    listed = story.get("sources")
    return any(str(source.get("section")).lower() == "ai" for source in (listed if isinstance(listed, list) else []) if isinstance(source, dict))


def _talk() -> set[str]:
    """The sites where readers post: what is said there is no story of its own."""
    return {site.name for site in SITES if site.talk}


def column(item: dict) -> bool:
    """Is it a writer's own column, told as "I" and "my", and not news? What people say in quotes doesn't count."""
    return len(ME.findall(QUOTED.sub(" ", "\n".join(item.get("text") or [])))) >= OWN


def _group(story: dict, items: list[dict], now: dt.datetime) -> int:
    """0 for fresh news, 1 for older news, 2 for a column: too few facts for a set that a viewer can follow."""
    own = [items[n - 1] for n in story["items"]]
    told = [item for item in own if item["source"] not in _talk()]
    if told and all(column(item) for item in told):
        return 2
    return 0 if max(dt.datetime.fromisoformat(item["date"]) for item in own) >= now - dt.timedelta(hours=FRESH) else 1


def arrange(stories: list[dict], items: list[dict], made: list[str], now: dt.datetime | None = None) -> list[dict]:
    """The model's stories, or without them each item with enough text, newest first: fresh news, then older news, then columns.
    After an episode about AI, the first news about something else moves to the top."""
    if not stories:
        alone = [n for n, item in enumerate(items, 1) if item["source"] not in _talk() and topics.words(item["title"], [item]) >= MIN_WORDS]
        stories = [topics.story([n], items) for n in sorted(alone, key=lambda n: items[n - 1]["date"], reverse=True)]
    groups = {id(story): _group(story, items, _utc(now or dt.datetime.now(dt.timezone.utc))) for story in stories}
    stories = sorted(stories, key=lambda story: groups[id(story)])
    days = [(marker.split()[0], n, marker.split()[1].lower()) for n, marker in enumerate(made) if re.match(r"\d{4}-\d\d-\d\d (ai|other)\b", marker, re.I)]
    newest = max(days)[2] if days else ""
    first = next((n for n, story in enumerate(stories) if not _about_ai(story) and groups[id(story)] < 2), 0) if newest == "ai" else 0
    return stories[first:first + 1] + stories[:first] + stories[first + 1:]


def mark(topic: dict, facts: dict, day: str) -> str:
    """The day, what the story is about, and its items: "2026-12-22 ai ars:some-story". Empty when no item has a usable key."""
    keys = [key for key in _keys(topic) if re.fullmatch(r"[^\s<>]+", key)]
    return " ".join([day, "ai" if _about_ai(topic) else "other", *keys]) if keys else ""
