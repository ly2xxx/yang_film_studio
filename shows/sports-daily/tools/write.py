"""Write a Bounce Back stand-up set (script.json) from an episode's facts.json with Ollama, and check it.

    python write.py write <folder> [--topic topic.json]                   # asks Ollama, checks, writes script.json
    python write.py write <folder> --lang zh [--adapt <English folder>]   # in Chinese, adapting the English set if given
    python write.py check <folder>                                        # checks a script.json written by hand

The checks are code, not the model: the shape the animation and the book need, a running time of
about two to three minutes, and every number in the set (digits or words, cards included) found in
facts.json. A failed check goes back to the model with the problems listed, up to three tries.
Capitalised words that are not in the facts (possible names) are listed for a person to read; a
Chinese set lists each name it uses beside its English original, which must be in the facts.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import book  # noqa: E402
import llm  # noqa: E402

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE.parent / "episodes" / "2026-12-22-man-united" / "script.json"
EXAMPLE_ZH = HERE.parent / "episodes" / "2026-12-22-man-united-zh" / "script.json"
MOODS = ("happy", "excited", "shock", "deadpan")
CARDS = ("title", "score", "stat", "list")
CARD_LIMITS = {"subtitle": 60, "title": 30, "item": 46, "label": 75}   # a title card's subtitle, a list's title and items and a stat's label, in letters as `width` counts them
SECONDS = (120.0, 185.0)   # the set's estimated length (speech and laughs), before the walk-on and end card
TRIES = 3
WAIT = 20   # seconds before asking again when the model service fails

UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                    "fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if w != "_"}
ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9,
            "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14, "fifteenth": 15, "sixteenth": 16, "seventeenth": 17, "eighteenth": 18,
            "nineteenth": 19, "twentieth": 20, "thirtieth": 30, "fortieth": 40, "fiftieth": 50, "sixtieth": 60, "seventieth": 70, "eightieth": 80, "ninetieth": 90}
SCALES = {"hundred": 100, "thousand": 10**3, "k": 10**3, "million": 10**6, "m": 10**6, "mn": 10**6, "billion": 10**9, "bn": 10**9,
          "万": 10**4, "亿": 10**8}
FIGURE = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:([万亿])|[ -]?(hundred|thousand|million|billion)\b|(k|mn|m|bn)\b)?", re.I)   # 2.5 million, £50m, 3亿
DIGIT = "zero|one|two|three|four|five|six|seven|eight|nine"
COUNT = rf"(?:(?:{'|'.join(TENS)})[ -])?(?:{'|'.join(UNITS)})|{'|'.join(TENS)}"
POINT = re.compile(rf"\b({COUNT}) point ((?:{DIGIT})(?: (?:{DIGIT}))*)\b", re.I)
HALF = re.compile(rf"\b({COUNT}) and a half(?= (?:thousand|million|billion)\b)", re.I)   # seven and a half million
PART = re.compile(r"\b(half|quarter of) an? (?=(?:hundred|thousand|million|billion)\b)", re.I)   # half a million
FREE = {0, 1, 2, 3}   # small counts ("one story", "two mince pies") are allowed without a source
COMMON = set("""I I'm I've I'd I'll OK Max Bounce Back Sunday Monday Tuesday Wednesday Thursday Friday Saturday January February
March April May June July August September October November December Christmas Eve Day New Year Santa Mr Mrs Ms
Yes No Hey Oh Well So And But Now Then Look Listen Folks Ladies Gentlemen Thank You Sir God Okay Wow Seriously
Right Nobody Somebody Everybody""".split())


CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNITS = {"十": 10, "百": 100, "千": 1000}
CN_NUMERAL = "[零〇一二两三四五六七八九十百千]+"
CN_POINT = re.compile(f"({CN_NUMERAL})点([零〇一二三四五六七八九]+)(?![零〇一二两三四五六七八九十百千分刻])")   # 两点五 is 2.5; 八点四十 is a time
CN_CLOCK = re.compile(f"((?:凌晨|清晨|早上|早晨|上午|中午|下午|傍晚|晚上|夜里|半夜|深夜){CN_NUMERAL})点")
CN_TENTH = re.compile(f"({CN_NUMERAL}点一)(?![零〇一二两三四五六七八九十百千分刻])")   # 三点一个人 is "at three, one person", or 3.1
CN_SAYINGS = re.compile(r"差一点|百分之|双十[一二]|乱七八糟|七上八下|四面八方|五花八门|五湖四海|八卦|万一|千万(?=别|不|要)"
                        r"|(?<![\d零〇一二两三四五六七八九十百千几半])(?:周|星期|礼拜)[一二三四五六](?![场次轮局个])")   # these are not counts (百分之五十 is 50)


MIXED = re.compile(r"(?:\d[\d,]*(?:\.\d+)?[百千]?[万亿]?)+")   # 1亿5000万, 3万5, 5千万


def _mixed_amount(match: re.Match) -> str:
    """Figures with Chinese units as one figure: 1亿5000万 is 150000000, and 3万5 is 35000."""
    if not re.search("[百千万亿]", match[0]):
        return match[0]
    total, unit = 0.0, 1
    for figure, *units in re.findall(r"(\d[\d,]*(?:\.\d+)?)([百千]?)([万亿]?)", match[0]):
        scale = CN_UNITS.get(units[0], 1) * SCALES.get(units[1], 1)
        total += float(figure.replace(",", "")) * (unit / 10 if scale == 1 and len(figure) == 1 and unit > 1 else scale)
        unit = SCALES.get(units[1]) or CN_UNITS.get(units[0], 1)
    return str(int(total)) if total.is_integer() else str(round(total, 6))


def _after(unit: int, low: str) -> int:
    """What follows 万 or 亿: a digit alone counts the next unit down, so 三万五 is 35000."""
    return 0 if not low else CN_DIGITS[low] * unit // 10 if low in CN_DIGITS else chinese_number(low)


def chinese_number(run: str) -> int:
    """十三 is 13, 三十四 is 34, 二十 is 20, 一九三六 (a year read digit by digit) is 1936, 三万五千 is 35000, 三亿五千万 is 350000000."""
    if "亿" in run:
        high, low = run.split("亿", 1)
        return chinese_number(high) * 10**8 + _after(10**8, low)
    if "万" in run:
        high, low = run.split("万", 1)
        return chinese_number(high) * 10000 + _after(10**4, low)
    if not any(ch in CN_UNITS for ch in run):
        return int("".join(str(CN_DIGITS[ch]) for ch in run))
    total, digit = 0, None
    for ch in run:
        if ch in CN_UNITS:
            total += (1 if digit is None else digit) * CN_UNITS[ch]
            digit = None
        else:
            digit = CN_DIGITS[ch]
    return total + (digit or 0) * (CN_UNITS[run[-2]] // 10 if len(run) > 1 and run[-2] in CN_UNITS else 1)   # 一百八 is 180, 一百零八 is 108


def _spoken_decimal(match: re.Match) -> str:
    """"two point five" and "two and a half" (million) as "2.5"."""
    whole = sum(UNITS.get(word, TENS.get(word, 0)) for word in re.split("[ -]", match[1].lower()))
    return f"{whole}." + ("".join(str(UNITS[word]) for word in match[2].lower().split()) if match.re is POINT else "5")


def _english_numbers(text: str) -> set[int]:
    """Whole amounts in words: "two hundred thousand", "a hundred", and a year said in two halves."""
    out, total, value, previous = set(), 0, None, ""   # total: the thousands and millions so far; value: the part being read
    words = re.findall(r"[a-z]+|[^\sa-z]", text.lower().replace("-", " "))
    for word, following in zip(words, [*words[1:], ""]):
        if word in ("hundredth", "thousandth", "millionth"):
            word, value = word[:-2], value or 1
        v = ORDINALS.get(word, UNITS.get(word, TENS.get(word)))
        if word in ("hundred", "thousand", "million", "billion") and (value or previous == "a"):   # not "hundreds of fans"
            value = (value or 1) * SCALES[word]
            if word != "hundred":
                total, value = total + value, None
        elif word == "and" and previous in SCALES and (total or value) and (following in UNITS or following in TENS or following in ORDINALS):
            pass   # "a hundred and eighty" is one number
        elif v is None:
            if value is not None or total:
                out.add(total + (value or 0))
            total, value = 0, None
        elif value is None:
            value = v
        elif value >= 100 and value % 100 == 0 or value >= 20 and value % 10 == 0 and v < 10:
            value += v
        elif 10 <= value < 100 and v >= 10:   # a year said in two halves
            value = value * 100 + v
        else:
            out.add(total + value)
            total, value = 0, v
        previous = word
    return out | ({total + (value or 0)} if value is not None or total else set())


def numbers(text: str) -> set[int | float]:
    """Every amount in figures ("£50m", "2.3", "3亿"), English words ("nineteen thirty-six" is 1936) or Chinese numerals."""
    text = CN_TENTH.sub(lambda m: m[1].replace("点", " 点 "), CN_CLOCK.sub(r"\1 点 ", MIXED.sub(_mixed_amount, CN_SAYINGS.sub(" ", text))))
    text = CN_POINT.sub(lambda m: f"{chinese_number(m[1])}.{''.join(str(CN_DIGITS[ch]) for ch in m[2])}", text)
    text = PART.sub(lambda m: "0.5 " if m[1].lower() == "half" else "0.25 ", HALF.sub(_spoken_decimal, POINT.sub(_spoken_decimal, text)))
    out: set[int | float] = set()
    for figure, *units in FIGURE.findall(text):
        value = round(float(figure.replace(",", "")) * SCALES.get("".join(units).lower(), 1), 6)
        out.add(int(value) if value.is_integer() else value)
    text = FIGURE.sub(" # ", text)
    for run in re.findall(f"{CN_NUMERAL}(?:[万亿]{CN_NUMERAL}|[万亿])*", text):
        # 七八个 is "seven or eight", not 78
        out |= {CN_DIGITS[ch] for ch in run} if len(run) == 2 and all(ch in CN_DIGITS for ch in run) else {chinese_number(run)}
    return out | _english_numbers(text)


def _fact_strings(value: object) -> list[str]:
    """Every value in a fact as text, without the names of its fields."""
    if isinstance(value, (dict, list)):
        return [text for item in (value.values() if isinstance(value, dict) else value) for text in _fact_strings(item)]
    return [str(value)] if isinstance(value, (str, int, float)) and not isinstance(value, bool) else []


def known_numbers(facts: dict) -> set[int | float]:
    """The numbers a set may use: those in the facts a reader sees, not in game ids, fetch times or the story's own pitch."""
    seen = [[section.get("title"), section.get("lines")] for section in facts.get("sections") or [] if isinstance(section, dict)]
    for game in facts.get("games") or []:
        if isinstance(game, dict):
            seen.append([game.get(key) for key in ("league", "date", "status", "recap_title", "recap")])
            seen += [[side.get(key) for key in ("name", "short", "score", "record", "leaders")]
                     for side in (game.get("away"), game.get("home")) if isinstance(side, dict)]
    known: set[int | float] = set()
    for text in _fact_strings(seen):
        known |= numbers(text)
        for figure in re.findall(r"(\d[\d,]*(?:\.\d+)?)(?:m|mn)\b", text, re.I):   # 50m may be metres
            known |= numbers(figure)
    return known


