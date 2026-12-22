"""Find today's sports stories for Bounce Back and suggest the stand-up angles; parse the pick.

    python topics.py find --out-dir out/            # topics.json + topics.md (the issue body)
    python topics.py pick --body-file issue.md --pick 3 --out topic.json

find: reads the last two days of final scores (feed.py's leagues) and the latest ESPN news
for each league, groups them into stories (a match with its recap and the news about it, or a
team's news), and asks Ollama to choose the best eight for a stand-up set: why the story is hot,
the comedy angle, an on-screen hook and a sample joke. Without OLLAMA_API_KEY it still lists the
stories, ranked by how much news they have, and leaves the angles to you.

topics.md ends with the stories as JSON in an HTML comment, so a "/pick N" reply on the issue
can be turned into the story to collect facts for (pick).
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
from feed import LEAGUES, SCOREBOARD, get_json, parse  # noqa: E402

NEWS = "https://site.api.espn.com/apis/site/v2/sports/{path}/news?limit=40"
MARK = "bounce-back-topics"
SHOW = 8
# A comedy show leaves these alone: they never reach the topics, the facts or the model.
SENSITIVE = re.compile(r"\b(indict\w*|arrest\w*|charged|charges|domestic|violen\w*|assault\w*|abus\w*|police|court|lawsuit|"
                       r"sued|trial|prison|jail\w*|dies|died|death|dead|killed|suicide|shooting|gun|cancer|DUI|harass\w*|"
                       r"gambling|betting probe|investigation)\b", re.I)


def _ids(article: dict, kind: str) -> list[str]:
    out = []
    for c in article.get("categories", []):
        if c.get("type") == kind:
            value = c.get(f"{kind}Id") or (c.get(kind) or {}).get("id")
            if value:
                out.append(str(value))
    return out


def _team_names(article: dict) -> list[str]:
    return [(c.get("team") or {}).get("description", "") for c in article.get("categories", []) if c.get("type") == "team"]


def gather(today: dt.date, fetch=get_json, hours: int = 48) -> list[dict]:
    """Every story worth a look: matches with their news, then teams with news but no match."""
    since = dt.datetime.combine(today, dt.time(), dt.timezone.utc) - dt.timedelta(hours=hours - 24)
    stories: dict[str, dict] = {}
    for league, path in LEAGUES.items():
        for day in (today - dt.timedelta(days=2), today - dt.timedelta(days=1), today):
            try:
                finals, _ = parse(fetch(SCOREBOARD.format(path=path, yyyymmdd=day.strftime("%Y%m%d"))), league)
            except Exception as error:  # one league failing must not stop the list
                print(f"[warn] {league} scoreboard {day}: {error}", file=sys.stderr)
                continue
            for g in finals:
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
            if when < since or not a.get("headline") or SENSITIVE.search(f"{a['headline']} {a.get('description', '')}"):
                continue
            item = {"headline": a["headline"], "description": a.get("description", ""), "published": published[:16],
                    "url": ((a.get("links") or {}).get("web") or {}).get("href", "")}
            events, teams = _ids(a, "event"), _ids(a, "team")
            # A story is a match when ESPN tags one (even one older than the scoreboards read), else a team.
            key = f"{path}:{events[0]}" if events else (f"{path}:team:{teams[0]}" if teams else None)
            if key is None:
                continue
            stories.setdefault(key, {"key": key, "league": league, "path": path, "event": events[0] if events else None,
                                     "team": teams[0] if teams else None, "teams": _team_names(a), "score": "", "date": "",
                                     "team_ids": teams, "title": a["headline"], "summary": a.get("description", ""), "news": []})
            stories[key]["news"].append(item)
            for team in teams:
                stories[key].setdefault("mentions", {})[team] = stories[key].get("mentions", {}).get(team, 0) + 1
    # News about a team that played in the last few days belongs to its latest game.
    for key in [k for k, s in stories.items() if ":team:" in k]:
        s = stories[key]
        games = [g for g in stories.values() if g["event"] and g["path"] == s["path"] and s["team"] in g.get("team_ids", [])]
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
        if s["heat"] and per_league.get(s["league"], 0) < 5:
            per_league[s["league"]] = per_league.get(s["league"], 0) + 1
            shortlist.append(s)
    return shortlist[:24]


PROMPT = """You pick stories for "Bounce Back", a daily 2-3 minute cartoon stand-up comedy show about sport.
The host, Max, is an armchair fan who has never finished a jog. One story per episode. The goal is
a short that makes people stop scrolling, laugh, and comment, so it earns views.

