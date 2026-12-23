"""The evening run and the tests' own workflow, read as text, and that the show stays apart from the others."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

SHOW = Path(__file__).resolve().parents[1]
WORKFLOWS = SHOW.parents[1] / ".github" / "workflows"
FLOW = (WORKFLOWS / "safe-mode.yml").read_text(encoding="utf-8")
TESTS = (WORKFLOWS / "safe-mode-tests.yml").read_text(encoding="utf-8")
TOPICS, EPISODE = FLOW[FLOW.index("\n  topics:\n"):FLOW.index("\n  episode:\n")], FLOW[FLOW.index("\n  episode:\n"):]


def steps(job: str) -> dict[str, str]:
    """The job's steps, each under its name (or the action it uses)."""
    parts = re.split(r"(?m)^      - ", job[job.index("\n    steps:\n"):])[1:]
    return {re.match(r"(?:name: |uses: |run: )([^#@\n]*)", part)[1].strip(): part for part in parts}


def permissions(text: str, indent: str) -> dict[str, str]:
    block = re.search(rf"(?m)^{indent}permissions:\n((?:{indent}  .*\n)+)", text)[1]
    return dict(line.strip().split(": ") for line in block.splitlines())


def test_it_runs_every_evening_twelve_hours_from_the_morning_show():
    assert re.findall(r"cron: \"(.*)\"", FLOW) == ["17 18 * * *"]


def test_one_evening_run_at_a_time_and_each_pick_its_own():
    assert "  group: safe-mode-${{ (github.event_name == 'issue_comment' || inputs.issue) && github.run_id || 'topics' }}\n  cancel-in-progress: false" in FLOW


def test_only_trusted_people_can_pick_and_only_on_a_topics_issue():
    condition = EPISODE[EPISODE.index("    if: >-"):EPISODE.index("    runs-on:")]
    for part in ("!github.event.issue.pull_request", "contains(github.event.issue.labels.*.name, 'safe-mode-topics')", "startsWith(github.event.comment.body, '/pick')",
                 """contains(fromJSON('["OWNER", "MEMBER", "COLLABORATOR"]'), github.event.comment.author_association)"""):
        assert part in condition
    assert "-f \"labels[]=safe-mode-topics\"" in steps(TOPICS)["Open the topics issue"]


def test_an_evening_without_stories_makes_no_episode():
    assert "needs.topics.outputs.stories != '0'" in EPISODE and "grep -c '^### ' out/topics.md" in steps(TOPICS)["Find tonight's stories"]


@pytest.mark.parametrize("text, count", [(FLOW, 6), (TESTS, 2)])
def test_actions_are_pinned_to_commits(text, count):
    used = re.findall(r"uses: (.*)", text)
    assert len(used) == count and all(re.fullmatch(r"actions/[\w-]+@[0-9a-f]{40} # v\d+\.\d+\.\d+", action) for action in used)


def test_each_job_has_only_the_permissions_it_needs():
    assert permissions(FLOW, "") == permissions(TESTS, "") == {"contents": "read"}
    assert permissions(TOPICS, "    ") == {"contents": "read", "issues": "write", "pull-requests": "read"}
    assert permissions(EPISODE, "    ") == {"contents": "write", "issues": "write", "pull-requests": "write"}


def test_secrets_reach_only_the_steps_that_use_them():
    using = {"OLLAMA_API_KEY": set(), "MAIL_PASSWORD": set()}
    for name, step in (steps(TOPICS) | steps(EPISODE)).items():
        for secret in re.findall(r"secrets\.(\w+)", step):
            assert secret in {"OLLAMA_API_KEY", "MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO", "MAIL_SERVER"}
            using.setdefault(secret, set()).add(name)
    assert using["OLLAMA_API_KEY"] == {"Find tonight's stories", "Collect the facts and write the set"}
    assert using["MAIL_PASSWORD"] == {"Email the topics", "Email the episode"}
    assert len(re.findall(r"secrets\.", FLOW)) == 10 and "secrets." not in TESTS


def test_no_outside_text_stands_inside_a_script():
    """An expression is put into the script before the shell reads it, so a comment or a title could run as code. None is needed: `env` holds them."""
    scripts = [re.split(r"\n        run: ", step, maxsplit=1)[1] for step in (steps(TOPICS) | steps(EPISODE) | steps(TESTS)).values() if "\n        run: " in step]
    assert len(scripts) == 15 and not any("${{" in script for script in scripts)