def invented(text: str, known: set[int | float]) -> list[int | float]:
    """The numbers in a text that the facts do not have. 三点一 may be a time or 3.1, so it passes if either is known."""
    readings = [numbers(text), numbers(CN_TENTH.sub(r"\1零", text))]
    return min((sorted(reading - known - FREE) for reading in readings), key=len)


def script_text(script: dict) -> list[tuple[str, str]]:
    """(where, text) for everything the audience hears or sees."""
    out = [("title", script.get("title", ""))] + [("logline", x) for x in [_text(script.get("logline"))] if x] + [("end card", x) for x in script.get("end_card", [])]
    for i, seg in enumerate(script.get("segments", []), 1):
        g = seg.get("graphic", {})
        out.append((f"segment {i} hook", seg.get("hook", "")))
        out.append((f"segment {i} card", book.describe(g) if g.get("type") in CARDS else json.dumps(g)))
        for j, line in enumerate(seg.get("lines", []), 1):
            out.append((f"segment {i} line {j}", line.get("text", "")))
    return out


def estimate(script: dict) -> float:
    return sum(book.line_seconds(line) for seg in script.get("segments", []) for line in seg.get("lines", []))


def _text(value: object) -> str:
    """Text for a field the model may have left null or written as a number."""
    return "" if value is None else str(value)


