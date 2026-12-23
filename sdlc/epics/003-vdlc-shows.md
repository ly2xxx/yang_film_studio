# VDLC shows: status

Design: [`docs/vdlc-shows.md`](../../docs/vdlc-shows.md) · Base branch: `main` · State: building

| Piece | Repository | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 0: A summary now | `yang_film_studio` | `011-vdlc-shows-piece-0-a-summary` | [118](https://github.com/ly2xxx/yang_film_studio/issues/118) | [123](https://github.com/ly2xxx/yang_film_studio/pull/123) | merged |
| 1: The base | `.vdlc-shows` | | | | planned |
| 2: Topics and scripts | `.vdlc-shows` | | | | planned |
| 3: Voice, sound and video | `.vdlc-shows` | | | | planned |
| 4: Script book and report | `.vdlc-shows` | | | | planned |
| 5: The staged workflow | `.vdlc-shows` | | | | planned |
| 6: Safe Mode moves | `yang_film_studio` | | | | planned |
| 7: Bounce Back moves | `yang_film_studio` | | | | planned |
| 8: The plugin skill | `vdlc-plugin` | | | | planned |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Piece 1, in `.vdlc-shows`. First the owner creates `ly2xxx/.vdlc-shows` and adds its `OLLAMA_API_KEY` secret, before piece 1.

## Deviations and follow-ups

- **Piece 0:** The scripts keep `gh api`, where the plan assumed `gh issue create`. The file table is made with `find` and `numfmt`, so a small file shows as `4.3KB` and not `0.0MB`. Bounce Back's failure text now goes through `out/failure.md`. The tests run the real report command on a committed episode. The summary has not been seen on GitHub until the next run of each show.
