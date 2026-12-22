# Bounce Back (NBA daily, English)

A daily cartoon talk show about last night's NBA games, hosted by Bounce, a basketball in a bow tie.
Each episode is a script book (PDF) for whoever makes the video: the shot, the screen graphic, and every
line with its mood, stage direction, sound cue and timecode, plus a fact sheet.

## Make an episode

```bash
python shows/nba-daily/tools/feed.py --date 2026-12-21 --out shows/nba-daily/episodes/2026-12-22/facts.json
# write episodes/<date>/script.json from facts.json (every number must come from it)
python shows/nba-daily/tools/book.py shows/nba-daily/episodes/2026-12-22
```

`feed.py` reads ESPN's public scoreboard and keeps only final games, with box-score leaders and the
wire-service recap line. `book.py` writes `script.md`, `pictures/` and `bounce-back-<date>.pdf`.
It needs Pillow and reportlab.

## Rules

- Facts come only from `facts.json`; games not final when the feed ran are left out and named on the fact sheet.
- No league or team logos, no player likenesses: Bounce, the desk and the screen carry the show.
- Jokes are about the ball, the numbers and the night, never mean about players.
