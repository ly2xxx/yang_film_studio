"""Find today's sports stories for Bounce Back and suggest the stand-up angles; parse the pick.

    python topics.py find --out-dir out/ [--language All]   # topics.json + topics.md (the issue body)
    python topics.py pick --body-file issue.md --pick 3 --out topic.json

find: reads the last days' final scores and the latest ESPN news for the sports in SPORTS, groups
them into stories (a match with its recap and the news about it, or the news about a team or a
player), and asks Ollama to choose the best eight for a stand-up set: why the story is hot,
the comedy angle, an on-screen hook and a sample joke. Without OLLAMA_API_KEY it still lists the
stories, ranked by how much news they have, and leaves the angles to you.

The show is for the whole world, so American leagues get at most US_MAX places, after everything
else: the first story, which the daily run makes, is American only when there is nothing else.

topics.md ends with the stories as JSON in an HTML comment, so a "/pick N" reply on the issue
can be turned into the story to collect facts for (pick). It also keeps the language chosen for the
day (All, English or Chinese), which a pick follows unless it names its own: "/pick 2 chinese".

--done is a file of earlier pull request descriptions: the stories they were made from are left out,
so the daily run never makes the same match twice, nor news about the same team or player within a week.
So are the one-story episodes already in the repository.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import llm  # noqa: E402
from feed import SCOREBOARD, get_json, parse  # noqa: E402

NEWS = "https://site.api.espn.com/apis/site/v2/sports/{path}/news?limit=40"
MARK = "bounce-back-topics"
DONE = "bounce-back-story"   # marks the story in an episode's pull request (see episode.py)
EPISODES = Path(__file__).resolve().parents[1] / "episodes"
# What the world follows first; an article in two of them counts for the first one named.
SPORTS = {
    "Premier League": "soccer/eng.1", "LaLiga": "soccer/esp.1", "Serie A": "soccer/ita.1", "Bundesliga": "soccer/ger.1",
    "Ligue 1": "soccer/fra.1", "Champions League": "soccer/uefa.champions", "Formula 1": "racing/f1", "Cricket": "cricket/8039",
    "Tennis (men)": "tennis/atp", "Tennis (women)": "tennis/wta", "World football": "soccer/all", "Golf": "golf/pga", "UFC": "mma/ufc",
    "NBA": "basketball/nba", "NFL": "football/nfl", "NHL": "hockey/nhl", "College football": "football/college-football",
}
US_LEAGUES = {"NBA", "NFL", "NHL", "College football"}
US_WORDS = re.compile(r"\b(USMNT|USWNT|MLS|NWSL|USL|NCAA|U\.S\. (?:Soccer|Open Cup))\b")   # American football news inside the world feeds
US_MAX = 2
NEVER_FIRST = {"Cricket"}   # huge in some countries, unknown in China: worth a pick, wrong for the daily episode in both languages
SHOW = 8
BEFORE = ":before"   # after the key of a match whose episode was made before it was played
GATHERED = "T07:00"   # the day's list is ready by then (the run starts at 06:17 UTC): later news was not in it
NEWS_DAYS = 7   # a club or a player can be news again; a match cannot
LANGUAGES = {"all": "All", "en": "English", "zh": "Chinese"}
LANGUAGE_WORDS = {"all": "all", "both": "all", "bilingual": "all", "双语": "all",
                  "english": "en", "en": "en", "英文": "en", "英语": "en",
                  "chinese": "zh", "zh": "zh", "mandarin": "zh", "中文": "zh", "汉语": "zh"}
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


def sensitive(text: str) -> bool:
    """True when the text has a sensitive term, ignoring ordinary sports wording."""
    return bool(SENSITIVE.search(_SPORTS_PHRASES.sub(" ", text or "")))


def _ids(article: dict, kind: str) -> list[str]:
    out = []
    for c in article.get("categories", []):
        if c.get("type") == kind:
            value = c.get(f"{kind}Id") or (c.get(kind) or {}).get("id")
            if value:
                out.append(str(value))
    return out


def is_american(story: dict) -> bool:
    return story["league"] in US_LEAGUES or bool(US_WORDS.search(story["title"]))


def _team_names(article: dict) -> list[str]:
    return [(c.get("team") or {}).get("description", "") for c in article.get("categories", []) if c.get("type") == "team"]


_EVENT_KEY = re.compile(r"[^/\s]+/[^:\s]+:(\d+)")


def _event_id(story: dict) -> str | None:
    """The match a story is about, from its key (soccer/eng.1:401879204), or None for team, player and other news."""
    found = _EVENT_KEY.fullmatch(str(story.get("key", "")))
    return found[1] if found else None


def _merge_events(stories: list[dict]) -> list[dict]:
    """One story per match, though several leagues' feeds may carry it: the one with a score, else the first, with all the news."""
    kept: dict[tuple, dict] = {}
    for story in stories:
        event = _event_id(story)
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


