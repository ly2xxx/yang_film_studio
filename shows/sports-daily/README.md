# Bounce Back (daily sports, in English and Chinese)

A daily cartoon stand-up set about one sports story. Max, a stand-up comic and the world's biggest armchair fan, tells it on a
comedy-club stage. The news is the raw material; the jokes and the hooks are what people watch for. Max is plain and belongs to
no sport, so he can carry any story. He is an original character, not an impression of a real comedian.

Each episode is two to three minutes: a script book (PDF) for whoever makes the video, and a video with Max's voice, in each
language. In Chinese the show is 触底反弹 and its host is 麦克斯.

## What is here

The show's own part is in this folder. The work that every show needs, such as the voice, the video, the script book and the
pull request, is done by the shows' engine, [`ly2xxx/.vdlc-shows`](https://github.com/ly2xxx/.vdlc-shows).

| File | Holds |
| :-- | :-- |
| `show.toml` | The settings: names, languages, voices, length, the words the voice gets wrong, what the script books say about Max |
| `sources.json` | The news sites, and ESPN's leagues: see [Which sports](#which-sports) and [Other sites](#other-sites) |
| `sites.py` | Reads that file, and says what is wrong in it |
| `sources.py` | ESPN's scores and news, the feeds of other sites, what a comedy show leaves alone, the order of the stories, and the facts of a match |
| `prompts.py` | Max's character, and what the model is asked, in English and in Chinese |
| `checks.py` | The cards and their lengths, and the jokes that wear out: the jogging joke, once in a set, and "That's not X, that's Y", twice. A title that names the story |
| `stage.py`, `look.py` | The comedy club, the pictures of a set, its cover, and Max himself |
| `install.sh` | Gets the engine, for the tests and for work by hand |
| `episodes/` | The finished episodes. The two about Manchester United are the examples the model is shown |

## The morning run (GitHub Actions)

`.github/workflows/bounce-back.yml` runs the show every day at 20:17 UTC. GitHub can start a scheduled run late, sometimes by hours.
Each stage is a job with its own page, which says what it made.

| Job | Does |
| :-- | :-- |
| 1 · Find the stories | Reads ESPN's scores and news of the last three days and groups them into stories: a match with its news, or a team's news. A long article of another site in `sources.json` is a story by itself, and a short one backs up ESPN's story about the same match. The model picks the best 8, without those already made. They arrive as the issue "Bounce Back topics <date>", labelled `bounce-back-topics` and assigned to the owner, so GitHub emails it |
| 2 · Write the script | The facts and Max's set for story 1, in English, then adapted into Chinese. Code checks the shape, the length, the language and every number, up to 3 tries each. If no set passes, story 2 and then story 3 have their turn |
| 3 · Record the voice, 4 · Film the video, 5 · Make the script book | The episode's files in each language. The videos are downloads from the run, for 30 days |
| 6 · Open the pull request | The scripts and the books to review, a comment on the issue, and an email. Its page has a table of all that was made |

Merge the pull request to keep the episode, or close it to drop it. When something fails, **Report what went wrong** says why on
the issue. If one language fails its checks, the other still goes ahead. If a voice or a video fails, the script books still
arrive, and the pull request says what is missing.

### Another story

Reply `/pick 2` on the topics issue. A language and a note may follow: `/pick 2 chinese focus on the manager`. Only the owner,
members and collaborators can. **Run workflow** with no issue does what the morning run does; with an issue and a pick it makes
that story.

### Language

| Where | How |
| :-- | :-- |
| Run workflow | The **Language** menu: All, English or Chinese |
| The morning run | The variable `BOUNCE_BACK_LANGUAGE`: `All`, `English` or `Chinese`. Without it, All |
| `/pick` | The first word after the number: `/pick 2 chinese`, `/pick 2 english`, `/pick 2 all`. Without one it follows the day's choice |

All makes `<episode>` and `<episode>-zh` in one pull request. The Chinese set is not a translation: the facts stay, and each joke
moves to something a Chinese audience knows. A page of its book sets each English line beside its Chinese version and says
why it changed. Chinese alone is written straight from the facts. The fact sheet stays in the sites' English in both books.

### Which sports

The show is for the whole world. `sources.json` lists what it follows, under ESPN's `leagues`: the five big European football
leagues, the Champions League, world football, Formula 1, cricket, tennis, golf and UFC, then the American leagues (NBA, NFL, NHL,
college football). To add, move or take out a league, change that list in a pull request: the tests say what is wrong in the file.

```json
{"name": "Premier League", "path": "soccer/eng.1"}
```

