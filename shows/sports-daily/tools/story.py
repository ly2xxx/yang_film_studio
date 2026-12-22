"""Collect the facts for a one-story episode from ESPN: a match, its report, the table and a team's results.

    python shows/sports-daily/tools/story.py --league soccer/eng.1 --event 401879204 --team 360 \
        --out shows/sports-daily/episodes/2026-12-22-man-united/facts.json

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

from feed import get_json

API = "https://site.api.espn.com/apis"


def match(summary: dict, league: str, event: str) -> dict:
    comp = summary["header"]["competitions"][0]
    sides = {c["homeAway"]: c for c in comp["competitors"]}
    team = lambda s: {"name": s["team"]["displayName"], "short": s["team"].get("shortDisplayName", s["team"]["displayName"]),
                      "score": s.get("score", ""), "record": "", "leaders": {}}
    article = summary.get("article") or {}
    paragraphs = report(summary)
    return {"id": event, "league": league, "date": comp.get("date", "")[:10], "home": team(sides["home"]), "away": team(sides["away"]),
            "status": comp.get("status", {}).get("type", {}).get("detail", "FT"),
            "recap_title": article.get("headline", ""), "recap": paragraphs[0] if paragraphs else ""}


def report(summary: dict) -> list[str]:
    story = (summary.get("article") or {}).get("story", "")
    paragraphs = [html.unescape(re.sub(r"<[^>]+>", "", p)).strip() for p in re.split(r"</p>", story)]
    return [p for p in paragraphs if p]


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
    out = []
    for child in standings.get("children", []):
        for e in child["standings"]["entries"]:
            s = {x["name"]: x.get("displayValue") for x in e["stats"]}
            out.append(f"{s.get('rank')}. {e['team']['displayName']}: played {s.get('gamesPlayed')}, won {s.get('wins')}, drawn {s.get('ties')}, "
                       f"lost {s.get('losses')}, goals {s.get('pointsFor')}-{s.get('pointsAgainst')}, {s.get('points')} points")
    return sorted(out, key=lambda line: int(line.split(".")[0]))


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
    parser.add_argument("--league", required=True, help="ESPN sport/league path, e.g. soccer/eng.1")
    parser.add_argument("--event", required=True, help="ESPN event id of the match")
    parser.add_argument("--team", help="ESPN team id whose league results to include")
    parser.add_argument("--name", default="", help="league name for the fact sheet, e.g. 'Premier League'")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    summary = get_json(f"{API}/site/v2/sports/{args.league}/summary?event={args.event}")
    standings = get_json(f"{API}/v2/sports/{args.league}/standings")
    game = match(summary, args.name or args.league, args.event)
    sections = [
        {"title": f"{game['home']['name']} {game['home']['score']}, {game['away']['name']} {game['away']['score']}: goals and cards", "lines": events(summary)},
        {"title": "Match statistics", "lines": stats(summary)},
        {"title": f"Match report: {game['recap_title']}", "lines": report(summary)},
        {"title": "League table", "lines": table(standings)},
    ]
    if args.team:
        schedule = get_json(f"{API}/site/v2/sports/{args.league}/teams/{args.team}/schedule")
        sections.append({"title": f"{schedule.get('team', {}).get('displayName', 'Team')}: league results", "lines": results(schedule)})
    facts = {
        "from": game["date"], "to": game["date"],
        "fetched": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "source": f"{API}/…/{args.league}/(summary, standings, team schedule)",
        "rule": "Every number, quote and claim in the script comes from this file.",
        "games": [game], "not_final": [], "sections": sections,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{game['recap_title']} -> {args.out} ({sum(len(s['lines']) for s in sections)} fact lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