def gather(today: dt.date, fetch=get_json, hours: int = 48) -> list[dict]:
    """Every story worth a look: matches with their news, then teams with news but no match."""
    since = dt.datetime.combine(today, dt.time(), dt.timezone.utc) - dt.timedelta(hours=hours - 24)
    stories: dict[str, dict] = {}
    seen: set[str] = set()
    for league, path in SPORTS.items():
        for day in () if path == "soccer/all" else (today - dt.timedelta(days=2), today - dt.timedelta(days=1), today):
            try:
                finals, _ = parse(fetch(SCOREBOARD.format(path=path, yyyymmdd=day.strftime("%Y%m%d"))), league)
            except Exception as error:  # one league failing must not stop the list
                print(f"[warn] {league} scoreboard {day}: {error}", file=sys.stderr)
                continue
            for g in finals:
                for field in ("recap", "recap_title"):
                    if sensitive(g.get(field)):
                        g[field] = ""   # as when the feed has none: the title names the teams
                stories[f"{path}:{g['id']}"] = {
                    "key": f"{path}:{g['id']}", "league": league, "path": path, "event": g["id"],
                    "team": g["home"].get("team_id") or g["away"].get("team_id"), "date": g.get("date", ""),
                    "team_ids": [x for x in (g["home"].get("team_id"), g["away"].get("team_id")) if x],
                    "teams": [g["away"]["name"], g["home"]["name"]],
                    "score": f"{g['away']['name']} {g['away']['score']}, {g['home']['name']} {g['home']['score']} ({g['status']})",
                    "title": g.get("recap_title") or f"{g['away']['name']} at {g['home']['name']}",
                    "summary": g.get("recap", ""), "news": []}
        try:
            articles = fetch(NEWS.format(path=path)).get("articles", [])
        except Exception as error:
            print(f"[warn] {league} news: {error}", file=sys.stderr)
            continue
        for a in articles:
            published = a.get("published", "")
            try:
                when = dt.datetime.fromisoformat(published.replace("Z", "+00:00"))
            except ValueError:
                continue
            if when < since or not a.get("headline") or a["headline"] in seen or sensitive(f"{a['headline']} {a.get('description', '')}"):
                continue
            seen.add(a["headline"])
            item = {"headline": a["headline"], "description": a.get("description", ""), "published": published[:16],
                    "id": str(a.get("id") or "") if a.get("type") != "Media" else "",   # a clip has no text to read
                    "url": ((a.get("links") or {}).get("web") or {}).get("href", "")}
            events, teams = _ids(a, "event"), _ids(a, "team")
            # A story is a match when ESPN tags one (even one older than the scoreboards read), else a team,
            # else a player (tennis, golf, fighting), else the article by itself.
            players = _ids(a, "athlete")
            key = (f"{path}:{events[0]}" if events else f"{path}:team:{teams[0]}" if teams else
                   f"{path}:athlete:{players[0]}" if players else f"{path}:news:{a.get('id') or a['headline']}")
            if events and path == "soccer/all":   # the same match in its own league
                key = next((k for k, s in stories.items() if s["event"] == events[0] and k.startswith("soccer/")), key)
            stories.setdefault(key, {"key": key, "league": league, "path": path, "event": events[0] if events else None,
                                     "team": teams[0] if teams else None, "teams": _team_names(a), "score": "", "date": "",
                                     "team_ids": teams, "title": a["headline"], "summary": a.get("description", ""), "news": []})
            if teams and not events:   # news about a club, which can outlive the match it is filed under
                item["club"] = [teams[0], next(iter(_team_names(a)), "")]
            stories[key]["news"].append(item)
            for team in teams:
                stories[key].setdefault("mentions", {})[team] = stories[key].get("mentions", {}).get(team, 0) + 1
    stories = {s["key"]: s for s in _merge_events(list(stories.values()))}
    # News about a team that played in the last few days belongs to its latest game.
    for key in [k for k, s in stories.items() if ":team:" in k]:
        s = stories[key]
        sport = s["path"].split("/")[0]   # a club has one id in every competition
        games = [g for g in stories.values() if g["event"] and g["path"].split("/")[0] == sport and s["team"] in g.get("team_ids", [])]
        if games:
            game = max(games, key=lambda g: g.get("date", ""))
            game["news"] += [n for n in s["news"] if n["headline"] not in {m["headline"] for m in game["news"]}]
            game.setdefault("mentions", {})[s["team"]] = game.get("mentions", {}).get(s["team"], 0) + len(s["news"])
            del stories[key]
    for s in stories.values():  # the team the news is about, for its results and the table
        mentioned = {k: v for k, v in s.pop("mentions", {}).items() if not s.get("team_ids") or k in s["team_ids"]}
        if mentioned:
            s["team"] = max(mentioned, key=mentioned.get)
    out = list(stories.values())
    for s in out:
        s["heat"] = 2 * len(s["news"]) + (1 if s["summary"] else 0)
    out.sort(key=lambda s: -s["heat"])
    per_league: dict[str, int] = {}
    shortlist = []
    for s in out:
        if s["heat"] and per_league.get(s["league"], 0) < (2 if is_american(s) else 5):
            per_league[s["league"]] = per_league.get(s["league"], 0) + 1
            shortlist.append(s)
    return world_first(shortlist, 26, 5)


