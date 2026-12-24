"""The evening run, which is a call to the shows' engine, and the tests' own workflow."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest
import yaml

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
WORKFLOWS, ENGINE = ROOT / ".github" / "workflows", ROOT / ".vdlc-engine"
FLOW = (WORKFLOWS / "safe-mode.yml").read_text(encoding="utf-8")
TESTS = (WORKFLOWS / "safe-mode-tests.yml").read_text(encoding="utf-8")


def load(text: str) -> dict:
    return yaml.load(text, yaml.BaseLoader)   # every value as text, and the key `on` as it is


DAILY = load(FLOW)
JOB = DAILY["jobs"]["show"]
CALL = re.fullmatch(r"ly2xxx/\.vdlc-shows/(\.github/workflows/vdlc-github-show\.yml)@([0-9a-f]{40})", JOB["uses"])
ENGINES = load((ENGINE / CALL[1]).read_text(encoding="utf-8"))["on"]["workflow_call"]


def test_it_runs_every_evening_twelve_hours_from_the_morning_show():
    assert DAILY["on"]["schedule"] == [{"cron": "17 18 * * *"}] and set(DAILY["on"]) == {"schedule", "workflow_dispatch", "issue_comment"}
    assert DAILY["on"]["issue_comment"] == {"types": ["created"]}   # changing or deleting a comment must not make another episode


def test_one_evening_run_at_a_time_and_each_pick_its_own():
    assert DAILY["concurrency"] == {"group": "safe-mode-${{ (github.event_name == 'issue_comment' || inputs.issue) && github.run_id || 'topics' }}", "cancel-in-progress": "false"}


def test_only_trusted_people_can_pick_and_only_on_a_topics_issue():
    parts = ["github.event_name != 'issue_comment' ||", "(!github.event.issue.pull_request &&", "contains(github.event.issue.labels.*.name, 'safe-mode-topics') &&",
             "startsWith(github.event.comment.body, '/pick') &&", """contains(fromJSON('["OWNER", "MEMBER", "COLLABORATOR"]'), github.event.comment.author_association))"""]
    assert " ".join(JOB["if"].split()) == " ".join(parts)


def test_it_calls_the_engine_with_what_the_engine_asks_for():
    assert list(DAILY["jobs"]) == ["show", "youtube"] and JOB["with"] == {"show": "shows/tech-daily"} | {name: f"${{{{ inputs.{name} }}}}" for name in ("issue", "pick", "note")}
    assert set(JOB["with"]) - {"show"} == set(DAILY["on"]["workflow_dispatch"]["inputs"]) and set(JOB["with"]) <= set(ENGINES["inputs"])
    assert JOB["secrets"] == {name: f"${{{{ secrets.{name} }}}}" for name in ENGINES["secrets"]}   # by name: the repository's other secrets stay here
    assert "MAIL_TO" in JOB["secrets"] and "language" not in JOB["with"]


def test_the_tests_use_the_engine_that_the_workflow_names():
    """If not: bash shows/tech-daily/install.sh pip install"""
    assert subprocess.run(["git", "-C", str(ENGINE), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip() == CALL[2]


def test_without_the_engines_full_commit_nothing_is_installed(tmp_path):
    for name in (".github/workflows/safe-mode.yml", "shows/tech-daily/install.sh"):
        (tmp_path / name).parent.mkdir(parents=True)
        (tmp_path / name).write_text((ROOT / name).read_text(encoding="utf-8").replace(CALL[2], "main"), encoding="utf-8")
    done = subprocess.run(["bash", str(tmp_path / "shows/tech-daily/install.sh"), "touch", "installed"], capture_output=True, text=True)
    assert done.returncode == 1 and "full commit" in done.stderr and sorted(path.name for path in tmp_path.iterdir()) == [".github", "shows"]


def test_each_job_has_only_the_permissions_it_needs():
    assert DAILY["permissions"] == load(TESTS)["permissions"] == {"contents": "read"}
    assert JOB["permissions"] == {"contents": "write", "issues": "write", "pull-requests": "write"} and "secrets." not in TESTS


def test_the_tests_run_when_the_show_changes_but_not_for_an_episode():
    found = load(TESTS)
    assert found["on"]["pull_request"] == {"branches": ["main"], "paths": ["shows/tech-daily/**", "!shows/tech-daily/episodes/**", "shows/tech-daily/episodes/2026-12-22-pilot/**",
                                                                          ".github/workflows/safe-mode*.yml"]}
    steps = found["jobs"]["tests"]["steps"]
    assert all(re.fullmatch(r"actions/[\w-]+@[0-9a-f]{40}", step["uses"]) for step in steps if "uses" in step)
    scripts = "\n".join(step.get("run", "") for step in steps)
    assert "bash shows/tech-daily/install.sh pip install" in scripts and "python -m pytest -q shows/tech-daily/tests" in scripts and "${{" not in scripts


@pytest.mark.parametrize("name", ["sdlc.yml", "sdlc-phase.yml"])
def test_the_pipeline_installs_the_engine_too(name):
    assert "&& bash shows/tech-daily/install.sh uv pip install " in (WORKFLOWS / name).read_text(encoding="utf-8")


def test_a_video_is_posted_only_when_someone_trusted_asks_on_this_shows_pull_request():
    flow = load((WORKFLOWS / "safe-mode-youtube.yml").read_text(encoding="utf-8"))
    job = flow["jobs"]["youtube"]
    parts = ["github.event_name != 'issue_comment' ||", "(github.event.issue.pull_request &&", "startsWith(github.event.issue.title, 'Safe Mode: ') &&", "startsWith(github.event.comment.body, '/publish') &&",
             """contains(fromJSON('["OWNER", "MEMBER", "COLLABORATOR"]'), github.event.comment.author_association))"""]
    assert " ".join(job["if"].split()) == " ".join(parts) and set(flow["on"]) == {"workflow_dispatch", "issue_comment"} and flow["on"]["issue_comment"] == {"types": ["created"]}
    assert flow["permissions"] == {"contents": "read"} and job["permissions"] == {"actions": "read", "contents": "read", "pull-requests": "write"}
    assert job["concurrency"]["cancel-in-progress"] == "false" and job["concurrency"]["group"].startswith("safe-mode-youtube-${{ ")


def test_posting_uses_the_same_engine_and_only_this_channels_key():
    job = load((WORKFLOWS / "safe-mode-youtube.yml").read_text(encoding="utf-8"))["jobs"]["youtube"]
    file, commit = re.fullmatch(r"ly2xxx/\.vdlc-shows/(\.github/workflows/vdlc-github-youtube\.yml)@([0-9a-f]{40})", job["uses"]).groups()
    asked = load((ENGINE / file).read_text(encoding="utf-8"))["on"]["workflow_call"]
    assert commit == CALL[2] and set(job["with"]) == set(asked["inputs"]) and set(job["secrets"]) == set(asked["secrets"]) and job["with"]["show"] == "shows/tech-daily"
    assert job["secrets"]["YOUTUBE_TOKEN"] == "${{ secrets.YOUTUBE_TOKEN_SAFE_MODE }}"


def test_each_run_uploads_its_english_video_private_after_the_pull_request():
    job, asked = DAILY["jobs"]["youtube"], load((WORKFLOWS / "safe-mode-youtube.yml").read_text(encoding="utf-8"))["jobs"]["youtube"]
    assert job["needs"] == "show" and job["if"] == "${{ !cancelled() && needs.show.outputs.pull != '' }}" and "pull" in ENGINES["outputs"]
    assert job["with"] == {"show": "shows/tech-daily", "pull": "${{ needs.show.outputs.pull }}", "public": "false"}   # only a person makes it public
    assert all(job[key] == asked[key] for key in ("uses", "permissions", "secrets"))
    assert job["concurrency"] == {"group": "safe-mode-youtube-${{ needs.show.outputs.pull }}", "cancel-in-progress": "false"}   # with a reply on that pull request: one at a time
