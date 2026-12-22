"""Voice a Bounce Back episode: script.json -> voice/<segment>-<line>.wav and timing.json.

    python shows/sports-daily/tools/voice.py shows/sports-daily/episodes/<episode> [--voice am_puck]

Each line is spoken by Kokoro (an open-source text-to-speech model, Apache-2.0) at a pace
that follows its mood: quicker when excited, slower for deadpan, fastest when the stage
direction says so. timing.json records how long each line really takes; book.py and
animate.py use it, so the book's timecodes, the captions and the mouth follow the voice.

A Chinese set ("lang": "zh") is read in Mandarin by one of the same model's Chinese voices; misaki
turns the characters into sounds, tones included. A line may carry "say": what the voice reads
instead of "text", for a name or a word it gets wrong (the captions keep "text").

The model files (about 350 MB) are downloaded once from the kokoro-onnx GitHub release into
~/.cache/bounce-back/kokoro (or $BOUNCE_BACK_MODELS).
Needs kokoro-onnx, soundfile and numpy; for Chinese also "misaki[zh]".
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import book  # noqa: E402  (the caption pieces the timing is counted in)

RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")
SHA256 = {"kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
          "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
VOICES = {"en": "am_puck", "zh": "zm_yunxi"}
SPEED = {"excited": 1.04, "shock": 0.98, "happy": 0.98, "deadpan": 0.88}
PAUSE = {".": 0.28, "!": 0.24, "?": 0.32, "…": 0.55,  # the beat after each sentence
         "。": 0.28, "！": 0.24, "？": 0.32, "：": 0.22}


def _sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def models() -> Path:
    """The folder with the model files, each checked against its hash: a wrong one is downloaded again, a wrong download stops the run."""
    folder = Path(os.environ.get("BOUNCE_BACK_MODELS", Path.home() / ".cache/bounce-back/kokoro"))
    folder.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        target, part = folder / name, folder / f"{name}.part"
        if target.exists() and _sha256(target) == SHA256[name]:
            continue
        target.unlink(missing_ok=True)
        print(f"downloading {name} …", file=sys.stderr)
        urllib.request.urlretrieve(RELEASE + name, part)
        if _sha256(part) != SHA256[name]:
            part.unlink()
            raise SystemExit(f"{name} is not the file it should be (wrong SHA-256): it was deleted")
        part.rename(target)
    return folder


SPELLED = ("UFC", "VAR", "ATP", "ERS", "FIA", "KO", "ODI", "IPL", "FA", "AFC", "LAFC", "USC", "NCAA", "BYU", "VIP")   # the voice reads these as words
AS_WRITTEN = set("""OK NBA NFL PSG FIFA UEFA US USA UK AC RB WTA PGA LPGA MMA MLS NHL NFC UCLA LSU TCU LIV FC CF GP DP TV BBC ESPN MVP
CEO TKO PK WBC MCG LBW DNF BMW DJ AI LA NY""".split())   # and these rightly


def spelled(text: str) -> str:
    """Write the abbreviations the voice gets wrong as letters: VAR as "V eigh R". Not \\b: a Chinese character counts as a letter there."""
    return re.sub(rf"(?<![A-Za-z])(?:{'|'.join(SPELLED)})(?![A-Za-z])", lambda m: " ".join("eigh" if c == "A" else c for c in m[0]), text)


def speakable(text: str) -> str:
    """What the voice should read: shouted words in lower case (so they aren't spelled out), some abbreviations as letters."""
    text = re.sub(r"(\d[a-z%]{0,2}) ?– ?(?=[£$€]?\d)", r"\1 to ", text.replace("…", "..."))   # 2–1, £50m–£60m
    text = spelled(re.sub(r"\s+–\s+", ", ", text).replace("–", " "))   # any other dash is a breath, or joins two names

    def word(m: re.Match) -> str:
        shouted = m[0] == "US" and re.search(r"\b(?!THE\b)[A-Z]{2,} $", text[:m.start()])   # GIVE US A BREAK, but THE US OPEN
        return m[0] if len(m[0]) == 1 or m[0] in AS_WRITTEN and not shouted else m[0].lower()
    return re.sub(r"\b[A-Z]+(?:'[A-Z]+)*\b", word, text)


def sentences(text: str) -> list[str]:
    """Split a line where the comic takes a breath: after . ! ? and the dramatic …
    (in Chinese also after ：, the beat before a punchline)."""
    if book.CJK.search(text):
        return [s for s in re.findall(r"[^。！？：…]+(?:[。！？：…]+[”’》）]*)?", text.strip()) if s.strip()]
    return [s for s in re.split(r"(?<=[.!?…])\s+", text.strip()) if s]


# Words the dictionary reads wrongly here (a character with two readings), mostly sports talk.
READINGS = {"争冠": "zheng1 guan4", "夺冠": "duo2 guan4", "冠亚军": "guan4 ya4 jun1", "三冠王": "san1 guan4 wang2", "够不着": "gou4 bu5 zhao2",
            "睡不着": "shui4 bu5 zhao2", "看得见": "kan4 de5 jian4", "待的时间": "dai1 de5 shi2 jian1", "补觉": "bu3 jiao4",
            "点球": "dian3 qiu2", "一脚": "yi4 jiao3", "主场": "zhu2 chang3", "客场": "ke4 chang3", "两场": "liang2 chang3"}
DIGITS = "零〇一二三四五六七八九十百千万"


def pinyin(text: str) -> list[list[str]]:
    """Each word's syllables with tone numbers as they are spoken, not as the dictionary has them:
    third tones in a row (老板), and 一 and 不, which change with the syllable after them (一次, 不错)."""
    import jieba
    from pypinyin import Style, lazy_pinyin
    jieba.setLogLevel(40)
    for word in READINGS:
        jieba.add_word(word, 10 ** 7)
    words = [w for w in jieba.lcut(text) if w.strip()]
    out = [lazy_pinyin(w, style=Style.TONE3, neutral_tone_with_five=True) if w not in READINGS else READINGS[w].split() for w in words]
    flat = [(i, j) for i, syllables in enumerate(out) for j in range(len(syllables))]
    chars = "".join(words)
    if len(chars) != len(flat):
        return out
    for i, syllables in enumerate(out):   # two third tones in one word: the first becomes a second
        for j in range(len(syllables) - 1):
            if syllables[j].endswith("3") and syllables[j + 1].endswith("3"):
                syllables[j] = syllables[j][:-1] + "2"
    for n, (i, j) in enumerate(flat):   # 第一 keeps its first tone
        if chars[n] == "一" and n and chars[n - 1] == "第":
            out[i][j] = "yi1"
    for n, (i, j) in enumerate(flat[:-1]):
        if words[i] in READINGS:
            continue
        tone = out[flat[n + 1][0]][flat[n + 1][1]][-1]
        if chars[n] == "不" and tone == "4":
            out[i][j] = "bu2"
        elif chars[n] == "一" and chars[n + 1] not in DIGITS and (n == 0 or chars[n - 1] not in DIGITS + "第"):
            out[i][j] = "yi2" if tone == "4" else "yi4"
    return out


def numbers(text: str) -> str:
    """Figures as a Chinese speaker says them: a score 2-3 or 223/3 is 比 (4/34 stays a fraction), and 2场 is 两场."""
    def score(m):
        a, sign, b = m.groups()
        return m.group() if sign == "/" and int(a) <= int(b) else f"{a}比{b}"
    text = re.sub(r"(?<![\d./–-])(\d{1,3})([-–/])(\d{1,3})(?![\d./%–-])", score, text)
    text = re.sub(r"(?<![\d.第比/–-])2(?=(?:分(?!之)|[场球个支次年轮周天位名座胜平负]))", "两", text)
    import cn2an
    return cn2an.transform(text, "an2cn")


def mandarin(tts):
    """A function from Chinese text to the model's sounds. Latin letters (VAR, B费) are read as in English."""
    import warnings
    warnings.filterwarnings("ignore", category=SyntaxWarning)
    from misaki.zh import ZHG2P
    known = set(tts.tokenizer.vocab)

    def sounds(text: str) -> str:
        text = ZHG2P.map_punctuation(numbers(re.sub(r"[“”‘’《》（）()·]", "", text).replace("…", "。")))
        out = ""
        for run in re.findall(r"[\u4e00-\u9fff]+|[A-Za-z][A-Za-z' ]*|[^\u4e00-\u9fffA-Za-z]+", text):
            if book.CJK.match(run):
                out += " ".join("".join(ZHG2P.py2ipa(s) for s in word) for word in pinyin(run)).replace(chr(815), "")
            elif run[0].isalpha():
                out += tts.tokenizer.phonemize(spelled(run.strip()), "en-us") + " "
            else:
                out += run
        lost = {c for c in out if c not in known}
        if lost:
            print(f"[warn] no sound for {' '.join(sorted(lost))} in {text!r}", file=sys.stderr)
        return re.sub(r"(\. )+", ". ", out)
    return sounds


def speed(line: dict) -> float:
    s = SPEED.get(line.get("mood", "happy"), 1.0)
    if re.search("fast|语速(加|很)?快", line.get("direction", "").lower()):
        s *= 1.15
    if re.search("slow|放慢|慢慢", line.get("direction", "").lower()):
        s *= 0.9
    if book.CJK.search(line["text"]):   # Mandarin slurs when it is slowed further than this
        s = max(s, 0.88)
    return round(s, 2)


def trim(samples: np.ndarray, rate: int, floor: float = 0.01) -> np.ndarray:
    loud = np.flatnonzero(np.abs(samples) > floor)
    if not len(loud):
        return samples
    pad = int(0.04 * rate)
    return samples[max(0, loud[0] - pad):loud[-1] + pad]


def _speech_text(line: dict) -> str:
    """Return the words to speak; a hand-written script may set say."""
    return line.get("say") or line.get("text", "")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("episode", help="episode folder with script.json")
    parser.add_argument("--voice", help="Kokoro voice (default am_puck, e.g. am_michael, bm_george; for Chinese zm_yunxi, e.g. zm_yunjian, zf_xiaoxiao)")
    args = parser.parse_args(argv)
    from kokoro_onnx import Kokoro

    folder = Path(args.episode)
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    m = models()
    tts = Kokoro(str(m / FILES[0]), str(m / FILES[1]))
    chinese = script.get("lang") == "zh"
    voice = args.voice or VOICES["zh" if chinese else "en"]
    sounds = mandarin(tts) if chinese else None
    out = folder / "voice"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.wav"):
        old.unlink()
    lines = []
    for s, segment in enumerate(script["segments"], 1):
        for n, line in enumerate(segment["lines"], 1):
            pieces, parts, at = [], [], 0.0
            said = sentences(line["text"])
            read = sentences(_speech_text(line))
            if len(read) != len(said):
                raise SystemExit(f"segment {s} line {n}: \"say\" needs the same sentences as \"text\"")
            for i, (sentence, aloud) in enumerate(zip(said, read)):
                if chinese:
                    samples, rate = tts.create(sounds(aloud), voice=voice, speed=speed(line), is_phonemes=True)
                else:
                    samples, rate = tts.create(speakable(aloud), voice=voice, speed=speed(line), lang="en-us")
                samples = trim(np.asarray(samples, dtype=np.float32), rate)
                parts.append({"words": len(book.tokens(sentence)), "start": round(at, 2), "end": round(at + len(samples) / rate, 2)})
                pieces.append(samples)
                at += len(samples) / rate
                if i < len(said) - 1:
                    gap = PAUSE.get(sentence.rstrip("'\"”’》）")[-1:], 0.2)
                    pieces.append(np.zeros(int(gap * rate), np.float32))
                    at += gap
            samples = np.concatenate(pieces)
            name = f"{s:02}-{n:02}.wav"
            sf.write(out / name, samples, rate)
            lines.append({"file": f"voice/{name}", "speech": round(len(samples) / rate, 2), "parts": parts})
    timing = {"voice": voice, "engine": "Kokoro v1.0 (kokoro-onnx)", "rate": rate, "lines": lines}
    (folder / "timing.json").write_text(json.dumps(timing, indent=1) + "\n", encoding="utf-8")
    total = sum(x["speech"] for x in lines)
    print(f"{len(lines)} lines voiced with {voice}: {int(total // 60)}:{int(total % 60):02d} of speech -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
