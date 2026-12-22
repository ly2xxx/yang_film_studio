"""The emails: without settings or with wrong ones the show goes on. No mail server is used."""
from __future__ import annotations

import smtplib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from safemode import mail  # noqa: E402
from safemode.__main__ import main  # noqa: E402

GOOD = {"MAIL_USERNAME": "norbert@example.com", "MAIL_PASSWORD": "pass word", "MAIL_TO": "users@example.com"}
BODY = "Tonight: **Legs**\n\n<details><summary>The whole set</summary>\n\n**Hook**\n\n> line *(mimes)*\n\n</details>\n\n<!-- safe-mode-story 2026-12-22 ai ars:one -->\n"


@pytest.fixture
def post(tmp_path, monkeypatch):
    """Runs the mail command with these settings; gives the exit code and what reached the server."""
    class Server:
        sent, error = [], None

        def __init__(self, host, port, context, timeout):
            if Server.error:
                raise Server.error
            Server.sent.append((host, port))

        def __enter__(self):
            return self

        def __exit__(self, *error):
            return False

        def login(self, user, password):
            Server.sent.append((user, password))

        def send_message(self, message):
            Server.sent.append(message)
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", Server)
    (tmp_path / "body.md").write_text(BODY, encoding="utf-8")

    def run(settings, *attach, subject="Safe Mode episode: Legs", error=None):
        Server.error = error
        for name in ("MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO", "MAIL_SERVER", "MAIL_PORT"):
            monkeypatch.delenv(name, raising=False)
        for name, value in settings.items():
            monkeypatch.setenv(name, value)
        files = [part for path in attach for part in ("--attach", str(path))]
        return main(["mail", "--subject", subject, "--body-file", str(tmp_path / "body.md"), *files]), Server.sent
    return run


@pytest.mark.parametrize("missing", [*GOOD, None])
def test_without_every_setting_it_is_skipped(post, capsys, missing):
    code, sent = post({name: value for name, value in GOOD.items() if missing and name != missing} | ({missing: " "} if missing else {}))
    assert code == 0 and not sent and "mail: skipped" in capsys.readouterr().out


@pytest.mark.parametrize("settings, error", [({}, smtplib.SMTPAuthenticationError(535, b"no\n100% wrong")), ({}, OSError("no such host")), ({"MAIL_PORT": "many"}, None),
                                             ({"MAIL_TO": "a@b.c\nBcc: d@e.f"}, None)])
def test_wrong_settings_warn_and_carry_on(post, capsys, settings, error):
    code, _ = post(GOOD | settings, error=error)
    warning = capsys.readouterr().out
    assert code == 0 and warning.startswith("::warning title=Safe Mode mail::not sent") and warning.count("\n") == 1 and "pass word" not in warning


def test_the_email_has_the_set_and_the_files(post, tmp_path):
    (tmp_path / "legs.pdf").write_bytes(b"book")
    (tmp_path / "legs.mp4").write_bytes(b"film")
    code, (server, login, message) = post(GOOD, tmp_path / "legs.pdf", tmp_path / "gone.pdf", tmp_path / "legs.mp4", subject="Two\nlines")
    assert code == 0 and server == ("smtp.gmail.com", 465) and login == ("norbert@example.com", "pass word")
    assert (message["Subject"], message["From"], message["To"]) == ("Two lines", "norbert@example.com", "users@example.com")
    assert [(part.get_filename(), part.get_content_type(), part.get_content()) for part in message.iter_attachments()] == [
        ("legs.pdf", "application/pdf", b"book"), ("legs.mp4", "video/mp4", b"film")]
    plain, page = (message.get_body((kind,)).get_content() for kind in ("plain", "html"))
    assert "safe-mode-story" not in plain + page and "<strong>Hook</strong>" in page and "<em>(mimes)</em>" in page   # the set inside <details> is formatted


def test_another_server(post):
    _, sent = post(GOOD | {"MAIL_SERVER": "mail.example.com", "MAIL_PORT": "2465"})
    assert sent[0] == ("mail.example.com", 2465)


def test_a_video_too_large_is_left_out_and_named(post, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mail, "LIMIT", 10)
    for name, size in (("a.pdf", 6), ("b.mp4", 5), ("c.txt", 4)):
        (tmp_path / name).write_bytes(b"x" * size)
    _, sent = post(GOOD, *(tmp_path / name for name in ("a.pdf", "b.mp4", "c.txt")))
    assert [part.get_filename() for part in sent[2].iter_attachments()] == ["a.pdf", "c.txt"]
    assert "artifacts):* b.mp4" in sent[2].get_body(("plain",)).get_content() and "too large to attach: b.mp4" in capsys.readouterr().out


def test_a_missing_body_is_an_error(tmp_path, capsys):
    assert main(["mail", "--subject", "s", "--body-file", str(tmp_path / "gone.md")]) == 2 and "gone.md" in capsys.readouterr().err


def test_mail_is_not_in_the_help(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    assert "mail" not in capsys.readouterr().out
