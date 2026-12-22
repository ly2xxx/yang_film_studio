<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-4@7cec42d -->
## Approach
Add the smallest new surfaces that satisfy Piece 4: `sfx.py`, `voice.py`, `video.py`, and `episode.py` in the existing `safemode` package; hide `film` and `report` from help; add `write --made` and free episode suffixes; and cover each layer with fake-`speak` tests plus one optional two-second ffmpeg render test.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `PYTHONPATH=shows/tech-daily python -m safemode film <folder>` makes the book, records the voice, remakes the book with the recorded times, and produces `safe-mode-<episode>.mp4`; the mixed sound has exactly `round(show.duration * 24000)` samples and the mouth motion comes from the voice. | 1, 2, 12, 13, 14 | 3, 4 |
| `voice/` contains one WAV per spoken line and `timing.json` matches the script; the default voice is `bm_daniel` or `SAFE_MODE_VOICE`, and `speakable` changes what is read while captions keep the script's own words. | 3–7 | 2 |
| The sound effects cover every `write.BEATS` value plus applause and cheer, add the new `error_chime` and `dial_up` sounds, and `room_tone` takes a sample count at 24000 Hz. | 8–11 | 1 |
| `write --made <file>` writes `made.json` with `folder`, `episode` and a valid marker; a taken episode name gets `-2`, `-3` (never the old folder); `report --made ... --out-dir ...` writes `title.txt`, `pr.md` and `report.md` with the book link, video status, logline, length, tries, names to read and the marker as the last line, with `report.md` keeping the full set inside `<details>` and script text safely escaped. | 15–20 | 4 |
| A voice or video failure prints `::warning title=Safe Mode video::<why>`, leaves the book, removes the failed voice files/timing or half-made video, and still exits 0; only a book that cannot be made exits 2. `--help` lists only `find` and `pick`. | 21–24 | 4 |
| The new voice/episode tests use a fake `speak`; when ffmpeg is present one renders two seconds of video; `ruff check shows` is clean. The existing tests still pass. | 25–28 | 1–4 |

## Phase 1: Sound effects library

<!-- phase: 1 -->
<!-- targets: shows/tech-daily/safemode/sfx.py, shows/tech-daily/tests/test_safe_mode_voice.py -->
<!-- frozen: shows/tech-daily/tests/test_safe_mode_book.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_write.py -->

**Goal:** Every `write.BEATS` cue, `applause`, `cheer`, `error_chime`, `dial_up`, and exact-length `room_tone` exists and is tested.

