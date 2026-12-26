# News sites in a file: status

Design: [`docs/news-sites.md`](../../docs/news-sites.md) · Base branch: `main` · State: in progress

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Safe Mode's sites | `017-news-sites-piece-1-safe-mode` | [218](https://github.com/ly2xxx/yang_film_studio/issues/218) | [224](https://github.com/ly2xxx/yang_film_studio/pull/224) | merged |
| 2: Bounce Back's sites and leagues | `018-news-sites-piece-2-bounce-back` | [227](https://github.com/ly2xxx/yang_film_studio/issues/227) | [230](https://github.com/ly2xxx/yang_film_studio/pull/230) | merged |
| 3: Other sports sites | `019-news-sites-piece-3-other-sports` | [234](https://github.com/ly2xxx/yang_film_studio/issues/234) | | building |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Piece 3: a new plan is asked for.

## Deviations and follow-ups

- Piece 1: the first plan left the README for the last phase, but a test wants it to name every code file. The design now says so, and the plan was made again. The old and the new code gave the same 60 items and prompts on the day's saved answers of the three sites.
- Piece 2: the old and the new code asked for the same 97 addresses and gave the same 22 stories on the day's saved answers. ESPN's articles can't be reached from the build machine, so the first daily run is the real check of those.
- Piece 3: the first plan gave a story and its facts shapes that Bounce Back doesn't have, and froze a test that must change. The design now has the exact shapes, and the plan was made again.
