"""Fetch the finals of several sports over a few days from ESPN's public scoreboards into facts.json.

Only games ESPN marks final go into "games"; anything still being played is listed under
"not_final" and never reaches the script. Each game keeps its status (OT, FT, …), the
box-score leaders where ESPN gives them and the news-agency recap line, so every number
and every claim in a script can be traced back.

    python shows/nba-daily/tools/feed.py --from 2026-12-19 --to 2026-12-21 \
        --out shows/nba-daily/episodes/2026-12-22/facts.json

(The NBA's own cdn.nba.com feed refuses automated requests, so ESPN is the source.)
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import sys
import urllib.request
from pathlib import Path

SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard?dates={yyyymmdd}"

LEAGUES = {
    "NFL": "football/nfl",
    "NBA": "basketball/nba",
    "NHL": "hockey/nhl",
    "Premier League": "soccer/eng.1",
    "LaLiga": "soccer/esp.1",
    "College football": "football/college-football",
}


def get_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "bounce-back-feed/0.2", "Accept": "application/json", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
        if response.headers.get("Content-Encoding") == "gzip" or body[:2] == b"\x1f\x8b":
            body = gzip.decompress(body)
        return json.loads(body)


def _team(side: dict) -> dict:
    leaders = {}
    for group in side.get("leaders", []):
        if group.get("leaders"):
            top = group["leaders"][0]
            leaders[group.get("name", "")] = {"player": top.get("athlete", {}).get("displayName", ""), "value": top.get("displayValue", "")}
    records = side.get("records") or [{}]
    return {
        "name": side["team"]["displayName"],
        "team_id": str(side["team"].get("id", "")),
        "short": side["team"].get("shortDisplayName", side["team"]["displayName"]),
        "score": side.get("score", ""),
        "record": records[0].get("summary", ""),
        "leaders": leaders,
    }


def parse(board: dict, league: str) -> tuple[list[dict], list[dict]]:
    finals, not_final = [], []
    for event in board.get("events", []):
        competition = (event.get("competitions") or [{}])[0]
        status = competition.get("status", event.get("status", {})).get("type", {})
        sides = {s["homeAway"]: s for s in competition.get("competitors", [])}
        if set(sides) != {"home", "away"}:
            continue
        game = {"id": event.get("id", ""), "league": league, "date": event.get("date", "")[:10], "home": _team(sides["home"]), "away": _team(sides["away"])}
        if not status.get("completed"):
            not_final.append(game | {"status": status.get("description", "")})
            continue
        headline = (competition.get("headlines") or [{}])[0]
        game["status"] = status.get("detail", "Final")
        game["recap_title"] = headline.get("shortLinkText", "")
        game["recap"] = headline.get("description", "").lstrip("— ").strip()
        finals.append(game)
    return finals, not_final


def build(first: dt.date, last: dt.date, leagues: dict[str, str] = LEAGUES, fetch=get_json) -> dict:
    games, not_final, sources, seen = [], [], [], set()
    day = first
    while day <= last:
        for league, path in leagues.items():
            url = SCOREBOARD.format(path=path, yyyymmdd=day.strftime("%Y%m%d"))
            sources.append(url)
            done, pending = parse(fetch(url), league)
            for game in done:
                if game["id"] not in seen:
                    seen.add(game["id"])
                    games.append(game)
            if day == last:
                not_final += pending
        day += dt.timedelta(days=1)
    return {
        "from": first.isoformat(),
        "to": last.isoformat(),
        "fetched": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "source": SCOREBOARD.format(path="<sport>/<league>", yyyymmdd="<date>"),
        "leagues": list(leagues),
        "rule": "Only games ESPN marks final are used; every number and claim in the script comes from this file.",
        "games": games,
        "not_final": [g for g in not_final if g["id"] not in seen],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from", dest="first", help="first day, YYYY-MM-DD (default: yesterday)")
    parser.add_argument("--to", dest="last", help="last day, YYYY-MM-DD (default: yesterday)")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    yesterday = dt.date.today() - dt.timedelta(days=1)
    last = dt.date.fromisoformat(args.last) if args.last else yesterday
    first = dt.date.fromisoformat(args.first) if args.first else last
    facts = build(first, last)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    by_league = {}
    for g in facts["games"]:
        by_league[g["league"]] = by_league.get(g["league"], 0) + 1
    print(f"{len(facts['games'])} final ({', '.join(f'{k} {v}' for k, v in by_league.items())}), {len(facts['not_final'])} not final -> {args.out}")
    return 0 if facts["games"] else 1


if __name__ == "__main__":
    sys.exit(main())