**Changes:**
- `shows/tech-daily/safemode/sfx.py`: create the module with `RATE = 24000`.
  - Port the private synthesis helpers and non-voice effects from `shows/sports-daily/tools/sfx.py`: `_rng`, `_band`, `_low`, `_high`, `_resonator`, `_room`, `_envelope`, `_norm`, `_voice`, `_crowd_voices`, `laugh`, `groan`, `murmur`, `applause`, `cheer`, `gasp`, `_drum`, `rimshot`, `_saw`, and `sad_trombone`. Omit `air_horn` and any shouting.
  - Implement `def applause(seconds: float = 2.0, density: float = 260, seed: int = 4) -> np.ndarray` and `def cheer(seconds: float = 2.2, seed: int = 5) -> np.ndarray` with the ported helpers.
  - Implement `def room_tone(samples: int) -> np.ndarray`: return exactly `samples` float32 samples at `RATE`; for `samples <= 0`, return `np.zeros(0, dtype=np.float32)`.
  - Implement `def error_chime() -> np.ndarray`: two soft falling sine notes, normalized below clipping, never an OS sound.
  - Implement `def dial_up() -> np.ndarray`: a made-up modem burst of low noise plus two or three short tones, non-empty.
  - Implement `def cue(beat: str, seconds: float) -> np.ndarray | None` by lower-casing `beat` and matching: `laugh` → `laugh(seconds, size=1.2 if "big" in beat else 1.0)`, `applause` → `applause(seconds)`, `cheer` → `cheer(seconds)`, `groan` → `groan(seconds)`, `gasp` → `gasp(seconds)`, `rimshot` → `rimshot()`, `trombone` → `sad_trombone()`, `error chime` or `error` → `error_chime()`, `dial-up` or `dial up` → `dial_up()`, else `None`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_voice.py`, test `test_room_tone_exact_samples_and_rate`: assert `sfx.RATE == 24000`; call `sfx.room_tone(137)` and assert `isinstance(sound, np.ndarray)` and `sound.shape == (137,)`.
- [ ] `test_cue_covers_every_write_beat_and_named_cues`: iterate `sorted(write.BEATS) + ["applause", "cheer"]`; assert `sfx.cue(beat, 1.0)` is non-`None`, is an `np.ndarray`, and has `size > 0`; assert `sfx.cue("not a cue", 1.0) is None`.
- [ ] `test_error_chime_and_dial_up_are_nonempty`: assert both are non-empty `np.ndarray`s, all finite, with positive peak.
- [ ] Observable check: `python -m pytest shows/tech-daily/tests/test_safe_mode_voice.py -v` passes.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_voice.py -v && ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Voice recording and speakable text

<!-- phase: 2 -->
<!-- targets: shows/tech-daily/safemode/voice.py, shows/tech-daily/tests/test_safe_mode_voice.py -->
<!-- frozen: shows/tech-daily/safemode/sfx.py, shows/tech-daily/tests/test_safe_mode_book.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_write.py -->

**Goal:** `voice.record(folder, script, speak=fake)` writes one WAV per spoken line and a matching `timing.json`, with the approved spoken-form substitutions and default/env voice.

**Changes:**
- `shows/tech-daily/safemode/voice.py`: create the module.
  - Add private `def _voice() -> str: return os.environ.get("SAFE_MODE_VOICE", "bm_daniel")`.
  - Add `def speak(text: str, speed: float) -> tuple[np.ndarray, int]`: import `kokoro_onnx` only inside this function, load the same model/voice filenames used by `shows/sports-daily/tools/voice.py`, call `Kokoro(...).create(text, voice=_voice(), speed=speed, lang="en-gb")`, and return its `(samples, rate)`.
  - Port `spelled`/`speakable` from `shows/sports-daily/tools/voice.py`, keeping only Safe Mode rules: money (`$80` → `80 dollars`, `$1.5 billion` → `1.5 billion dollars`, `$3.99` → `3 dollars 99`, `£50m` → `50 million pounds`, `€20` → `20 euros`, `$1` → `1 dollar`), `SPELLED` = `EV`, `LED`, `AWS`, `IPO`, `AR`, `SEC`, `FAQ`, `AGI` with optional plural `s`, `SAID` = `ZIP`→`zip`, `SaaS`→`sass`, `DDoS`→`dee doss`, `NVIDIA`→`Nvidia`, `24/7`→`24 7`, numeric dash→` to `, spaced/em dash→pause, `…`→`...`, and word-internal hyphens unchanged. In spelled acronyms, write the letter A as `eigh` (`AWS` → `eigh W S`).
  - Add private `_line_text(line: dict) -> str` using the pilot’s text field (`line["text"]`; keep this helper as the only adjustment point if the pilot field differs).
  - Add private `_sentences(text: str) -> list[str]`: port `sentences` from sports voice.
  - Add private `_speed(line: dict) -> float`: port `speed` from sports voice.
  - Add private `_trim(samples: np.ndarray, rate: int, floor: float = 0.01) -> np.ndarray`: port `trim`.
  - Implement `def record(folder: Path, script: dict, speak=None) -> None`:
    - `call = speak or globals()["speak"]`; create `folder / "voice"`.
    - Use `timing.timeline(script)` for line order; keep per-segment 1-based line counters.
    - For each row, split `_line_text(row["line"])` into sentences; for each sentence call `call(speakable(sentence), _speed(row["line"]))`; trim; join sentence clips with `int(rate * 0.08)` zero samples.
    - Write `voice/<segment>-<line>.wav` as mono 16-bit PCM at the returned rate.
    - Build `parts` entries `{"words": len(timing.tokens(sentence)), "start": seconds_before_sentence, "end": seconds_before_sentence + sentence_seconds}`.
    - Append `{"speech": total_seconds, "voice_file": f"voice/{name}.wav", "parts": parts}`.
    - Write `timing.json` as `{"lines": [...]}` with one entry per timeline row, in order.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_voice.py`, test `test_speakable_approved_forms`: assert exact outputs for `$80`, `$1.5 billion`, `$3.99`, `£50m`, `€20`, `$1`, `EVs and AWS and IPO` → `E Vs and eigh W S and I P O`, `ZIP SaaS DDoS NVIDIA 24/7` → `zip sass dee doss Nvidia 24 7`, and `2-3, 2–3, Wi-Fi, GPT-5, …` → `2 to 3, 2 to 3, Wi-Fi, GPT-5, ...`.