def test_a_failure_is_reported_as_plain_text(tmp_path):
    step = steps(EPISODE)["Report a failure"]
    assert "if: failure()" in step and "tail -n 20 out/errors.txt | sed 's/^/    /'" in step
    assert step.index('cat out/failure.md >> "$GITHUB_STEP_SUMMARY"') < step.index('case "$ISSUE"') < step.index("gh api")
    (tmp_path / "out").mkdir()
    (tmp_path / "out/errors.txt").write_text("boom\n", encoding="utf-8")
    said = run_step(EPISODE, "Report a failure", tmp_path, ISSUE="", RUN_URL="https://example.test/run")
    assert "https://example.test/run" in said and "\n    boom\n" in said and not (tmp_path / "gh.txt").exists()   # shown, though there is no issue to post it on
    assert run_step(EPISODE, "Report a failure", tmp_path, ISSUE="7", RUN_URL="https://example.test/run") == said
    assert "issues/7/comments -F body=@out/failure.md" in (tmp_path / "gh.txt").read_text(encoding="utf-8")


def script_of(job: str, name: str) -> str:
    """A step's own script, as bash gets it."""
    return textwrap.dedent(steps(job)[name].split("\n        run: ", 1)[1].removeprefix("|\n"))


def run_step(job: str, name: str, folder: Path, **env: str) -> str:
    """Run a step's script in the folder, with a gh that notes its calls in gh.txt and answers 7. Gives what the run's summary shows."""
    tools, summary = folder / "bin", folder / "summary.md"
    tools.mkdir(exist_ok=True)
    (tools / "gh").write_text('#!/bin/sh\necho "$*" >> gh.txt\necho 7\n', encoding="utf-8")
    (tools / "gh").chmod(0o755)
    summary.unlink(missing_ok=True)
    kept = {key: value for key, value in os.environ.items() if key not in ("PR", "DOWNLOAD", "ISSUE", "RUN_URL", "BRANCH")}
    paths = os.pathsep.join((str(tools), str(Path(sys.executable).parent), os.environ["PATH"]))
    subprocess.run(["bash", "-e", "-o", "pipefail", "-c", script_of(job, name)], cwd=folder, check=True, env=kept | {
        "PATH": paths, "PYTHONPATH": str(SHOW), "REPO": "owner/repo", "GITHUB_STEP_SUMMARY": str(summary), "GITHUB_OUTPUT": str(folder / "output.txt")} | env)
    return summary.read_text(encoding="utf-8")


