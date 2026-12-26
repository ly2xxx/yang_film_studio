<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#piece-1@bc4ecdd -->
## Summary
Safe Mode in `shows/tech-daily/` will read its three existing news sites from a new validated `sources.json` through a new `sites.py`, preserving today’s items, keys, order and facts. The change adds a documented site schema, RSS/Atom reading, `talk` and `active` handling, banner source tracking and talk-site prompt wording so future site changes need only the file. A malformed file stops the run with every problem explained; feed failures remain warnings and other sites continue.

## Behaviour
1. Given the real `shows/tech-daily/sources.json`, when `sites.load` is called, then it returns three `Site` records in file order `ars`, `tc`, `hn` with names `Ars Technica`, `TechCrunch`, `Hacker News`; types `feed`, `feed`, `hacker-news`; URLs equal to the pre-change `ARS_URL`, `TC_URL`, `HN_URL`; `tc.id == "guid"`; `ars.skip_sections == ["Culture", "Health", "Cars"]`; `tc.skip_sections == ["Culture", "Health", "Cars"]`; `ars.skip_lines == ["Read full article", "Comments"]`; `hn.talk is True`; all three `active` true; and no `SettingsError`.
2. Given a `sources.json` file that is not valid JSON, when `sites.load` is called, then it raises `SettingsError` whose `.problems` contains one plain sentence saying the file is not JSON.
3. Given a file lacks the top-level `sites` field, or a site object lacks any required field `name`, `key`, `type` or `url`, when `sites.load` is called, then it raises `SettingsError` with one sentence per missing field naming the site or index and the field.
4. Given a site object contains a field not in `name`, `key`, `type`, `url`, `id`, `skip_sections`, `skip_lines`, `talk`, `active`, when `sites.load` is called, then it raises `SettingsError` with one sentence naming the site and unknown field.
5. Given a site field has a wrong JSON type or a disallowed value, when `sites.load` is called, then it raises `SettingsError` with one sentence naming the site and field: `name` empty, over 24 characters or containing `:`; `key` not lower-case letters and digits; `type` not `feed` or `hacker-news`; `url` not starting `https://`; `id` not `link` or `guid`; `skip_sections` or `skip_lines` not an array of strings; `talk` or `active` not a boolean.
6. Given two sites share a `name` or share a `key`, when `sites.load` is called, then it raises `SettingsError` with one sentence naming the repeated field.
7. Given `{"sites": []}` or a file where every site has `"active": false`, when `sites.load` is called, then it raises `SettingsError` with one sentence saying the file has no active site.
8. Given a file with more than one problem, when `sites.load` is called, then it raises `SettingsError` and `.problems` contains one sentence per problem, with every problem present.
9. Given the real file, when `read` runs with fixed fake feeds, then only active sites are fetched, in file order, and the items’ `source`, order and facts match the pre-change output.
10. Given feed items from the three real sites, when `read` runs, then keys remain exactly `ars:<last part of the link>`, `tc:<p number from the guid or the link’s last part when there is no p number>` and `hn:<objectID>`, with no key pattern changed.
11. Given an RSS 2.0 feed with `<rss><channel><item>`, when `read` runs, then each item uses `<title>`, the `<link>` that is `alternate` or has no `rel`, `<pubDate>`, the first `<category>` text, and `<content:encoded>` or else `<description>` for text.
12. Given an Atom feed with `<feed><entry>`, when `read` runs, then each entry uses `entry`, `title`, the `link` that is `alternate` or has no `rel`, `published` or else `updated`, the first `category`’s `term`, and `content` or else `summary`.
13. Given a feed response whose XML root is neither `rss` nor `feed`, when `read` runs, then it emits `report.warning("Safe Mode news", ...)` naming the site, contributes no items from that site, and other active sites continue.
14. Given a feed item whose first category term matches the site’s `skip_sections` in lower case, when `read` runs, then that item is omitted.
15. Given a feed text paragraph whose lower-case text matches the site’s `skip_lines`, when `read` runs, then that paragraph is omitted from `text`; for Ars Technica the paragraphs `Read full article` and `Comments` are omitted.
16. Given a feed item whose computed id is empty, when `read` runs, then that item alone is omitted with a `report.warning("Safe Mode news", ...)` naming the site, and other items and sites continue.
17. Given an active site URL raises `OSError`, when `read` runs, then `::warning title=Safe Mode news::could not read <site name>` is emitted and other active sites continue.
18. Given all active site URLs raise `OSError`, when `read` runs, then it returns `[]` and emits one warning per active site.
19. Given active sites returned items, when the count line is produced, then it is exactly `- News read: Ars Technica 12, TechCrunch 18, Hacker News 29`, with each active site name and count in file order.
20. Given an item whose site has `talk: true`, when grouping runs, then the item is placed in the talk group using the `talk` field rather than the literal name `Hacker News`.
21. Given no model is available, when `arrange` falls back, then it lists enough-text items from every active non-`talk` site, including a 95-word TechCrunch item.
22. Given a file with active and paused sites, when `checks.SOURCES` is read, then it contains every site’s `name` in file order, including paused sites.
23. Given a site with `active: false`, when `read` runs, then its URL is not fetched and it contributes no items.
24. Given a paused site’s name, when `checks.banner` validates a banner naming it, then the banner is accepted.
25. Given today’s real file with one talk site, Hacker News, when prompts are built, then the two talk sentences are exactly `A Hacker News title` and `Hacker News is`, and Safe Mode prompts otherwise stay unchanged letter for letter.
26. Given two talk sites named Hacker News and Lobsters, when prompts are built, then the sentences are exactly `A Hacker News or Lobsters title` and `Hacker News and Lobsters are`.
27. Given no talk sites, when prompts are built, then both talk-site sentences are omitted.
28. Given a fourth feed site with an RSS 2.0 URL in `sources.json` and no code change, when `read`, `banner` and prompts run, then its items are read, its banner name is accepted, and prompts still build.
29. Given a fourth feed site with an Atom URL in `sources.json` and no code change, when `read`, `banner` and prompts run, then its items are read, its banner name is accepted, and prompts still build.
30. Given `shows/tech-daily/README.md`, when read, then it has a `News sites` part documenting every field, how to add a site, pausing with `"active": false`, and never changing a `key`.
31. Given `shows/tech-daily/tests/test_safe_mode_sites.py`, when the safe-mode tests run without network or secrets, then it covers each `sites.load` refusal, the real file, a fourth RSS site, a fourth Atom site, and a paused site that is not read but whose banner works.
32. Given the repository, when `ruff check shows` runs, then lint passes.
33. Given the existing Safe Mode tests, when they run, then they still pass.