From the candidate stories below (JSON), choose the {n} with the most comedy potential and buzz
today. Prefer stories a casual fan gets in one line: a giant brought low, an absurd number, an
upset, a streak, a record, a drama, a famous name. Avoid stories that are only about an injury,
a death, a crime, or someone's private life.

Use ONLY the facts in the candidates; never add a number, name or claim that is not there.
Jokes may be about the situation, the numbers and the host himself, never mean about a player.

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
                   for s in stories]
        try:
            answer = llm.chat_json(PROMPT.format(n=SHOW, candidates=json.dumps(compact, ensure_ascii=False, indent=1)))
            chosen = []
            for t in answer.get("topics", []):
                if t.get("key") in by_key and t["key"] not in {c["key"] for c in chosen}:
                    chosen.append(by_key[t["key"]] | {k: str(t.get(k, "")).strip() for k in ("title", "why", "angle", "hook", "joke")})
            if chosen:
                return chosen[:SHOW]
            print("[warn] the model chose no known story; listing by news volume", file=sys.stderr)
        except Exception as error:
            print(f"[warn] Ollama: {error}; listing by news volume", file=sys.stderr)
    return [s | {"why": "", "angle": "", "hook": "", "joke": ""} for s in stories[:SHOW]]


def markdown(day: dt.date, topics: list[dict]) -> str:
    out = [f"Today's stories for a **Bounce Back** stand-up episode, best first. Pick one and Max gets a 2–3 minute set out of it.", "",
           "**To make an episode, reply to this issue with `/pick <number>`**, for example `/pick 2`. "
           "Add a note after it to steer the jokes: `/pick 2 focus on the manager`.", ""]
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
    out += [f"<!-- {MARK} {day.isoformat()}", data, "-->", ""]
    return "\n".join(out)


def read_topics(body: str) -> tuple[str, list[dict]]:
    found = re.search(rf"<!-- {MARK} (\d{{4}}-\d{{2}}-\d{{2}})\n(.*?)\n-->", body, re.S)
    if not found:
        raise SystemExit("this issue has no Bounce Back topics data")
    return found.group(1), json.loads(found.group(2))


def parse_pick(comment: str) -> tuple[int, str]:
    found = re.match(r"\s*/pick\s+#?(\d+)\s*(.*)", comment, re.S)
    if not found:
        raise SystemExit("write /pick <number>, e.g. /pick 2")
    return int(found.group(1)), found.group(2).strip()[:500]


def slug(text: str) -> str:
    words = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return words if len(words) <= 40 else words[:41].rsplit("-", 1)[0]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("find")
    f.add_argument("--date", help="today, YYYY-MM-DD (default: today in UTC)")
    f.add_argument("--out-dir", required=True)
    p = sub.add_parser("pick")
    p.add_argument("--body-file", required=True, help="the topics issue body")
    p.add_argument("--comment", default="", help="the /pick comment (or use --pick)")
    p.add_argument("--pick", type=int)
    p.add_argument("--note", default="")
    p.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if args.command == "find":
        day = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(dt.timezone.utc).date()
        topics = suggest(gather(day))
        out = Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "topics.json").write_text(json.dumps(topics, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        (out / "topics.md").write_text(markdown(day, topics), encoding="utf-8")
        print(f"{len(topics)} topics -> {out}")
        return 0 if topics else 1
    day, topics = read_topics(Path(args.body_file).read_text(encoding="utf-8"))
    number, note = (args.pick, args.note) if args.pick else parse_pick(args.comment)
    if not 1 <= number <= len(topics):
        raise SystemExit(f"pick a number from 1 to {len(topics)}")
    topic = topics[number - 1] | {"number": number, "note": note or args.note, "date": day}
    topic["episode"] = f"{day}-{slug(topic['title'])}"
    Path(args.out).write_text(json.dumps(topic, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"picked {number}: {topic['title']} -> episode {topic['episode']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