- [ ] `test_record_writes_one_wav_per_line_and_timing_matches_script`: load `docs/safe-mode/pilot/script.json`; fake `speak` returns `(np.ones(4800, dtype=np.float32) * 0.1, 24000)`; call `voice.record(folder, script, speak=fake)`; assert `len(json.loads(timing.json)["lines"]) == len(timing.timeline(script))`, each entry has `speech`, `voice_file`, `parts`, and every `voice_file` exists under `folder`.
- [ ] `test_record_uses_default_or_env_voice`: with `SAFE_MODE_VOICE` unset, `voice._voice() == "bm_daniel"`; with it set to `am_onyx`, `voice._voice() == "am_onyx"`.
- [ ] `test_record_uses_script_words_for_parts`: fake captures spoken text; script line contains `$80`; assert captured text contains `80 dollars`, while the line’s `parts[0]["words"]` equals `len(timing.tokens(original_sentence))` and the script dict itself is unchanged.
- [ ] Observable check: `python -m pytest shows/tech-daily/tests/test_safe_mode_voice.py -v` passes.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_voice.py -v && ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Video mixing and rendering

<!-- phase: 3 -->
<!-- targets: shows/tech-daily/safemode/video.py, shows/tech-daily/tests/test_safe_mode_episode.py -->
<!-- frozen: shows/tech-daily/safemode/sfx.py, shows/tech-daily/safemode/voice.py, shows/tech-daily/tests/test_safe_mode_voice.py, shows/tech-daily/tests/test_safe_mode_book.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_write.py -->

**Goal:** `video.mix` returns exactly `round(show.duration * 24000)` samples and sets `show.mouth` from recorded `parts`; `video.render(..., stop=2)` produces an H.264/AAC 1280x720 24fps MP4 when ffmpeg is present.

