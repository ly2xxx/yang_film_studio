"""Voice a Bounce Back episode: script.json -> voice/<segment>-<line>.wav and timing.json.

    python shows/sports-daily/tools/voice.py shows/sports-daily/episodes/<date> [--voice am_puck]

Each line is spoken by Kokoro (an open-source text-to-speech model, Apache-2.0) at a pace
that follows its mood: quicker when excited, slower for deadpan, fastest when the stage
direction says so. timing.json records how long each line really takes; book.py and
animate.py use it, so the book's timecodes, the captions and the mouth follow the voice.

The model files (about 350 MB) are downloaded once from the kokoro-onnx GitHub release into
~/.cache/bounce-back/kokoro (or $BOUNCE_BACK_MODELS).
Needs kokoro-onnx, soundfile and numpy.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")
VOICE = "am_puck"
SPEED = {"excited": 1.04, "shock": 0.98, "happy": 0.98, "deadpan": 0.88}
PAUSE = {".": 0.28, "!": 0.24, "?": 0.32, "…": 0.55}  # the beat after each sentence


def models() -> Path:
    folder = Path(os.environ.get("BOUNCE_BACK_MODELS", Path.home() / ".cache/bounce-back/kokoro"))
    folder.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        if not (folder / name).exists():
            print(f"downloading {name} …", file=sys.stderr)
            urllib.request.urlretrieve(RELEASE + name, folder / f"{name}.part")
            (folder / f"{name}.part").rename(folder / name)
    return folder


def speakable(text: str) -> str:
    """What the voice should read: shouted words in lower case (so they aren't spelled out)."""
    text = text.replace("…", "...").replace("–", " to ")
    return re.sub(r"\b[A-Z][A-Z']+\b", lambda m: m.group(0) if m.group(0) in ("I", "OK") else m.group(0).lower(), text)


def sentences(text: str) -> list[str]:
    """Split a line where the comic takes a breath: after . ! ? and the dramatic …"""
    return [s for s in re.split(r"(?<=[.!?…])\s+", text.strip()) if s]


def speed(line: dict) -> float:
    s = SPEED.get(line.get("mood", "happy"), 1.0)
    if "fast" in line.get("direction", "").lower():
        s *= 1.15
    if "slow" in line.get("direction", "").lower():
        s *= 0.9
    return round(s, 2)


def trim(samples: np.ndarray, rate: int, floor: float = 0.01) -> np.ndarray:
    loud = np.flatnonzero(np.abs(samples) > floor)
    if not len(loud):
        return samples
    pad = int(0.04 * rate)
    return samples[max(0, loud[0] - pad):loud[-1] + pad]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("episode", help="episode folder with script.json")
    parser.add_argument("--voice", default=VOICE, help=f"Kokoro voice (default {VOICE}; e.g. am_michael, am_fenrir, bm_george)")
    args = parser.parse_args(argv)
    from kokoro_onnx import Kokoro

    folder = Path(args.episode)
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    m = models()
    tts = Kokoro(str(m / FILES[0]), str(m / FILES[1]))
    out = folder / "voice"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.wav"):
        old.unlink()
    lines = []
    for s, segment in enumerate(script["segments"], 1):
        for n, line in enumerate(segment["lines"], 1):
            pieces, parts, at = [], [], 0.0
            said = sentences(line["text"])
            for i, sentence in enumerate(said):
                samples, rate = tts.create(speakable(sentence), voice=args.voice, speed=speed(line), lang="en-us")
                samples = trim(np.asarray(samples, dtype=np.float32), rate)
                parts.append({"words": len(sentence.split()), "start": round(at, 2), "end": round(at + len(samples) / rate, 2)})
                pieces.append(samples)
                at += len(samples) / rate
                if i < len(said) - 1:
                    gap = PAUSE.get(sentence.rstrip("'\"")[-1:], 0.2)
                    pieces.append(np.zeros(int(gap * rate), np.float32))
                    at += gap
            samples = np.concatenate(pieces)
            name = f"{s:02}-{n:02}.wav"
            sf.write(out / name, samples, rate)
            lines.append({"file": f"voice/{name}", "speech": round(len(samples) / rate, 2), "parts": parts})
    timing = {"voice": args.voice, "engine": "Kokoro v1.0 (kokoro-onnx)", "rate": rate, "lines": lines}
    (folder / "timing.json").write_text(json.dumps(timing, indent=1) + "\n", encoding="utf-8")
    total = sum(x["speech"] for x in lines)
    print(f"{len(lines)} lines voiced with {args.voice}: {int(total // 60)}:{int(total % 60):02d} of speech -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
