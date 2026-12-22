"""How long a set runs, and the numbers a text holds."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from safemode import numbers, timing  # noqa: E402


def test_tokens_and_beat_words():
    assert timing.tokens("") == [] and timing.tokens("one two") == ["one", "two"]
    expected = {"": 0.0, "big laugh": 2.2, "applause": 2.2, "Crowd cheers": 2.2, "sad trombone": 1.9, "dial-up": 1.9,
                "audience laughs": 1.6, "groan": 1.6, "rimshot": 1.2, "crowd gasps": 1.2, "error chime": 1.2}
    assert {beat: timing.beat_seconds(beat) for beat in expected} == expected


def test_speech_and_line_seconds():
    assert timing.speech_seconds({"text": "word " * 26}) == pytest.approx(10.0)
    assert timing.speech_seconds({"text": "word " * 26, "speech": 4.5}) == 4.5
    assert timing.speech_seconds({"text": ""}) == 0.0
    assert timing.line_seconds({"text": "word " * 26}) == pytest.approx(10.35)
    assert timing.line_seconds({"text": "word " * 26, "beat": "audience laughs"}) == pytest.approx(11.95)


def test_timeline_and_clock():
    lines = [{"text": "word " * 26}, {"text": "word " * 13, "beat": "rimshot"}, {"text": "bye"}]
    rows = timing.timeline({"segments": [{"name": "Same", "lines": lines[:2]}, {"name": "Same", "lines": lines[2:]}]})
    assert all(set(row) == {"index", "segment", "line", "start", "seconds"} for row in rows)
    assert [row["index"] for row in rows] == [0, 0, 1] and {row["segment"] for row in rows} == {"Same"}
    assert [row["line"] for row in rows] == lines
    assert [row["start"] for row in rows] == pytest.approx([0, 10.35, 10.35 + 6.55 + 0.4])
    assert [timing.clock(seconds) for seconds in (0, 9.9, 65, 600)] == ["0:00", "0:09", "1:05", "10:00"]


def test_apply_timing_copies_and_returns_none(tmp_path):
    saved = tmp_path / "timing.json"
    script = {"segments": [{"lines": [{"text": "hello"}]}]}
    saved.write_text(json.dumps({"lines": [{"index": 0, "speech": 1.5, "voice_file": "a.wav", "parts": [1, 2]}]}))
    assert timing.apply_timing(tmp_path, script) is script
    assert script["segments"][0]["lines"] == [{"text": "hello", "speech": 1.5, "voice_file": "a.wav", "parts": [1, 2]}]
    saved.unlink()
    plain = {"segments": [{"lines": [{"text": "hello"}]}]}
    assert timing.apply_timing(tmp_path, plain) is None and plain == {"segments": [{"lines": [{"text": "hello"}]}]}


def test_apply_timing_refuses_a_recording_of_another_script(tmp_path):
    (tmp_path / "timing.json").write_text(json.dumps([{"speech": 1.5}]))
    script = {"segments": [{"lines": [{"text": "one"}]}, {"lines": [{"text": "two"}]}]}
    with pytest.raises(ValueError, match="does not match"):
        timing.apply_timing(tmp_path, script)
    assert "speech" not in script["segments"][0]["lines"][0]


def test_numbers_recognizes_figures_scales_currency_words_ordinals_and_half():
    text = "1,234 and 3.5 for $80, in 4K, £50m, twenty-one, the ninety-ninth, half a million, 2 trillion"
    assert numbers.numbers(text) >= {1234, 3.5, 80, 4, 4000, 50, 50_000_000, 21, 99, 500_000, 2_000_000_000_000}


@pytest.mark.parametrize("text, expected", [
    ("one hundred and five", {105}), ("a hundred users", {100}), ("hundreds of users", set()),
    ("two million three hundred thousand", {2_300_000}), ("twelve trillion", {12 * 10**12}),
    ("nineteen eighty-four", {1984}), ("twenty twenty-six", {2026}), ("nine or ten", {9, 10}),
    ("two point five", {2.5}), ("seven and a half million", {7.5, 7_500_000}), ("a quarter of a billion", {250_000_000}),
    ("the twenty-first, the fortieth and the 22nd", {21, 40, 22}), ("GPT-5", {5}), ("€1.2bn", {1.2, 1_200_000_000}),
    ("4 5", {4, 5}), ("the weight of tennis", set()),
])
def test_numbers_reads_amounts_exactly(text, expected):
    assert numbers.numbers(text) == expected


def test_every_ordinal_to_ninety_ninth_is_read():
    small, tens = list(numbers.SMALL), list(numbers.TENS)
    ordinal = {value: word for word, value in numbers.ORDINALS.items()}
    for value in range(1, 100):
        word = ordinal.get(value) or f"{tens[value // 10 - 2]}-{ordinal[value % 10]}"
        assert numbers.numbers(f"the {word} user") == {value}, word
    assert small[19] == "nineteen" and len(ordinal) == 27


def test_invented_frees_zero_to_three_and_known():
    assert numbers.invented("0 1 2 3 4 5", set()) == [4, 5]
    assert numbers.invented("80 99", {80}) == [99]
    assert numbers.invented("2.5 times faster", set()) == [2.5], "only the whole small counts are free"


def test_a_scaled_figure_needs_only_its_amount():
    assert numbers.invented("1.2 million, or 4K", {1_200_000, 4000}) == []
    assert numbers.invented("4K for 4 users", {4000}) == [4]
    assert numbers.invented("4K", {4}) == [4000]