def _text_score_card(value: object) -> None:
    """Team names as text on every score card: a club can be called 1860."""
    if isinstance(value, dict):
        away, home = value.get("away"), value.get("home")
        if isinstance(away, dict) and isinstance(home, dict) and "name" in away and "name" in home:
            away["name"], home["name"] = _text(away["name"]), _text(home["name"])
    for item in value.values() if isinstance(value, dict) else value if isinstance(value, list) else []:
        _text_score_card(item)


def clean(answer) -> dict:
    """The model's answer with its harmless slips put right: nulls dropped, text as text, scores as numbers."""
    if not isinstance(answer, dict):
        return {}
    segments = answer.get("segments")
    for seg in segments if isinstance(segments, list) else []:
        if not isinstance(seg, dict):
            continue
        for key in ("name", "hook"):
            seg[key] = str(seg.get(key) or "")
        seg["games"] = [str(x) for x in seg["games"]] if isinstance(seg.get("games"), list) else []
        g = seg["graphic"] = {k: v for k, v in seg["graphic"].items() if v is not None} if isinstance(seg.get("graphic"), dict) else {}
        for key in ("title", "subtitle", "note", "big", "label"):
            if key in g:
                g[key] = str(g[key])
        if isinstance(g.get("items"), list):
            g["items"] = [str(x) for x in g["items"]]
        for side in ("away", "home"):
            if isinstance(g.get(side), dict) and re.fullmatch(r"\d+", str(g[side].get("score", "")).strip()):
                g[side]["score"] = int(g[side]["score"])   # "103" and "95" compare as text the wrong way round
        for line in seg["lines"] if isinstance(seg.get("lines"), list) else []:
            if isinstance(line, dict):
                line["text"] = str(line.get("text") or "")
                for key in ("beat", "direction"):
                    if not line.get(key):
                        line.pop(key, None)
                    else:
                        line[key] = str(line[key])
                line.pop("say", None)   # the voice would read words that nothing checks; only a person may write it
                if "beat" in line:
                    line["beat"] = line["beat"].lower()   # the sounds and the audience's laughs are looked up in lower case
    answer["title"], answer["logline"] = _text(answer.get("title")).strip(), _text(answer.get("logline")).strip()
    if isinstance(answer.get("end_card"), list):
        answer["end_card"] = [_text(item) for item in answer["end_card"]]
    _text_score_card(answer)
    return answer


