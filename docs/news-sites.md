# News sites in a file

Safe Mode and Bounce Back have their news sites written into `sources.py`. After this epic each show has a `sources.json` beside it: a person adds, pauses or changes a site there, without touching code, and each show can read any number of sites.
It is built in 3 pieces, one SDLC feature each, in order. Each piece builds on the code the earlier ones merged: extend those files, never redesign them.

## Rules for every piece

- **Where**: piece 1 only `shows/tech-daily/`, pieces 2 and 3 only `shows/sports-daily/`. Python 3.12, standard library only, `from __future__ import annotations`, short docstrings in plain English as in the files beside.
- **The shows stay separate**: each has its own `sources.json`, its own `sites.py` that reads it, and its own tests. Neither imports from the other, though some lines are then in both.
- **Tonight's news stays the same**: with the `sources.json` of this epic, each show reads the same addresses and gives the same items, keys, order and facts as before. A key is in the hidden marker of old episodes, so it must never change. This epic adds no new site; the owner added TechCrunch's AI feed to Safe Mode on 2026-12-26.
- **Only feeds and data addresses**: RSS, Atom, Hacker News' search and ESPN's data. An article's web page is never read, because the sites ask crawlers to stay away. No key, no password: a site that needs one is out of scope.
- **What stays in code**: the words a comedy show leaves alone (`UNSAFE_TERMS`, `SENSITIVE`), the hours and days, the limits, and the order of the stories. They hold for every site.
- **A wrong file stops the run and says why**: `sites.load` raises `vdlc_shows.settings.SettingsError` with every problem in the file, one plain sentence each, naming the site and the field. A site that is right in the file but doesn't answer is a warning, as today, and the others go on.
- **Tests**: pytest in `tests/`, no network, no key. Keep every existing test's meaning; change only how it finds an address or a name, unless a piece says more. Lint: `ruff check shows`. No test runs git.
- **Never in scope**: the engine `ly2xxx/.vdlc-shows` (its `show.toml` refuses fields it doesn't know, hence a file of our own), the workflows, committed episodes, the stage except one line of text in piece 3, reading web pages.

## Facts the plan must not guess

Read from the code and the real feeds on 2026-12-26. Use these exactly.

- The engine loads a show's folder as a package: `from . import sites` works in `sources.py`, `checks.py`, `prompts.py` and `look.py`. Tests get a module with `SHOW.module("sites")`, where `SHOW = settings.load(FOLDER)`. `settings.SettingsError(problems: list[str])` keeps the list in `.problems`.
- `report.say(text)` prints and adds to the run's page; `report.warning(title, text)` makes a warning. Safe Mode's title is `"Safe Mode news"`, Bounce Back's `"Bounce Back news"`.
- An item is `{"key", "source", "section", "title", "date", "url", "text", "points", "comments"}`; `source` is the site's name, and a key is `ars:<last part of the link>`, `tc:<number>` or `hn:<objectID>`.
- Ars Technica's feed has the article in `content:encoded` and ends it with the lines "Read full article" and "Comments". TechCrunch's has only a `description` of one paragraph, and its `guid` is `https://techcrunch.com/?p=3203703`: the key's number is that `p`, or without it the link's last part. So for both sites, the paragraphs of `content:encoded`, or else of `description`, are today's text.
- `prompts.RULES` in Safe Mode is a plain string that is never formatted. `TOPICS` is formatted, so its braces are doubled.
- `checks.banner` must know the name of a site that is no longer read: old episodes are filmed again on request.
- **Bounce Back**: an ESPN path always has a `/`, and ESPN's keys start with the path: `soccer/eng.1:401879204`.
- `event_id(key)` finds a match only in a key with a `/` before the colon. `done_stories` leaves any other key out for seven days.
- **A test in each show, `test_safe_mode_show.py` and `test_bounce_back_show.py`, fails unless `README.md` names every `.py` file of the show.** So the table in the README gets the rows for `sites.py` and `sources.json` in the same phase that adds `sites.py`: `README.md` is a target of that phase, never frozen there.
- `prompts.RULES`, `prompts.TOPICS` and `checks.SOURCES` are made when the module is loaded, so a test with other sites copies the show's `.py` files and `show.toml` into `tmp_path`, writes its own `sources.json` there, and loads that folder with `settings.load`.
- `test_bounce_back_show.py` quotes the start of `facts_intro`, "以下是 ESPN 的英文原文".
- The engine never saves an item's `text`; what must reach `facts` is in the item's other fields (`FIELDS`).

## Done

**Piece 1, Safe Mode** (`shows/tech-daily/`). `sources.json` holds its sites: Ars Technica, TechCrunch, TechCrunch AI and Hacker News. Two feeds of one website share a key, and an article in both counts once. `sites.py` has the frozen dataclass `Site` (`name`, `key`, `type`, `url`, `id="link"`, `skip_sections=[]`, `skip_lines=[]`, `talk=False`, `active=True`) and `load(path)`.

- A refused file gives problems such as `sources.json: Site TechCrunch has a bad key: it must be small letters and digits`, `… is missing url`, `… has unknown field colour`, `sources.json: Site key tc is repeated`, `sources.json: The file has no active site`. Bounce Back's `sites.py` uses the same sentences.
- `sources.py`: `SITES`; `_feed(data, site)` reads RSS 2.0 and Atom, `_rss_item` and `_atom_entry` one entry each, `_id(site, guid, link)` gives the id, and an odd item is left out alone with a warning. `read` asks the active sites, in the file's order, and one failing site is a warning.
- `prompts.TALK` names the `talk` sites; `checks.SOURCES` names all, a paused one too.
- `tests/test_safe_mode_sites.py`: its fixture `show` copies the show's `.py` files and `show.toml` into `tmp_path` with a `sources.json` of its own.

**Piece 2, Bounce Back** (`shows/sports-daily/`). `sources.json` holds ESPN and its 17 leagues. `sites.py` has the frozen dataclasses `League` (`name`, `path`, `american=False`, `never_first=False`, `scores=True`, `table=True`) and `Site` (`name`, `key`, `type`, `api`, `articles`, `leagues`, `active=True`), `TYPES = {"espn": Site}` with the dataclass of each type, and `load(path)`. `_fields` and `_twice` check any dataclass. Two `espn` sites are refused only when both are active.

- `sources.py`: `SITES`; `ESPN`, the active ESPN site; `LEAGUES`, its leagues by path; `_league(story)`, the league of a story by its name, or one with the defaults.
- `tests/test_bounce_back_sites.py`: its fixture `show(*leagues, **answers)` makes a copied show, and `show(...).asked` lists the addresses that `get_json` was asked for.

## Piece 1: Safe Mode's sites

Safe Mode reads the sites that `shows/tech-daily/sources.json` lists. Three phases: the file, `sites.py` and the README's two rows; `sources.py` and `checks.py`; `prompts.py` and the README's part "News sites".

- **`sources.json`**: `{"sites": [...]}`, in today's order. A site has `name` (1 to 24 letters, no colon, each once), `key` (small letters and digits, each once), `type` (`"feed"` or `"hacker-news"`) and `url` (starts with `https://`). It may have `id` (`"link"`, the default, or `"guid"`; see the Facts), `skip_sections` and `skip_lines` (lists of texts, compared in small letters), `talk` (default false: readers post there, so it proves nothing) and `active` (default true).
- **Values**: `ars`: feed, `skip_lines` as today; `tc`: feed, `"id": "guid"`; both `skip_sections` Culture, Health, Cars. `hn`: hacker-news, `"talk": true`. The addresses are today's.
- **`sites.py`**: a frozen dataclass `Site` with those fields, and `load(path: Path) -> tuple[Site, ...]`, which refuses a file that isn't JSON, a missing or unknown field, a wrong type or value, a repeated name or key, and a file with no active site.
- **`sources.py`**: `SITES = sites.load(...)` replaces the three addresses, `FEEDS`, `SECTION_DROP` and `CLOSING`. `read` goes through the active sites. One reader for `feed` reads RSS 2.0 and Atom: `entry`, `title`, the `link` that is `alternate` or has no `rel`, `published` or else `updated`, the first `category`'s `term`, `content` or else `summary`. Another root than `rss` or `feed` is an error, so a warning. An item whose id is empty is left out alone, with a warning, as an odd one today.
- `items` says how many each active site gave: `- News read: Ars Technica 12, TechCrunch 18, Hacker News 29`.
- `_group` asks for `talk` instead of the name Hacker News. Without the model, `arrange` lists items with enough text from every site that isn't `talk`; the test that leaves out a TechCrunch item with 95 words now expects it.
- **`checks.py`**: `SOURCES` is the name of every site in the file, paused ones too.
- **`prompts.py`**: the two sentences about Hacker News name the `talk` sites: "A Hacker News title", "Hacker News is"; with two, "A Hacker News or Lobsters title", "Hacker News and Lobsters are". With none, both are left out. With today's file both prompts stay the same, letter for letter.
- **`README.md`**: a part "News sites" with each field, how to add one, and: pause with `"active": false` instead of deleting, never change a `key`.
- **Tests**: `tests/test_safe_mode_sites.py` for each refusal and the real file; a fourth site, RSS and then Atom, goes through `read`, `banner` and the prompts with no code changed; a paused site isn't read, but its banner still works.

## Piece 2: Bounce Back's sites and leagues

Bounce Back reads ESPN and the leagues that `shows/sports-daily/sources.json` lists. Two phases: the file, `sites.py` and the README's two rows; `sources.py` and the README's part "Which sports".

- **`sources.json`**: `{"sites": [...]}` with one site: `name` `"ESPN"`, `key` `"espn"`, `type` `"espn"`, `api` and `articles` (today's `API`, and `ARTICLE` without `/{id}`), and `leagues`, the 17 of `SPORTS` in today's order.
- A league has `name` and `path` (`sport/league`), each once. It may have `american` (default false), `never_first` (default false), `scores` (default true: it has matches of its own) and `table` (default true). Today's values: the four of `US_LEAGUES` are `american`; Cricket is `never_first` and has no `table`; World football has no `scores`.
- **`sites.py`**: frozen dataclasses `League` and `Site`, and `load(path: Path) -> tuple[Site, ...]`, with refusals as in piece 1: the same kinds of mistakes, more than one `espn` site, a site with no league, no active site. `active` works as in piece 1. A site's `type` decides which fields it has, so that piece 3 can add one.
- **`sources.py`**: `SITES` and what is worked out from it replace `API`, `ARTICLE`, `SPORTS`, `US_LEAGUES` and `NEVER_FIRST`. The checks for `soccer/all` ask for `scores`; the one for `cricket/` asks for `table`. A pick from an old issue whose league is no longer in the file is still made, with the defaults.
- `US_WORDS`, `US_MAX`, `CANDIDATES` and the rest stay in code.
- **`README.md`**: "Which sports" says how to add, reorder or take out a league, and what each field does.
- **Tests**: `tests/test_bounce_back_sites.py` for each refusal and the real file, with its 17 leagues in order; a league added in a test's file is read, and its `american`, `never_first`, `scores` and `table` do what they say.

## Piece 3: Other sports sites

Bounce Back can read the news feed of any sports site beside ESPN. Two phases: `sites.py` and `sources.py` with their tests; the texts that name ESPN, and `README.md`.

- **A site of type `"feed"`**, a dataclass `Feed` beside ESPN's, in `TYPES`: `name`, `key` (never `espn`), `url`, and `id`, `skip_sections`, `skip_lines` and `active` as in Safe Mode's file, and `american` (default false). None is added to the file.
- **`sources.py`**: a reader for RSS and Atom, as piece 1 describes it. `gather` adds each item since yesterday as a story of its own: key `<site key>:news:<id>`, `path` the site's key, `league` the site's name, no match and no team, `summary` the first paragraph cut to 300 letters at a word, and one entry in `news`. `sensitive` items are left out, by title and by summary.
- An item needs `WORDS = 90` words of text, because a set can use nothing else. When a feed answers but no item has them, a warning says so. The run's page says how many stories each feed site gave.
- ESPN may be paused, but not taken out of the file: `sites.load` says so. Then only the feeds are read, and `ESPN` is still there for a pick from an old issue.
- **`facts`**: a story whose `path` is a feed site's key has the parts "News" and "Article: <headline> (<day>)", with the paragraphs from the feed, without sensitive ones, at most 16. An item that has left the feed raises a `ValueError` that says so. ESPN is not asked for a table.
- An article of a feed is not joined with ESPN's story about the same match: both can be on the list.
- **Texts**: the plate in `look.py` ("facts: ESPN", "数据：ESPN") and the Chinese prompt name the active sites, two at most, then "and others" / "等". With today's file they don't change. `facts_intro` in `show.toml` says "以下是新闻网站的英文原文" instead of "以下是 ESPN 的英文原文", and so does the test that quotes it, `test_bounce_back_show.py`: a target of that phase.
- **`README.md`**: how to add a site, and that its feed must carry the articles' text.
- **Tests**: a feed site in a test's file goes through `items`, `arrange`, `mark` and `facts`; each rule above has a test; with today's file nothing changes.
