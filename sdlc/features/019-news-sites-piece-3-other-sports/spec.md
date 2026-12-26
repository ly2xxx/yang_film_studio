<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#done,docs/news-sites.md#piece-3@ac5f15e -->
## Summary
Bounce Back in `shows/sports-daily/` gains a `"feed"` site type so sports RSS and Atom feeds can become their own stories and fact blocks beside ESPN. Feed stories follow the same pipeline, sensitive items stay out, active sites are named in the plate and Chinese prompt, and ESPN can be paused but not removed. No feed site is added to the current `sources.json`, so today’s ESPN-only stories and output remain unchanged.

## Behaviour
1. Given a `sources.json` containing one site of `type: "feed"` with valid `name`, `key`, `url`, `id`, `skip_sections`, `skip_lines`, `active` and `american`, when `sites.load` reads it, then it returns a `Feed` carrying those values.
2. Given a feed site whose `key` is `espn`, when `sites.load` reads the file, then it raises `SettingsError` with a problem naming the site and saying the key must not be `espn`.
3. Given a feed site marked `active: false`, when `sites.load` reads it and `gather` runs, then the site is accepted and its feed is not read.
4. Given a `sources.json` whose ESPN site is `active: false` and which has at least one active feed site, when `sites.load` and `gather` run, then no error is raised and only the feed sites are read.
5. Given a `sources.json` with no ESPN site entry at all, when `sites.load` reads it, then it raises `SettingsError` with a problem naming ESPN and saying it may be paused but not removed.
6. Given a feed site missing `url`, when `sites.load` reads it, then it raises `SettingsError` with a problem naming the site and `url`.
7. Given a feed site with an unknown field, when `sites.load` reads it, then it raises `SettingsError` with a problem naming the site and the field.
8. Given two sites with the same key, when `sites.load` reads the file, then it raises `SettingsError` with a problem saying the key is repeated.
9. Given a `sources.json` with no active site, when `sites.load` reads it, then it raises `SettingsError` with a problem saying the file has no active site.
10. Given a `sources.json` with several problems, when `sites.load` reads it, then `SettingsError.problems` contains one plain sentence for every problem.
11. Given the committed `shows/sports-daily/sources.json`, when it is loaded, then no site has `type: "feed"` and the ESPN stories, keys, order, facts, plate and prompt text are unchanged.
12. Given a feed site with RSS 2.0 or Atom entries dated today or yesterday, when `gather` runs, then each usable entry becomes one story with key `<site key>:news:<id>`, `path` equal to the site key, `league` equal to the site name, no match and no team, `summary` equal to its first paragraph cut to at most 300 letters at a word, and exactly one entry in `news`.
13. Given a feed entry whose title contains a sensitive term, when `gather` runs, then no story is made from that entry.
14. Given a feed entry whose summary contains a sensitive term, when `gather` runs, then no story is made from that entry.
15. Given a feed entry with fewer than 90 words of text, when `gather` runs, then no story is made from that entry.
16. Given an active feed site that answers with no entries or with no entry having 90 words, when `gather` runs, then `report.warning("Bounce Back news", ...)` is made with text saying that site gave no usable story.
17. Given an active feed site whose URL does not answer, when `gather` runs, then a warning names that site and the other feed sites still produce their stories.
18. Given an active feed site that produces stories, when `gather` runs, then the run page gets a line naming that site and the number of stories it gave.
19. Given a feed entry missing a required field, when `gather` runs, then that entry is left out alone with a warning and the other entries continue.
20. Given a feed story, when it passes through `items`, `arrange`, `mark` and `facts`, then it is carried through each step without being dropped.
21. Given a feed story with a headline and day, when `facts` runs, then its parts contain `"News"` and `"Article: <headline> (<day>)"`.
22. Given a feed story with more than 16 non-sensitive paragraphs and at least one sensitive paragraph, when `facts` runs, then at most 16 non-sensitive paragraphs are included and no sensitive paragraph is included.
23. Given a feed story whose id is no longer in its feed, when `facts` runs, then it raises `ValueError` with a message saying the item has left the feed.
24. Given an ESPN match story and a feed article about the same match, when stories are arranged, then both remain on the list and are not joined.
25. Given a feed story, when `facts` runs, then it does not ask ESPN for a table.
26. Given the active sites, when the English plate in `look.py` is built, then it names at most two active site names and, when there are more, contains `and others`.
27. Given the active sites, when the Chinese plate in `look.py` is built, then it names at most two active site names and, when there are more, contains `等`.
28. Given today’s `sources.json` with only ESPN active, when the English plate in `look.py` is built, then the text is `facts: ESPN`.
29. Given today’s `sources.json` with only ESPN active, when the Chinese plate in `look.py` is built, then the text is `数据：ESPN`.
30. Given the active sites, when the Chinese prompt in `prompts.py` is built, then it names at most two active site names and, when there are more, contains `等`.
31. Given today’s `sources.json`, when the Chinese prompt in `prompts.py` is built, then it is unchanged.
32. Given `show.toml`, when read, then `facts_intro` is `以下是新闻网站的英文原文`.
33. Given `tests/test_bounce_back_show.py`, when run, then its `facts_intro` expectation is `以下是新闻网站的英文原文`.
34. Given `shows/sports-daily/README.md`, when read, then it explains how to add a `type: "feed"` site and states that the feed must carry the article text.
35. Given the test suite, when run, then every existing test still passes.

