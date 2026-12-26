<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#done,docs/news-sites.md#piece-2@fd7e26b -->
# Intent: Bounce Back sites and leagues from its own files

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Bounce Back’s operators cannot change which ESPN league feeds the show follows without editing Python, because its site addresses and its 17 leagues live in `sources.py`. That makes adding, reordering, pausing or correcting a league a code change, and mistakes in a site or league list have no single reviewable file that refuses them with a clear explanation. Old episodes also depend on item keys staying stable, so an accidental change can break a re-film and its facts.

## Outcome
Bounce Back in `shows/sports-daily/` reads its ESPN site and its 17 leagues from its own `sources.json` through `sites.py`, while keeping tonight’s output the same: the same addresses, items, keys, order and facts as before, with no new site. A bad file is refused with `vdlc_shows.settings.SettingsError` listing every problem as a plain sentence naming the site and field, and a site that does not answer is only a warning. `sources.py` works out its site and league values from that file, and the README explains how to add, reorder or remove a league and what each league field does.

## Done when
- `shows/sports-daily/sources.json` describes one active ESPN site with `name` `"ESPN"`, `key` `"espn"`, `type` `"espn"`, today’s `api` and `articles` values, and exactly the 17 leagues from `SPORTS` in today’s order; each league has `name` and `path` once, today’s `american`, `never_first`, `scores` and `table` values, and omission defaults to false, false, true and true.
- `shows/sports-daily/sites.py` provides the frozen `League` and `Site` dataclasses and `load(path) -> tuple[Site, ...]`; a bad file raises `vdlc_shows.settings.SettingsError` with every problem as a plain sentence naming the site and field, including a repeated `espn` site, a site with no league, and no active site; `active` pauses a site as in piece 1, and a site’s `type` decides which fields it has.
- `shows/sports-daily/sources.py` uses `SITES` and values worked out from it in place of `API`, `ARTICLE`, `SPORTS`, `US_LEAGUES` and `NEVER_FIRST`; checks for `soccer/all` ask for `scores`, Cricket asks for `table`, and an old issue pick whose league is no longer in the file is still made with the defaults.
- With this epic’s `sources.json`, Bounce Back reads the same addresses and gives the same items, keys, order and facts as before; keys in old hidden markers never change and no new site is added.
- `shows/sports-daily/README.md` has the two rows for `sites.py` and `sources.json` and a “Which sports” section saying how to add, reorder or take out a league and what each field does; `tests/test_bounce_back_sites.py` runs with pytest, no network and no key, covers each refusal and the real file’s 17 leagues in order, and shows a league added in a test’s file is read with its `american`, `never_first`, `scores` and `table` doing what they say; `ruff check shows` passes.
- The existing tests still pass.

## Not in scope
- The engine `ly2xxx/.vdlc-shows`, its `show.toml` field rules, the workflows, committed episodes, and piece 3’s stage text or new site type.
- Safe Mode’s piece 1 files; this piece covers Bounce Back’s site and league file only.
- Reading an article’s web page, adding any site beyond ESPN, and any site or feature that needs a key or password.
- Changing the show’s identity, `UNSAFE_TERMS`, `SENSITIVE`, hours and days, limits, story order, `US_WORDS`, `US_MAX`, `CANDIDATES`, the rest of the code’s constants, or any existing item key.
- Adding a new league beyond today’s 17 as part of this piece.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/news-sites.md#rules-for-every-piece`
- `docs/news-sites.md#facts-the-plan-must-not-guess`
- `docs/news-sites.md#done`
- `docs/news-sites.md#piece-2`