| Field of a league | Holds |
| :-- | :-- |
| `name` | Its name in the list and in the facts |
| `path` | ESPN's name for it, sport and league, as in the addresses of its data. It starts the key of each story |
| `american` | Optional: `true` gives it few places. At most 2 of the 8 stories are American, always after the others, so the daily episode is American only when there is nothing else |
| `never_first` | Optional: `true` keeps it from being the first story. Cricket has it, because China does not follow it; `/pick` it when you want it |
| `scores` | Optional: `false` for a feed that has only news about other leagues' matches, such as world football |
| `table` | Optional: `false` when ESPN's table isn't this season's, as for cricket |

The order counts: an article that two leagues carry belongs to the first one. The site itself has a `name`, a `key`, its `type`
(`espn`), and `api` and `articles`, the two addresses that ESPN's data comes from. `"active": false` pauses a site, but one must stay
active. A mistake in the file stops the run, which says what to change. A league that doesn't answer is only a warning.

### Other sites

The show can read the news feed of any sports site beside ESPN. Add it to `sites` in `sources.json`, after ESPN, in a pull request:

```json
{"name": "My Sports Site", "key": "mysite", "type": "feed", "url": "https://example.com/sport/rss"}
```

| Field of a feed | Holds |
| :-- | :-- |
| `name` | Its name in the list and in the facts, and on the stage of an episode that has its words in the facts. No league may have the same one |
| `key` | A short name in small letters and digits, which starts the key of each of its stories. **Never change it**: the hidden markers of old episodes hold it |
| `url` | The address of its RSS or Atom feed, with `https://`. An article's own page is never read |
| `id` | Optional: what tells its items apart. `link`, the last part of the link, or `guid`, the number in a guid like `https://site.com/?p=123` |
| `skip_sections`, `skip_lines` | Optional: sections to leave out, by an item's first category, and lines that are no news, such as "Read more" |
| `american` | Optional: `true` gives its stories few places, as for a league |
| `active` | Optional: `false` pauses a site, ESPN too |

What an item of the feed does depends on its text, because the article's page is never read:

- **90 words or more**: it is a story by itself. It isn't joined with ESPN's story about the same match, so both can be on the list.
- **Fewer**: it is no story, but it can **back up a match of ESPN's**. BBC Sport, whose feed has a sentence or two for each article, does
  this. The match moves up the list, by as much as one more ESPN article would move it, and the sentence joins its facts, with a link.

An item backs up a match when it names both teams, its address or its section says the same sport, and both are about women's sport or
neither is. In doubt it is left out: a wrong pair would put a wrong fact in a set. The names a team goes by, such as Man Utd, are in
`NICKNAMES` in `sources.py`. A site has two items at most beside a match.

The run's page says how many stories each site gave and how many matches it backed up. When it gave nothing at all, a warning says so.

### Stories already made

Each episode's pull request, and its report on the issue, end with a hidden marker: the story's key and its date, so the story
isn't suggested again, whether you merge the pull request or close it.

- A match is made once, whichever league's feed it comes from next. An episode made before its match was played is marked
  `:before`, so the result can still be a story.
- Club news that comes after its match's episode is a story of its own, listed last.
- News about a club, a player or anything else (a `:team:`, `:athlete:` or `:news:` key) is left out for seven days.
- News that tells the last episode's event again under another key, such as reactions to its match, goes to the end of the list
  with a note, and the next story is made. The model decides this, for episodes of that day and the day before. Something new
  about the same club is not a repeat. `/pick` a repeat when you want it anyway.

### Before you post an episode

Code checks the numbers. A person must check the rest: the names, the claims, and whether it is funny. The pull request lists the
names that the facts don't have, and for Chinese every name beside its English original.

### Post it on YouTube

`.github/workflows/bounce-back-youtube.yml` posts the English video on the show's own channel. Every run of
`bounce-back.yml` uses it to upload its new episode, **private**, and the link comes as a comment on the pull request. Only a person makes a
video public, with a reply on that pull request, open or merged. Chinese videos are not posted: upload those by hand.

