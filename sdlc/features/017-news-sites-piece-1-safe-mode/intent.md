<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#piece-1@144fc3c -->
# Intent: Safe Mode's sites from a validated file

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Safe Mode's maintainers cannot change or pause a news site without editing code, tests, prompts and checks. That costs time and risks altering tonight's news or the hidden marker keys stored in old episodes. The show needs one validated, machine-readable site list that preserves today's output exactly while making site changes safe and explainable.

## Outcome
Safe Mode in `shows/tech-daily/` reads the three current sites from a validated `sources.json` via `sites.py`, in today's order and with today's values. The show keeps producing the same items, keys, order and facts as before, while a new RSS or Atom site can be added through the file without code changes; paused sites remain known to banners but are not read; and a bad file stops the run with every problem explained. Feed failures remain warnings and the other sites continue.

## Done when
- `sources.json` is accepted with `ars`, `tc` and `hn` in today's order and values, and `sites.load` refuses a non-JSON file, a missing or unknown field, a wrong type or value, a repeated name or key, or a file with no active site, raising `SettingsError` with every problem as one plain sentence naming the site and field.
- Reading the active sites gives the same addresses, items, keys, order and facts as before; keys such as `ars:<last part of the link>`, `tc:<p number or last part of the link>` and `hn:<objectID>` do not change, and no new site is added.
- The feed reader handles RSS 2.0 and Atom, uses `id`, `skip_sections`, `skip_lines`, `talk` and `active` as specified, leaves out an empty id alone with a warning, warns and continues when a site does not answer, and `items` reports how many each active site gave.
- `talk` sites drive grouping and prompts; without the model the fallback lists enough-text items from every non-`talk` site; `checks.SOURCES` names every site in the file, paused ones too, so old-episode banners still work; `README.md` documents each field, how to add a site, pausing with `"active": false`, and never changing a `key`.
- A fourth site, RSS and then Atom, goes through read, banner and prompts with no code change; tests cover each refusal, the real file, and a paused site that is not read but whose banner still works; lint passes with `ruff check shows`.
- The existing tests still pass.

## Not in scope
Any change to Bounce Back or `shows/sports-daily/`; adding a new site to the real file; reading article web pages; sites that need a key or password; the engine, workflows, committed episodes, or the stage except the later piece 3's one line of text.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/news-sites.md#rules-for-every-piece`
- `docs/news-sites.md#facts-the-plan-must-not-guess`
- `docs/news-sites.md#piece-1`

