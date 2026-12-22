"""Collect the facts for a one-story episode from ESPN: a match, its report, the table and a team's results.

    python shows/sports-daily/tools/story.py --league soccer/eng.1 --event 401879204 --team 360 \
        --out shows/sports-daily/episodes/2026-12-22-man-united/facts.json
    python shows/sports-daily/tools/story.py --topic topic.json --out .../facts.json   # a story picked with topics.py

Every part is optional except the league: with no match (a story about a team), facts.json has
the team's news, the table and its results. --topic adds the picked story's news items.

facts.json keeps the match in the same shape as feed.py's games (so the script can name it),
plus "sections" for the fact sheet: the goals and cards, the match report paragraphs, the
league table and the team's league results. Every claim in the script must be in here.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from feed import get_json  # noqa: E402
from topics import sensitive  # noqa: E402

API = "https://site.api.espn.com/apis"
ARTICLE = "https://content.core.api.espn.com/v1/sports/news/{id}"


def match(summary: dict, league: str, event: str) -> dict:
    comp = summary["header"]["competitions"][0]
    sides = {c["homeAway"]: c for c in comp["competitors"]}
    team = lambda s: {"name": s["team"]["displayName"], "short": s["team"].get("shortDisplayName", s["team"]["displayName"]),
                      "score": s.get("score", ""), "record": "", "leaders": {}}
    headline = (summary.get("article") or {}).get("headline") or ""
    text = report(summary)
    return {"id": event, "league": league, "date": comp.get("date", "")[:10], "home": team(sides["home"]), "away": team(sides["away"]),
            "status": comp.get("status", {}).get("type", {}).get("detail", "FT"),
            "recap_title": "" if sensitive(headline) else headline, "recap": text[0] if text else ""}


def report(summary: dict) -> list[str]:
    """The match report's paragraphs, without those a comedy show leaves alone."""
    return [p for p in paragraphs((summary.get("article") or {}).get("story") or "") if not sensitive(p)]


def paragraphs(story: str) -> list[str]:
    lines = [html.unescape(re.sub(r"<[^>]+>", "", p)).strip() for p in re.split(r"</p>", story)]
    return [p for p in lines if p]


def events(summary: dict) -> list[str]:
    keep = ("Goal", "Penalty", "Card", "Own Goal")
    out = []
    for e in summary.get("keyEvents", []) or []:
        kind = e.get("type", {}).get("text", "")
        if any(k in kind for k in keep) and e.get("text"):
            out.append(f"{e.get('clock', {}).get('displayValue', '')} {e['text']}")
    return out


def stats(summary: dict) -> list[str]:
    names = {"possessionPct": "possession %", "totalShots": "shots", "shotsOnTarget": "on target", "wonCorners": "corners", "yellowCards": "yellow cards"}
    out = []
    for t in summary.get("boxscore", {}).get("teams", []):
        s = {x["name"]: x.get("displayValue") for x in t.get("statistics", [])}
        out.append(f"{t['team']['displayName']}: " + ", ".join(f"{label} {s[k]}" for k, label in names.items() if k in s))
    return out


def table(standings: dict) -> list[str]:
    """Soccer: one ranked line per team. Formula 1: drivers, then teams. Other sports: each conference, best record first."""
    out = []
    for child in standings.get("children", []):
        entries = [((e.get("team") or e.get("athlete"))["displayName"], {x["name"]: x.get("displayValue") for x in e["stats"]}) for e in child["standings"]["entries"]]
        if entries and all(s.get("rank") and s.get("points") for _, s in entries):
            lines = [f"{s.get('rank')}. {name}: played {s.get('gamesPlayed')}, won {s.get('wins')}, drawn {s.get('ties')}, "
                     f"lost {s.get('losses')}, goals {s.get('pointsFor')}-{s.get('pointsAgainst')}, {s.get('points')} points" for name, s in entries]
            out += sorted(lines, key=lambda line: int(line.split(".")[0]))
            continue
        if entries and all(s.get("rank") and s.get("championshipPts") for _, s in entries):
            out += [f"{child.get('name', '')}: {s['rank']}. {name}: {s['championshipPts']} points"
                    for name, s in sorted(entries, key=lambda e: int(e[1]["rank"]))]
            continue
        def pct(s):
            try:
                return float(s.get("winPercent") or 0)
            except ValueError:
                return 0.0
        for name, s in sorted(entries, key=lambda e: -pct(e[1])):
            parts = [f"record {s['overall']}" if s.get("overall") else f"won {s.get('wins')}, lost {s.get('losses')}"]
            parts += [f"{label} {s[k]}" for k, label in (("points", "points"), ("streak", "streak"), ("pointsFor", "scored"), ("pointsAgainst", "conceded")) if s.get(k)]
            out.append(f"{child.get('name', '')}: {name}: " + ", ".join(parts))
    return out


