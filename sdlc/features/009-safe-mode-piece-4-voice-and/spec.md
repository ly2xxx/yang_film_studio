<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-4@844fa62 -->
## Summary
Adds Safe Mode Piece 4 so a chosen `shows/tech-daily/episodes/` folder can become a voiced MP4 and a reviewer-ready report package. The existing `safemode` package gains voice recording, sound effects, video rendering, `made.json`, and `report`, while keeping the book available when voice or video fails.

## Behaviour
1. Given a valid episode folder containing `script.json` and `facts.json`, when `PYTHONPATH=shows/tech-daily python -m safemode film <folder>` runs with a working `speak` and ffmpeg, then the command exits 0 and writes `safe-mode-<episode>.mp4` in `<folder>`.
2. Given a successful `film` run, when the book is inspected, then `script.md` and `safe-mode-<episode>.pdf` have been rebuilt after `timing.json` exists so recorded speech times are used.
3. Given a script and a fake `speak`, when `voice.record(folder, script)` runs, then `<folder>/voice/` contains one WAV file per spoken line, named `<segment>-<line>.wav`.
4. Given a script and a completed `voice.record`, when `timing.json` is read, then it has one `lines` entry per script line in script order, and each entry carries `speech`, `voice_file` and `parts` for that line.
5. Given `SAFE_MODE_VOICE` is not set, when `voice.record` calls `speak`, then the voice used is `bm_daniel`.
6. Given `SAFE_MODE_VOICE` is set, when `voice.record` calls `speak`, then the voice used is the value of `SAFE_MODE_VOICE`.
7. Given script text containing money, spellable acronyms, `SAID` words, numeric dashes and word-internal hyphens, when `speakable(text)` is applied, then the text passed to `speak` uses the approved read forms while `timing.json`'s `parts` word counts are taken from the script's own sentence with `timing.tokens`.
8. Given every value in `write.BEATS` and the named `applause` and `cheer` cues, when `sfx.cue(beat, seconds)` is called, then it returns a sound for each of those cues.
9. Given an integer sample count, when `sfx.room_tone(samples)` is called, then it returns exactly that many samples and `sfx.RATE` is 24000.
10. Given no arguments, when `sfx.error_chime()` is called, then it returns a non-empty sound array that is not a system sound.
11. Given no arguments, when `sfx.dial_up()` is called, then it returns a non-empty made-up modem sound array.
12. Given a `Show` with a known `duration`, when `video.mix(show, folder)` runs, then the returned sound has exactly `round(show.duration * 24000)` samples.
13. Given recorded voice timing, when `video.mix(show, folder)` runs, then `show.mouth` is set from the voice rather than from an estimate.
14. Given `video.render(show, sound, out, stop=2)` and ffmpeg present, then `out` is an H.264/AAC video at 1280x720 and 24 frames a second containing the first two seconds of frames.
15. Given `python -m safemode write --made <file> ...` succeeds with a valid pick, then `<file>` contains JSON with `folder`, `episode`, and a `marker` of the approved `<!-- safe-mode-story ... -->` shape built from the episode date, `topics.about_ai(topic)` and `facts.picked_keys(topic)`.
16. Given the target episode folder name already exists, when `write` runs for the same episode name, then it uses `<episode>-2` and does not change the older folder.
17. Given both `<episode>` and `<episode>-2` already exist, when `write` runs for the same episode name, then it uses `<episode>-3` and does not change either older folder.
18. Given a `made.json` file, when `PYTHONPATH=shows/tech-daily python -m safemode report --made <file> --out-dir <dir>` runs, then `<dir>/title.txt`, `<dir>/pr.md` and `<dir>/report.md` are written.
19. Given report inputs, when `pr.md` and `report.md` are read, then each contains the book link, the video status with an artifact link when `<folder>/safe-mode-<episode>.mp4` exists or a line saying there is none, the logline, the length, the tries, the names to read before posting, and `marker` as the last line.
20. Given `report.md`, when it is read, then its full report set is inside `<details>` and script-derived text is escaped so it cannot start a Markdown comment, a tag, or an `@` mention.
21. Given voice recording fails, when `film` runs, then it prints `::warning title=Safe Mode video::<why>`, leaves the book present, removes `voice/` and `timing.json`, and exits 0.
22. Given video rendering fails after voice recording, when `film` runs, then it prints `::warning title=Safe Mode video::<why>`, leaves the book present, removes the half-made video file, and exits 0.
23. Given the book cannot be made, when `film` runs, then the command exits 2.
24. Given `python -m safemode --help`, when the output is read, then it lists only `find` and `pick` and does not list `book`, `film` or `report`.
25. Given the voice and episode tests run without network access, secrets or model files, when they use a fake `speak`, then `test_safe_mode_voice.py` and `test_safe_mode_episode.py` pass.
26. Given ffmpeg is present, when the episode test renders video, then it renders and checks two seconds of video.
27. Given `ruff check shows` is run, then it is clean.
28. Given the existing tests are run, then they still pass.

