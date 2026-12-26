"""Where Bounce Back's stories come from: the last days' scores and news of ESPN's leagues, and the news feeds of other sites, all in sources.json.

The show is for the whole world, so American leagues get few places, after everything else: the first story, which the daily run
makes, is American only when there is nothing else.
"""
from __future__ import annotations

import datetime as dt
import gzip
import html
import json
import re
import sys
import textwrap
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

from vdlc_shows import topics
from vdlc_shows.report import say, warning

from . import sites
from .sites import Feed, League

SITES = sites.load(Path(__file__).parent / "sources.json")
ESPN = next((site for site in SITES if site.type == "espn" and site.active), None) or next(site for site in SITES if site.type == "espn")
# What the world follows first; an article in two of them counts for the first one named.
LEAGUES = {league.path: league for league in ESPN.leagues}
FEEDS = {site.key: site for site in SITES if site.type == "feed"}   # a story's path is one of these keys, or an ESPN path, which has a /
ENCODED, ATOM = "{http://purl.org/rss/1.0/modules/content/}encoded", "{http://www.w3.org/2005/Atom}"
BLOCK_END = re.compile(r"</(?:li|h\d|div|blockquote)>|<br\s*/?>", re.I)   # a line ends here too
WORDS = 90   # the fewest words of an item that is a story of its own: a set can use nothing else. A shorter one can back up a match of ESPN's
BACKING = 2   # the most items of one site beside a match
# How a site's address or section says the sport that ESPN's path starts with: rugby's Bristol and Newcastle are not football's.
CALLED = {"soccer": {"football", "soccer"}, "cricket": {"cricket"}, "football": {"american-football", "nfl"}, "basketball": {"basketball", "nba"},
          "hockey": {"ice-hockey", "nhl"}, "baseball": {"baseball", "mlb"}}
WOMEN = re.compile(r"\b(?:women|woman|wsl|wnba|nwsl|lionesses)\b", re.I)
# How the news calls a team that ESPN gives its whole name.
NICKNAMES = {"Manchester United": ("Man Utd", "Man United"), "Manchester City": ("Man City",), "Tottenham Hotspur": ("Spurs",), "Wolverhampton Wanderers": ("Wolves",),
             "Nottingham Forest": ("Nottm Forest", "Forest"), "West Bromwich Albion": ("West Brom",), "Sheffield United": ("Sheffield Utd", "Sheff Utd"),
             "Paris Saint-Germain": ("PSG", "Paris St-Germain"), "Internazionale": ("Inter Milan", "Inter"), "Bayern Munich": ("Bayern",)}
ENDING = re.compile(r"^AFC | (?:& Hove Albion|City|United|Town|County|Hotspur|Wanderers|Rovers|Albion|FC)$")   # often left out
SHARED = {"Manchester", "Sheffield", "Bristol", "Dundee", "New York", "Los Angeles"}   # then two teams would have one name
EPISODES = Path(__file__).resolve().parent / "episodes"
US_WORDS = re.compile(r"\b(USMNT|USWNT|MLS|NWSL|USL|NCAA|U\.S\. (?:Soccer|Open Cup))\b")   # American football news inside the world feeds
US_MAX = 2
CANDIDATES, US_CANDIDATES = 26, 5   # what the model chooses from
BEFORE = ":before"   # after the key of a match whose episode was made before it was played
GATHERED = "T07:00"   # a run set for 20:17 UTC often starts after midnight: news after this hour was not in that day's list (after a run on time, the check for the same news catches a repeat)
NEWS_DAYS = 7   # a club or a player can be news again; a match cannot
FIELDS = ("key", "league", "path", "event", "team", "teams", "score", "title", "summary", "news", "backup", "made_before")   # what the issue keeps of a story
# A comedy show leaves these alone: they never reach the topics, the facts or the model.
SENSITIVE = re.compile(r"\b(indict\w*|arrest\w*|charged|charges|domestic|violen\w*|assault\w*|abus\w*|police|court|lawsuit|"
                       r"sued|trial|prison|jail\w*|dies|died|death|dead|killed|suicide|shooting|gun|cancer|DUI|harass\w*|"
                       r"gambling|betting probe|investigation)\b", re.I)
# The same words in ordinary sports talk, which stay.
_SPORTS_PHRASES = re.compile(r"\b(?:sudden[- ]death|death overs?|at the death|(?:on|off|down|across)[- ](?:the )?court|"
                             r"(?:home|full|half|cent(?:re|er))[- ]court|court (?:one|two|\d+)|"
                             r"shooting (?:guard|from|percentage|night|slump|streak|\d+)|"
                             r"(?:(?:three|3)[- ]point|free[- ]throw|field[- ]goal|outside|poor|hot|cold|jump)[- ]shooting|"
                             r"charged (?:down|forward|upfield|towards?))\b", re.I)


