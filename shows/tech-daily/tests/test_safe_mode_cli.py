"""The find and pick commands, with made-up feeds and a replaced model."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from email.utils import format_datetime
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
from safemode import feeds, llm, topics  # noqa: E402
from safemode.__main__ import main  # noqa: E402

DAY = dt.date(2026, 12, 22)
LONG = " ".join(["word"] * 95)


def ars(*entries):
    """An Ars Technica feed of (slug, section) items, an hour old."""
    when = format_datetime(dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1))
    items = "".join(f"<item><title>Title {slug}</title><link>https://example.com/2026/12/{slug}/</link><pubDate>{when}</pubDate><category>{section}</category>"
                    f"<content:encoded>&lt;p&gt;{LONG}&lt;/p&gt;</content:encoded></item>" for slug, section in entries)
    return f'<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>{items}</channel></rss>'.encode()


@pytest.fixture
def news(monkeypatch):
    """Replace the feeds, and the model's stories (None: no model)."""
    def use(*entries, stories=None, fail=()):
        pages = {feeds.ARS_URL: ars(*entries), feeds.TC_URL: b"<rss><channel></channel></rss>", feeds.HN_URL: b'{"hits": []}'}

        def get(url):
            if url in fail:
                raise OSError("down")
            return pages[url]
        monkeypatch.setattr(feeds, "get", get)
        monkeypatch.setattr(llm, "available", lambda: stories is not None)
        monkeypatch.setattr(llm, "chat_json", lambda prompt: {"stories": stories})
    return use


def found(folder):
    return topics.read_topics((folder / "topics.md").read_text(encoding="utf-8"))[1]


def test_find_writes_topics_with_fake_feeds_and_model(news, tmp_path):
    news(("one", "Tech"), stories=[{"items": [1], "title": "Picked", "joke": "Ha."}])
    assert main(["find", "--out-dir", str(tmp_path / "new")]) == 0
    body = (tmp_path / "new" / "topics.md").read_text(encoding="utf-8")
    assert body.splitlines()[-1].startswith("<!-- safe-mode-topics ") and body.endswith(" -->") and LONG not in body
    assert [(s["title"], s["sources"][0]["key"]) for s in found(tmp_path / "new")] == [("Picked", "ars:one")]


def test_find_one_feed_failure_warns_and_continues(news, tmp_path, capsys):
    news(("one", "Tech"), fail=[feeds.TC_URL])
    assert main(["find", "--out-dir", str(tmp_path)]) == 0
    assert "TechCrunch" in capsys.readouterr().err and [s["title"] for s in found(tmp_path)] == ["Title one"]


def test_find_all_feeds_fail_writes_empty_topics(news, tmp_path, capsys):
    news(fail=[feeds.ARS_URL, feeds.TC_URL, feeds.HN_URL])
    assert main(["find", "--out-dir", str(tmp_path)]) == 0
    assert capsys.readouterr().err.count("warning:") == 3 and '"topics":[]' in (tmp_path / "topics.md").read_text(encoding="utf-8")


def test_find_drops_done_keys_and_ai_first(news, tmp_path):
    (tmp_path / "done.txt").write_text("<!-- safe-mode-story 2026-12-22 ai ars:done -->", encoding="utf-8")
    news(("done", "Tech"), ("robots", "AI"), ("rockets", "Space"), stories=[{"items": [1], "title": "Robots"}, {"items": [2], "title": "Rockets"}])
    assert main(["find", "--out-dir", str(tmp_path)]) == 0
    assert [s["title"] for s in found(tmp_path)] == ["Rockets", "Robots"] and "ars:done" not in (tmp_path / "topics.md").read_text(encoding="utf-8")


@pytest.fixture
def body(tmp_path):
    source = {"key": "ars:1", "source": "Ars Technica", "section": "Tech", "title": "T", "date": "", "url": "", "points": 0, "comments": 0}
    stories = [{"items": [n], "title": title, "why": "", "angle": "", "hook": "", "joke": "", "sources": [source]} for n, title in ((1, "First"), (2, "Second one!"))]
    path = tmp_path / "body.md"
    path.write_text(topics.markdown(DAY, stories).replace('"title":"T"', '"title":"T","text":["secret"]'), encoding="utf-8")   # as if edited by hand
    return path


def test_pick_by_number(body, tmp_path):
    assert main(["pick", "--body-file", str(body), "--pick", "2", "--out", str(tmp_path / "topic.json")]) == 0
    text = (tmp_path / "topic.json").read_text(encoding="utf-8")
    picked = json.loads(text)
    assert picked["topic"]["title"] == "Second one!" and picked["episode"] == "2026-12-22-second-one" and "note" not in picked
    assert '"text"' not in text and "secret" not in text


def test_pick_by_comment(body, tmp_path):
    assert main(["pick", "--body-file", str(body), "--comment", "/pick 2 a note", "--out", str(tmp_path / "topic.json")]) == 0
    picked = json.loads((tmp_path / "topic.json").read_text(encoding="utf-8"))
    assert (picked["topic"]["items"], picked["note"], picked["episode"]) == ([2], "a note", "2026-12-22-second-one")


@pytest.mark.parametrize("which", [["--pick", "3"], ["--pick", "0"], ["--comment", "hello"]])
def test_a_wrong_pick_is_an_error_without_a_file(body, tmp_path, capsys, which):
    assert main(["pick", "--body-file", str(body), *which, "--out", str(tmp_path / "topic.json")]) == 2
    assert "error:" in capsys.readouterr().err and not (tmp_path / "topic.json").exists()


def test_help_lists_exactly_find_and_pick():
    shown = subprocess.run([sys.executable, "-m", "safemode", "--help"], env={**os.environ, "PYTHONPATH": str(PACKAGE)}, text=True, capture_output=True)
    assert shown.returncode == 0 and "{find,pick}" in shown.stdout


@pytest.mark.parametrize("command", [
    ["pick", "--body-file", "gone/issue.md", "--pick", "1", "--out", "topic.json"], ["pick", "--body-file", "issue.md", "--pick", "1", "--out", "gone/topic.json"],
    ["write", "--pick", "gone/topic.json", "--root", "episodes"], ["book", "gone"], ["film", "gone"], ["report", "--made", "gone/made.json", "--out-dir", "out"]])
def test_a_missing_file_or_folder_is_an_error_not_a_traceback(body, tmp_path, monkeypatch, capsys, command):
    monkeypatch.chdir(tmp_path)
    Path("issue.md").write_text(body.read_text(encoding="utf-8"), encoding="utf-8")
    assert main(command) == 2
    assert (err := capsys.readouterr().err).startswith("error: ") and "gone" in err


def test_the_list_and_the_pick_need_no_installed_package():
    """The evening's list, and the answer to a wrong /pick, come before the packages are installed."""
    code = ("import sys; sys.modules.update(dict.fromkeys(('numpy', 'PIL', 'reportlab', 'soundfile', 'scipy', 'kokoro_onnx', 'markdown')))\n"
            "from safemode.__main__ import main; sys.exit(main(['pick', '--body-file', 'gone.md', '--pick', '1', '--out', 'x']))")
    done = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
    assert done.returncode == 2 and done.stderr == "error: gone.md: No such file or directory\n"
