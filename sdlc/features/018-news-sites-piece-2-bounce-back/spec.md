<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#done,docs/news-sites.md#piece-2@efecd86 -->
## Summary
Bounce Back now reads its one ESPN site and its 17 leagues from its own `sources.json` through `shows/sports-daily/sites.py`, while keeping the same addresses, items, keys, order and facts as before. A bad file stops the run with `vdlc_shows.settings.SettingsError` listing every problem in plain sentences, and the README explains how operators add, reorder or remove a league.

## Behaviour
1. Given `shows/sports-daily/sources.json`, when `sites.load(Path("shows/sports-daily/sources.json"))` completes, then it returns a tuple containing exactly one active `Site` with `name == "ESPN"`, `key == "espn"` and `type == "espn"`.
2. Given the site returned from the real `sources.json`, when `api` and `articles` are read, then `api` equals the current `API` value in `shows/sports-daily/sources.py` before this change, and `articles` equals the current `ARTICLE` value with `"/{id}"` removed.
3. Given the site returned from the real `sources.json`, when `leagues` is read, then it contains exactly 17 `League` values in the same order as the 17 entries of current `SPORTS` in `shows/sports-daily/sources.py`.
4. Given the 17 leagues, when each is compared with the current `SPORTS` entry at the same index, then `name`, `path`, `american`, `never_first`, `scores` and `table` match the current values.
5. Given a league object that omits `american`, `never_first`, `scores` or `table`, when loaded, then the omitted field is `False`, `False`, `True`, `True` respectively.
6. Given a league object whose `american`, `never_first`, `scores` or `table` is not a boolean, when loaded, then `vdlc_shows.settings.SettingsError` is raised with a problem naming the site, the league and the field.
7. Given a league object missing `name` or missing `path`, when loaded, then `SettingsError` is raised with a problem naming the site, the league and each missing field.
8. Given two leagues with the same `name` or the same `path`, when loaded, then `SettingsError` includes a problem naming the repeated league value.
9. Given a league whose `path` does not contain `/`, when loaded, then `SettingsError` names the site, the league and `path` as needing `sport/league`.
10. Given an ESPN site with a field not allowed for type `"espn"` (for example `colour`), when loaded, then `SettingsError` names the site and the unknown field.
11. Given a site whose `type` is not `"espn"` in this piece, when loaded, then `SettingsError` names the site and `type`.
12. Given an ESPN site missing `name`, `key`, `type`, `api`, `articles` or `leagues`, when loaded, then `SettingsError` lists every missing field with the site name.
13. Given an ESPN site whose `leagues` list is empty, when loaded, then `SettingsError` includes a problem naming the site and saying it has no league.
14. Given two sites whose `type` is `"espn"`, when loaded, then `SettingsError` includes a problem saying an `espn` site is repeated.
15. Given two sites with the same `key` or same `name` ignoring case, when loaded, then `SettingsError` includes a problem saying the repeated key or name.
16. Given `sources.json` has no active site, including `"sites": []` or every site with `active: false`, when loaded, then `SettingsError` includes the sentence `The file has no active site`.
17. Given one active site and one paused site in the same file, when loaded, then the paused site is returned with `active is False` and the active site is returned with `active is True`.
18. Given the path does not exist, when `load` is called, then `SettingsError` includes a problem naming the missing file.
19. Given the file is not valid JSON, when `load` is called, then `SettingsError` includes a problem naming the file and that it is not JSON.
20. Given the file has no `sites` field or has `sites` not as a list, when loaded, then `SettingsError` includes a problem naming the file and the `sites` field.
21. Given a site entry is not an object, when loaded, then `SettingsError` includes a problem naming the site number.
22. Given the file has several independent mistakes, when loaded, then `.problems` contains a separate plain sentence for every mistake, not only the first.
23. Given `shows/sports-daily/sources.py` is imported, when inspected, then it defines `SITES` as a `tuple[Site, ...]` loaded from `sources.json` and does not define `API`, `ARTICLE`, `SPORTS`, `US_LEAGUES` or `NEVER_FIRST`.
24. Given a temporary show folder whose `sources.json` changes the ESPN `api` and `articles` values, when `sources.py` requests ESPN data in that folder, then it uses those file values and not code constants.
25. Given an active ESPN request fails, when gathering news, then `report.warning("Bounce Back news", ...)` is made and no exception escapes.
26. Given the same ESPN responses as before this change, when gathering, items and facts run with the new `sources.json`, then the same addresses, items, keys, order and facts are produced and no new site is added.
27. Given an old hidden marker contains the ESPN key `soccer/eng.1:401879204`, when the same item is made after this change, then its key is exactly `soccer/eng.1:401879204`.
28. Given a league with `scores: false`, such as `soccer/all`, when match facts are gathered, then no scores are requested or used for that league.
29. Given a league with `table: false`, such as `cricket/`, when facts are gathered, then no table is requested or used for that league.
30. Given a story from an old issue whose league path is no longer in `sources.json`, when facts or items are made, then the story is still made with the default League flags `american=False`, `never_first=False`, `scores=True` and `table=True`.
31. Given a league with `american: true`, when story order is decided, then that league is treated as American in the same places the old `US_LEAGUES` were used.
32. Given a league with `never_first: true`, when story order is decided, then that league is never placed first in the same places the old `NEVER_FIRST` were used.
33. Given `shows/sports-daily/README.md`, when checked, then it names `sites.py` and `sources.json`, and has a section headed `Which sports` explaining how to add, reorder or take out a league and what each league field does.
34. Given `tests/test_bounce_back_sites.py`, when run with pytest without network access or a key, then it covers every refusal, the real file’s 17 leagues in order, and a league added in a test file whose `american`, `never_first`, `scores` and `table` values affect their respective decisions.
35. Given the repository, when `ruff check shows` is run, then it exits successfully.
36. Given the existing pytest suite, when run, then every existing test still passes.