def get(url: str, accept: str = "*/*") -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "bounce-back-feed/0.2", "Accept": accept, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
        if response.headers.get("Content-Encoding") == "gzip" or body[:2] == b"\x1f\x8b":
            body = gzip.decompress(body)
        return body


def get_json(url: str) -> dict:
    return json.loads(get(url, "application/json"))


def sensitive(text: str | None) -> bool:
    """True when the text has a sensitive term, ignoring ordinary sports wording."""
    return bool(SENSITIVE.search(_SPORTS_PHRASES.sub(" ", text or "")))


# ---------------------------------------------------------------- the day's stories

def _league(story: dict) -> League:
    """What sources.json says of the story's league. One that is no longer there has the defaults."""
    known = [*ESPN.leagues, *(League(site.name, site.key, site.american) for site in FEEDS.values())]
    return next((league for league in known if league.name == story["league"]), League(story["league"], story.get("path", "")))


def sites_of(facts: dict) -> list[str]:
    """The sites that a fact sheet comes from. The older ones don't say it: they are all ESPN's."""
    return facts.get("sites") or [ESPN.name]


def facts_of(script: dict) -> dict:
    """The fact sheet beside a script, for the stage, which is given the script alone. Nothing when the script isn't in the episodes."""
    def said(one: dict) -> tuple:
        return one.get("lang"), one.get("title"), [line["text"] for segment in one["segments"] for line in segment["lines"]]
    for path in EPISODES.glob("*/script.json"):
        if (sheet := path.with_name("facts.json")).is_file() and said(json.loads(path.read_text(encoding="utf-8"))) == said(script):
            return json.loads(sheet.read_text(encoding="utf-8"))
    return {}


def named(language: str, names: list[str]) -> str:
    """These sites, for the stage and the Chinese prompt: two at most, then "and others"."""
    chinese = language == "zh"
    if len(names) < 3:
        return ("、" if chinese else " and ").join(names)
    return "、".join(names[:2]) + " 等" if chinese else ", ".join(names[:2]) + " and others"


def _side(side: dict) -> dict:
    return {"name": side["team"]["displayName"], "id": str(side["team"].get("id", "")), "score": side.get("score", "")}


def finals(board: dict) -> list[dict]:
    """The matches that are over, from a scoreboard. What is still being played is no story yet."""
    out = []
    for event in board.get("events", []):
        competition = (event.get("competitions") or [{}])[0]
        status = competition.get("status", event.get("status", {})).get("type", {})
        sides = {side["homeAway"]: side for side in competition.get("competitors", [])}
        if set(sides) != {"home", "away"} or not status.get("completed"):
            continue
        headline = (competition.get("headlines") or [{}])[0]
        out.append({"id": event.get("id", ""), "date": event.get("date", "")[:10], "home": _side(sides["home"]), "away": _side(sides["away"]),
                    "status": status.get("detail", "Final"), "title": headline.get("shortLinkText", ""),
                    "summary": headline.get("description", "").lstrip("— ").strip()})
    return out


def _match_story(game: dict, league: str, path: str) -> dict:
    home, away = game["home"], game["away"]
    title, summary = ("" if sensitive(game[key]) else game[key] for key in ("title", "summary"))   # as when the feed has none: the title names the teams
    return {"key": f"{path}:{game['id']}", "league": league, "path": path, "event": game["id"], "team": home["id"] or away["id"], "date": game["date"],
            "team_ids": [side["id"] for side in (home, away) if side["id"]], "teams": [away["name"], home["name"]],
            "score": f"{away['name']} {away['score']}, {home['name']} {home['score']} ({game['status']})",
            "title": title or f"{away['name']} at {home['name']}", "summary": summary, "news": []}


def _ids(article: dict, kind: str) -> list[str]:
    """The matches, teams or players ESPN tags an article with."""
    found = [one.get(f"{kind}Id") or (one.get(kind) or {}).get("id") for one in article.get("categories", []) if one.get("type") == kind]
    return [str(value) for value in found if value]


def _team_names(article: dict) -> list[str]:
    return [(one.get("team") or {}).get("description", "") for one in article.get("categories", []) if one.get("type") == "team"]


def is_american(story: dict) -> bool:
    return _league(story).american or bool(US_WORDS.search(story["title"]))


def event_id(key: str) -> str | None:
    """The match a story is about, from its key (soccer/eng.1:401879204), or None for team, player and other news."""
    found = re.fullmatch(r"[^/\s]+/[^:\s]+:(\d+)", key)
    return found[1] if found else None


