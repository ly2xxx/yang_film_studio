"""Norbert's voice: every line of a script as a WAV file, and timing.json with how long each one really takes.

Kokoro speaks (an open-source text-to-speech model, Apache-2.0; about 350 MB, downloaded once), at a pace that follows the
line's mood. The captions keep the script's own words; `speakable` is only what he reads aloud.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import urllib.request
from collections.abc import Callable
from pathlib import Path

import numpy as np
import soundfile as sf

from . import sfx, timing

RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
SHA256 = {"kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
          "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
VOICE, LANGUAGE = "bm_daniel", "en-gb"
SPEED = {"excited": 1.04, "shock": 0.98, "happy": 0.98, "deadpan": 0.88}
PAUSE = {".": 0.28, "!": 0.24, "?": 0.32, "…": 0.55}   # the breath after a sentence
QUOTES = "'\"”’)"
Speak = Callable[[str, float], tuple[np.ndarray, int]]


# ---------------------------------------------------------------- the words

SPELLED = ("EV", "LED", "AWS", "IPO", "AR", "SEC", "FAQ", "AGI")   # the voice reads these as words
SAID = {"ZIP": "zip", "SaaS": "sass", "DDoS": "dee doss", "NVIDIA": "Nvidia", "24/7": "24 7"}
MONEY = {"$": ("dollar", "dollars"), "£": ("pound", "pounds"), "€": ("euro", "euros")}
SIZES = {"k": "thousand", "m": "million", "mn": "million", "b": "billion", "bn": "billion", "t": "trillion", "tn": "trillion"}


def _money(m: re.Match) -> str:
    """"$80" as "80 dollars": the voice says the sign first."""
    one, many = MONEY[m["sign"]]
    size = (m["word"] or "").strip().casefold()
    size = SIZES.get(size, size)
    if size:
        return f"{m['whole']}{m['part'] or ''} {size} {many}"
    if m["part"] and len(m["part"]) == 3:   # $3.99
        cents = int(m["part"][1:])
        return f"{m['whole']} {one if m['whole'] == '1' else many}{f' {cents}' if cents else ''}"
    return f"{m['whole']}{m['part'] or ''} {one if m['whole'] == '1' and not m['part'] else many}"


def speakable(text: str) -> str:
    """What the voice should read, so that it sounds like the text."""
    text = text.replace("…", "...").replace("’", "'")
    for written, said in SAID.items():
        text = re.sub(rf"(?<![\w/]){re.escape(written)}(?![\w/])", said, text)
    text = re.sub(r"(\d[a-z%]{0,2}) ?[–-] ?(?=[$£€]?\d)", r"\1 to ", text, flags=re.I)   # 2-3, £50m–£60m
    text = re.sub(r"(?P<sign>[$£€])(?P<whole>\d[\d,]*)(?P<part>\.\d+)?(?P<word> ?(?:thousand|million|billion|trillion)\b|(?:[kmbt]|mn|bn|tn)\b)?",
                  _money, text, flags=re.I)
    text = re.sub(r"(?<=[a-z])/(?=(?:day|week|month|year)\b)", " a ", text)   # $80/year
    text = re.sub(r"\s*—\s*|\s+[–-]\s+", ", ", text).replace("–", "-")
    return re.sub(rf"(?<!\w)({'|'.join(SPELLED)})(s?)(?!\w)", lambda m: " ".join("eigh" if c == "A" else c for c in m[1]) + m[2], text)


def sentences(text: str) -> list[str]:
    """The line cut where he takes a breath: after . ! ? and the dramatic …"""
    return [part for part in re.split(rf"(?<=[.!?…])\s+|(?<=[.!?…][{QUOTES}])\s+", text.strip()) if part]


def speed(line: dict) -> float:
    pace, how = SPEED.get(line.get("mood"), 1.0), line.get("direction", "").casefold()
    return round(pace * (1.15 if "fast" in how else 1.0) * (0.9 if "slow" in how else 1.0), 2)


# ---------------------------------------------------------------- the model

def _sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def models() -> Path:
    """The folder with the model's files. A file with the wrong hash is fetched again, and a wrong download is refused."""
    folder = Path(os.environ.get("SAFE_MODE_MODELS") or Path.home() / ".cache/safe-mode/kokoro")
    folder.mkdir(parents=True, exist_ok=True)
    for name, wanted in SHA256.items():
        target, part = folder / name, folder / f"{name}.part"
        if target.exists() and _sha256(target) == wanted:
            continue
        print(f"downloading {name} ...", file=sys.stderr)
        with urllib.request.urlopen(RELEASE + name, timeout=60) as answer, part.open("wb") as file:
            shutil.copyfileobj(answer, file)
        if _sha256(part) != wanted:
            part.unlink()
            raise RuntimeError(f"{name} is not the file it should be (wrong SHA-256), so it was deleted")
        part.replace(target)
    return folder


def _name() -> str:
    return os.environ.get("SAFE_MODE_VOICE", "").strip() or VOICE


def kokoro() -> Speak:
    from kokoro_onnx import Kokoro
    folder = models()
    model = Kokoro(*(str(folder / name) for name in SHA256))
    return lambda text, pace: model.create(text, voice=_name(), speed=pace, lang=LANGUAGE)


# ---------------------------------------------------------------- the recording

def trim(samples: np.ndarray, rate: int, floor: float = 0.01) -> np.ndarray:
    """The samples without the silence at both ends, but for a moment."""
    loud = np.flatnonzero(np.abs(samples) > floor)
    pad = int(0.04 * rate)
    return samples[max(0, loud[0] - pad):loud[-1] + pad] if len(loud) else samples


def _line(line: dict, speak: Speak) -> tuple[np.ndarray, list[dict]]:
    """(the line's sound, its parts: how many words are said between which seconds)."""
    pieces, parts, length, before = [], [], 0, ""
    for sentence in sentences(line["text"]):
        samples, rate = speak(speakable(sentence), speed(line))
        if rate != sfx.RATE:
            raise ValueError(f"the voice came at {rate} Hz, not {sfx.RATE}")
        samples = trim(np.asarray(samples, dtype=np.float32).reshape(-1), rate)
        if parts:
            breath = np.zeros(int(PAUSE.get(before.rstrip(QUOTES)[-1:], 0.2) * rate), np.float32)
            pieces.append(breath)
            length += len(breath)
        pieces.append(samples)
        parts.append({"words": len(timing.tokens(sentence)), "start": round(length / rate, 3), "end": round((length + len(samples)) / rate, 3)})
        length += len(samples)
        before = sentence
    return np.concatenate(pieces), parts


def record(folder: Path, script: dict, speak: Speak | None = None) -> Path:
    """Say every line into folder/voice, and write folder/timing.json once they are all there; gives its path."""
    folder, speak = Path(folder), speak or kokoro()
    clear(folder)
    (folder / "voice").mkdir()
    lines = []
    for number, segment in enumerate(script["segments"], 1):
        for n, line in enumerate(segment["lines"], 1):
            samples, parts = _line(line, speak)
            name = f"voice/{number:02}-{n:02}.wav"
            sf.write(folder / name, samples, sfx.RATE)
            lines.append({"speech": round(len(samples) / sfx.RATE, 3), "voice_file": name, "parts": parts})
    out = folder / "timing.json"
    out.write_text(json.dumps({"voice": _name(), "lines": lines}, indent=1) + "\n", encoding="utf-8")
    return out


def clear(folder: Path) -> None:
    """Take away an earlier recording, whole or half made."""
    shutil.rmtree(folder / "voice", ignore_errors=True)
    (folder / "timing.json").unlink(missing_ok=True)