**Changes:**
- `shows/tech-daily/safemode/video.py`: create the module with `from . import sfx, stage, timing`.
  - Implement `def mix(show: stage.Show, folder: Path) -> np.ndarray`: allocate `sfx.room_tone(int(round(show.duration * sfx.RATE)))`; for each `show.rows` row read `folder / row["line"]["voice_file"]` as mono 16-bit WAV, convert to float32, add at `round(row["start"] * sfx.RATE)`; for each row beat, add `sfx.cue(row["beat"], timing.beat_seconds(row["beat"]))` at `row["start"] + row["speech"] + 0.35`; clip add to bounds.
  - Set `show.mouth = [False] * int(math.ceil(show.duration * stage.FPS))`; for each row with `line["voice_file"]`, for each `part` in `line.get("parts", [])`, mark frames true whose time in `[row["start"] + part["start"], row["start"] + part["end"])`. Return the mix truncated/padded to exactly `int(round(show.duration * sfx.RATE))`.
  - Implement `def render(show: stage.Show, sound: np.ndarray, out: Path, stop: float | None = None) -> None`: choose `seconds = min(stop, show.duration)` when `stop` is not `None`, else `show.duration`; `frames = int(round(seconds * stage.FPS))`; slice audio to `int(round(seconds * sfx.RATE))`; write a temporary mono 16-bit WAV at `sfx.RATE`; run `ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 24 -i - -i <tmp.wav> -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest -movflags +faststart <out>`; pipe `show.frame(i / stage.FPS).convert("RGB").tobytes()` for `i in range(frames)`; close stdin, wait, raise `RuntimeError(stderr)` on non-zero, unlink the temp WAV in a `finally`.
  - Implement `def film(folder: Path, script: dict) -> Path`: `show = stage.Show(script)`, `sound = mix(show, folder)`, `out = folder / f"safe-mode-{folder.name}.mp4"`, `render(show, sound, out)`, return `out`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_episode.py`, test `test_mix_has_exact_samples_and_mouth_from_voice`: load `docs/safe-mode/pilot/script.json`; write `timing.json` with one entry per `timing.timeline(script)` row, each `{"speech": 0.4, "voice_file": "voice/intro-1.wav", "parts": [{"words": 1, "start": 0.0, "end": 0.4}]}`; write one valid 24000 Hz WAV at `folder/voice/intro-1.wav`; call `timing.apply_timing`, then `stage.Show`; assert `len(video.mix(show, folder)) == round(show.duration * 24000)` and `any(show.mouth) is True`.
- [ ] `test_render_two_seconds_when_ffmpeg_present`: skip when `shutil.which("ffmpeg") is None`; load pilot script into `stage.Show`; use `np.zeros(round(show.duration * sfx.RATE), dtype=np.float32)`; call `video.render(show, sound, tmp_path / "clip.mp4", stop=2)`; `ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate -show_entries format=duration -of json` must show a video stream `h264`, `1280`, `720`, `24/1`, an audio stream `aac`, and duration within `0.2` of `2.0`.
- [ ] Observable check: `python -m pytest shows/tech-daily/tests/test_safe_mode_episode.py -v` passes; ffmpeg test may skip only when `ffmpeg` is absent.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_episode.py -v && ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Episode film, report, `--made`, and hidden CLI

<!-- phase: 4 -->
<!-- targets: shows/tech-daily/safemode/episode.py, shows/tech-daily/safemode/__main__.py, shows/tech-daily/safemode/write.py, shows/tech-daily/tests/test_safe_mode_episode.py -->
<!-- frozen: shows/tech-daily/safemode/sfx.py, shows/tech-daily/safemode/voice.py, shows/tech-daily/safemode/video.py, shows/tech-daily/safemode/book.py, shows/tech-daily/safemode/stage.py, shows/tech-daily/tests/test_safe_mode_voice.py, shows/tech-daily/tests/test_safe_mode_book.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_write.py -->

**Goal:** `film` makes the book before and after voice and produces the MP4 with warning cleanup; `write --made` writes the marker; `report` writes the three report files; help hides the new commands.

**Changes:**
- `shows/tech-daily/safemode/write.py`:
  - Add `def free_name(root: Path, name: str) -> str`: return `name` if `root / name` is absent, else the first absent `f"{name}-{n}"` for `n = 2, 3, ...`.
  - In `run(pick: Path, root: Path)`, keep the existing signature and exit codes. Replace only the episode-folder calculation with `episode = free_name(root, pick_data["episode"])`; do not change `check.json`, `facts.json`, or `script.json` writing.
- `shows/tech-daily/safemode/episode.py`: create the module with `json`, `html`, `shutil`, `Path`, and relative imports `book`, `facts`, `timing`, `voice`, `video`, `write`.
  - `def film(folder: Path) -> Path`: call `book.make(folder)` first and let its failure propagate. Load `script.json`. In a `try`, call `voice.record(folder, script)`, then `script = timing.apply_timing(folder, script) or script`; on exception remove `folder/voice` with `shutil.rmtree(..., ignore_errors=True)`, unlink `folder/timing.json`, print exactly `::warning title=Safe Mode video::{exc}`, and return the first book path. In a second `try`, call `book.make(folder)` again and `return video.film(folder, script)`; on exception unlink `folder / f"safe-mode-{folder.name}.mp4"`, print the same warning with `{exc}`, and return the first book path.
  - `def report(made: dict, out_dir: Path) -> None`: read `script.json`, optional `facts.json`, optional `check.json`; title from `script["title"]` or `facts["story"]["title"]` or `made["episode"]`; logline from `script["logline"]` or `facts["story"]["hook"]`; length `timing.clock(write.length(script))`; tries `int(check.get("tries", 0))`; names from `facts["sections"]` items’ `source` values, de-duplicated in order. Book link is `(folder / "script.md").as_posix()`. Video line is `Video: [safe-mode-<episode>.mp4](<folder>/safe-mode-<episode>.mp4)` when that file exists, else `Video: none`.
  - Add private `_escape(text: str) -> str: return html.escape(str(text), quote=False).replace("@", "&#64;")`; use it for every script-derived text line in `pr.md` and `report.md`.
  - Write `out_dir/title.txt` as title plus newline. Write `out_dir/pr.md` with title, book link, video line, logline, length, tries, names, then `made["marker"]` as the final line. Write `out_dir/report.md` as `<details>`, `<summary>Safe Mode report</summary>`, blank, the same report body, blank, `</details>`, then `made["marker"]` as the final line.
- `shows/tech-daily/safemode/__main__.py`:
  - Add hidden `film <folder>` and hidden `report --made <file> --out-dir <dir>` via `add_parser(..., help=argparse.SUPPRESS)`.
  - Add `--made <file>` (`type=Path`) to the existing hidden `write` parser.
  - Set the subparsers action `metavar="{find,pick}"` so `--help` usage shows only those names; keep `write`, `book`, `film`, and `report` hidden.
  - Dispatch `film`: `try: episode.film(Path(args.folder)); return 0 except Exception: return 2`. Dispatch `report`: load `made.json`, call `episode.report(made, Path(args.out_dir))`, return 0. For `write` with `--made`: after `write.run` returns 0, read the pick, choose `chosen = write.free_name(root, pick["episode"])`, and write `{"folder": str(root / chosen), "episode": chosen, "marker": f"<!-- safe-mode-story {pick['episode']} {topics.about_ai(pick['topic'])} {' '.join(facts.picked_keys(pick['topic']))} -->"}` with `json.dumps(..., ensure_ascii=False, indent=2) + "\n"`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_episode.py`, test `test_write_free_name_suffixes_never_reuses_old_folder`: create `root/ep`, assert `write.free_name(root, "ep") == "ep-2"`; create `root/ep-2`, assert `write.free_name(root, "ep") == "ep-3"`; assert both old folders still exist.
