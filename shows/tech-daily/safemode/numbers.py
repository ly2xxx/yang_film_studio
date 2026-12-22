"""The numbers in a text, in figures or in words, so that a script can be held to its facts.

Inside the package only: import it as `from . import numbers`, or it hides Python's own module.
"""
from __future__ import annotations

import re

FREE = {0, 1, 2, 3}   # small counts ("one story", "two users") need no source
SMALL = {word: value for value, word in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {word: 10 * value for value, word in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
ORDINALS = {word: value for value, word in enumerate(
    "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth "
    "sixteenth seventeenth eighteenth nineteenth twentieth".split(), 1)}
ORDINALS |= {word[:-1] + "ieth": value for word, value in TENS.items()}
WORDS = SMALL | TENS | ORDINALS
SCALES = {"hundred": 100, "thousand": 10**3, "million": 10**6, "billion": 10**9, "trillion": 10**12}
SHORT = {"k": 10**3, "m": 10**6, "mn": 10**6, "bn": 10**9, "tn": 10**12}
FIGURE = re.compile(r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
                    r"(?:[ -]?(hundred|thousand|million|billion|trillion|bn|tn)\b|(k|mn|m)\b)?", re.I)   # 4K, £50m, $1.2 billion
DIGIT = "|".join(list(SMALL)[:10])
COUNT = rf"(?:{'|'.join(TENS)})(?:[ -](?:{DIGIT}))?|{'|'.join(SMALL)}"
BIG = "hundred|thousand|million|billion|trillion"
POINT = re.compile(rf"\b({COUNT}) point ((?:{DIGIT})(?: (?:{DIGIT}))*)\b", re.I)   # two point five
HALF = re.compile(rf"\b({COUNT}) and a half(?= (?:{BIG})\b)", re.I)                # seven and a half million
PART = re.compile(rf"\b(half|quarter of) an? (?=(?:{BIG})\b)", re.I)               # half a million


def _number(value: float) -> int | float:
    value = round(value, 6)
    return int(value) if float(value).is_integer() else value


def _in_words(text: str) -> set[int]:
    """Whole amounts in words: "two hundred thousand", "a hundred and five", "ninety-ninth", and a year said in two halves."""
    out: set[int] = set()
    total, value, previous = 0, None, ""   # total: the thousands and millions so far; value: the part being read
    words = re.findall(r"[a-z]+|[^\sa-z]", text.lower().replace("-", " "))
    for word, following in zip(words, [*words[1:], ""]):
        if word in ("hundredth", "thousandth", "millionth", "billionth", "trillionth"):
            word, value = word[:-2], value or 1
        found = WORDS.get(word)
        if word in SCALES and (value or previous == "a"):   # "a hundred", but not "hundreds of users"
            value = (value or 1) * SCALES[word]
            if word != "hundred":
                total, value = total + value, None
        elif word == "and" and previous in SCALES and (total or value) and following in WORDS:
            pass   # "a hundred and five" is one number
        elif found is None:
            if value is not None or total:
                out.add(total + (value or 0))
            total, value = 0, None
        elif value is None:
            value = found
        elif value >= 100 and value % 100 == 0 or value >= 20 and value % 10 == 0 and found < 10:
            value += found
        elif 10 <= value < 100 and found >= 10:   # nineteen thirty-six
            value = value * 100 + found
        else:
            out.add(total + value)
            total, value = 0, found
        previous = word
    return out | ({total + (value or 0)} if value is not None or total else set())


def _read(text: str) -> tuple[set[int | float], list[tuple[int | float, int | float]]]:
    """Every number, and the (written, scaled) pairs: 4K may be 4,000 jobs or a screen, 50m a sum or a distance."""
    def decimal(match: re.Match) -> str:
        whole = max(_in_words(match[1]))
        return f"{whole}.{''.join(str(SMALL[digit]) for digit in match[2].lower().split())}" if match.re is POINT else f"{whole}.5"

    text = HALF.sub(decimal, POINT.sub(decimal, text))
    found, pairs = set(), []

    def part(match: re.Match) -> str:   # half a million: only the amount, there is no written figure
        share = 0.5 if match[1].lower() == "half" else 0.25
        found.add(_number(share * SCALES[match[2].lower()]))
        return " # "

    text = re.sub(PART.pattern + rf"({BIG})\b", part, text, flags=re.I)
    for figure, long, short in FIGURE.findall(text):
        written, scale = _number(float(figure.replace(",", ""))), (long or short).lower()
        found.add(written)
        if scale:
            pairs.append((written, _number(written * (SCALES | SHORT)[scale])))
            found.add(pairs[-1][1])
    return found | _in_words(FIGURE.sub(" # ", text)), pairs


def numbers(text: str) -> set[int | float]:
    """Every amount in the text, in figures or in words. "4K" and "50m" count both as written and scaled."""
    return _read(text)[0]


def invented(text: str, known: set[int | float]) -> list[int | float]:
    """The numbers the facts don't have. "4K" is fine when 4,000 is known: its 4 is not a number of its own."""
    found, pairs = _read(text)
    unknown = found - known - FREE
    covered = {written for written, scaled in pairs if scaled in known}
    bare = _read(FIGURE.sub(lambda m: " # " if m[2] or m[3] else m[0], text))[0]   # the same figure on its own still counts
    return sorted(unknown - (covered - bare))