def world_first(stories: list[dict], most: int, american: int) -> list[dict]:
    """The stories in their order, but the first is one China and Britain both follow, and American ones are few and last."""
    us = [s for s in stories if is_american(s)][:american]
    world = [s for s in stories if not is_american(s)][:most - len(us)]
    first = next((i for i, s in enumerate(world) if s["league"] not in NEVER_FIRST), 0)
    return [world[first]] + world[:first] + world[first + 1:] + us if world else us


PROMPT = """You pick stories for "Bounce Back", a daily 2-3 minute cartoon stand-up comedy show about sport.
The host, Max, is an armchair fan. The audience is the whole world, above all China, Britain and the
rest of Europe and Asia: mostly casual viewers, not Americans. One story per episode. The goal is
a short that makes people stop scrolling, laugh, and comment, so it earns views.

From the candidate stories below (JSON), choose the {n} with the most comedy potential and buzz
today. Prefer stories a casual fan gets in one line: a giant brought low, an absurd number, an
upset, a streak, a record, a drama, a famous name. Avoid stories that are only about an injury,
a death, a crime, or someone's private life.

Balance matters. Choose stories people know in Beijing, London and Lagos: big football clubs, Messi,
Neymar, Formula 1, tennis stars, a cricket shock. Cover at least three different sports when the
candidates allow, and at most three stories from one league. At most two may come from American
leagues (NBA, NFL, NHL, college sport, MLS), only when someone outside America would care, and never first.
The first story becomes today's episode in English and Chinese: make it one that casual fans in both China
and Britain already care about (a big football club or star, Formula 1, tennis), not cricket.

A candidate with "made_before" is a club that had an episode about that match that day. Choose it only when its news
is a new event (a manager sacked, a star sold), never for more talk about the same match.

Use ONLY the facts in the candidates; never add a number, name or claim that is not there.
Jokes may be about the situation, the numbers and the host himself, never mean about a player.
Give each story its own kind of joke, about that story: compare it with everyday life anywhere
(work, trains, takeaway, families, phones), never with jogging or running.

Answer JSON: {{"topics": [{{"key": "<candidate key>", "title": "<short punchy topic title>",
"why": "<one sentence: why people care today>", "angle": "<the comedy premise, one sentence>",
"hook": "<on-screen hook, at most 7 words, capitals>", "joke": "<one sample joke Max could say>"}}]}}
Best first.

Candidates:
{candidates}
"""


def suggest(stories: list[dict]) -> list[dict]:
    """The stories to email, best first, with Ollama's angles when a key is set."""
    by_key = {s["key"]: s for s in stories}
    if llm.available() and stories:
        compact = [{k: s[k] for k in ("key", "league", "teams", "score", "title", "summary")} | {"news": [n["headline"] + ": " + n["description"] for n in s["news"][:6]]}
                   | ({"made_before": s["made_before"]} if s.get("made_before") else {})
                   for s in stories]
        try:
            answer = llm.chat_json(PROMPT.format(n=SHOW, candidates=json.dumps(compact, ensure_ascii=False, indent=1)))
            chosen = []
            for t in answer.get("topics", []):
                if t.get("key") in by_key and t["key"] not in {c["key"] for c in chosen}:
                    chosen.append(by_key[t["key"]] | {k: str(t.get(k) or "").strip() for k in ("why", "angle", "hook", "joke")}
                                  | {"title": str(t.get("title") or "").strip() or by_key[t["key"]]["title"]})
            if chosen:
                chosen = world_first(chosen, SHOW, US_MAX)
                spare = [s | {"why": "", "angle": "", "hook": "", "joke": ""} for s in world_first(stories, SHOW, 0) if s["key"] not in {c["key"] for c in chosen}]
                return world_first(chosen + spare[:SHOW - len(chosen)], SHOW, US_MAX)
            print("[warn] the model chose no known story; listing by news volume", file=sys.stderr)
        except Exception as error:
            print(f"[warn] Ollama: {error}; listing by news volume", file=sys.stderr)
    return [s | {"why": "", "angle": "", "hook": "", "joke": ""} for s in world_first(stories, SHOW, US_MAX)]