| Reply | Does |
| :-- | :-- |
| `/publish` | Uploads the video, private, when the run did not: with its title, description, source links, hashtags, cover, "not made for kids" and the AI label |
| `/publish public` | Makes it public, and puts the source links in the first comment |
| `/publish Man United Are Bottom of the League` | The same with a title of your own; also after `public`, and for a video that is already there |
| `/publish refilm` | Records and films the episode again with today's code and script, and uploads that. An earlier copy stays until you delete it |
| `/publish short public` | Makes only the [Short](#the-short) public: `/publish public` never does. `/publish short`, with `refilm` or a title of your own, works in the same way |

Watch the private video before you make it public. The answer is a comment on the pull request, with the link. Without `refilm` it
posts the video that was made with the pull request, which GitHub keeps for 30 days. For an episode without a pull request of its own,
use **Run workflow** with its folder name: it is filmed on the spot.

**How people find it.** The title says what the story is, with a name from the facts, in at most 60 letters; a title that is only a joke is
sent back to the model. The Chinese prompt asks for the same, but no code checks it. The description ends with two hashtags of the story,
which must be in the facts, and the show's own from `hashtags` in `show.toml`. The cover is a picture of its own: Max's face, the first
segment's number and its hook, large enough for a phone. Episodes made before 27 December 2026 keep theirs, but `refilm` gives them the
new cover, and a title after `/publish` a clearer one.

### The Short

Every new English episode also gets a Short: an upright video of at most 45 seconds with its **best parts**, not simply its opening
(`short = 45` in `show.toml`). When the script has passed its checks, the model reads the finished set and ranks its five best jokes, each
of which must work for someone who has read only the headline. The best one plays first, then as many more as fit, then the question.
The episode's title stays at the top nearly all the time. Chinese episodes have none, because they are not posted.

The run uploads it beside the episode, private too, and the pull request's table says which parts are in it. To choose others, edit
`"short"` in the pull request's `script.json`: a part's number and its first and last line, the best first. Then reply
`/publish short refilm`. YouTube has no key for the link from a Short to the full video: once both are public, open the Short in
YouTube Studio and choose the episode under **Related video**.

## Settings

In the repository's Settings → Secrets and variables → Actions:

| Name | Kind | What it does |
| :-- | :-- | :-- |
| `OLLAMA_API_KEY` | secret | Needed. Without it the issue lists the stories with the most news, and no set can be written |
| `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` | secrets | Optional: emails with the list, the books and the videos. For Gmail the password is an app password. When they are missing or wrong, the run carries on |
| `MAIL_SERVER` | secret | Optional; `smtp.gmail.com` |
| `BOUNCE_BACK_LANGUAGE` | variable | Optional; `All` |
| `BOUNCE_BACK_MODEL` | variable | Optional; `deepseek-v4.1-flash:cloud` |
| `BOUNCE_BACK_VOICE`, `BOUNCE_BACK_VOICE_ZH` | variables | Optional; `am_puck` and `zm_yunxi`, voices of the Kokoro model |
| `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` | secrets | For `/publish`: the client in the Google project |
| `YOUTUBE_TOKEN_BOUNCE_BACK` | secret | For `/publish`: the refresh token made with this show's channel chosen. It manages the channel's videos, so it is never written anywhere else |
| `BOUNCE_BACK_YOUTUBE_CHANNEL` | variable | Optional; the channel's ID, when the channel's name hasn't "Bounce Back" in it |
| `OLLAMA_HOST` | variable | Optional; `https://ollama.com` |

For the pull request, Settings → Actions → General must allow Actions to create pull requests. Otherwise the report links the branch.

## A newer engine

The show runs exactly the version of the engine whose commit id is in `.github/workflows/bounce-back.yml` and
`bounce-back-youtube.yml`, after the `@`. To take a newer one, change that id in a pull request, in both and for every show in this repository at once: their tests share one copy of the engine.

## One episode by hand

Python 3.12, ffmpeg and the DejaVu, Liberation and WenQuanYi Zen Hei fonts. From the repository's top folder:

```bash
bash shows/sports-daily/install.sh pip install   # the engine in .vdlc-engine, and its packages
export PYTHONPATH=.vdlc-engine
python -m vdlc_shows check --show shows/sports-daily
python -m vdlc_shows find --show shows/sports-daily --out-dir out                                              # out/topics.md
python -m vdlc_shows pick --show shows/sports-daily --body-file out/topics.md --pick 1 --out out/topic.json
python -m vdlc_shows write --show shows/sports-daily --pick out/topic.json --root shows/sports-daily/episodes --made out/made.json   # needs OLLAMA_API_KEY
python -m vdlc_shows voice --show shows/sports-daily --episode shows/sports-daily/episodes/<episode>
python -m vdlc_shows film --show shows/sports-daily --episode shows/sports-daily/episodes/<episode>
python -m vdlc_shows book --show shows/sports-daily --episode shows/sports-daily/episodes/<episode>
```

The first recording also fetches the voice model (about 350 MB). Videos and sound files are never committed. If the voice gets a
word wrong, add it to `[aloud]` in `show.toml`, or give that line in `script.json` a `"say"` with what to read aloud.
Tests: `python -m pytest -q shows/sports-daily/tests` (offline, once `install.sh` has run), with `pytest` installed. They also
run on pull requests to `main` that change the show or its engine.

`episodes/2026-12-22` is the first pilot, with several stories in one set. The show doesn't make those any more, so it doesn't pass
today's checks, but it can still be filmed.

## Rules

- One story per episode. Every number, name, quote and claim comes from the sites' data in `facts.json`.
- Each story starts with one plain line, so a viewer who doesn't follow that sport still gets it.
- Jokes are about the numbers, the situation and Max himself, never mean about a player. No crime, injuries or deaths as punchlines, no politics, no swearing.
- No league or team logos, and no player's likeness.
- Before earning money from the show, check that the terms of ESPN, and of any other site in `sources.json`, allow that use of their data.