def width(text: str) -> int:
    """In letters: a Chinese character is as wide as two."""
    return len(text) + len(book.CJK.findall(text))


def language_problems(script: dict, facts: dict) -> list[str]:
    """Is the set in the language it says, and are a Chinese set's names in the facts?"""
    out = []
    chinese = script.get("lang") == "zh"
    for where, text in script_text(script):
        found = len(book.CJK.findall(text))
        if not chinese and found:
            out.append(f"{where} must be in English")
        elif re.fullmatch(r"segment \d+ card", where):   # a card may be only numbers and names
            continue
        elif chinese and ("line" in where and found < len(re.findall(r"[A-Za-z]", text)) or not found):
            out.append(f"{where} must be in Chinese ({text[:60]!r})")
    source = json.dumps(facts_only(facts), ensure_ascii=False).lower()
    names = script.get("names") or []
    if not isinstance(names, list):
        out.append('names must be a list of {"en", "zh"} entries')
        names = []
    for name in names:
        if not isinstance(name, dict) or not name.get("en") or not name.get("zh"):
            out.append('names: each entry needs "en" and "zh"')
        elif str(name["en"]).lower() not in source:
            out.append(f"names: {name['en']!r} is not in the facts; spell it as the facts do, or leave the person out")
    if script.get("adapted_from"):
        notes = script.get("adaptation")
        if not isinstance(notes, list) or not 5 <= len(notes) <= 16 or not all(
                isinstance(n, dict) and all(isinstance(n.get(k), str) and n[k] for k in ("en", "zh", "why")) for n in notes):
            out.append('adaptation must be a list of 5 to 16 {"en", "zh", "why"} entries')
    return out


GAG = re.compile(r"\bjog(?:s|ged|ging|ger)?\b|跑完|晨跑|慢跑", re.I)


def facts_only(facts: dict) -> dict:
    """The facts without the picked story's own pitch: the model wrote that, so it proves nothing."""
    return {k: v for k, v in facts.items() if k != "story"}