## Interfaces
### `shows/tech-daily/sites.py` (new)
```python
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from vdlc_shows.settings import SettingsError

@dataclass(frozen=True)
class Site:
    name: str
    key: str
    type: Literal["feed", "hacker-news"]
    url: str
    id: Literal["link", "guid"] = "link"
    skip_sections: list[str] = field(default_factory=list)
    skip_lines: list[str] = field(default_factory=list)
    talk: bool = False
    active: bool = True

def load(path: Path) -> tuple[Site, ...]:
    ...
```
`load` raises `vdlc_shows.settings.SettingsError` with every problem in `.problems`.

### `shows/tech-daily/sources.json` (new)
```json
{
  "sites": [
    {
      "name": "Ars Technica",
      "key": "ars",
      "type": "feed",
      "url": "<current ARS_URL>",
      "skip_sections": ["Culture", "Health", "Cars"],
      "skip_lines": ["Read full article", "Comments"],
      "talk": false,
      "active": true
    },
    {
      "name": "TechCrunch",
      "key": "tc",
      "type": "feed",
      "url": "<current TC_URL>",
      "id": "guid",
      "skip_sections": ["Culture", "Health", "Cars"],
      "skip_lines": [],
      "talk": false,
      "active": true
    },
    {
      "name": "Hacker News",
      "key": "hn",
      "type": "hacker-news",
      "url": "<current HN_URL>",
      "skip_sections": [],
      "skip_lines": [],
      "talk": true,
      "active": true
    }
  ]
}
```
The three `<current ..._URL>` placeholders are the existing `sources.py` URL strings moved unchanged.

### `shows/tech-daily/sources.py`
```python
SITES: tuple[Site, ...] = sites.load(Path(__file__).with_name("sources.json"))
```
Remove the module constants `ARS_URL`, `TC_URL`, `HN_URL`, `FEEDS`, `SECTION_DROP` and `CLOSING`.
`read`, `items`, `_group` and `arrange` keep their existing names, parameters and return types; only their data source, filtering and grouping rules change. Items remain dictionaries with exactly `key`, `source`, `section`, `title`, `date`, `url`, `text`, `points`, `comments`.

### `shows/tech-daily/checks.py`
`SOURCES` keeps its existing collection type and becomes every `Site.name` from the file, in file order, including sites with `active: false`.

### `shows/tech-daily/prompts.py`
No new names or signatures. `RULES` remains a plain string that is never formatted; `TOPICS` keeps doubled braces. The two Hacker News sentences are derived from the `talk` site names as specified in Behaviour.

### `shows/tech-daily/README.md`
Add a `News sites` part covering every field, how to add a site, pausing with `"active": false`, and never changing a `key`.

### `shows/tech-daily/tests/test_safe_mode_sites.py` (new)
Pytest tests for every `sites.load` refusal, the real file, a fourth RSS site, a fourth Atom site, and a paused site that is not read but whose banner works.

## Out of scope
Any change to Bounce Back or `shows/sports-daily/`. Adding a new site to the real `sources.json`. Reading article web pages. Sites that need a key or password. The engine `ly2xxx/.vdlc-shows`, workflows, committed episodes, or the stage except the later piece 3 one line of text. Importing between `shows/tech-daily/` and `shows/sports-daily/`. Changing the words in `UNSAFE_TERMS` or `SENSITIVE`, the hours and days, the limits, or the order of stories. Changing hidden marker key formats. Tests that use network, secrets, manual steps or git.

## Open questions
None.
