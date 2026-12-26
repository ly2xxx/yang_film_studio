# Safe Mode (daily technology, in English)

A daily cartoon stand-up set about one technology story. Norbert, an anxious, literal, over-formal IT man, tells it
on comedy night in his own server room. He reads the terms and conditions, calls the audience "users", and the joke is mostly
on him. He is an original character, not anyone from television.

Each episode is two to three minutes: a script book (PDF) for whoever makes the video, and a video with Norbert's voice.

The script's `logline` is the on-screen story banner: the source, a colon, and one plain sentence of at most 120 letters. The first
episodes have a longer summary, and show the name "Safe Mode" there.

## What is here

The show's own part is in this folder. The work that every show needs, such as the voice, the video, the script book and the
pull request, is done by the shows' engine, [`ly2xxx/.vdlc-shows`](https://github.com/ly2xxx/.vdlc-shows).

| File | Holds |
| :-- | :-- |
| `show.toml` | The settings: names, voice, length, the words the voice gets wrong, what the script book says about Norbert |
| `sources.json` | The news sites: see [News sites](#news-sites) |
| `sites.py` | Reads that file, and says what is wrong in it |
| `sources.py` | Reads the sites, what a comedy show leaves alone, and the order of the stories |
| `prompts.py` | Norbert's character, and what the model is asked |
| `checks.py` | The cards and their lengths, the banner's sentence, a title that says what happened, and the phrases that belong to other shows |
| `stage.py`, `look.py` | The server room, the pictures of a set, its cover, and Norbert himself |
| `install.sh` | Gets the engine, for the tests and for work by hand |
| `episodes/` | The finished episodes. The pilot is the example the model is shown |

## The daily run (GitHub Actions)

`.github/workflows/safe-mode.yml` runs the show every day at 21:17 UTC. GitHub can start a scheduled run late, sometimes by hours.
Each stage is a job with its own page, which says what it made.

| Job | Does |
| :-- | :-- |
| 1 · Find the stories | Reads the last four days' news from the sites in `sources.json`: Ars Technica, TechCrunch with its AI feed, and Hacker News. The model picks up to 8 stories, without those already made. They arrive as the issue "Safe Mode topics <date>", labelled `safe-mode-topics` and assigned to the owner, so GitHub emails it |
| 2 · Write the script | The facts and Norbert's set, for story 1. Code checks its shape, its length and every number, up to 3 tries. If no set passes, story 2 and then story 3 have their turn |
| 3 · Record the voice, 4 · Film the video, 5 · Make the script book | The episode's files. The video is a download from the run, for 30 days |
| 6 · Open the pull request | The script and the book to review, a comment on the issue, and an email. Its page has a table of all that was made |

Merge the pull request to keep the episode, or close it to drop it. An evening with no story that has enough facts opens the issue
and makes no episode. When something fails, **Report what went wrong** says why on the issue. If the voice or the video fails, the
script book still arrives, and the pull request says there is no video.

### Another story

Reply `/pick 2` on the topics issue, with a note to steer the jokes if you like: `/pick 2 focus on the price`. Only the owner,
members and collaborators can. **Run workflow** with no issue does what the daily run does; with an issue and a pick it makes
that story.

### Stories already made

Each episode's pull request ends with a hidden marker holding the story's news items, so the story isn't suggested again,
whether you merge the pull request or close it. After an episode about AI, the next evening starts with something else.

The list has fresh news, older news, then columns. Fresh means at most two days old. A column is a writer's personal story, told as "I"
and "my": it has too few facts for a set that a viewer can follow, so it is made only when no news gives a set that passes, or when
you `/pick` it.

The same news can come back in another article. Such a story goes to the end of the list with a note, and the next one is made.
The model decides this, for episodes of that day and the day before. Something new about the same company is not a repeat.
`/pick` a repeat when you want it anyway.

### Before you post an episode

Code checks the numbers. A person must check the rest: the names, the claims, and whether it is funny. The pull request lists the
names that the facts don't have.

### Post it on YouTube

`.github/workflows/safe-mode-youtube.yml` posts the English video on the show's own channel. Every run of
`safe-mode.yml` uses it to upload its new episode, **private**, and the link comes as a comment on the pull request. Only a person makes a
video public, with a reply on that pull request, open or merged.

| Reply | Does |
| :-- | :-- |
| `/publish` | Uploads the video, private, when the run did not: with its title, description, source links, hashtags, cover, "not made for kids" and the AI label |
| `/publish public` | Makes it public, and puts the source links in the first comment |
| `/publish SpaceX Caught a Rocket With Chopsticks` | The same with a title of your own; also after `public`, and for a video that is already there |
| `/publish refilm` | Records and films the episode again with today's code and script, and uploads that. An earlier copy stays until you delete it |
| `/publish short public` | Makes only the [Short](#the-short) public: `/publish public` never does. `/publish short`, with `refilm` or a title of your own, works in the same way |

Watch the private video before you make it public. The answer is a comment on the pull request, with the link. Without `refilm` it
posts the video that was made with the pull request, which GitHub keeps for 30 days. For an episode without a pull request of its own,
use **Run workflow** with its folder name: it is filmed on the spot.

**How people find it.** The title says what the story is, with a name from the facts, in at most 60 letters; a title that is only a joke is
sent back to the model. The description ends with two hashtags of the story, which must be in the facts, and the show's own from
`hashtags` in `show.toml`. The cover is a picture of its own: Norbert's face, the first segment's number and its hook, large enough for a
phone. Episodes made before 27 December 2026 keep theirs, but `refilm` gives them the new cover, and a title after `/publish` a clearer one.

### The Short

Every new English episode also gets a Short: an upright video of at most 45 seconds with its **best parts**, not simply its opening
(`short = 45` in `show.toml`). When the script has passed its checks, the model reads the finished set and ranks its five best jokes, each
of which must work for someone who has read only the headline. The best one plays first, then as many more as fit, then the question.
The story's banner stays at the top all the time.

The run uploads it beside the episode, private too, and the pull request's table says which parts are in it. To choose others, edit
`"short"` in the pull request's `script.json`: a part's number and its first and last line, the best first. Then reply
`/publish short refilm`. YouTube has no key for the link from a Short to the full video: once both are public, open the Short in
YouTube Studio and choose the episode under **Related video**.

## News sites

`sources.json` lists the sites the show reads, in the order of its list. To add one, copy a site's part, change it, and open a pull
request: the tests say what is wrong in the file.

```json
{"name": "TechCrunch", "key": "tc", "type": "feed", "url": "https://techcrunch.com/feed/", "id": "guid"}
```

| Field | Holds |
| :-- | :-- |
| `name` | Its name on the banner, at most 24 letters and without a colon |
| `key` | A short name in small letters and digits, which starts the key of each of its items. **Never change it**: the hidden markers of old episodes hold it. Two feeds of one website, such as TechCrunch's, share it, so an article in both counts once |
| `type` | `feed` for an RSS or Atom feed, `hacker-news` for Hacker News' search |
| `url` | The address of the feed, with `https://`. An article's own page is never read |
| `id` | Optional: what tells its items apart. `link`, the last part of the link, or `guid`, the number in a guid like `https://site.com/?p=123` |
| `skip_sections` | Optional: sections to leave out, by an item's first category. Capitals don't count |
| `skip_lines` | Optional: lines that are no news, such as "Read full article" |
| `talk` | Optional: `true` when readers post there. It then proves nothing, and is never a story by itself |
| `active` | Optional: `"active": false` pauses the site. **Pause a site instead of deleting it**, so that old episodes keep their banner when they are filmed again |

A set needs about 90 words of news, so a site whose feed carries the articles' text is worth more than one with a sentence for each.
A mistake in the file stops the run, which says what to change. A site that doesn't answer is only a warning on the run's page, where
the line "News read" also says how many items each site gave.

## Settings

In the repository's Settings → Secrets and variables → Actions:

| Name | Kind | What it does |
| :-- | :-- | :-- |
| `OLLAMA_API_KEY` | secret | Needed. Without it the issue lists the newest stories, and no set can be written |
| `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` | secrets | Optional: emails with the list, the book and the video. For Gmail the password is an app password. When they are missing or wrong, the run carries on |
| `MAIL_SERVER` | secret | Optional; `smtp.gmail.com` |
| `SAFE_MODE_MODEL` | variable | Optional; `deepseek-v4.1-flash:cloud` |
| `SAFE_MODE_VOICE` | variable | Optional; `bm_daniel`, a British voice of the Kokoro model |
| `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` | secrets | For `/publish`: the client in the Google project |
| `YOUTUBE_TOKEN_SAFE_MODE` | secret | For `/publish`: the refresh token made with this show's channel chosen. It manages the channel's videos, so it is never written anywhere else |
| `SAFE_MODE_YOUTUBE_CHANNEL` | variable | Optional; the channel's ID, when the channel's name hasn't "Safe Mode" in it |
| `OLLAMA_HOST` | variable | Optional; `https://ollama.com` |

For the pull request, Settings → Actions → General must allow Actions to create pull requests. Otherwise the report links the branch.

## A newer engine

The show runs exactly the version of the engine whose commit id is in `.github/workflows/safe-mode.yml` and
`safe-mode-youtube.yml`, after the `@`. To take a newer one, change that id in a pull request, the same in both: the show's tests
then run with it.

## One episode by hand

Python 3.12, ffmpeg and the DejaVu fonts. From the repository's top folder:

```bash
bash shows/tech-daily/install.sh pip install   # the engine in .vdlc-engine, and its packages
export PYTHONPATH=.vdlc-engine
python -m vdlc_shows check --show shows/tech-daily
python -m vdlc_shows find --show shows/tech-daily --out-dir out                                              # out/topics.md
python -m vdlc_shows pick --show shows/tech-daily --body-file out/topics.md --pick 1 --out out/topic.json
python -m vdlc_shows write --show shows/tech-daily --pick out/topic.json --root shows/tech-daily/episodes --made out/made.json   # needs OLLAMA_API_KEY
python -m vdlc_shows voice --show shows/tech-daily --episode shows/tech-daily/episodes/<episode>
python -m vdlc_shows film --show shows/tech-daily --episode shows/tech-daily/episodes/<episode>
python -m vdlc_shows book --show shows/tech-daily --episode shows/tech-daily/episodes/<episode>
```

The first recording also fetches the voice model (about 350 MB). Videos and sound files are never committed.
Tests: `python -m pytest -q shows/tech-daily/tests` (offline, once `install.sh` has run), with `pytest` installed. They also
run on pull requests to `main` that change the show or its engine.

## Rules

- One story per episode. Every number, name and claim comes from the news feeds, and never from an article's own page.
  What readers post, such as a Hacker News title, is no proof.
- No party politics, crime, deaths, war or stories about minors, nothing about anyone's private life, and no swearing.
- Norbert is an original: no real comedian's or television character's name, look, voice or catchphrase.
- The sounds are made by code, and the stage has no logos.
- Before earning money from the show, check that each feed's terms allow that use.
