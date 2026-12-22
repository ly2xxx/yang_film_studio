"""An episode after its script is written: film it, and report what was made for a person to read."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from . import book, video, voice


def _load(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"no readable {path.name} in {path.parent}: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"no readable {path.name} in {path.parent}")
    return value


# ---------------------------------------------------------------- film

def _warn(what: str, error: Exception) -> None:
    why = " ".join(f"{type(error).__name__}: {error}".split()).replace("%", "%25")[-300:]
    print(f"::warning title=Safe Mode video::{what} ({why})", flush=True)


def _video(folder: Path) -> Path:
    return folder / f"safe-mode-{folder.name}.mp4"


def film(folder: Path) -> Path:
    """The book, the voice, the book again with the recorded times, and the video; gives the book. Without a video the book still goes out."""
    folder = Path(folder).resolve()
    voice.clear(folder)
    _video(folder).unlink(missing_ok=True)
    made = book.make(folder)
    print(made, flush=True)
    try:
        voice.record(folder, _load(folder / "script.json"))
        book.make(folder)
    except Exception as error:
        voice.clear(folder)
        book.make(folder)   # with the estimated times again
        _warn("no video: the voice failed", error)
        return made
    try:
        print(video.film(folder, _load(folder / "script.json")), flush=True)
    except Exception as error:
        _video(folder).unlink(missing_ok=True)
        _warn("no video: making it failed", error)
    return made


# ---------------------------------------------------------------- report

def _said(text: object) -> str:
    """Text from the script, on one line, so that GitHub shows it as it is: no comment, tag, link, style or mention."""
    text = re.sub(r"([\\`*_\[\]#|~])", r"\\\1", " ".join(str(text).split()))
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("@", "@\u200b")


def _book_link(folder: Path) -> str:
    name, repo, branch = f"safe-mode-{folder.name}.pdf", os.environ.get("REPO"), os.environ.get("BRANCH")
    return f"[{name}](https://github.com/{repo}/blob/{branch}/{folder.as_posix()}/{name})" if repo and branch else name


def _set(script: dict) -> list[str]:
    out = ["<details><summary>The whole set</summary>", ""]
    for segment in script["segments"]:
        out += [f"**{_said(segment['hook'])}**", ""]
        for line in segment["lines"]:
            how = f" *({_said(line['direction'])})*" if line.get("direction") else ""
            beat = f" *[{_said(line['beat'])}]*" if line.get("beat") else ""
            out += [f"> {_said(line['text'])}{how}{beat}", ""]
    return [*out, "</details>", ""]


def report(made: Path, out_dir: Path) -> None:
    """Write title.txt, pr.md (the pull request) and report.md (the issue's comment and the email) for the episode in made.json."""
    where = _load(Path(made))
    if not isinstance(where.get("folder"), str):
        raise ValueError(f"{made} has no folder")
    folder, marker = Path(where["folder"]), where.get("marker") or ""
    script, check = _load(folder / "script.json"), _load(folder / "check.json")
    issue, run, pull = (os.environ.get(name, "").strip() for name in ("ISSUE", "RUN_URL", "PR"))
    title = " ".join(str(script["title"]).split())[:120]

    seconds, tries, names = round(check.get("seconds", 0)), check.get("tries", 1), check.get("names") or []
    link = f", {run}" if run else ""
    facts = [f"- **Script book:** {_book_link(folder)}",
             f"- **Video:** in the run's artifacts{link}" if _video(folder).exists() else f"- **No video:** making it failed, see the run{link}. The script book is complete.",
             f"- **Length:** about {seconds // 60}:{seconds % 60:02}, in {len(script['segments'])} segments. It passed its checks on try {tries}.",
             f"- **Names to read before posting** (not found in the facts): {', '.join(map(_said, names)) or 'none'}"]
    pr = [f"Safe Mode episode for review, from the stories in #{issue}." if issue else "Safe Mode episode for review.", "",
          f"**{_said(title)}.** {_said(script['logline'])}", "", *facts, "",
          "Code checked the numbers. Please check the names, the claims and whether it is funny.", "",
          "Merge to keep the script, the facts and the book in the repository. Close it to drop the episode. Either way its story is not suggested again.", ""]
    comment = [f"### Episode ready: {_said(title)}", "", _said(script["logline"]), "", *([f"- **Pull request to review:** {pull}"] if pull else []), *facts, "", *_set(script)]

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "title.txt").write_text(title + "\n", encoding="utf-8")
    for name, lines in (("pr.md", pr), ("report.md", comment)):
        (out_dir / name).write_text("\n".join([*lines, marker]).rstrip() + "\n", encoding="utf-8")