def check(script: dict, facts: dict) -> tuple[list[str], list[str]]:
    """(problems the model must fix, words a person should look at)."""
    problems: list[str] = []
    chinese = script.get("lang") == "zh"
    segments = script.get("segments")
    if not isinstance(segments, list) or not 5 <= len(segments) <= 10:
        problems.append("segments must be a list of 6 to 9 segments")
        segments = segments if isinstance(segments, list) else []
    if not script.get("title"):
        problems.append("title is missing")
    end = script.get("end_card")
    if not isinstance(end, list) or not 1 <= len(end) <= 3 or not all(isinstance(x, str) and x for x in end):
        problems.append("end_card must be a list of 1 to 3 short lines")
    for i, seg in enumerate(segments, 1):
        where = f"segment {i}"
        if not isinstance(seg, dict):
            problems.append(f"{where} is not an object")
            continue
        if not seg.get("name") or not seg.get("hook"):
            problems.append(f"{where} needs a name and a hook")
        elif width(seg["hook"]) > 34:
            problems.append(f"{where} hook is too long: at most 34 letters or 17 Chinese characters")
        g = seg.get("graphic") or {}
        kind = g.get("type")
        need = {"title": ("title",), "score": ("away", "home"), "stat": ("big", "label"), "list": ("title", "items")}.get(kind if isinstance(kind, str) else None)
        if need is None:
            problems.append(f"{where} graphic type must be one of {', '.join(CARDS)}")
        elif any(not g.get(k) for k in need):
            problems.append(f"{where} {kind} card needs {', '.join(need)}")
        elif kind == "score" and not all(isinstance(g[s], dict) and g[s].get("name") and isinstance(g[s].get("score"), int) for s in ("away", "home")):
            problems.append(f"{where} score card: away and home need a name and a score that is a number")
        elif kind == "list" and (not isinstance(g["items"], list) or len(g["items"]) > 5):
            problems.append(f"{where} list card: items must be a list of at most 5")
        elif kind == "stat" and (len(g["big"]) > 8 or width(g["big"]) > 10):
            problems.append(f"{where} stat card: big must be at most 8 characters (5 in Chinese)")
        elif kind == "stat" and width(g["label"]) > CARD_LIMITS["label"]:
            problems.append(f"{where} card: the label must be at most {CARD_LIMITS['label']} letters (37 Chinese characters)")
        elif kind == "list" and width(g["title"]) > CARD_LIMITS["title"]:
            problems.append(f"{where} card: a list's title must be at most {CARD_LIMITS['title']} letters (15 Chinese characters)")
        elif kind == "list" and any(width(item) > CARD_LIMITS["item"] for item in g["items"]):
            problems.append(f"{where} card: each list item must be at most {CARD_LIMITS['item']} letters (23 Chinese characters)")
        elif kind == "title" and width(_text(g.get("subtitle"))) > CARD_LIMITS["subtitle"]:
            problems.append(f"{where} card: the subtitle must be at most {CARD_LIMITS['subtitle']} letters ({CARD_LIMITS['subtitle'] // 2} Chinese characters)")
        elif width(g.get("title", "")) > 44 or width(g.get("note", "")) > 70:
            problems.append(f"{where} card: the title must be at most 44 letters (22 Chinese characters), the note 70 (35)")
        lines = seg.get("lines")
        if not isinstance(lines, list) or not 1 <= len(lines) <= 4:
            problems.append(f"{where} needs 1 to 4 lines")
            continue
        for j, line in enumerate(lines, 1):
            if not isinstance(line, dict) or not str(line.get("text", "")).strip():
                problems.append(f"{where} line {j} has no text")
            elif line.get("mood") not in MOODS:
                problems.append(f"{where} line {j} mood must be one of {', '.join(MOODS)}")
    if problems:
        return problems, []
    seconds = estimate(script)
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"the set runs about {seconds:.0f} seconds; it must run {SECONDS[0]:.0f} to {SECONDS[1]:.0f} "
                        + ("(about 400 to 600 Chinese characters with the laughs)" if chinese else "(about 330 to 420 spoken words with the laughs)"))
    problems += language_problems(script, facts)
    gags = [where for where, text in script_text(script) if where != "logline" and GAG.search(text)]
    if len(gags) > 1:
        problems.append(f"the jogging gag is used {len(gags)} times ({', '.join(gags)}); keep one at most and write new jokes for the rest")
    source = json.dumps(facts_only(facts), ensure_ascii=False)
    known = known_numbers(facts)
    for where, text in script_text(script):
        extra = invented(text, known)
        if extra:
            problems.append(f"{where}: {', '.join(map(str, extra))} not in the facts ({text[:90]!r})")
    for i, seg in enumerate(segments, 1):
        for j, line in enumerate(seg["lines"], 1):
            if "beat" in line and not any(word in _text(line["beat"]).lower() for word in book.BEAT_WORDS):
                problems.append(f"segment {i} line {j} beat must be one of {', '.join(book.BEAT_WORDS)}")
    lower = source.lower()
    names = set()
    for _, text in script_text(script):
        text = re.sub(r"(^|[.!?…:;]\s+|[\"'‘“(]\s*)[A-Z][\w'’]*", r"\1", text)   # the word that opens a sentence or a quote
        for word in re.findall(r"\b[A-Z][a-zA-Z'’]+", text):
            base = word.rstrip("'’s") if word.endswith(("'s", "’s")) else word
            if base not in COMMON and base.lower() not in lower and not base.isupper():
                names.add(base)
    listed = script.get("names")
    if chinese:   # no capitals to go by: the list the set came with, for a person to read
        return problems, [f"{n['zh']} = {n['en']}" for n in (listed if isinstance(listed, list) else []) if isinstance(n, dict) and n.get("en") and n.get("zh")]
    return problems, sorted(names)