def _merge_events(stories: list[dict]) -> list[dict]:
    """One story per match, though several leagues' feeds may carry it: the one with a score, else the first, with all the news."""
    kept: dict[tuple, dict] = {}
    for story in stories:
        event = event_id(story["key"])
        key = (story["path"].split("/")[0], event) if event else (story["key"],)
        first = kept.get(key)
        if first is None:
            kept[key] = story
            continue
        news, mentions = {n["headline"]: n for n in [*story["news"], *first["news"]]}, dict(first.get("mentions", {}))
        order = dict.fromkeys(n["headline"] for n in [*first["news"], *story["news"]])
        for team, count in story.get("mentions", {}).items():
            mentions[team] = mentions.get(team, 0) + count
        best = story if story.get("score") and not first.get("score") else first
        kept[key] = best | {"news": [news[headline] for headline in order], "mentions": mentions}
    return list(kept.values())


def _add_news(stories: dict[str, dict], article: dict, league: str, path: str) -> None:
    """File an article under its match, else its team, else its player (tennis, golf, fighting), else by itself."""
    news = {"headline": article["headline"], "description": article.get("description", ""), "published": article["published"][:16],
            "id": str(article.get("id") or "") if article.get("type") != "Media" else "",   # a clip has no text to read
            "url": ((article.get("links") or {}).get("web") or {}).get("href", "")}
    events, teams, players = (_ids(article, kind) for kind in ("event", "team", "athlete"))
    key = (f"{path}:{events[0]}" if events else f"{path}:team:{teams[0]}" if teams else
           f"{path}:athlete:{players[0]}" if players else f"{path}:news:{article.get('id') or article['headline']}")
    if events and not LEAGUES[path].scores:   # the same match in its own league
        key = next((k for k, story in stories.items() if story["event"] == events[0] and k.startswith(path.split("/")[0] + "/")), key)
    story = stories.setdefault(key, {
        "key": key, "league": league, "path": path, "event": events[0] if events else None, "team": teams[0] if teams else None,
        "teams": _team_names(article), "score": "", "date": "", "team_ids": teams, "title": article["headline"], "summary": article.get("description", ""), "news": []})
    if teams and not events:   # news about a club, which can outlive the match it is filed under
        news["club"] = [teams[0], next(iter(_team_names(article)), "")]
    story["news"].append(news)
    for team in teams:
        story.setdefault("mentions", {})[team] = story.get("mentions", {}).get(team, 0) + 1


def _join_team_news(stories: dict[str, dict]) -> None:
    """News about a team that played in the last few days belongs to its latest game."""
    for key in [key for key in stories if ":team:" in key]:
        story, sport = stories[key], stories[key]["path"].split("/")[0]   # a club has one id in every competition
        games = [one for one in stories.values() if one["event"] and one["path"].split("/")[0] == sport and story["team"] in one.get("team_ids", [])]
        if not games:
            continue
        game = max(games, key=lambda one: one.get("date", ""))
        known = {n["headline"] for n in game["news"]}
        game["news"] += [n for n in story["news"] if n["headline"] not in known]
        game.setdefault("mentions", {})[story["team"]] = game.get("mentions", {}).get(story["team"], 0) + len(story["news"])
        del stories[key]


def _rss_item(element: ET.Element) -> dict:
    said = {name: (element.findtext(tag) or "").strip() for name, tag in (("title", "title"), ("section", "category"), ("guid", "guid"))}
    links = [one.text or "" for one in element.iter("link") if one.get("rel", "alternate") == "alternate"]
    return said | {"link": links[0] if links else "", "when": parsedate_to_datetime(element.findtext("pubDate") or ""), "html": element.findtext(ENCODED) or element.findtext("description") or ""}


def _atom_entry(element: ET.Element) -> dict:
    title, category = element.find(ATOM + "title"), element.find(ATOM + "category")
    said = title.text or "" if title is not None else ""
    links = [one.get("href") or "" for one in element.iter(ATOM + "link") if one.get("rel", "alternate") == "alternate"]
    return {"title": " ".join(_lines(said)) if title is not None and title.get("type") == "html" else said, "link": links[0] if links else "",
            "section": (category.get("term") or "").strip() if category is not None else "", "guid": element.findtext(ATOM + "id") or "",
            "when": dt.datetime.fromisoformat((element.findtext(ATOM + "published") or element.findtext(ATOM + "updated") or "").strip()),
            "html": element.findtext(ATOM + "content") or element.findtext(ATOM + "summary") or ""}


