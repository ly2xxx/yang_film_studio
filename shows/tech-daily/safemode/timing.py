"""How long a set runs: the words at 2.6 a second, a breath after each line, and the room's laughs."""
from __future__ import annotations

import json
from pathlib import Path

WORDS_PER_SECOND = 2.6
BREATH = 0.35   # after every line
GAP = 0.4       # between two segments


def tokens(text: str) -> list[str]:
    """The words, as the captions light them up."""
    return text.split() if text else []


def beat_seconds(beat: str) -> float:
    """How long the room reacts, or the sound plays, before the next line."""
    if not beat:
        return 0.0
    low = beat.casefold()
    for seconds, words in ((2.2, ("big", "applause", "cheer")), (1.9, ("trombone", "dial-up")), (1.6, ("laugh", "groan"))):
        if any(word in low for word in words):
            return seconds
    return 1.2


def speech_seconds(line: dict) -> float:
    """The recorded length once the line has been voiced, else an estimate."""
    if line.get("speech") is not None:
        return float(line["speech"])
    return len(tokens(line.get("text", ""))) / WORDS_PER_SECOND


def line_seconds(line: dict) -> float:
    return speech_seconds(line) + BREATH + beat_seconds(line.get("beat", ""))


def timeline(script: dict) -> list[dict]:
    """Every line in order: its segment's position and name, the line itself, its start and its length."""
    out, start = [], 0.0
    for index, segment in enumerate(script.get("segments", [])):   # by position: two segments may share a name
        start += GAP if index else 0.0
        for line in segment.get("lines", []):
            seconds = line_seconds(line)
            out.append({"index": index, "segment": segment.get("name", ""), "line": line, "start": start, "seconds": seconds})
            start += seconds
    return out


def apply_timing(folder: Path, script: dict) -> dict | None:
    """Copy each line's recorded length, file and parts from timing.json into the script; None when there is no recording."""
    path = Path(folder) / "timing.json"
    if not path.exists():
        return None
    saved = json.loads(path.read_text(encoding="utf-8"))
    entries = saved.get("lines", []) if isinstance(saved, dict) else saved
    voiced = {entry.get("index", position): entry for position, entry in enumerate(entries)}
    lines = [line for segment in script.get("segments", []) for line in segment.get("lines", [])]
    if set(voiced) != set(range(len(lines))):
        raise ValueError("timing.json does not match script.json: record the voice again")
    for position, line in enumerate(lines):
        line.update({key: voiced[position][key] for key in ("speech", "voice_file", "parts") if key in voiced[position]})
    return script


def clock(seconds: float) -> str:
    total = int(seconds)
    return f"{total // 60}:{total % 60:02d}"