PROMPT = """You write "Bounce Back", a daily 2-3 minute cartoon stand-up comedy short about ONE sports story.
The comic is Max, an original character: an armchair fan who has never finished a jog, warm, quick,
a little self-deprecating. He is not any real comedian; never copy a real comic's catchphrases or bits.

THE STORY
{story}

THE FACTS (the only source of truth)
{facts}

RULES
- Every number, name, date, score, quote and claim comes from THE FACTS. Never invent or round a
  number, never add a player, a record or a history the facts do not state. If a fact is not there,
  joke about something that is. Numbers may be digits or words, but they must match the facts.
  Never exaggerate with numbers: no "a million times", no "a hundred percent".
- Jokes target the situation, the numbers, the fans' pain and Max himself; never mean about a
  player's body, family, private life, race, religion or nationality; nothing about injuries, deaths
  or crimes as punchlines; no swearing. Family friendly, but with bite.
- Stand-up craft: the first line states the hook. A laugh about every ten seconds. Use act-outs
  (a "direction" telling Max what to mime), one bit of crowd work (talking to someone in the front
  row), the rule of three, a deadpan tag after a big laugh, and a callback in the closer.
- The viewer may live anywhere and may never have watched this sport. Open with one plain sentence that
  says who, what and why it is surprising; never just read out the hook. No play-by-play: tell only the
  two or three moments that matter. Never cite a source on stage ("the report says", "according to"). At most two technical terms in the whole set, each explained by a joke.
- Compare with everyday life anywhere in the world, a different comparison each time. Max's own gag
  (he has never finished a jog) may appear once at most, better not at all.
- Shape: {segments} segments, 2 or 3 lines each, about 330 to 420 spoken words in all (2-3 minutes).
  Segment 1 sets up the story; the last segment is the closer, ending on a yes/no question for the
  comments (repeat it in end_card).
- Each segment has a hook: an on-screen line, CAPITALS, at most 34 characters, with the shocking fact.
- Each segment has one card ("graphic"), one of:
  {{"type": "title", "title": "...", "subtitle": "..."}}   (subtitle: at most 60 characters)
  {{"type": "score", "away": {{"name": "...", "score": 2}}, "home": {{"name": "...", "score": 3}}, "note": "..."}}
  {{"type": "stat", "big": "20th", "label": "..."}}   (big: at most 8 characters, label: at most 75)
  {{"type": "list", "title": "...", "items": ["...", "..."]}}   (title: at most 30 characters; at most 5 items of at most 46 characters each)
- Each line: "text" (what Max says), "mood" (one of happy, excited, shock, deadpan), optional
  "direction" (an act-out) and optional "beat" (the audience: "audience laughs", "big laugh",
  "groans", "applause", "cheers", or a sound: "rimshot", "sad trombone", "air horn").
- "games": the ids of the games a segment talks about, from the facts' games ({games}), else [].
{note}
Answer with JSON only, in exactly this shape (this example is another episode: copy its shape and
its craft, never its facts or jokes):
{example}
"""


PROMPT_ZH = """你是中文脱口秀节目《触底反弹》（Bounce Back）的编剧。节目每天一期，卡通单口喜剧，2 到 3 分钟，只讲一个体育故事。
演员叫麦克斯，原创角色：资深沙发球迷，一次步都没跑完过，热情、反应快、爱自嘲。他不是任何真实的喜剧演员，不要模仿真人的口头禅或段子。
观众是中国大陆的普通年轻人，不一定懂这项运动。用简体中文、地道的口语写，要像在台上说话，不要翻译腔。

【故事】
{story}

【事实】（唯一的依据，ESPN 英文原文）
{facts}
{source}
【规则】
- 每一个数字、名字、日期、比分、引语、说法都必须来自【事实】。不许编造或四舍五入，不许加事实里没有的球员、纪录、历史。没有的事实就别用，换一个笑点。
  数字用阿拉伯数字或中文数字都行，但必须和事实一致；不要用“十分精彩”“一百个不愿意”这类带数字的夸张说法。
  不要用数字夸张，例如 "a million times"、"a hundred percent"。讲进球顺序、比赛过程时，先核对时间。
- 笑点对准处境、数字、球迷的痛苦和麦克斯自己；不拿球员的身材、家庭、私生活、种族、宗教、国籍开玩笑；不拿伤病、死亡、犯罪当笑点；不涉及政治；不说脏话。
- 笑点要长在中国观众的生活里：熬夜看球、外卖、挤地铁、加班、年终奖、过年催婚、办了卡不去的健身房、抢红包、相亲、谐音梗、网络用语。
  每个比喻一听就懂，一场里不要重复同一个梗，不要照抄下面例子里的梗。谐音梗最多两个，必须真的谐音。
- 观众很可能从没看过这项运动。第一段用一句大白话说清楚：谁、发生了什么、为什么让人吃惊。不要复述比赛流水账，只讲最关键的两三个瞬间。台上不要说“报告说”“据报道”。
  整场最多两个专业术语（比如“第四档”“首攻线”这种），每个都要用一个笑话顺便解释清楚。少见的译名第一次出现时说明他是谁。
- 麦克斯“从没跑完步”这个梗全场最多用一次，最好不用。
- 脱口秀的手艺：第一句就把钩子抛出来；先铺垫、再抖包袱，包袱放在句子最后；大约每十秒一个笑点；有现场表演（"direction" 写麦克斯演什么）；
  有一次和前排观众互动；用三段式；大笑之后冷面补一刀；结尾呼应前面的梗。
- 结构：{segments} 段，每段 2 到 3 句，台词总共 400 到 600 个汉字（2 到 3 分钟）。
  第一段交代故事，让外行也听懂；最后一段收尾，用一个“会还是不会”这样的二选一问题引导评论（end_card 里再写一遍）。
- 每段有一个钩子 "hook"：屏幕上的一行字，最多 17 个汉字，写最惊人的事实。
- 每段有一张卡片 "graphic"，四选一：
  {{"type": "title", "title": "……", "subtitle": "……"}}   （subtitle 最多 30 个汉字）
  {{"type": "score", "away": {{"name": "……", "score": 2}}, "home": {{"name": "……", "score": 3}}, "note": "……"}}
  {{"type": "stat", "big": "倒数第一", "label": "……"}}   （big 最多 5 个汉字或 8 个字符；label 最多 75 个字母的宽度，即 37 个汉字）
  {{"type": "list", "title": "……", "items": ["……", "……"]}}   （title 最多 30 个字母的宽度，即 15 个汉字；最多 5 条，每条最多 46 个字母的宽度，即 23 个汉字）
- 每句台词："text"（麦克斯说的话，中文），"mood"（只能是英文 happy、excited、shock、deadpan 之一），可选 "direction"（中文，表演说明），
  可选 "beat"（只能用英文："audience laughs"、"big laugh"、"crowd gasps"、"groans"、"applause"、"cheers"、"rimshot"、"sad trombone"、"air horn"）。
- "games"：这一段讲到的比赛 id，只能从这里选（{games}），没有就写 []。
- "names"：台词和卡片里用到的每一个人名、队名，写成 {{"en": "事实里的英文原名", "zh": "你用的中文名"}}。用中国球迷通行的译名；拿不准译名的人就不要提。
{note}{adaptation}
只输出 JSON，结构和下面的例子完全一样（例子是另一期节目：学它的结构和手艺，不要用它的事实和笑点）：
{example}
"""

