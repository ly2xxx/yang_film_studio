# Safe Mode (daily technology, in English)

A daily cartoon stand-up set about one technology story. Norbert, an anxious, literal, over-formal IT man, tells it
on comedy night in his own server room. He reads the terms and conditions, calls the audience "users", and the joke is mostly
on him. He is an original character, not anyone from television.

Each episode is two to three minutes: a script book (PDF) for whoever makes the video, and a video with Norbert's voice.

## The evening run (GitHub Actions)

`.github/workflows/safe-mode.yml` runs the show every day at 18:17 UTC. GitHub can start a scheduled run late, sometimes by hours.

```text
topics    find: the last two days' news from Ars Technica, TechCrunch and Hacker News. Ollama picks up to 8 stories for
          stand-up, each with why it's hot, the comedy angle, a hook and a sample joke. Stories already made are left out
          ──► issue "Safe Mode topics <date>" (label safe-mode-topics, assigned to the owner: GitHub emails it)
episode   story 1 → write: the facts, then Norbert's set; code checks its shape, length and every number, up to 3 tries.
          If no set passes for story 1, it tries 2, then 3 → film: the book, the voice and the video
          ──► a pull request to review, with the script book; the video in the run's artifacts for 30 days;
              the whole set in a comment on the issue
you       merge the pull request to keep the episode, or close it to drop it
```

An evening with no story that has enough facts opens the issue and makes no episode. A failed episode says why on the issue. If the
voice or the video fails, the script book still arrives, and the pull request says there is no video.

### Another story

Reply `/pick 2` on the topics issue, with a note to steer the jokes if you like: `/pick 2 focus on the price`. Only the owner,
members and collaborators can. **Run workflow** with no issue does what the evening run does; with an issue and a pick it makes
that story.

### Stories already made

Each episode's pull request and its report end with a hidden marker holding the story's news items, so the story isn't
suggested again, whether you merge the pull request or close it. After an episode about AI, the next evening starts with something else.

### Before you post an episode

Code checks the numbers. A person must check the rest: the names, the claims, and whether it is funny. The pull request lists the
names that the facts don't have.

## Settings

In the repository's Settings → Secrets and variables → Actions:

| Name | Kind | What it does |
| :-- | :-- | :-- |
| `OLLAMA_API_KEY` | secret | Needed. Without it the issue lists the newest stories, and no set can be written |
| `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` | secrets | Optional: emails with the list, the book and the video. For Gmail the password is an app password. When they are missing or wrong, the run carries on |
| `MAIL_SERVER` | secret | Optional; `smtp.gmail.com` |
| `SAFE_MODE_MODEL` | variable | Optional; `deepseek-v4.1-flash:cloud` |
| `SAFE_MODE_VOICE` | variable | Optional; `bm_daniel`, a British voice of the Kokoro model |
| `OLLAMA_HOST` | variable | Optional; `https://ollama.com` |

For the pull request, Settings → Actions → General must allow Actions to create pull requests. Otherwise the report links the branch.

## One episode by hand

Python 3.12 with `pip install -r shows/tech-daily/requirements.txt`, ffmpeg and the DejaVu fonts. From the repository's top folder:

```bash
export PYTHONPATH=shows/tech-daily
python -m safemode find --out-dir out                                              # out/topics.md
python -m safemode pick --body-file out/topics.md --pick 1 --out out/topic.json
python -m safemode write --pick out/topic.json --root shows/tech-daily/episodes --made out/made.json   # needs OLLAMA_API_KEY
python -m safemode film shows/tech-daily/episodes/<episode>                        # the book, the voice and the video
python -m safemode report --made out/made.json --out-dir out                       # what the pull request says
```

`book <folder>` makes only the script book. `film` takes about three minutes; the first time it also fetches the voice model
(about 350 MB) and keeps it in `~/.cache/safe-mode/kokoro`. Videos and sound files are never committed.
Tests: `python -m pytest -q shows/tech-daily/tests` (offline). They also run on pull requests to `main` that change the show.

## Rules

- One story per episode. Every number, name and claim comes from the news feeds, and never from an article's own page.
  A Hacker News title is only what a reader posted.
- No party politics, crime, deaths, war or stories about minors, nothing about anyone's private life, and no swearing.
- Norbert is an original: no real comedian's or television character's name, look, voice or catchphrase.
- The sounds are made by the show's own code, and the stage has no logos.
- Before earning money from the show, check that each feed's terms allow that use.
