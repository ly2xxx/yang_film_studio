"""The episode as a video: the show's frames, with Norbert's voice and the room, through ffmpeg."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from . import sfx, stage, timing


def _mouth(voice: np.ndarray, frames: int) -> list[bool]:
    """Open where the voice is loud, one answer a frame. A long loud stretch still shuts it for a moment now and then."""
    hop = sfx.RATE // stage.FPS
    level = np.sqrt(np.mean(voice[:frames * hop].reshape(frames, hop) ** 2, axis=1))
    heard = level[level > 0.001]
    if not len(heard):
        return [False] * frames
    is_open = level > 0.25 * np.percentile(heard, 75)
    held = np.convolve(is_open, [1, 1, 1])[:frames] == 3   # this frame and the two before it
    return [bool(x) for x in is_open & ~(held & (np.arange(frames) % 5 == 0))]


def _loud(sound: np.ndarray, gain: float = 2.0, knee: float = 0.5, top: float = 0.7) -> np.ndarray:
    """As loud as other videos (about -16 LUFS). What rises over the knee is rounded off, so nothing clips."""
    size = np.abs(sound) * gain
    over = knee + (top - knee) * np.tanh((size - knee) / (top - knee))
    return (np.sign(sound) * np.where(size > knee, over, size)).astype(np.float32)


def mix(show: stage.Show, folder: Path) -> np.ndarray:
    """The whole sound: his voice on each line, the room on each beat, applause on and off. It also sets the show's mouth."""
    frames = round(show.duration * stage.FPS)
    samples = round(show.duration * sfx.RATE)
    voice, room = np.zeros(samples + sfx.RATE, np.float32), np.zeros(samples + sfx.RATE, np.float32)

    def put(track: np.ndarray, at: float, sound: np.ndarray) -> None:
        first = round(at * sfx.RATE)
        sound = sound[:max(0, len(track) - first)]
        track[first:first + len(sound)] += sound

    put(room, 0.0, sfx.applause(stage.LEAD + 1.2, 240, 11))
    for row in show.rows:
        said, rate = sf.read(Path(folder) / row["line"]["voice_file"], dtype="float32")
        if rate != sfx.RATE:
            raise ValueError(f"{row['line']['voice_file']} is at {rate} Hz, not {sfx.RATE}")
        put(voice, row["start"], said)
        sound = sfx.cue(row["beat"], timing.beat_seconds(row["beat"])) if row["beat"] else None
        if sound is not None:
            put(room, row["start"] + row["speech"] + 0.08, sound)
    last = stage.WALK_OFF + stage.END_CARD
    goodbye = sfx.cheer(last, 12)
    put(room, show.end - 0.3, goodbye * np.linspace(1, 0, len(goodbye)) ** 0.5)

    show.mouth = _mouth(voice, frames)
    return _loud(voice[:samples] * 0.9 + room[:samples] * 1.05 + sfx.room_tone(samples))


def render(show: stage.Show, sound: np.ndarray, out: Path, stop: float | None = None) -> None:
    """The show and its sound as an MP4, up to `stop` seconds."""
    seconds = show.duration if stop is None else min(stop, show.duration)
    with tempfile.TemporaryDirectory() as temporary:
        track = Path(temporary) / "sound.wav"
        sf.write(track, sound[:round(seconds * sfx.RATE)], sfx.RATE)
        command = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{stage.W}x{stage.H}", "-r", str(stage.FPS), "-i", "-",
                   "-i", str(track), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
        with (Path(temporary) / "errors.txt").open("w+", encoding="utf-8", errors="replace") as errors:   # a pipe could fill up and stop it
            ffmpeg = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=errors)
            try:
                with ffmpeg.stdin as pipe:
                    for n in range(round(seconds * stage.FPS)):
                        pipe.write(show.frame(n / stage.FPS).tobytes())
            except BrokenPipeError:   # it gave up early, and says why
                pass
            except BaseException:
                ffmpeg.kill()
                ffmpeg.wait()
                raise
            if ffmpeg.wait():
                errors.seek(0)
                raise RuntimeError(f"ffmpeg ended with {ffmpeg.returncode}: {errors.read().strip()[-500:]}")


def film(folder: Path, script: dict) -> Path:
    """Make safe-mode-<episode>.mp4 from the recorded voice in the folder."""
    folder = Path(folder).resolve()
    if timing.apply_timing(folder, script) is None:
        raise ValueError(f"{folder} has no timing.json: record the voice first")
    show, out = stage.Show(script), folder / f"safe-mode-{folder.name}.mp4"
    render(show, mix(show, folder), out)
    return out