def language(text: str, default: str = "all") -> str:
    """all, en or zh from the switch's value; a word it doesn't know never stops the show."""
    word = (text or "").strip().lower()
    if word and word not in LANGUAGE_WORDS:
        print(f"[warn] unknown language {text!r}; using {LANGUAGES[default]}", file=sys.stderr)
    return LANGUAGE_WORDS.get(word, default)


def _days_since(marked: str, today: dt.date | None) -> int:
    """How long ago a story was made; 0 without a readable date or a day to count from, so it still counts as made."""
    try:
        return (today - dt.date.fromisoformat(marked)).days if marked and today else 0
    except ValueError:
        return 0


def done_stories(text: str, episodes: Path = EPISODES, *, today: dt.date | None = None) -> set[str]:
    """Stories already made: the keys marked in earlier pull requests, and the games of one-story episodes here.
    A match is made once, and once more if the first episode came before it was played. A team, a player or other news can be a story again NEWS_DAYS days after the last one."""
    done = set()
    for key, marked in re.findall(rf"<!-- {DONE} (\S+)(?: (\d{{4}}-\d{{2}}-\d{{2}}))? -->", text):
        if key.endswith(BEFORE):
            done.add(f"before:{_event_id({'key': key.removesuffix(BEFORE)})}")
        elif event := _event_id({"key": key}):   # the same match may come from another league's feed next time
            done |= {key, f"event:{event}"}
        elif _days_since(marked, today) <= NEWS_DAYS:
            done.add(key)
    for path in episodes.glob("*/facts.json"):
        games = json.loads(path.read_text(encoding="utf-8")).get("games", [])
        if len(games) == 1:
            done.add(f"event:{games[0]['id']}")
    return done


def is_done(story: dict, done: set[str]) -> bool:
    event = _event_id(story)
    return story["key"] in done or f"event:{event}" in done or (not story.get("score") and f"before:{event}" in done)


def made_days(text: str, episodes: Path = EPISODES) -> dict[str, str]:
    """The day each match's last episode was made, by the match's id."""
    made = [(_event_id({"key": key.removesuffix(BEFORE)}), day) for key, day in re.findall(rf"<!-- {DONE} (\S+) (\d{{4}}-\d{{2}}-\d{{2}}) -->", text)]
    for path in episodes.glob("*/facts.json"):
        games = json.loads(path.read_text(encoding="utf-8")).get("games", [])
        if len(games) == 1 and re.match(r"\d{4}-\d{2}-\d{2}", path.parent.name):
            made.append((str(games[0]["id"]), path.parent.name[:10]))
    return {event: max(day for other, day in made if other == event) for event, _ in made if event}


def still_to_make(stories: list[dict], done: set[str], days: dict[str, str]) -> list[dict]:
    """The stories without those already made. News about a club that came after its match's episode is a story of its own,
    listed last, with the day and the title of that episode's match in "made_before"."""
    out, again = [], []
    for s in stories:
        if not is_done(s, done):
            out.append(s)
            continue
        day = days.get(_event_id(s) or "")
        clubs: dict[str, list[dict]] = {}
        for n in s["news"]:
            if day and n.get("club") and n["published"] > day + GATHERED:
                clubs.setdefault(n["club"][0], []).append(n)
        for club, news in clubs.items():
            news.sort(key=lambda n: n["published"], reverse=True)
            fresh = s | {"key": f"{s['path']}:team:{club}", "event": None, "team": club, "team_ids": [club], "teams": [news[0]["club"][1]],
                         "score": "", "date": "", "title": news[0]["headline"], "summary": news[0]["description"], "news": news,
                         "made_before": f"{day}: {s['title']}"}
            if not is_done(fresh, done):
                again.append(fresh)
    return out + again