ADAPT = """
【英文版】（这一期已经写好的英文脱口秀）
{english}

这不是翻译，是改编：段落和事实可以跟着英文版走，但每个笑点都要重新找落点。英文梗在中文里不好笑，就换成中国观众生活里的梗；
英文版里如果有和【事实】对不上的地方，以【事实】为准。中文版必须和英文版一样好笑，甚至更好笑。
"""

ADAPT_NOTES = """- "adaptation"：8 到 14 条改编说明，每条 {"en": "英文版原句", "zh": "对应的中文台词", "why": "为什么这么改，一句话"}。中文版新加的笑点，en 写 "(new in Chinese)"。
"""


def facts_text(facts: dict) -> str:
    parts = []
    for g in facts.get("games", []):
        parts.append(f"GAME {g['id']} ({g.get('league', '')}, {g.get('date', '')}): {g['away']['name']} {g['away']['score']}, "
                     f"{g['home']['name']} {g['home']['score']} ({g.get('status', '')})")
    for s in facts.get("sections", []):
        parts.append(s["title"].upper() + "\n" + "\n".join(f"- {line}" for line in s["lines"]))
    return "\n\n".join(parts)


def _example(script: dict, keys: list[str]) -> str:
    """A finished set for the model to copy the shape of, without "say", which only a person writes."""
    segments = [{**seg, "lines": [{k: v for k, v in line.items() if k != "say"} for line in seg["lines"]]} for seg in script["segments"]]
    return json.dumps({k: segments if k == "segments" else script.get(k) for k in keys}, ensure_ascii=False, indent=1)


def prompt(facts: dict, topic: dict, lang: str = "en", english: dict | None = None) -> str:
    story = facts.get("story") or {}
    story = {**story, **{k: topic[k] for k in ("title", "why", "angle", "hook", "joke") if topic.get(k)}}
    note = topic.get("note") or story.get("note")
    keys = ["title", "logline", "end_card", "segments"]
    fields = {
        "story": "\n".join(f"{k}: {v}" for k, v in story.items() if k != "note") or "(see the facts)",
        "facts": facts_text(facts),
        "games": ", ".join(g["id"] for g in facts.get("games", [])) or "none"}
    if lang != "zh":
        example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        return PROMPT.format(**fields, segments="7 to 9", note=f"- The producer asks: {note}\n" if note else "",
                             example=_example(example, keys))
    example = json.loads(EXAMPLE_ZH.read_text(encoding="utf-8"))
    keys += ["names"] + (["adaptation"] if english else [])
    return PROMPT_ZH.format(
        **fields, segments="7 到 9", note=f"- 制片人的要求：{note}\n" if note else "",
        source=ADAPT.format(english=_example(english, ["title", "logline", "end_card", "segments"])) if english else "",
        adaptation=ADAPT_NOTES if english else "",
        example=_example(example, keys))


