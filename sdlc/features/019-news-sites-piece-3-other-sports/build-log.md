## Phase 1: Feed site type and validation

Status: done. Files: `shows/sports-daily/sites.py`, `shows/sports-daily/tests/test_bounce_back_sites.py`.

`sources.json` may hold sites of the type `feed` beside ESPN. A wrong one is refused with every problem in it, and ESPN may be paused but not taken out. The file itself didn't change.

**Checks**

- `python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py -v`: passed.
- `ruff check shows`: no findings.
- `sdlc_stage.py verify --phase 1`: passed.

**Deviations and notes**

- `Site` is now the name for both kinds, `Espn | Feed`, and ESPN's dataclass is `Espn`: `load` returns `Site`s, as before.
- The sentences keep the form that `sites.py` has since piece 2, where the plan has others: `has a bad type: it must be espn or feed`, `has a bad key: espn belongs to ESPN`, and `The file has no site of the type espn: pause it with "active": false instead`, which also says what to do.
- `skip_sections` and `skip_lines` are tuples in small letters, as in Safe Mode, because the dataclass is frozen.
- Not in the plan: a feed can't have the name of one of ESPN's leagues, because a story's league is found by its name.
- Some of the plan's tests are cases of one test, and a few names differ, in every phase. Each case that the plan names is tested.

## Phase 2: Feed reader, stories, warnings and run-page counts

Status: done. Files: `shows/sports-daily/sources.py`, `shows/sports-daily/tests/test_bounce_back_sites.py`.

`gather` reads the RSS or Atom feed of each active site and adds each item since yesterday with 90 words of text as a story of its own. A site that doesn't answer, or gives no usable text, is a warning, and the run's page says how many stories each site gave.

**Checks**

- `python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py -v`: passed.
- `ruff check shows`: no findings.
- `sdlc_stage.py verify --phase 2`: passed.

**Deviations and notes**

- `get` reads an address and `get_json` uses it, so there is one place with the `User-Agent` and gzip, instead of a second function `get_feed`.
- `paragraphs` and the feed reader share `_lines`, instead of a copy of Safe Mode's HTML parser. A line also ends at a list item, a heading or a `<br>`.
- The page has one line for all sites, `- Stories from other sites: The Guard 2, Other 0`, as Safe Mode's has. The warning about too little text comes only when no item has 90 words, as the design says, and not on a day when a site simply has nothing new.
- The 90 words are counted without the sensitive paragraphs, because a set can't use those. An item whose first paragraph is sensitive is left out, even when that part is behind the 300 letters of the summary.
- `news[0]["id"]` is empty: it is ESPN's number of an article, and `facts` would ask ESPN for it. The story's `key` holds the item's id.
- The list is sorted by how much is said about a story, as before, so feed stories stand between ESPN's. An `american` site gets the few places of an American league.
- Of two items with the same title, the second is left out, as for ESPN's articles.
- After the pipeline's review: a feed that answers without any item is a warning too, `the feed of The Guard is empty`.
- The review's other points stand as built: a file without any site says that it has no active site; the facts are the article as its feed has it now, with its present title and day, so that they fit its text; the plate and `facts_intro` keep the words around the names of the sites.

## Phase 3: Feed facts, mark and no ESPN table

Status: done. Files: `shows/sports-daily/sources.py`, `shows/sports-daily/tests/test_bounce_back_sites.py`.

The facts of a feed story are the article as its feed has it now, in the two sections of the design, and ESPN is not asked. An item that has left its feed, or a site that has left the file, is refused with a clear error, so that the run goes on to the next story.

**Checks**

- `python -m pytest shows/sports-daily/tests/test_bounce_back_sites.py -v`: passed.
- `ruff check shows`: no findings.
- `sdlc_stage.py verify --phase 3`: passed.

**Deviations and notes**

- The line of "News" is `2026-12-21 The Guard: <headline>`, in the form of ESPN's news lines. The summary is the start of the article, which is the next section, so it isn't said twice.
- `source` is the address of the feed, as for Safe Mode's and ESPN's facts, and `sources` has an entry for each section, as the script book needs.
- `FEEDS` finds a story's site by its `path`, instead of a function `_feed_site`.
- `named(language)` is here, and not in phase 4 in `look.py` and `prompts.py` both: `SITES` is in this file, and the rule is written once.

## Phase 4: Active-site plate, prompt, facts_intro and README

Status: done. Files: `shows/sports-daily/look.py`, `shows/sports-daily/prompts.py`, `shows/sports-daily/show.toml`, `shows/sports-daily/README.md`, `shows/sports-daily/tests/test_bounce_back_show.py`, `shows/sports-daily/tests/test_bounce_back_sites.py`.

The plate on the stage and the Chinese prompt name the sites that the show reads, two at most, and with today's file they are the same as before. The README says how to add a site and that its feed must carry the articles' text.

**Checks**

- `python -m pytest shows/sports-daily/tests/test_bounce_back_show.py shows/sports-daily/tests/test_bounce_back_sites.py -v`: passed.
- `ruff check shows`: no findings.
- `sdlc_stage.py verify --phase 4 --full`: passed.

**Deviations and notes**

- `look.py` and `prompts.py` take the names from `sources.named`, instead of `plate` and `_sites`. The whole plate is `AI-generated · facts: ESPN`.
- In Chinese there is a space before 等, `ESPN、The Guard 等`, because the names are in Latin letters.
- `facts_intro` keeps the rest of its sentence.
- The README says that the terms of each site must allow the use of its text before the show earns money, as it said of ESPN.