## Interfaces
### `shows/sports-daily/sources.json`
A JSON object with exactly one key, `sites`, whose value is a list. For this piece the list holds one site object with these fields:

- `name: str` — `"ESPN"`.
- `key: str` — `"espn"`.
- `type: str` — `"espn"`.
- `api: str` — the current `API` value from `shows/sports-daily/sources.py`.
- `articles: str` — the current `ARTICLE` value from `shows/sports-daily/sources.py` with `"/{id}"` removed.
- `leagues: list[object]` — the 17 leagues currently in `SPORTS` in `shows/sports-daily/sources.py`, in that order.
- `active: bool` — optional, default `true`.

Each league object has:

- `name: str`
- `path: str` — `sport/league`, always containing `/`.
- `american: bool` — optional, default `false`.
- `never_first: bool` — optional, default `false`.
- `scores: bool` — optional, default `true`.
- `table: bool` — optional, default `true`.

### `shows/sports-daily/sites.py`
```python
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class League:
    name: str
    path: str
    american: bool = False
    never_first: bool = False
    scores: bool = True
    table: bool = True

@dataclass(frozen=True)
class Site:
    name: str
    key: str
    type: str
    api: str
    articles: str
    leagues: list[League]
    active: bool = True

def load(path: Path) -> tuple[Site, ...]
```

`load` raises `vdlc_shows.settings.SettingsError` for a bad file; the error’s `.problems` is the list of plain sentences. For this piece the only valid `Site.type` is `"espn"`, whose fields are `api`, `articles` and `leagues`; the common fields are `name`, `key`, `type` and `active`.

### `shows/sports-daily/sources.py`
Add:

```python
SITES: tuple[Site, ...]
```

`SITES` is loaded from `shows/sports-daily/sources.json`. Remove the module-level names `API`, `ARTICLE`, `SPORTS`, `US_LEAGUES` and `NEVER_FIRST`. Existing function signatures in `sources.py` remain unchanged.

## Out of scope
- The engine `ly2xxx/.vdlc-shows`, its `show.toml` field rules, the workflows, committed episodes, and piece 3’s stage text or new site type.
- Safe Mode’s piece 1 files; this piece covers Bounce Back’s site and league file only.
- Reading an article’s web page, adding any site beyond ESPN, and any site or feature that needs a key or password.
- Changing the show’s identity, `UNSAFE_TERMS`, `SENSITIVE`, hours and days, limits, story order, `US_WORDS`, `US_MAX`, `CANDIDATES`, the rest of the code’s constants, or any existing item key.
- Adding a new league beyond today’s 17 as part of this piece.

## Open questions
None
