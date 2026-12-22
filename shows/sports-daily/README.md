# Bounce Back (daily sports, English)

A daily cartoon stand-up set: Max, a stand-up comic and the world's biggest armchair fan,
turns the latest sports news, from any sport, into a funny monologue. The content is the product:
the news is the raw material, and the jokes and the hooks are what people watch for. The host is
deliberately plain and belongs to no sport, so he can carry any story. Each segment opens with a hook
line (on screen and spoken), so it can also be cut into a vertical clip.

Each episode is a script book (PDF) for whoever makes the video: the shot with its hook, the screen
graphic, and every line with its mood, stage direction, sound cue and timecode, plus a fact sheet of
the games the script uses.

## The daily flow (GitHub Actions)

`.github/workflows/bounce-back.yml` runs the show every day. It is its own flow: it never calls or
changes the VDLC Picture Book (`vdlc-book.yml`).

```text
06:17 UTC  topics    topics.py find: ESPN scores and news of the last three days, grouped into
                     stories (a game with its news, or a team's news); Ollama picks the best 8 for
                     stand-up, each with why it's hot, the comedy angle, a hook and a sample joke
           ──► issue "Bounce Back topics <date>" (label bounce-back-topics, assigned to you:
               GitHub emails it) + an email of its own when the MAIL_* secrets are set
you        reply "/pick 2" on the issue (a note after it steers the jokes: "/pick 2 focus on the manager")
           episode   topics.py pick → story.py (the facts) → write.py (Ollama writes the set; code
                     checks its shape, its length and every number against the facts, up to 3 tries)
                     → voice.py → animate.py → book.py
           ──► pull request with the episode folder; video and script book in the run's
               artifacts, in an issue comment with the whole set, and in the email
```

Only the owner, members and collaborators can start an episode. Run workflow does either step by
hand: with no issue it finds topics; with an issue and a pick it makes that episode.

Setup: the secret `OLLAMA_API_KEY` (the VDLC flow's). Without it the topics still arrive, ranked by
how much news each story has and without angles, and an episode cannot be written. Optional:
`MAIL_USERNAME`, `MAIL_PASSWORD` (for Gmail, an app password), `MAIL_TO` and `MAIL_SERVER`
(default smtp.gmail.com) for the emails with the video attached; variables `BOUNCE_BACK_MODEL`
(default `deepseek-v4.1-flash:cloud`), `OLLAMA_HOST` and `BOUNCE_BACK_VOICE` (default `am_puck`).
For the pull request, Settings → Actions → General must allow Actions to create pull requests;
otherwise the comment links the branch.

Before posting an episode, read the pull request's "names to read": capitalised words in the set
that are not in the facts. Numbers are checked by code; names and claims need a person.

## One story by hand

```bash
python shows/sports-daily/tools/topics.py find --out-dir out             # out/topics.md, out/topics.json
python shows/sports-daily/tools/topics.py pick --body-file out/topics.md --pick 2 --out out/topic.json
python shows/sports-daily/tools/story.py --topic out/topic.json --out shows/sports-daily/episodes/<episode>/facts.json
python shows/sports-daily/tools/write.py write shows/sports-daily/episodes/<episode> --topic out/topic.json  # needs OLLAMA_API_KEY
python shows/sports-daily/tools/voice.py shows/sports-daily/episodes/<episode>
python shows/sports-daily/tools/animate.py shows/sports-daily/episodes/<episode>
python shows/sports-daily/tools/book.py shows/sports-daily/episodes/<episode>
```

A hand-written `script.json` goes through the same checks with `write.py check <episode>`.
`story.py` also takes `--league soccer/eng.1 --event <id> --team <id>` directly. Tests:
`python -m pytest -q shows/sports-daily/tests` (offline).

## A multi-story episode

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

## Other languages

A script with `"lang": "zh"` makes a Chinese book (and animation): the WenQuanYi Zen Hei font
(`fonts-wqy-zenhei`), lines broken between characters, timing at about 4.2 characters a second,
and the book's own words in Chinese. `episodes/2026-12-22-man-united-zh` is the first: the Man United
set adapted for a Chinese audience, not translated word for word. The facts stay the same and are
checked by `write.py check` (it reads Chinese numerals too), while each joke moves to something a
Chinese audience knows: staying up for the match, takeaway, being asked "found a partner yet?" at
New Year, prepaid cards, an apple on Christmas Eve, a pun on the manager's nickname. The script's `adaptation` list
prints as a page that sets each English line beside its Chinese version and says why it changed.
The fact sheet stays in ESPN's English, so every claim can be checked against the original.

## Rules

- One story per episode, two to three minutes.
- Facts and quotes come only from `facts.json`; games not final when the feed ran are left out and named on the fact sheet.
- No league or team logos, no player likenesses: Max, the stage and the cards carry the show.
- One comic only, an original voice: stand-up techniques (act-outs, crowd work, callbacks), never an impression of a real comedian.
- Each story starts with one plain line, so a viewer who doesn't follow that sport still gets it.
- A laugh about every ten seconds; jokes about the numbers, the situation and the host himself, never mean about players.