- [ ] `test_write_made_cli_writes_made_json`: monkeypatch `safemode.write.run` to return 0, `safemode.topics.about_ai` to return `"ai"`, and `safemode.facts.picked_keys` to return `["abc"]`; call `main(["write", "--pick", str(pick), "--root", str(root), "--made", str(made_path)])`; assert return 0 and JSON keys exactly `folder`, `episode`, `marker`, with marker `<!-- safe-mode-story <episode> ai abc -->`.
- [ ] `test_report_writes_files_escapes_and_marker_last`: create `folder/script.json` with logline `<!-- bad <b> @user`, `folder/facts.json` with one section item source `Ars Technica`, `folder/check.json` with `{"tries": 2}`, and `folder/safe-mode-<episode>.mp4`; monkeypatch `safemode.write.length` to return `65.0`; call `episode.report(made, out_dir)`; assert `title.txt`, `pr.md`, `report.md` exist; assert `report.md` contains `<details>`, `&lt;!-- bad &lt;b&gt; &#64;user`, book link `script.md`, video link, `Length: 1:05`, `Tries: 2`, `Ars Technica`; assert the last line of both `pr.md` and `report.md` equals `made["marker"]`.
- [ ] `test_help_hides_new_commands`: with `pytest.raises(SystemExit)`, call `main(["--help"])`; capsys output contains `find` and `pick` and does not contain `film`, `report`, `book`, or `write`.
- [ ] `test_film_voice_failure_cleans_voice_keeps_book_and_warns`: create `folder/script.json`; monkeypatch `safemode.book.make` to write `folder/script.md` and return its path; monkeypatch `safemode.voice.record` to raise `RuntimeError("no voice")`; call `episode.film(folder)`; assert stdout contains `::warning title=Safe Mode video::no voice`, `folder/script.md` exists, `folder/voice` is absent, and `folder/timing.json` is absent.
- [ ] `test_film_video_failure_removes_half_video_keeps_book_and_warns`: monkeypatch `safemode.book.make` to write `folder/script.md`; monkeypatch `safemode.voice.record` to no-op; monkeypatch `safemode.video.film` to write `folder/safe-mode-<folder.name>.mp4` then raise `RuntimeError("ffmpeg failed")`; call `episode.film(folder)`; assert warning contains `ffmpeg failed`, the MP4 is absent, and `folder/script.md` exists.
- [ ] `test_cli_film_book_failure_exits_2`: monkeypatch `safemode.episode.film` to raise `RuntimeError("bad book")`; assert `main(["film", str(folder)]) == 2`.
- [ ] Observable check: `PYTHONPATH=shows/tech-daily python -m safemode --help` lists only `find` and `pick`.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_episode.py -v && ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- `ffmpeg` may be absent: Phase 3 skips the render assertion; Phase 4’s real `film` path would print the warning and leave the book.
- The pilot script’s line-text key is assumed to be `line["text"]`; Phase 2’s `_line_text` is the single adjustment point, and the voice tests would catch a wrong key.
- Report source-name shape in `facts["sections"]` is assumed to be section dicts with `items` entries carrying `source`; Phase 4’s report test uses that fixture and would catch a mismatch.
- Making `write` choose `-2`, `-3` can break existing write expectations if any test assumes direct reuse; the Phase 4 final whole-suite verification catches that.
- Hiding argparse subcommands can leak names through `metavar` or help strings; Phase 4’s help test catches it.
- Real Kokoro model files may be absent locally; tests inject fake `speak`, and Phase 4 warning tests never load the model.

## Open questions
- The exact script-line text key is not shown in the supplied facts. Assumption: `line["text"]`; all voice code goes through `_line_text`.
- The exact report source for “names to read” is not shown. Assumption: `facts["sections"][*]["items"][*]["source"]`, de-duplicated in order.
- The exact report “tries” field is not shown. Assumption: `check.json["tries"]`, defaulting to `0` when absent.
- The exact return value of `episode.film` on a warned voice/video failure is not specified. Assumption: return the first book `Path`; the command still exits `0`.
- The marker’s picked-key separator is not specified. Assumption: a single space between keys.
- The exact script line text used for caption word counts is resolved by calling `timing.tokens` on the script sentence, never on `speakable(sentence)`.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/009-safe-mode-piece-4-voice-and/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/009-safe-mode-piece-4-voice-and`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

