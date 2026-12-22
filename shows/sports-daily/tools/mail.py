"""Send a Bounce Back email (the topics list, or a finished episode) when mail secrets are set.

    python mail.py --subject "..." --body-file topics.md [--attach video.mp4 --attach book.pdf]

Environment: MAIL_USERNAME, MAIL_PASSWORD (for Gmail, an app password), MAIL_TO, and optional
MAIL_SERVER (default smtp.gmail.com) and MAIL_PORT (default 465, SSL). Without them it prints
"mail: skipped" and succeeds: the GitHub issue (assigned to you) is the notification then. Wrong
settings or a mail server that refuses also only print a warning: an email never stops the show.
Attachments that would take the email past 17 MB are left out and named in the email instead.
"""
from __future__ import annotations

import argparse
import mimetypes
import os
import re
import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path

LIMIT = 17 * 1024 * 1024   # Gmail takes 25 MB, and attachments grow by a third on the way


def html(markdown_text: str) -> str:
    try:
        import markdown
        markdown_text = markdown_text.replace("<details>", '<details markdown="1">')   # else the script inside stays unformatted
        return markdown.markdown(markdown_text, extensions=["extra"])
    except ImportError:
        from html import escape
        return f"<pre style='white-space:pre-wrap;font-family:sans-serif'>{escape(markdown_text)}</pre>"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--subject", required=True)
    parser.add_argument("--body-file", required=True)
    parser.add_argument("--attach", action="append", default=[])
    args = parser.parse_args(argv)
    user, password, to = (os.environ.get(k, "").strip() for k in ("MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO"))
    if not (user and password and to):
        print("mail: skipped (MAIL_USERNAME, MAIL_PASSWORD and MAIL_TO are not all set)")
        return 0
    try:
        send(args, user, password, to)
    except Exception as error:  # a bad address, port, password or server: say so and carry on
        print(f"::warning title=Bounce Back mail::not sent ({type(error).__name__}: {' '.join(str(error).split())}). Check the MAIL_* secrets.")
    return 0


def send(args: argparse.Namespace, user: str, password: str, to: str) -> None:
    body = re.sub(r"<!--.*?-->", "", Path(args.body_file).read_text(encoding="utf-8"), flags=re.S).strip()
    message = EmailMessage()
    message["Subject"], message["From"], message["To"] = args.subject, user, to
    size, left_out = 0, []
    files = []
    for name in args.attach:
        path = Path(name)
        if not path.is_file():
            continue
        if size + path.stat().st_size > LIMIT:
            left_out.append(path.name)
            continue
        size += path.stat().st_size
        files.append(path)
    if left_out:
        body += "\n\n*Too large to attach (download them from the run's artifacts):* " + ", ".join(left_out)
    message.set_content(body)
    message.add_alternative(html(body), subtype="html")
    for path in files:
        kind = (mimetypes.guess_type(path.name)[0] or "application/octet-stream").split("/")
        message.add_attachment(path.read_bytes(), maintype=kind[0], subtype=kind[1], filename=path.name)
    server, port = os.environ.get("MAIL_SERVER") or "smtp.gmail.com", int(os.environ.get("MAIL_PORT") or 465)
    with smtplib.SMTP_SSL(server, port, context=ssl.create_default_context(), timeout=60) as smtp:
        smtp.login(user, password)
        smtp.send_message(message)
    print(f"mail: sent {args.subject!r} with {len(files)} attachment(s)")


if __name__ == "__main__":
    sys.exit(main())
