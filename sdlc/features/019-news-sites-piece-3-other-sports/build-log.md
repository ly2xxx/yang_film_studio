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
- Of two items with the same title, the second is left out.
