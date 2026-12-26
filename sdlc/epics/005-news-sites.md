# News sites in a file: status

Design: [`docs/news-sites.md`](../../docs/news-sites.md) · Base branch: `main` · State: complete

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Safe Mode's sites | `017-news-sites-piece-1-safe-mode` | [218](https://github.com/ly2xxx/yang_film_studio/issues/218) | [224](https://github.com/ly2xxx/yang_film_studio/pull/224) | merged |
| 2: Bounce Back's sites and leagues | `018-news-sites-piece-2-bounce-back` | [227](https://github.com/ly2xxx/yang_film_studio/issues/227) | [230](https://github.com/ly2xxx/yang_film_studio/pull/230) | merged |
| 3: Other sports sites | `019-news-sites-piece-3-other-sports` | [234](https://github.com/ly2xxx/yang_film_studio/issues/234), [236](https://github.com/ly2xxx/yang_film_studio/issues/236) | [241](https://github.com/ly2xxx/yang_film_studio/pull/241) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Nothing is left to build. On `main` after piece 3, all 598 tests of the two shows pass.

What only a real run can check:

- Bounce Back's first daily run: ESPN's articles, which the build machine can't reach.
- Safe Mode's first daily run, with TechCrunch's AI feed.
- The first sports site that is added: the run's page says how many stories it gave, or that its feed has too little text.

## Deviations and follow-ups

- Piece 1: the first plan left the README for the last phase, but a test wants it to name every code file. The design now says so, and the plan was made again. The old and the new code gave the same 60 items and prompts on the day's saved answers of the three sites.
- Piece 2: the old and the new code asked for the same 97 addresses and gave the same 22 stories on the day's saved answers. ESPN's articles can't be reached from the build machine, so the first daily run is the real check of those.
- Piece 3: the first plan gave a story and its facts shapes that Bounce Back doesn't have, and froze a test that must change. The design now has the exact shapes, and the plan was made again.
- Piece 3: the names of the sites are worked out once, in `sources.named`. A feed can't have the name of one of ESPN's leagues, because a story's league is found by its name. With the day's saved answers the 22 stories and 97 addresses were still the same; in a trial with ESPN paused, a real feed gave a story and its facts.
- Added by the owner during the epic, not by a piece: TechCrunch's AI feed in Safe Mode ([231](https://github.com/ly2xxx/yang_film_studio/pull/231)). Two feeds of one website may share a key, so that an article in both counts once.
