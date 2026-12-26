## Phase 1: Validated site file

Status: done. Files: `shows/tech-daily/sources.json`, `shows/tech-daily/sites.py`, `shows/tech-daily/README.md`, `shows/tech-daily/tests/test_safe_mode_sites.py`.

`sources.json` holds today's three sites with the addresses copied from `sources.py`. `sites.load` returns them in the file's order, or refuses the file with every problem in it. Nothing reads the file yet.

**Checks**

- `python -m pytest shows/tech-daily/tests/test_safe_mode_sites.py -v`: passed.
- `ruff check shows`: no findings.
- `sdlc_stage.py verify --phase 1`: passed.

**Deviations and notes**

- Each problem starts with `sources.json: ` and then the plan's sentence, because a failed run shows it without any other context. A bad value also says what is right: `Site TechCrunch has a bad key: it must be small letters and digits`.
- Repeated names are compared without capitals, so `ars technica` beside `Ars Technica` is refused.
- Two more refusals: a missing file, and a second top-level field beside `sites`.
