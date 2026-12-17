import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "harvest-skills" / "scripts" / "prompt_patterns.py"
sys.path.insert(0, str(SCRIPT.parent))

from prompt_patterns import find_patterns, pattern_key, read_prompts  # noqa: E402


def test_pattern_key_normalises():
    assert pattern_key("Run the TESTS, then fix 3 failures", 4) == "run the tests then"


def test_groups_and_counts_projects():
    prompts = [
        ("Run the tests and fix failures", "alpha"),
        ("run the tests, then fix", "beta"),
        ("Run the tests and fix the lint", "beta"),
        ("Write a README for this", "alpha"),
    ]
    patterns = find_patterns(prompts, words=3, min_count=2)
    assert [p["pattern"] for p in patterns] == ["run the tests"]
    assert patterns[0]["count"] == 3
    assert patterns[0]["projects"] == 2


def test_skips_commands_and_short_prompts():
    prompts = [("/exit", "a")] * 5 + [("yes", "a")] * 5
    assert find_patterns(prompts, words=3, min_count=2) == []
    kept = find_patterns(prompts, words=3, min_count=2, min_words=1, include_commands=True)
    assert {p["pattern"] for p in kept} == {"exit", "yes"}


def test_cli_reads_jsonl_and_skips_bad_lines(tmp_path):
    history = tmp_path / "history.jsonl"
    lines = [json.dumps({"display": "Bump the version and update NEWS", "project": f"/x/{p}"}) for p in "abc"]
    lines += ["not json", json.dumps({"other": 1}), json.dumps(["a list"])]
    history.write_text("\n".join(lines) + "\n")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(history)], capture_output=True, text=True, check=True
    )
    assert "3 uses" in result.stdout
    assert "3 projects" in result.stdout
    assert "bump the version and" in result.stdout


def test_cli_missing_file(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path / "nope.jsonl")], capture_output=True, text=True
    )
    assert result.returncode == 1


def transcript_line(text, session="s1", cwd="/x/alpha", uuid=None, **extra):
    record = {
        "type": "user",
        "message": {"role": "user", "content": text},
        "cwd": cwd,
        "sessionId": session,
        "timestamp": "2030-01-10T09:00:00.000Z",
        **extra,
    }
    if uuid:
        record["uuid"] = uuid
    return json.dumps(record)


def write_lines(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def test_transcript_keeps_only_typed_prompts(tmp_path):
    result_block = [{"type": "tool_result", "content": "ok"}, {"type": "text", "text": "from a tool"}]
    write_lines(
        tmp_path / "p" / "s1.jsonl",
        [
            transcript_line("Fix the parser"),
            transcript_line([{"type": "text", "text": "<ide_opened_file>a.py</ide_opened_file>Run the tests"}]),
            transcript_line("<command-message>x</command-message> <command-name>/compact</command-name>"),
            transcript_line(result_block),
            transcript_line("Skill text", isMeta=True),
            transcript_line("Agent brief", isSidechain=True),
            transcript_line("Summary of the session", isCompactSummary=True),
            transcript_line("<task-notification>done</task-notification>"),
            transcript_line("[Request interrupted by user]"),
            json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Hello"}]}}),
        ],
    )
    prompts = [prompt for prompt, _ in read_prompts([tmp_path])]
    assert prompts == ["Fix the parser", "Run the tests", "/compact"]


def test_transcript_project_is_where_the_session_started(tmp_path):
    write_lines(
        tmp_path / "s1.jsonl",
        [transcript_line("Fix the parser"), transcript_line("Run the tests", cwd="/x/alpha/src")],
    )
    assert {project for _, project in read_prompts([tmp_path])} == {"alpha"}


def test_transcript_records_copied_to_another_file_count_once(tmp_path):
    for name in ("s1", "s2"):
        write_lines(tmp_path / f"{name}.jsonl", [transcript_line("Fix the parser", session=name, uuid="u1")])
    assert len(list(read_prompts([tmp_path]))) == 1


def test_history_skips_sessions_that_have_a_transcript(tmp_path):
    history = tmp_path / "history.jsonl"
    write_lines(
        history,
        [
            json.dumps({"display": "Fix the parser", "project": "/x/alpha", "sessionId": "s1"}),
            json.dumps({"display": "Older prompt", "project": "/x/beta", "sessionId": "s0"}),
        ],
    )
    write_lines(tmp_path / "projects" / "s1.jsonl", [transcript_line("Fix the parser")] * 2)
    prompts = sorted(read_prompts([history, tmp_path / "projects"]))
    assert prompts == [("Fix the parser", "alpha"), ("Fix the parser", "alpha"), ("Older prompt", "beta")]


def test_since_filters_both_formats(tmp_path):
    history = tmp_path / "history.jsonl"
    day = 24 * 60 * 60 * 1000
    write_lines(
        history,
        [
            json.dumps({"display": "Old history", "timestamp": 1000 * day}),
            json.dumps({"display": "New history", "timestamp": 30000 * day}),
        ],
    )
    write_lines(
        tmp_path / "projects" / "s1.jsonl",
        [
            transcript_line("Old transcript", timestamp="2029-12-31T09:00:00.000Z"),
            transcript_line("New transcript"),
        ],
    )
    since = datetime(2030, 1, 1, tzinfo=timezone.utc)
    prompts = {prompt for prompt, _ in read_prompts([history, tmp_path / "projects"], since)}
    assert prompts == {"New history", "New transcript"}


def test_cli_accepts_folder_and_since(tmp_path):
    write_lines(tmp_path / "p" / "s1.jsonl", [transcript_line("Committed, next")] * 3)
    command = [sys.executable, str(SCRIPT), str(tmp_path), "--words", "1", "--min-words", "1"]
    result = subprocess.run([*command, "--since", "2030-01-01"], capture_output=True, text=True, check=True)
    assert "3 uses" in result.stdout
    result = subprocess.run([*command, "--since", "2031-01-01"], capture_output=True, text=True, check=True)
    assert "No repeated prompts found" in result.stdout
