"""Safe Mode's tools, one subcommand each.

    python -m safemode find --out-dir out                                   # out/topics.md, the issue with tonight's stories
    python -m safemode pick --body-file issue.md --pick 2 --out topic.json  # or --comment "/pick 2 focus on the price"
    python -m safemode write --pick topic.json --root shows/tech-daily/episodes   # the episode's facts and checked script
    python -m safemode book shows/tech-daily/episodes/2026-12-22-pilot            # the script book: script.md and the PDF
    python -m safemode film shows/tech-daily/episodes/2026-12-22-pilot            # the book, the voice and the video
    python -m safemode report --made out/made.json --out-dir out                  # what write --made made, for a person to read
    python -m safemode mail --subject "..." --body-file out/report.md --attach book.pdf   # an email, when the MAIL_* secrets are set

find leaves out the stories marked in <out-dir>/done.txt, when there is one.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from . import feeds, mail, topics   # what needs Pillow, NumPy and the others is imported by the command that uses it


def _find(out_dir: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    earlier = out_dir / "done.txt"
    text = earlier.read_text(encoding="utf-8") if earlier.exists() else ""
    done = topics.done_keys(text)
    items = [item for item in feeds.read(fetch=feeds.get) if item["key"] not in done]
    stories = topics.order_for_marker(topics.suggest(items), topics.newest_kind(text))
    (out_dir / "topics.md").write_text(topics.markdown(dt.datetime.now(dt.timezone.utc).date(), stories), encoding="utf-8")
    print(f"{len(stories)} stories from {len(items)} items -> {out_dir / 'topics.md'}")
    return 0


def _without_text(value):
    """The value without any article's text, which a body edited by hand could hold."""
    if isinstance(value, dict):
        return {key: _without_text(item) for key, item in value.items() if key != "text"}
    return [_without_text(item) for item in value] if isinstance(value, list) else value


def _pick(body_file: Path, number: int | None, comment: str | None, out: Path) -> int:
    day, stories = topics.read_topics(body_file.read_text(encoding="utf-8"))
    note = ""
    if comment is not None:
        number, note = topics.parse_pick(comment)
    if not isinstance(number, int) or not 1 <= number <= len(stories):
        print(f"error: pick must be between 1 and {len(stories)}", file=sys.stderr)
        return 2
    chosen = _without_text(stories[number - 1])
    payload = {"episode": f"{day.isoformat()}-{topics.slug(str(chosen.get('title', '')))}", "topic": chosen} | ({"note": note} if note else {})
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"picked {number}: {payload['episode']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="safemode", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True, metavar="{find,pick}")
    find = commands.add_parser("find", help="list tonight's stories")
    find.add_argument("--out-dir", type=Path, default=Path("out"))
    pick = commands.add_parser("pick", help="choose one story from the issue")
    pick.add_argument("--body-file", type=Path, required=True)
    which = pick.add_mutually_exclusive_group(required=True)
    which.add_argument("--pick", type=int)
    which.add_argument("--comment")
    pick.add_argument("--out", type=Path, required=True)
    write = commands.add_parser("write")   # no help text: --help lists the two commands a person uses
    write.add_argument("--pick", type=Path, required=True)
    write.add_argument("--root", type=Path, required=True)
    write.add_argument("--made", type=Path)
    for name in ("book", "film"):   # no help text either
        commands.add_parser(name).add_argument("folder", type=Path)
    report = commands.add_parser("report")
    report.add_argument("--made", type=Path, required=True)
    report.add_argument("--out-dir", type=Path, required=True)
    post = commands.add_parser("mail")
    post.add_argument("--subject", required=True)
    post.add_argument("--body-file", type=Path, required=True)
    post.add_argument("--attach", type=Path, action="append", default=[])
    args = parser.parse_args(argv)
    try:
        if args.command == "mail":
            mail.send(args.subject, args.body_file, args.attach)
            return 0
        if args.command == "book":
            from . import book
            print(book.make(args.folder))
            return 0
        if args.command in ("film", "report"):
            from . import episode
        if args.command == "film":
            episode.film(args.folder)
            return 0
        if args.command == "report":
            episode.report(args.made, args.out_dir)
            return 0
        if args.command == "write":
            from . import write as writer
            return writer.run(args.pick, args.root, args.made)
        return _find(args.out_dir) if args.command == "find" else _pick(args.body_file, args.pick, args.comment, args.out)
    except (OSError, ValueError) as error:   # a file that is missing, damaged or can't be written
        filename = getattr(error, "filename", None)
        print(f"error: {filename}: {error.strerror}" if filename else f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
