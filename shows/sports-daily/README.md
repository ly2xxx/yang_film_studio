# Bounce Back (daily sports, English and Chinese)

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
                     stand-up, each with why it's hot, the comedy angle, a hook and a sample joke.
                     Stories already made are left out (see below)
           ──► issue "Bounce Back topics <date>" (label bounce-back-topics, assigned to you:
               GitHub emails it) + an email of its own when the MAIL_* secrets work
           episode   story 1 → story.py (the facts) → episode.py (Ollama writes the English set, then
                     adapts it into Chinese; code checks the shape, length, language and every number
                     against the facts, up to 3 tries each) → voice.py and animate.py →
                     book.py (each language). If no script passes for story 1, it tries 2, then 3
           ──► a pull request for you to review, with the script books; the videos in the run's
               artifacts; both sets in a comment on the issue
you        review the pull request: merge it to keep the episode, close it to drop it.
           For another story, reply "/pick 2" on the issue
```

### Stories already made

Each episode's pull request, and its report on the topics issue, end with a hidden marker: the story's key
and its date. A match is made once: it stays left out, whichever league's feed it comes from next. An
episode made before its match was played is marked `:before`, so the result can still be a story. Club news that
comes after its match's episode is listed last, as a story of its own. News about a club, a player or
anything else (a `:team:`, `:athlete:` or `:news:` key) is left out for seven days after its marker, then
it can be a story again. An undated marker, from an older pull request, counts as done.

### Which sports

The show is for the whole world. `SPORTS` in `topics.py` lists what it follows: the five big European
football leagues, the Champions League, world football, Formula 1, cricket, tennis, golf and UFC, then the
American leagues (NBA, NFL, NHL, college football). At most 2 of the 8 stories are American, always
after the others, so the daily episode is American only when there is nothing else. Cricket is never the
first story either, because China does not follow it; `/pick` it when you want it. ESPN has no news
for table tennis, badminton, swimming or athletics, so those need another source.

### Language

| Where | How |
| :-- | :-- |
| Run workflow | the **Language** menu: All (default), English or Chinese |
| The morning run | the repository variable `BOUNCE_BACK_LANGUAGE`: `All` (default), `English` or `Chinese` |
| `/pick` | the first word after the number: `/pick 2 chinese`, `/pick 2 english`, `/pick 2 all`; without one it follows the day's choice. A note may follow: `/pick 2 chinese focus on the manager` |

All makes `<episode>` and `<episode>-zh` in one pull request, and the Chinese set adapts the English one
(with its page of adaptation notes). Chinese alone is written straight from the facts. If one language
fails its checks, the other still goes ahead and the pull request says what is missing. The Chinese
version has its own video, in Mandarin. If a video fails, the script books still go out for review and
the pull request says which video is missing.

Only the owner, members and collaborators can start an episode with `/pick`. Run workflow with no issue
does what the morning run does; with an issue and a pick it makes that episode.

Setup: the secret `OLLAMA_API_KEY` (the VDLC flow's). Without it the topics still arrive, ranked by
how much news each story has and without angles, and an episode cannot be written. Optional:
`MAIL_USERNAME`, `MAIL_PASSWORD` (for Gmail, an app password), `MAIL_TO` and `MAIL_SERVER`
(default smtp.gmail.com) for the emails with the books and video attached: when they are missing or
wrong, the run prints a warning and carries on to the pull request. Variables: `BOUNCE_BACK_LANGUAGE`, `BOUNCE_BACK_MODEL`
(default `deepseek-v4.1-flash:cloud`), `OLLAMA_HOST` `BOUNCE_BACK_VOICE` (default `am_puck`)
and `BOUNCE_BACK_VOICE_ZH` (default `zm_yunxi`).
For the pull request, Settings → Actions → General must allow Actions to create pull requests;
otherwise the comment links the branch.

Before posting an episode, read the pull request's "names to read": capitalised words in the set
that are not in the facts, and for Chinese every name beside its English original. Numbers are checked
by code; names and claims need a person.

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

For a Chinese set, copy `facts.json` to `<episode>-zh` and run `write.py write <episode>-zh --lang zh`,
with `--adapt <episode>` to adapt the English one. A hand-written `script.json` goes through the same checks with `write.py check <episode>`.
`story.py` also takes `--league soccer/eng.1 --event <id> --team <id>` directly. Tests:
`python -m pytest -q shows/sports-daily/tests` (offline). They also run on every pull request to `main` that changes the show's code (`bounce-back-tests.yml`).

## A multi-story episode

```bash
python shows/sports-daily/tools/feed.py --from 2026-12-19 --to 2026-12-21 --out shows/sports-daily/episodes/2026-12-22/facts.json
# write episodes/<date>/script.json from facts.json (every number and quote must come from it)
python shows/sports-daily/tools/book.py shows/sports-daily/episodes/2026-12-22
python shows/sports-daily/tools/voice.py shows/sports-daily/episodes/2026-12-22
python shows/sports-daily/tools/animate.py shows/sports-daily/episodes/2026-12-22
```

Python 3.12 and `pip install -r shows/sports-daily/requirements.txt`, plus ffmpeg. The versions are pinned,
so a new release never changes a morning run by surprise; `requirements.in` says how to update them.

`voice.py` speaks every line with Kokoro (open-source text-to-speech, Apache-2.0; voice `am_puck`,
change with `--voice`), sentence by sentence with a breath between, slower for deadpan and quicker
when excited. It writes `voice/*.wav` (not committed) and `timing.json`; the book's timecodes and the
animation follow `timing.json`. The model (about 350 MB) downloads once from the kokoro-onnx GitHub
release and is checked against the hashes in `SHA256` each time. Abbreviations the voice would read as a
word (UFC, VAR, FA) are in `SPELLED`, and are read letter by letter; those it reads rightly in capitals are in
`AS_WRITTEN`. Any other word in capitals is read as a shouted word. `sfx.py` synthesises the room (laughs, applause, cheers, groans, rimshot, air horn, sad
trombone) from noise and oscillators, so no sound library is needed.

A Chinese set is read in Mandarin (voice `zm_yunxi`) by the same model. If the voice gets a word wrong,
add it to `READINGS` in `voice.py`, or give that line a `"say"` with what to read aloud; the captions and
the book keep `"text"`.

`animate.py` renders the set as a 1280×720 video with sound (`bounce-back-<date>.mp4`, not committed):
Max on a comedy-club stage, poses and faces following each line's mood, the hook and card per
segment, word-by-word captions and the audience laughing on each beat. Its timing is the book's,
so a voice recorded to the book lines up. `--still <seconds>` writes one frame. The book's
pictures are frames from the same animation. Text on a card shrinks until it fits, and `write.py check`
limits a title card's subtitle to 60 letters, a list's title to 30, each list item to 46 and a stat's label to 75 (a Chinese character
counts as two).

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