def finish(script: dict, facts: dict, folder: Path) -> dict:
    """Add the show's fixed fields and keep only known game ids."""
    ids = {g["id"] for g in facts.get("games", [])}
    for seg in script["segments"]:
        seg["games"] = [x for x in seg["games"] if x in ids]
    names = [f"{g['away']['name']} {g['away']['score']}, {g['home']['name']} {g['home']['score']}" for g in facts.get("games", [])]
    out = {"show": "Bounce Back", "host": "Max", "style": "stand-up", "episode": folder.name,
           "title": script["title"], "logline": script.get("logline", ""),
           "facts_note": "Facts: ESPN" + (f" ({'; '.join(names)})" if names else "") + "; see the fact sheet.",
           "end_card": script["end_card"], "segments": script["segments"]}
    if script.get("lang") == "zh":
        out |= {"show": "触底反弹 Bounce Back", "host": "麦克斯", "lang": "zh", "names": script["names"],
                "facts_note": "事实来源：ESPN" + (f"（{'; '.join(names)}）" if names else "") + "。书末附英文原文的事实核对表。"}
        if script.get("adapted_from"):
            out |= {k: script[k] for k in ("adapted_from", "adaptation")}
    return out


def write(folder: Path, topic: dict, lang: str = "en", english: Path | None = None) -> int:
    """Ask for a set until one passes the checks. A Chinese set adapts the English one in `english`, if given."""
    facts = json.loads((folder / "facts.json").read_text(encoding="utf-8"))
    source = json.loads((english / "script.json").read_text(encoding="utf-8")) if english else None
    ask = prompt(facts, topic, lang, source)
    problems: list[str] = []
    text = ask
    for attempt in range(1, TRIES + 1):
        try:
            script = clean(llm.chat_json(text))
        except Exception as error:   # the service, not the set: ask the same again
            problems = [f"the model did not answer ({type(error).__name__}: {error})"]
            print(f"try {attempt}: {problems[0]}", file=sys.stderr)
            if isinstance(error, llm.LlmError) and not llm.available():   # no key: asking again won't help
                break
            if attempt < TRIES:
                time.sleep(WAIT * attempt)
            continue
        script["lang"] = lang
        script.pop("adapted_from", None)
        if source:
            script["adapted_from"] = english.name
        problems, names = check(script, facts)
        if lang == "zh" and not script.get("names"):
            problems.append("names is missing: list every person and team the set names")
        print(f"try {attempt}: {len(problems)} problem(s)" + (f", about {estimate(script):.0f}s" if not problems else ""))
        for p in problems:
            print(f"  - {p}")
        if not problems:
            final = finish(script, facts, folder)
            (folder / "script.json").write_text(json.dumps(final, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            (folder / "check.json").write_text(json.dumps({"tries": attempt, "seconds": round(estimate(final)), "names_to_read": names},
                                                          indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"script.json: {final['title']!r}, {len(final['segments'])} segments; names to read: {', '.join(names) or 'none'}")
            return 0
        text = ask + "\n\nYOUR LAST ANSWER HAD THESE PROBLEMS; fix every one and answer again:\n" + \
            "\n".join(f"- {p}" for p in problems) + "\n\nYOUR LAST ANSWER:\n" + json.dumps(script, ensure_ascii=False)
    (folder / "check.json").write_text(json.dumps({"tries": TRIES, "problems": problems}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[ERR] no script passed the checks after {TRIES} tries", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("write", "check"))
    parser.add_argument("episode", help="episode folder with facts.json")
    parser.add_argument("--topic", help="the picked story (topics.py pick), for its angle and the producer's note")
    parser.add_argument("--lang", choices=("en", "zh"), default="en", help="write: the set's language")
    parser.add_argument("--adapt", type=Path, help="write --lang zh: the English episode folder to adapt")
    args = parser.parse_args(argv)
    folder = Path(args.episode)
    if args.command == "write":
        topic = json.loads(Path(args.topic).read_text(encoding="utf-8")) if args.topic else {}
        return write(folder, topic, args.lang, args.adapt)
    facts = json.loads((folder / "facts.json").read_text(encoding="utf-8"))
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    problems, names = check(script, facts)
    for p in problems:
        print(f"- {p}")
    print(f"{len(problems)} problem(s); about {estimate(script):.0f}s; names to read: {', '.join(names) or 'none'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