## Interfaces

### `shows/tech-daily/safemode/__main__.py`
```python
def main(argv: list[str] | None = None) -> int
```
Changes:
- Adds the hidden subcommand `film <folder>`.
- Adds the hidden subcommand `report --made <file> --out-dir <dir>`.
- Adds `--made <file>` to the `write` subcommand.
- Help output still lists only `find` and `pick`.

### `shows/tech-daily/safemode/write.py`
```python
def run(pick, root)
```
Existing Piece 2 signature is retained. Behaviour changes so a taken episode name gets `-2`, `-3`, never the old folder. The CLI writes `made.json` when `write --made <file>` is supplied.

### `shows/tech-daily/safemode/sfx.py` (new)
```python
RATE = 24000

def cue(beat: str, seconds: float) -> np.ndarray | None
def applause(seconds: float = 2.0, density: float = 260, seed: int = 4) -> np.ndarray
def cheer(seconds: float = 2.2, seed: int = 5) -> np.ndarray
def room_tone(samples: int) -> np.ndarray
def error_chime() -> np.ndarray
def dial_up() -> np.ndarray
```

### `shows/tech-daily/safemode/voice.py` (new)
```python
def record(folder: Path, script: dict, speak=None) -> None
def speakable(text: str) -> str
```
The injectable callable has the shape:
```python
def speak(text: str, speed: float) -> tuple[np.ndarray, int]
```
`kokoro_onnx` is imported only inside the real `speak`.

### `shows/tech-daily/safemode/video.py` (new)
```python
def mix(show: Show, folder: Path) -> np.ndarray
def render(show: Show, sound: np.ndarray, out: Path, stop: float | None = None) -> None
def film(folder: Path, script: dict) -> Path
```

### `shows/tech-daily/safemode/episode.py` (new)
```python
def film(folder: Path) -> Path
def report(made: dict, out_dir: Path) -> None
```

### Data shapes
- `made.json`: `{"folder": str, "episode": str, "marker": str}`.
- `timing.json`: existing Piece 2 shape, `{"lines": [{"speech", "voice_file", "parts"}]}`, one entry per line in order.
- `voice/`: one `voice/<segment>-<line>.wav` per spoken line.

## Out of scope
- Other languages, posting to video sites, real people's voices or faces, and committing `.mp4` or `.wav` files.
- Changes to `shows/sports-daily` or `bounce-back.yml`, or touching `vdlc-book.yml`.
- Additional show formats, voice cloning, automatic publishing beyond the report package, and the left-out air horn or shouting sounds.

## Open questions
- The approved design does not state return types for `voice.record`, `episode.film` or `episode.report`; assumed `None`, `Path` and `None` respectively.
- The exact separator between picked item keys inside the `made.json` marker is not stated; assumed a single space, while keeping the approved `<!-- safe-mode-story ... -->` marker shape.
- The exact source for the report's “names to read”, `logline`, `length` and `tries` is not shown; assumed these come from the existing episode data and the facts/source names.
- The return type of `write.run` is not shown; the Piece 2 signature is retained and `--made` handling is at the CLI layer.
