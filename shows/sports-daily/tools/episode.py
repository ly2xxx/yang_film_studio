"""Make one picked story in the languages chosen for it, film it, and report what was made.

    python episode.py write  --topic out/topic.json --facts out/facts.json --made out/made.json
    python episode.py film   --made out/made.json
    python episode.py report --made out/made.json --out-dir out/

write: the English set goes to episodes/<episode>, the Chinese one to episodes/<episode>-zh. With both,
the Chinese set adapts the English one. A language whose set fails its checks is left out and reported;
the other still goes ahead. It fails only when no language passed.

film: voices and animates each set in its own language (voice.py, animate.py). A video that fails is
reported and never stops the show: the script books still go out for review.

made.json lists the books (language, folder, whether it has a video) and the failures. report turns it into title.txt,
pr.md (the pull request) and report.md (the issue comment and the email).
Environment, all optional: for film BOUNCE_BACK_VOICE (English) and BOUNCE_BACK_VOICE_ZH (Chinese);
for report REPO, BRANCH, ISSUE, RUN_URL.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import topics  # noqa: E402
import write as writer  # noqa: E402

SUFFIX = {"en": "", "zh": "-zh"}
VOICE = {"en": "BOUNCE_BACK_VOICE", "zh": "BOUNCE_BACK_VOICE_ZH"}


def free_name(root: Path, name: str) -> str:
    """The episode's folder name, with -2, -3… when that story was made before that day (in any language)."""
    n, out = 1, name
    while any((root / (out + s)).exists() for s in SUFFIX.values()):
        n += 1
        out = f"{name}-{n}"
    return out


def made_key(topic: dict, facts: dict) -> str:
    """The story's key for the marker. An episode made before its match was played leaves the result for another one."""
    before = topics._event_id(topic) and not topic.get("score") and not facts.get("games")
    return topic["key"] + (topics.BEFORE if before else "")


def make(topic: dict, facts: Path, root: Path) -> dict:
    name = free_name(root, topic["episode"])
    language = topic.get("language", "all")
    made = {"episode": name, "language": language, "story": made_key(topic, json.loads(facts.read_text(encoding="utf-8"))), "date": topic.get("date"), "number": topic.get("number"), "books": [], "failed": []}
    english = None
    for lang in ("en", "zh") if language == "all" else (language,):
        folder = root / (name + SUFFIX[lang])
        folder.mkdir(parents=True)
        shutil.copyfile(facts, folder / "facts.json")
        print(f"== {topics.LANGUAGES[lang]}")
        if writer.write(folder, topic, lang, english if lang == "zh" else None) == 0:
            made["books"].append({"lang": lang, "folder": folder.as_posix()})
            english = folder if lang == "en" else english
        else:
            made["failed"].append({"lang": lang, "problems": json.loads((folder / "check.json").read_text(encoding="utf-8"))["problems"]})
            shutil.rmtree(folder)   # half an episode never reaches the pull request
    return made


def tool(name: str, *args: str) -> None:
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / name), *args], check=True, timeout=600)


def film(made: dict) -> dict:
    for book in made["books"]:
        folder, label = Path(book["folder"]), topics.LANGUAGES[book["lang"]]
        voice = os.environ.get(VOICE[book["lang"]], "").strip()
        print(f"== {label} video", flush=True)
        try:
            tool("voice.py", book["folder"], *(["--voice", voice] if voice else []))
            tool("animate.py", book["folder"])
            book["video"] = True
        except (subprocess.SubprocessError, OSError) as error:
            book["video"] = False
            for half in folder.glob("*.mp4"):
                half.unlink()
            print(f"::warning title=Bounce Back video::no {label} video ({type(error).__name__}: {' '.join(str(error).split())[-200:]})", flush=True)
    return made


def load(folder: str, name: str) -> dict:
    return json.loads((Path(folder) / name).read_text(encoding="utf-8"))


def pdf_link(book: dict) -> str:
    folder = Path(book["folder"])
    name = f"bounce-back-{folder.name}.pdf"
    repo, branch = os.environ.get("REPO"), os.environ.get("BRANCH")
    return f"[{name}](https://github.com/{repo}/blob/{branch}/{folder.as_posix()}/{name})" if repo and branch else name