## Interfaces
- **`shows/sports-daily/sites.py`**: add the frozen dataclass `Feed` beside `Site`:
  - `name: str`
  - `key: str`
  - `url: str`
  - `id: str = "link"`
  - `skip_sections: list[str]` with the same empty-list default as Safe Mode’s `Site`
  - `skip_lines: list[str]` with the same empty-list default as Safe Mode’s `Site`
  - `active: bool = True`
  - `american: bool = False`
- **`shows/sports-daily/sites.py`**: change `TYPES` to `TYPES = {"espn": Site, "feed": Feed}`.
- **`shows/sports-daily/sites.py`**: `load(path)` keeps its existing parameters and return shape; a `type: "feed"` entry is returned as `Feed`, and validation still raises `settings.SettingsError(problems: list[str])` with `.problems`.
- **`shows/sports-daily/sources.py`**: add `WORDS = 90`.
- **`shows/sports-daily/sources.py`**: add the RSS/Atom reader helpers from piece 1: `_feed(data, site)`, `_rss_item(...)`, `_atom_entry(...)`, and `_id(site, guid, link) -> str`. `_rss_item` and `_atom_entry` keep piece 1’s signatures and return shapes.
- **`shows/sports-daily/sources.py`**: `gather` keeps its existing signature; it now also adds feed stories and the run-page feed counts and warnings.
- **`shows/sports-daily/sources.py`**: `ESPN` remains available as the configured ESPN `Site` when ESPN is paused.
- **`shows/sports-daily/look.py`**: the existing plate builder, which renders `facts: ESPN` and `数据：ESPN`, keeps its name and parameters; only its text changes to name active sites.
- **`shows/sports-daily/prompts.py`**: the existing Chinese prompt that names ESPN keeps its name and parameters; only its text changes to name active sites.
- **`shows/sports-daily/show.toml`**: `facts_intro = "以下是新闻网站的英文原文"`.
- **`shows/sports-daily/tests/test_bounce_back_show.py`**: change the quoted `facts_intro` expectation to `"以下是新闻网站的英文原文"`.
- **`shows/sports-daily/README.md`**: add the how-to for a `"feed"` site and the requirement that its feed carries the article text.

## Out of scope
- Adding an actual feed site to `shows/sports-daily/sources.json` now.
- Removing ESPN from `sources.json`.
- Reading article web pages.
- Requiring keys or passwords.
- Merging a feed article with ESPN’s story about the same match.
- Making ESPN provide a table.
- Changing the engine, workflows, committed episodes, or `stage.py`.
- Changing existing ESPN story keys or today’s ESPN-only output.
- Changing `shows/tech-daily/`.

## Open questions
None.