def _feed(site: Feed) -> list[dict]:
    """The items of a site's RSS or Atom feed: key, title, url, when and lines. An odd one is left out alone."""
    root = ET.fromstring(get(site.url))
    if root.tag not in ("rss", ATOM + "feed"):
        raise ValueError("the answer is neither RSS nor Atom")
    out = []
    for element in root.iter("item" if root.tag == "rss" else ATOM + "entry"):
        try:
            one = _rss_item(element) if root.tag == "rss" else _atom_entry(element)
            title, link = " ".join(one["title"].split()), one["link"].strip()
            number = urllib.parse.parse_qs(urllib.parse.urlsplit(one["guid"]).query).get("p", [""])[0] if site.id == "guid" else ""
            known = number or urllib.parse.urlsplit(link).path.rstrip("/").rsplit("/", 1)[-1]
            if not title or not known:
                raise ValueError("it has no title, or no link to know it by")
        except Exception as error:
            warning("Bounce Back news", f"left out one {site.name} item ({type(error).__name__}: {error})")
            continue
        if one["section"].lower() not in site.skip_sections:
            when = one["when"] if one["when"].tzinfo else one["when"].replace(tzinfo=dt.timezone.utc)
            out.append({"key": f"{site.key}:news:{known}", "title": title, "url": link, "when": when.astimezone(dt.timezone.utc),
                        "about": {one["section"].lower(), *urllib.parse.urlsplit(link).path.lower().split("/")},
                        "lines": [line for part in _lines(BLOCK_END.sub("</p>", one["html"])) if (line := " ".join(part.split())).lower() not in site.skip_lines]})
    return out


def _told(item: dict) -> list[str]:
    """What a set may use of an item: its first paragraphs, without those a comedy show leaves alone."""
    return [line for line in item["lines"] if not sensitive(line)][:16]


def _plain(text: str) -> str:
    """Without accents: a site may write Atletico for Atlético."""
    return "".join(letter for letter in unicodedata.normalize("NFKD", text) if not unicodedata.combining(letter))


def _names(team: str) -> set[str]:
    short = ENDING.sub("", team)
    return {_plain(name) for name in (team, *NICKNAMES.get(team, ()), *([] if short in SHARED else [short]))}