def articles(topic: dict, fetch=get_json) -> list[dict]:
    """The full text of the story's newest articles: most of the facts when there is no match (F1, cricket, tennis, a transfer)."""
    out = []
    for item in [n for n in topic.get("news", []) if n.get("id")][:3]:
        try:
            answer = fetch(ARTICLE.format(id=item["id"]))
            text = (answer.get("headlines") or [{}])[0].get("story", "")
        except Exception as error:
            print(f"[warn] article {item['id']}: {error}", file=sys.stderr)
            continue
        lines = [p for p in paragraphs(text) if not sensitive(p)][:16]
        if lines:
            out.append({"title": f"Article: {item['headline']} ({item.get('published', '')[:10]})", "lines": lines})
    return out


def news(topic: dict) -> list[str]:
    return [f"{n.get('published', '')[:10]} {n['headline']}: {n.get('description', '')}".strip(": ") for n in topic.get("news", [])]


def results(schedule: dict) -> list[str]:
    out = []
    for e in schedule.get("events", []):
        c = e["competitions"][0]
        if not c["status"]["type"].get("completed"):
            continue
        sides = {x["homeAway"]: x for x in c["competitors"]}
        score = lambda s: s["score"]["displayValue"] if isinstance(s.get("score"), dict) else s.get("score")
        out.append(f"{e['date'][:10]}: {sides['home']['team']['displayName']} {score(sides['home'])}, {sides['away']['team']['displayName']} {score(sides['away'])}")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--topic", help="a story picked with topics.py pick (fills --league, --event, --team and --name)")
    parser.add_argument("--league", help="ESPN sport/league path, e.g. soccer/eng.1")
    parser.add_argument("--event", help="ESPN event id of the match")
    parser.add_argument("--team", help="ESPN team id whose results to include")
    parser.add_argument("--name", default="", help="league name for the fact sheet, e.g. 'Premier League'")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    topic = json.loads(Path(args.topic).read_text(encoding="utf-8")) if args.topic else {}
    league = args.league or topic.get("path")
    event = args.event or topic.get("event")
    team_id = args.team or topic.get("team")
    name = args.name or topic.get("league") or league
    if not league:
        parser.error("give --league or --topic")
    sections, games = [], []
    game = None
    if event:
        try:
            summary = get_json(f"{API}/site/v2/sports/{league}/summary?event={event}")
            if summary["header"]["competitions"][0].get("status", {}).get("type", {}).get("completed"):
                game = match(summary, name, str(event))
            elif topic.get("news"):   # a preview, or a match being played: no score to joke about yet
                print(f"[warn] match {event} is not over; using the news", file=sys.stderr)
            else:
                raise SystemExit(f"match {event} is not over, and there is no news about it")
        except Exception as error:   # a race or a tournament is not a match with two sides
            if not topic.get("news"):
                raise
            print(f"[warn] match {event}: {type(error).__name__} {error}; using the news", file=sys.stderr)
    if game:
        games.append(game)
        sections += [
            {"title": f"{game['home']['name']} {game['home']['score']}, {game['away']['name']} {game['away']['score']}: key moments", "lines": events(summary)},
            {"title": "Match statistics", "lines": stats(summary)},
            {"title": f"Match report: {game['recap_title']}", "lines": report(summary)},
        ]
    if topic.get("news"):
        sections.append({"title": "News", "lines": news(topic)})
        sections += articles(topic)
    if not league.startswith("cricket/"):   # its table is an old tournament's
        try:
            sections.append({"title": "Standings", "lines": table(get_json(f"{API}/v2/sports/{league}/standings"))})
        except Exception as error:  # some leagues (college) have no standings feed
            print(f"[warn] standings: {error}", file=sys.stderr)
    if team_id:
        try:
            schedule = get_json(f"{API}/site/v2/sports/{league}/teams/{team_id}/schedule")
            sections.append({"title": f"{schedule.get('team', {}).get('displayName', 'Team')}: results this season", "lines": results(schedule)})
        except Exception as error:  # cricket and Formula 1 teams have none in this shape
            print(f"[warn] schedule: {type(error).__name__} {error}", file=sys.stderr)
    sections = [s for s in sections if s["lines"]]
    day = games[0]["date"] if games else topic.get("date", dt.date.today().isoformat())
    facts = {
        "from": day, "to": day,
        "fetched": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "source": f"{API}/…/{league}/(summary, news, standings, team schedule)",
        "rule": "Every number, quote and claim in the script comes from this file.",
        "story": {k: topic[k] for k in ("title", "why", "angle", "hook", "joke", "note") if topic.get(k)},
        "games": games, "not_final": [], "sections": sections,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{topic.get('title') or (games[0]['recap_title'] if games else league)} -> {args.out} "
          f"({sum(len(s['lines']) for s in sections)} fact lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
