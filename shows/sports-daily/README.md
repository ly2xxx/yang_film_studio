# Bounce Back (daily sports, English)

A daily cartoon stand-up set: Max, a stand-up comic and the world's biggest armchair fan,
turns the latest sports news, from any sport, into a funny monologue. The content is the product:
the news is the raw material, and the jokes and the hooks are what people watch for. The host is
deliberately plain and belongs to no sport, so he can carry any story. Each segment opens with a hook
line (on screen and spoken), so it can also be cut into a vertical clip.

Each episode is a script book (PDF) for whoever makes the video: the shot with its hook, the screen
graphic, and every line with its mood, stage direction, sound cue and timecode, plus a fact sheet of
the games the script uses.

## Make an episode

```bash
python shows/sports-daily/tools/feed.py --from 2026-12-19 --to 2026-12-21 --out shows/sports-daily/episodes/2026-12-22/facts.json
# write episodes/<date>/script.json from facts.json (every number and quote must come from it)
python shows/sports-daily/tools/book.py shows/sports-daily/episodes/2026-12-22
python shows/sports-daily/tools/voice.py shows/sports-daily/episodes/2026-12-22
python shows/sports-daily/tools/animate.py shows/sports-daily/episodes/2026-12-22
```

Python packages: `pip install pillow reportlab numpy scipy soundfile kokoro-onnx`, plus ffmpeg.

`voice.py` speaks every line with Kokoro (open-source text-to-speech, Apache-2.0; voice `am_puck`,
change with `--voice`), sentence by sentence with a breath between, slower for deadpan and quicker
when excited. It writes `voice/*.wav` (not committed) and `timing.json`; the book's timecodes and the
animation follow `timing.json`. The model (about 350 MB) downloads once from the kokoro-onnx GitHub
release. `sfx.py` synthesises the room (laughs, applause, cheers, groans, rimshot, air horn, sad
trombone) from noise and oscillators, so no sound library is needed.

`animate.py` renders the set as a 1280×720 video with sound (`bounce-back-<date>.mp4`, not committed):
Max on a comedy-club stage, poses and faces following each line's mood, the hook and card per
segment, word-by-word captions and the audience laughing on each beat. Its timing is the book's,
so a voice recorded to the book lines up. `--still <seconds>` writes one frame. The book's
pictures are frames from the same animation.

`feed.py` reads ESPN's public scoreboards (NFL, NBA, NHL, Premier League, LaLiga, college football;
the list is `LEAGUES` in the script) and keeps only final games, with box-score leaders and the
wire-service recap headline and line. `book.py` writes `script.md`, `pictures/` and
`bounce-back-<date>.pdf`. It needs Pillow and reportlab. In `script.json`, each segment lists the ids
of the games it uses (`games`), and the fact sheet shows exactly those.

## Rules

- Facts and quotes come only from `facts.json`; games not final when the feed ran are left out and named on the fact sheet.
- No league or team logos, no player likenesses: Max, the stage and the cards carry the show.
- One comic only, an original voice: stand-up techniques (act-outs, crowd work, callbacks), never an impression of a real comedian.
- Each story starts with one plain line, so a viewer who doesn't follow that sport still gets it.
- A laugh about every ten seconds; jokes about the numbers, the situation and the host himself, never mean about players.