def _match_of(item: dict, stories: list[dict]) -> dict | None:
    """ESPN's match that a short item is about: the latest one of that sport whose two teams it names. In doubt, none."""
    said = _plain(" ".join([item["title"], *item["lines"]]))
    fits = [story for story in stories if story["event"] and len(set(story["teams"])) == 2 and story.get("date", "") <= f"{item['when']:%Y-%m-%d}"
            and item["about"] & CALLED.get(story["path"].split("/")[0], set()) and bool(WOMEN.search(said)) == bool(WOMEN.search(" ".join([story["league"], *story["teams"]])))
            and all(any(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", said) for name in _names(team)) for team in story["teams"])]
    return max(fits, key=lambda story: story.get("date", ""), default=None)


def _back_up(stories: list[dict], site: Feed, items: list[dict]) -> int:
    """Put each short item beside the match that it is about, the newest first, and say how many matches the site backs up."""
    backed = set()
    for item in sorted(items, key=lambda one: one["when"], reverse=True):
        text = textwrap.shorten(" ".join(_told(item)), 300, placeholder=" …")
        if not text or sensitive(f"{item['title']} {' '.join(item['lines'])}") or not (story := _match_of(item, stories)):
            continue
        beside = story.setdefault("backup", [])
        if sum(one["site"] == site.name for one in beside) < BACKING:
            beside.append({"site": site.name, "headline": item["title"], "description": text, "published": item["when"].isoformat()[:16], "url": item["url"]})
            backed.add(story["key"])
    return len(backed)


def _feed_stories(since: dt.datetime, seen: set[str], espn: list[dict]) -> dict[str, dict]:
    """The other sites' news since then: a long item is a story of its own, without a match, and a short one backs up a match of ESPN's."""
    out: dict[str, dict] = {}
    given = {site.name: 0 for site in FEEDS.values() if site.active}
    backed = dict.fromkeys(given, 0)
    for site in FEEDS.values():
        if not site.active:
            continue
        try:
            found = _feed(site)
        except Exception as error:
            warning("Bounce Back news", f"could not read {site.name}: {error}")
            continue
        whole = [item for item in found if len(" ".join(_told(item)).split()) >= WORDS]
        backed[site.name] = _back_up(espn, site, [item for item in found if item not in whole and item["when"] >= since])
        if not whole and not backed[site.name]:
            warning("Bounce Back news", f"no item of {site.name} has {WORDS} words of text or is about a match of ESPN's, so it gives nothing" if found else f"the feed of {site.name} is empty")
        for item in whole:
            if item["when"] < since or item["title"] in seen or sensitive(f"{item['title']} {item['lines'][0]}"):
                continue
            seen.add(item["title"])
            summary = textwrap.shorten(item["lines"][0], 300, placeholder=" …")
            news = {"headline": item["title"], "description": summary, "published": item["when"].isoformat()[:16], "id": "", "url": item["url"]}
            out[item["key"]] = {"key": item["key"], "league": site.name, "path": site.key, "event": None, "team": None, "teams": [], "score": "", "date": "", "team_ids": [],
                                "title": item["title"], "summary": summary, "news": [news]}
            given[site.name] += 1
    if given:
        say("- Stories from other sites: " + ", ".join(f"{name} {count}" + (f" (and {backed[name]} of ESPN's matches backed up)" if backed[name] else "") for name, count in given.items()))
    return out


def gather(today: dt.date) -> list[dict]:
    """Every story worth a look: matches with their news, then teams with news but no match. The most talked about come first."""
    since = dt.datetime.combine(today, dt.time(), dt.timezone.utc) - dt.timedelta(days=1)
    stories: dict[str, dict] = {}
    seen: set[str] = set()
    for path, one in LEAGUES.items() if ESPN.active else ():
        league = one.name
        for day in () if not one.scores else (today - dt.timedelta(days=2), today - dt.timedelta(days=1), today):
            try:
                games = finals(get_json(f"{ESPN.api}/site/v2/sports/{path}/scoreboard?dates={day:%Y%m%d}"))
            except Exception as error:   # one league failing must not stop the list
                warning("Bounce Back news", f"could not read the {league} scores of {day}: {error}")
                continue
            for game in games:
                stories[f"{path}:{game['id']}"] = _match_story(game, league, path)
        try:
            articles = get_json(f"{ESPN.api}/site/v2/sports/{path}/news?limit=40").get("articles", [])
        except Exception as error:
            warning("Bounce Back news", f"could not read the {league} news: {error}")
            continue
        for article in articles:
            try:
                when = dt.datetime.fromisoformat(article.get("published", "").replace("Z", "+00:00"))
            except ValueError:
                continue
            headline = article.get("headline")
            if when < since or not headline or headline in seen or sensitive(f"{headline} {article.get('description', '')}"):
                continue
            seen.add(headline)
            _add_news(stories, article, league, path)
    stories = {story["key"]: story for story in _merge_events(list(stories.values()))}
    _join_team_news(stories)
    stories |= _feed_stories(since, seen, list(stories.values()))
    for story in stories.values():   # the team the news is about, for its results and the table
        mentioned = {team: count for team, count in story.pop("mentions", {}).items() if not story.get("team_ids") or team in story["team_ids"]}
        if mentioned:
            story["team"] = max(mentioned, key=mentioned.get)
        story["heat"] = 2 * len(story["news"]) + 2 * len({one["site"] for one in story.get("backup", [])}) + (1 if story["summary"] else 0)
    per_league: dict[str, int] = {}
    shortlist = []
    for story in sorted(stories.values(), key=lambda one: -one["heat"]):
        if story["heat"] and per_league.get(story["league"], 0) < (2 if is_american(story) else 5):
            per_league[story["league"]] = per_league.get(story["league"], 0) + 1
            shortlist.append(story)
    return _world_first(shortlist, CANDIDATES, US_CANDIDATES)


def _world_first(stories: list[dict], most: int, american: int) -> list[dict]:
    """The stories in their order, but the first is one China and Britain both follow, and American ones are few and last."""
    us = [story for story in stories if is_american(story)][:american]
    world = [story for story in stories if not is_american(story)][:most - len(us)]
    first = next((i for i, story in enumerate(world) if not _league(story).never_first), 0)
    return [world[first]] + world[:first] + world[first + 1:] + us if world else us


# ---------------------------------------------------------------- the stories already made

def _markers(made: list[str]) -> list[tuple[str, str]]:
    """(key, day) of each marker: "soccer/eng.1:401879204 2026-12-22", or the key alone in an old pull request."""
    found = [re.fullmatch(r"(\S+)(?: (\d{4}-\d{2}-\d{2}))?", marker) for marker in made]
    return [(one[1], one[2] or "") for one in found if one]


def _made_here() -> list[tuple[str, str]]:
    """(the match's id, the day) of each episode in the repository that is about one match."""
    out = []
    for path in sorted(EPISODES.glob("*/facts.json")):
        games = json.loads(path.read_text(encoding="utf-8")).get("games", [])
        if len(games) == 1:
            out.append((str(games[0]["id"]), path.parent.name[:10]))
    return out


def _days_since(marked: str, today: dt.date) -> int:
    """How long ago a story was made; 0 without a readable date, so it still counts as made."""
    try:
        return (today - dt.date.fromisoformat(marked)).days if marked else 0
    except ValueError:
        return 0


def done_stories(made: list[str], today: dt.date) -> set[str]:
    """Stories already made: the keys in earlier pull requests, and the matches of the episodes here.
    A match is made once, and once more if the first episode came before it was played. A team, a player or other news can be a story again
    after NEWS_DAYS days."""
    done = {f"event:{event}" for event, _ in _made_here()}
    for key, day in _markers(made):
        if key.endswith(BEFORE):
            done.add(f"before:{event_id(key.removesuffix(BEFORE))}")
        elif event := event_id(key):   # the same match may come from another league's feed next time
            done |= {key, f"event:{event}"}
        elif _days_since(day, today) <= NEWS_DAYS:
            done.add(key)
    return done


def is_done(story: dict, done: set[str]) -> bool:
    event = event_id(story["key"])
    return story["key"] in done or f"event:{event}" in done or (not story.get("score") and f"before:{event}" in done)


def made_days(made: list[str]) -> dict[str, str]:
    """The day each match's last episode was made, by the match's id."""
    out: dict[str, str] = {}
    for event, day in [(event_id(key.removesuffix(BEFORE)), day) for key, day in _markers(made)] + _made_here():
        if event and re.fullmatch(topics.DAY, day):
            out[event] = max(day, out.get(event, ""))
    return out


def still_to_make(stories: list[dict], done: set[str], days: dict[str, str]) -> list[dict]:
    """The stories without those already made. News about a club that came after its match's episode is a story of its own,
    listed last, with the day and the title of that episode's match in "made_before"."""
    out, again = [], []
    for story in stories:
        if not is_done(story, done):
            out.append(story)
            continue
        day = days.get(event_id(story["key"]) or "")
        clubs: dict[str, list[dict]] = {}
        for news in story["news"]:
            if day and news.get("club") and news["published"] > day + GATHERED:
                clubs.setdefault(news["club"][0], []).append(news)
        for club, news in clubs.items():
            news.sort(key=lambda one: one["published"], reverse=True)
            fresh = story | {"key": f"{story['path']}:team:{club}", "event": None, "team": club, "teams": [news[0]["club"][1]], "score": "",
                             "title": news[0]["headline"], "summary": news[0]["description"], "news": news, "backup": [], "made_before": f"{day}: {story['title']}"}
            if not is_done(fresh, done):
                again.append(fresh)
    return out + again


# ---------------------------------------------------------------- the facts of one story

def _lines(story: str) -> list[str]:
    return [line for part in re.split(r"</p>", story) if (line := html.unescape(re.sub(r"<[^>]+>", "", part)).strip())]


def paragraphs(story: str) -> list[str]:
    """An article's paragraphs, without those a comedy show leaves alone."""
    return [line for line in _lines(story) if not sensitive(line)]


def match(summary: dict, league: str, event: str) -> dict:
    """The match in short. It is kept in the episode's facts, so the same match isn't suggested again."""
    competition = summary["header"]["competitions"][0]
    sides = {side["homeAway"]: {"name": side["team"]["displayName"], "score": side.get("score", "")} for side in competition["competitors"]}
    return {"id": event, "league": league, "date": competition.get("date", "")[:10], "home": sides["home"], "away": sides["away"],
            "status": competition.get("status", {}).get("type", {}).get("detail", "FT")}


def key_moments(summary: dict) -> list[str]:
    out = []
    for event in summary.get("keyEvents") or []:
        kind = event.get("type", {}).get("text", "")
        if any(word in kind for word in ("Goal", "Penalty", "Card")) and event.get("text"):
            out.append(f"{event.get('clock', {}).get('displayValue', '')} {event['text']}")
    return out


def statistics(summary: dict) -> list[str]:
    names = {"possessionPct": "possession %", "totalShots": "shots", "shotsOnTarget": "on target", "wonCorners": "corners", "yellowCards": "yellow cards"}
    out = []
    for team in summary.get("boxscore", {}).get("teams", []):
        values = {one["name"]: one.get("displayValue") for one in team.get("statistics", [])}
        out.append(f"{team['team']['displayName']}: " + ", ".join(f"{label} {values[name]}" for name, label in names.items() if name in values))
    return out


def _share_won(values: dict) -> float:
    try:
        return float(values.get("winPercent") or 0)
    except ValueError:
        return 0.0


def table(standings: dict) -> list[str]:
    """Football: one ranked line per team. Formula 1: drivers, then teams. Other sports: each conference, best record first."""
    out = []
    for child in standings.get("children", []):
        entries = [((entry.get("team") or entry.get("athlete"))["displayName"], {one["name"]: one.get("displayValue") for one in entry["stats"]})
                   for entry in child["standings"]["entries"]]
        if entries and all(values.get("rank") and values.get("points") for _, values in entries):
            out += [f"{v['rank']}. {name}: played {v.get('gamesPlayed')}, won {v.get('wins')}, drawn {v.get('ties')}, lost {v.get('losses')}, "
                    f"goals {v.get('pointsFor')}-{v.get('pointsAgainst')}, {v['points']} points" for name, v in sorted(entries, key=lambda entry: int(entry[1]["rank"]))]
        elif entries and all(values.get("rank") and values.get("championshipPts") for _, values in entries):
            out += [f"{child.get('name', '')}: {v['rank']}. {name}: {v['championshipPts']} points" for name, v in sorted(entries, key=lambda entry: int(entry[1]["rank"]))]
        else:
            for name, v in sorted(entries, key=lambda entry: -_share_won(entry[1])):
                parts = [f"record {v['overall']}" if v.get("overall") else f"won {v.get('wins')}, lost {v.get('losses')}"]
                parts += [f"{label} {v[key]}" for key, label in (("points", "points"), ("streak", "streak"), ("pointsFor", "scored"), ("pointsAgainst", "conceded")) if v.get(key)]
                out.append(f"{child.get('name', '')}: {name}: " + ", ".join(parts))
    return out


def results(schedule: dict) -> list[str]:
    """A team's finished matches, one line each."""
    out = []
    for event in schedule.get("events", []):
        competition = event["competitions"][0]
        if not competition["status"]["type"].get("completed"):
            continue
        sides = {side["homeAway"]: side for side in competition["competitors"]}
        home, away = (f"{side['team']['displayName']} {side['score']['displayValue'] if isinstance(side.get('score'), dict) else side.get('score')}"
                      for side in (sides["home"], sides["away"]))
        out.append(f"{event['date'][:10]}: {home}, {away}")
    return out


def _articles(news: list[dict]) -> list[tuple[str, list[str], str]]:
    """The full text of the story's first articles: most of the facts when there is no match (Formula 1, cricket, tennis, a transfer)."""
    out = []
    for item in [one for one in news if one.get("id")][:3]:
        try:
            text = (get_json(f"{ESPN.articles}/{item['id']}").get("headlines") or [{}])[0].get("story", "")
        except Exception as error:
            warning("Bounce Back facts", f"could not read an article: {error}")
            continue
        out.append((f"Article: {item['headline']} ({item.get('published', '')[:10]})", paragraphs(text)[:16], item.get("url", "")))
    return out


def _over(summary: dict) -> bool:
    return bool(summary["header"]["competitions"][0].get("status", {}).get("type", {}).get("completed"))


def _match_facts(league: str, path: str, event: str) -> tuple[dict | None, list[tuple[str, list[str], str]]]:
    """(the match, its parts of the fact sheet), or nothing for one that is not over: a preview has no score to joke about yet."""
    summary = get_json(f"{ESPN.api}/site/v2/sports/{path}/summary?event={event}")
    if not _over(summary):
        print(f"match {event} is not over; using the news", file=sys.stderr)
        return None, []
    game, article = match(summary, league, event), summary.get("article") or {}
    home, away, headline = game["home"], game["away"], article.get("headline") or ""
    return game, [
        ("The match", [f"{game['league']}, {game['date']}: {away['name']} {away['score']}, {home['name']} {home['score']} ({game['status']})"], ""),
        (f"{home['name']} {home['score']}, {away['name']} {away['score']}: key moments", key_moments(summary), ""),
        ("Match statistics", statistics(summary), ""),
        (f"Match report: {'' if sensitive(headline) else headline}", paragraphs(article.get("story") or ""), "")]


def _feed_facts(story: dict) -> dict:
    """The article as its feed has it now, and nothing else: another site has no table and no results."""
    if not (site := FEEDS.get(story["path"])):
        raise ValueError(f"the site {story['path']} of this story is no longer in sources.json")
    item = next((one for one in _feed(site) if one["key"] == story.get("key")), None)
    if not item:
        raise ValueError(f"this story has left the feed of {site.name}")
    day = f"{item['when']:%Y-%m-%d}"
    sections = [{"title": "News", "lines": [f"{day} {site.name}: {item['title']}"]}, {"title": f"Article: {item['title']} ({day})", "lines": _told(item)}]
    return {"source": site.url, "sites": [site.name], "games": [], "sources": [{"title": section["title"], "url": item["url"]} for section in sections], "sections": sections}


def _picked(topic: dict) -> dict:
    """The ESPN story behind a pick."""
    listed = topic.get("sources")
    return next((one for one in (listed if isinstance(listed, list) else []) if isinstance(one, dict) and one.get("path")), {})


# ---------------------------------------------------------------- what the engine asks for

def items(made: list[str]) -> list[dict]:
    """Today's stories without those already made. A marker says "soccer/eng.1:401879204 2026-12-22"."""
    today = dt.datetime.now(dt.timezone.utc).date()
    stories = still_to_make(gather(today), done_stories(made, today), made_days(made))
    return [{key: story[key] for key in FIELDS if key in story} | {"text": [story["summary"], *(f"{n['headline']}: {n['description']}" for n in story["news"]), *(f"{n['site']}: {n['headline']}: {n['description']}" for n in story.get("backup", []))]}
            for story in stories]


def facts(topic: dict) -> dict:
    """The match with its report, the news and the articles, the table and the team's results. What ESPN doesn't have is left out."""
    story = _picked(topic)
    if not story:
        raise ValueError("this story has no ESPN data")
    if "/" not in story["path"]:
        return _feed_facts(story)
    path, event, news, game, parts = story["path"], story.get("event"), story.get("news") or [], None, []
    if event:
        try:
            game, parts = _match_facts(story.get("league") or path, path, str(event))
        except Exception as error:   # a race or a tournament is not a match with two sides
            print(f"match {event}: {type(error).__name__} {error}", file=sys.stderr)
        if not game and not news:
            raise ValueError(f"match {event} has no result yet, and there is no news about it")
    if news:
        parts += [("News", [f"{n.get('published', '')[:10]} {n['headline']}: {n.get('description', '')}".strip(": ") for n in news], ""), *_articles(news)]
    backup = story.get("backup") or []
    parts += [(f"{n['site']}: {n['headline']} ({n['published'][:10]})", [n["description"]], n["url"]) for n in backup]
    if path not in LEAGUES or LEAGUES[path].table:
        try:
            parts.append(("Standings", table(get_json(f"{ESPN.api}/v2/sports/{path}/standings")), ""))
        except Exception as error:   # some leagues (college) have no standings feed
            print(f"standings: {type(error).__name__} {error}", file=sys.stderr)
    if story.get("team"):
        try:
            schedule = get_json(f"{ESPN.api}/site/v2/sports/{path}/teams/{story['team']}/schedule")
            parts.append((f"{schedule.get('team', {}).get('displayName', 'Team')}: results this season", results(schedule), ""))
        except Exception as error:   # cricket and Formula 1 teams have none in this shape
            print(f"schedule: {type(error).__name__} {error}", file=sys.stderr)
    parts = [part for part in parts if part[1]]
    return {"source": f"{ESPN.api}/…/{path}/(summary, news, standings, team schedule)", "sites": list(dict.fromkeys([ESPN.name, *(n["site"] for n in backup)])), "games": [game] if game else [],
            "sources": [{"title": title, "url": url} for title, _, url in parts], "sections": [{"title": title, "lines": lines} for title, lines, _ in parts]}


def _with_league(story: dict) -> dict:
    return story | {"items": story["items"][:1], "sources": story["sources"][:1], "league": story["sources"][0]["league"]}


def arrange(stories: list[dict], items: list[dict], made: list[str]) -> list[dict]:
    """The model's stories, each one candidate, filled up with the most talked about. American ones are few and last, cricket is never first."""
    chosen = _world_first([_with_league(story) for story in stories], topics.STORIES, US_MAX)
    used = {story["sources"][0]["key"] for story in chosen}
    rest = [_with_league(topics.story([n], items)) for n in range(1, len(items) + 1)]
    if chosen:
        spare = [story for story in _world_first(rest, topics.STORIES, 0) if story["sources"][0]["key"] not in used]
        chosen += spare[:topics.STORIES - len(chosen)]
    out = _world_first(chosen or rest, topics.STORIES, US_MAX)
    return [{key: value for key, value in story.items() if key != "league"} for story in out]


def mark(topic: dict, facts: dict, day: str) -> str:
    """The story's key and the day. An episode made before its match was played leaves the result for another one."""
    story = _picked(topic)
    key = str(story.get("key") or "")
    before = event_id(key) and not story.get("score") and not facts.get("games")
    return f"{key}{BEFORE if before else ''} {day}" if re.fullmatch(r"[^\s<>]+", key) else ""


def above(story: dict) -> str:
    """The league and the score, over a pitch."""
    one = _picked(story)
    return " · ".join(filter(None, (f"*{one['league']}*" if one.get("league") else "", one.get("score"))))


def below(story: dict) -> str:
    """The story itself when the model gave no angle, and links to its news."""
    one = _picked(story)
    lines = [] if story.get("angle") else [f"- **Story:** {one.get('summary') or one.get('title', '')}"]
    news = [*(one.get("news") or [])[:3], *(n | {"headline": f"{n['site']}: {n['headline']}"} for n in one.get("backup") or [])]
    links = [f"[{re.sub(r'([][<>])', r'\\\1', n['headline'])}](<{n['url']}>)" for n in news if str(n.get("url")).startswith(("https://", "http://"))]
    return "\n".join(lines + ([f"- **Sources:** {' · '.join(links)}"] if links else []))