def report(made: dict) -> tuple[str, str, str]:
    """(title, pull request, issue comment)."""
    books = [b | {"script": load(b["folder"], "script.json"), "check": load(b["folder"], "check.json"),
                  "label": topics.LANGUAGES[b["lang"]]} for b in made["books"]]
    issue, run = os.environ.get("ISSUE", ""), os.environ.get("RUN_URL", "")
    title = " / ".join(" ".join(b["script"]["title"].split())[:80] for b in books)
    files = [f"- **{b['label']} script book:** {pdf_link(b)}" for b in books]
    films = [b["label"] for b in books if b.get("video")]
    if films:
        files.append(f"- **{' and '.join(films)} video{'s' * (len(films) > 1)}:** in the run's artifacts, {run}")
    files += [f"- **No {b['label']} video:** making it failed, see the run, {run}. The script is complete."
              for b in books if b.get("video") is False]
    if made.get("number"):
        files.append(f"- **Made from:** story {made['number']} on the topics list")
    missing = []
    for f in made["failed"]:
        missing += [f"**No {topics.LANGUAGES[f['lang']]} version:** its set did not pass the checks after {writer.TRIES} tries.", ""]
        missing += [f"- {p}" for p in f["problems"][:12]] + [""]

    marker = f"<!-- {' '.join(filter(None, (topics.DONE, made['story'], made.get('date'))))} -->"
    again = "the match can be a story again once it is played" if made["story"].endswith(topics.BEFORE) else "a match is not suggested again"
    pr = [f"Bounce Back episode for review, from the topics in #{issue}." if issue else "Bounce Back episode for review.", ""] + files + [""] + missing
    for b in books:
        names = b["check"].get("names_to_read") or []
        pr += [f"### {b['label']}: {b['script']['title']}", "", b["script"].get("logline", ""), "",
               f"- {len(b['script']['segments'])} segments, about {b['check']['seconds']} s. Passed on try {b['check']['tries']}: "
               "shape, length, language, and every number in the facts.",
               (f"- Chinese names, to read before posting: {'、'.join(names)}" if b["lang"] == "zh"
                else f"- Names not found in the facts, to read before posting: {', '.join(names) or 'none'}"), ""]
    pr += ["Code checked the numbers. Please check the names, the claims and whether it is funny.", "",
           "Merge to keep the scripts, facts and books in the repository. Close it to drop the episode. Either way "
           f"{again}, and news about a team or a player not for {topics.NEWS_DAYS} days.", "",
           marker, ""]

    out = [f"### Episode ready: {title}", "", *files]
    if os.environ.get("PR"):
        out.append(f"- **Pull request to review:** {os.environ['PR']}")
    out += [""] + missing
    for b in books:
        out += [f"<details><summary>The {b['label']} set</summary>", ""]
        for seg in b["script"]["segments"]:
            out += [f"**{seg['hook']}**", ""]
            for line in seg["lines"]:
                extra = f" *({line['direction']})*" if line.get("direction") else ""
                beat = f" *[{line['beat']}]*" if line.get("beat") else ""
                out += [f"> {line['text']}{extra}{beat}", ""]
        out += ["</details>", ""]
    out += [marker, ""]   # here too: the pull request may not have opened
    return title, "\n".join(pr), "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    w = sub.add_parser("write")
    w.add_argument("--topic", type=Path, required=True, help="the picked story (topics.py pick)")
    w.add_argument("--facts", type=Path, required=True, help="its facts (story.py)")
    w.add_argument("--root", type=Path, default=Path("shows/sports-daily/episodes"))
    w.add_argument("--made", type=Path, required=True)
    f = sub.add_parser("film")
    f.add_argument("--made", type=Path, required=True)
    r = sub.add_parser("report")
    r.add_argument("--made", type=Path, required=True)
    r.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "write":
        made = make(json.loads(args.topic.read_text(encoding="utf-8")), args.facts, args.root)
        args.made.write_text(json.dumps(made, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"made: {', '.join(b['folder'] for b in made['books']) or 'nothing'}")
        return 0 if made["books"] else 1
    if args.command == "film":
        made = film(json.loads(args.made.read_text(encoding="utf-8")))
        args.made.write_text(json.dumps(made, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        return 0
    title, pr, text = report(json.loads(args.made.read_text(encoding="utf-8")))
    for name, content in (("title.txt", title), ("pr.md", pr), ("report.md", text)):
        (args.out_dir / name).write_text(content + "\n", encoding="utf-8")
    print(title)
    return 0


if __name__ == "__main__":
    sys.exit(main())