def markdown(day: dt.date, topics: list[dict], lang: str = "all") -> str:
    out = ["Today's stories for a **Bounce Back** stand-up episode, best first.", "",
           f"**Story 1 is being made now** (or the next one, if its script does not pass the checks), language: **{LANGUAGES[lang]}**. The pull request will be linked in a comment here for you to review.", "",
           "**For another story, reply to this issue with `/pick <number>`**, for example `/pick 2`. "
           "Add a language to change it (`/pick 2 chinese`, `english` or `all`), and a note to steer the jokes: "
           "`/pick 2 chinese focus on the manager`.", ""]
    for i, t in enumerate(topics, 1):
        out += [f"### {i}. {t['title']}", "", f"*{t['league']}*" + (f" · {t['score']}" if t["score"] else ""), ""]
        for label, key in (("Why it's hot", "why"), ("Comedy angle", "angle"), ("Hook", "hook"), ("Sample joke", "joke")):
            if t.get(key):
                out.append(f"- **{label}:** {t[key]}")
        if not t.get("angle"):
            out.append(f"- **Story:** {t['summary'] or t['title']}")
        links = [f"[{n['headline']}]({n['url']})" for n in t["news"][:3] if n.get("url")]
        if links:
            out.append("- **Sources:** " + " · ".join(links))
        out.append("")
    if not any(t.get("angle") for t in topics):
        out += ["*No comedy angles today: OLLAMA_API_KEY is not set or the model did not answer, so these are ranked by news volume.*", ""]
    data = json.dumps([{k: t.get(k) for k in ("key", "league", "path", "event", "team", "teams", "score", "title", "summary", "why", "angle", "hook", "joke", "news")} for t in topics],
                      ensure_ascii=False).replace("--", "\\u002d\\u002d")
    out += [f"<!-- {MARK} {day.isoformat()} {lang}", data, "-->", ""]
    return "\n".join(out)


def read_topics(body: str) -> tuple[str, str, list[dict]]:
    """(the day, the language chosen for it, its stories)."""
    found = re.search(rf"<!-- {MARK} (\d{{4}}-\d{{2}}-\d{{2}})(?: (all|en|zh))?\r?\n(.*?)\r?\n-->", body, re.S)
    if not found:
        raise SystemExit("this issue has no Bounce Back topics data")
    return found.group(1), found.group(2) or "all", json.loads(found.group(3))


def parse_pick(comment: str) -> tuple[int, str, str]:
    """(number, language or "", note) from "/pick 2 chinese focus on the manager"."""
    found = re.match(r"\s*/pick\s+#?(\d+)\s*(.*)", comment, re.S)
    if not found:
        raise SystemExit("write /pick <number>, e.g. /pick 2")
    note = found.group(2).strip()
    first, rest = (note.split(None, 1) + ["", ""])[:2]
    lang = LANGUAGE_WORDS.get(first.strip(":,.，：。").lower(), "")
    return int(found.group(1)), lang, (rest if lang else note).strip()[:500]


def slug(text: str) -> str:
    words = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return words if len(words) <= 40 else words[:41].rsplit("-", 1)[0]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("find")
    f.add_argument("--date", help="today, YYYY-MM-DD (default: today in UTC)")
    f.add_argument("--out-dir", required=True)
    f.add_argument("--language", default="", help="All (default), English or Chinese")
    f.add_argument("--done", type=Path, help="earlier pull requests' and issue comments' text, whose stories are left out")
    p = sub.add_parser("pick")
    p.add_argument("--body-file", required=True, help="the topics issue body")
    p.add_argument("--comment", default="", help="the /pick comment (or use --pick)")
    p.add_argument("--pick", type=int)
    p.add_argument("--note", default="")
    p.add_argument("--language", default="", help="All, English or Chinese (default: the one chosen for that day's topics)")
    p.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if args.command == "find":
        day = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(dt.timezone.utc).date()
        earlier = args.done.read_text(encoding="utf-8") if args.done and args.done.exists() else ""
        topics = suggest(still_to_make(gather(day), done_stories(earlier, today=day), made_days(earlier)))
        out = Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "topics.json").write_text(json.dumps(topics, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        (out / "topics.md").write_text(markdown(day, topics, language(args.language)), encoding="utf-8")
        print(f"{len(topics)} topics -> {out}")
        return 0 if topics else 1
    day, chosen, topics = read_topics(Path(args.body_file).read_text(encoding="utf-8"))
    number, lang, note = (args.pick, "", args.note) if args.pick else parse_pick(args.comment)
    if not 1 <= number <= len(topics):
        raise SystemExit(f"pick a number from 1 to {len(topics)}")
    topic = topics[number - 1] | {"number": number, "note": note or args.note, "date": day,
                                  "language": lang or language(args.language, chosen)}
    topic["episode"] = f"{day}-{slug(topic['title'])}"
    Path(args.out).write_text(json.dumps(topic, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"picked {number}: {topic['title']} -> episode {topic['episode']}, language {LANGUAGES[topic['language']]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
