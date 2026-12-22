"""Fetch a night's NBA finals from ESPN's public scoreboard into facts.json.

Only games ESPN marks final go into "games"; games still in progress or not started are
listed under "not_final" and never reach the script. Each game keeps ESPN's box-score
leaders and the wire-service recap line, so every number in a script can be traced back.

    python shows/nba-daily/tools/feed.py --date 2026-12-21 --out shows/nba-daily/episodes/2026-12-22/facts.json

(The NBA's own cdn.nba.com feed refuses automated requests, so ESPN is the source.)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={yyyymmdd}"


def get_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "bounce-back-feed/0.1", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def _team(side: dict) -> dict:
    leaders = {}
    for group in side.get("leaders", []):
        if group.get("name") in ("points", "rebounds", "assists", "rating") and group.get("leaders"):
            top = group["leaders"][0]
            leaders[group["name"]] = {"player": top["athlete"]["displayName"], "value": top["displayValue"]}
    records = side.get("records") or [{}]
    return {
        "name": side["team"]["displayName"],
        "short": side["team"].get("shortDisplayName", side["team"]["displayName"]),
        "code": side["team"].get("abbreviation", ""),
        "score": int(side.get("score", 0)),
        "record": records[0].get("summary", ""),
        "leaders": leaders,
    }


def parse(board: dict) -> tuple[list[dict], list[dict]]:
    finals, not_final = [], []
    for event in board.get("events", []):
        competition = (event.get("competitions") or [{}])[0]
        status = competition.get("status", event.get("status", {})).get("type", {})
        sides = {s["homeAway"]: s for s in competition.get("competitors", [])}
        if set(sides) != {"home", "away"}:
            continue
        game = {"id": event.get("id", ""), "home": _team(sides["home"]), "away": _team(sides["away"])}
        if not status.get("completed"):
            not_final.append(game | {"status": status.get("description", "")})
            continue
        headline = (competition.get("headlines") or [{}])[0]
        game["periods"] = int(competition.get("status", {}).get("period", 4))
        game["recap_title"] = headline.get("shortLinkText", "")
        game["recap"] = headline.get("description", "").lstrip("— ").strip()
        finals.append(game)
    return finals, not_final


def build(date: dt.date, fetch=get_json) -> dict:
    url = SCOREBOARD.format(yyyymmdd=date.strftime("%Y%m%d"))
    finals, not_final = parse(fetch(url))
    return {
        "date": date.isoformat(),
        "fetched": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "source": url,
        "rule": "Only games ESPN marks final are used; every number in the script comes from this file.",
        "games": finals,
        "not_final": not_final,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--date", help="US game date, YYYY-MM-DD (default: yesterday)")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    date = dt.date.fromisoformat(args.date) if args.date else dt.date.today() - dt.timedelta(days=1)
    facts = build(date)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(facts['games'])} final, {len(facts['not_final'])} not final -> {args.out}")
    return 0 if facts["games"] else 1


if __name__ == "__main__":
    sys.exit(main())