def test_the_topics_reach_the_summary(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out/topics.md").write_text("STORY ONE\n", encoding="utf-8")
    said = run_step(TOPICS, "Open the topics issue", tmp_path, OWNER="owner")
    assert said == "The topics issue: https://github.com/owner/repo/issues/7\n\nSTORY ONE\n"
    assert (tmp_path / "output.txt").read_text(encoding="utf-8") == "number=7\n"


def test_both_jobs_and_every_step_have_a_plain_name():
    topics_job, episode_job = TOPICS, EPISODE
    assert "\n    name: 1 · Find the stories\n" in topics_job and "\n    name: 2 · Make the episode\n" in episode_job
    assert all(part.startswith("name: ") for text in (topics_job, episode_job) for part in re.split(r"(?m)^      - ", text[text.index("\n    steps:\n"):])[1:])
    assert {"Get the repository", "Set up Python", "Install what the topics need"} <= set(steps(topics_job))
    assert {"Get the repository", "Set up Python", "Install the video tools and packages", "Get the voice model", "Keep the videos and books to download"} <= set(steps(episode_job))


def show_what_was_made(tmp_path: Path, download: str) -> str:
    """The step's summary for the committed pilot, with a stand-in video."""
    folder = tmp_path / "pilot"
    if not folder.exists():
        shutil.copytree(SHOW / "episodes/2026-12-22-pilot", folder)
        (folder / "check.json").write_text('{"problems": [], "names": [], "seconds": 180.0, "tries": 1}', encoding="utf-8")
        (folder / "script.md").write_text("x" * 4_300, encoding="utf-8")
        (folder / "safe-mode-pilot.mp4").write_bytes(b"x" * 9_050_000)
    (tmp_path / "out").mkdir(exist_ok=True)
    (tmp_path / "out/made.json").write_text(json.dumps({"folder": "pilot", "episode": "pilot", "marker": ""}), encoding="utf-8")
    return run_step(EPISODE, "Show what was made", tmp_path, FOLDER="pilot", PR="https://example.test/pull/7", DOWNLOAD=download)


def test_show_what_was_made_shows_the_report(tmp_path):
    said = show_what_was_made(tmp_path, "")
    assert said.startswith((tmp_path / "out/report.md").read_text(encoding="utf-8")) and said.startswith("### Episode ready: ")
    assert "**Pull request to review:** https://example.test/pull/7" in said


def test_show_what_was_made_sits_between_the_pull_request_and_the_issue():
    found, order = steps(EPISODE), ["Open the pull request", "Show what was made", "Report on the issue"]
    assert [name for name in found if name in order] == order
    assert "PR: ${{ steps.pr.outputs.url }}" in found["Show what was made"] and "DOWNLOAD: ${{ steps.files.outputs.artifact-url }}" in found["Show what was made"]
    assert "        id: files\n" in found["Keep the videos and books to download"]


def test_report_on_the_issue_only_posts_the_report():
    step = steps(EPISODE)["Report on the issue"]
    assert "body=@out/report.md" in step and "safemode report" not in step


def test_show_what_was_made_writes_the_report_table_and_download(tmp_path):
    said = show_what_was_made(tmp_path, "https://example.test/files")
    assert "\n\n| File made | Size |\n| :-- | --: |\n| safe-mode-pilot.mp4 | 9.1MB |\n| script.md | 4.3" in said and '4.3kb |' in said.lower() and "facts.json" not in said
    assert said.endswith("\n\n**Download the videos and books** (kept for 30 days): https://example.test/files\n")


def test_show_what_was_made_leaves_out_an_empty_download(tmp_path):
    said = show_what_was_made(tmp_path, "")
    assert "| File made | Size |" in said and "Download the videos" not in said


def test_mail_never_stops_the_run():
    assert all("continue-on-error: true" in step for name, step in (steps(TOPICS) | steps(EPISODE)).items() if name.startswith("Email"))


def test_the_tests_run_when_the_show_changes_but_not_for_an_episode():
    assert re.findall(r"(?m)^      - \"(.*)\"", TESTS) == ["shows/tech-daily/**", "!shows/tech-daily/episodes/**", "shows/tech-daily/episodes/2026-12-22-pilot/**",
                                                         ".github/workflows/safe-mode*.yml"]
    assert "branches: [main]" in TESTS and "python -m pytest -q shows/tech-daily/tests" in TESTS and "ffmpeg fonts-dejavu-core" in TESTS


def test_the_show_names_no_other_show():
    others = ["-".join(("sports", "daily")), "-".join(("bounce", "back"))]
    files = [path for path in SHOW.rglob("*") if path.is_file() and "__pycache__" not in path.parts and "episodes" not in path.relative_to(SHOW).parts]
    files += WORKFLOWS.glob("safe-mode*.yml")
    assert len(files) > 20
    assert [path.name for path in files for other in others if other in path.read_text(encoding="utf-8", errors="ignore").lower()] == []


def test_the_pipeline_installs_both_shows():
    other = "-".join(("sports", "daily"))
    line = f"install-command: uv pip install -r shows/{other}/requirements.txt && uv pip install -r shows/tech-daily/requirements.txt ruff==0.17.8\n"
    assert all(line in (WORKFLOWS / name).read_text(encoding="utf-8") for name in ("sdlc.yml", "sdlc-phase.yml"))


def test_the_readmes_name_every_setting_and_command():
    text = (SHOW / "README.md").read_text(encoding="utf-8")
    settings = set(re.findall(r"(?:secrets|vars)\.(\w+)", FLOW))
    assert len(settings) == 8 and all(f"`{name}`" in text for name in settings) and "safe-mode-topics" in text and "/pick 2" in text
    assert all(f"python -m safemode {command} " in text for command in ("find", "pick", "write", "film", "report"))
    assert (SHOW.parents[1] / "README.md").read_text(encoding="utf-8").count("Safe Mode") == 1
