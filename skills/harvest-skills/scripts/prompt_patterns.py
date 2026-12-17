#!/usr/bin/env python3
"""Find prompts a user repeats, across projects, in agent prompt history files.

Usage: prompt_patterns.py PATH [...] [--since YYYY-MM-DD] [--min-count N] [--words N]
                         [--top N] [--min-words N] [--include-commands]

Each PATH is a JSONL file, or a folder that is searched for them. Two formats
can be mixed:

- Prompt history, one prompt per line. The text is read from the first of the
  fields "display", "prompt", "text" or "content" that holds a string, and the
  project from "project", "cwd" or "directory".
- Claude Code session transcripts. Only prompts the user typed are read, so tool
  results, subagent messages and compaction summaries are left out. The project
  is the folder the session started in.

A session found in both formats is counted once, from its transcript. Lines that
don't parse or have no prompt are skipped, and so are slash commands ("/exit")
and prompts shorter than --min-words words, unless asked for. --since keeps
prompts that have no timestamp.

Prompts are grouped by their first --words words (lowercased, punctuation and
numbers dropped), so "Run the tests and fix failures" and "run the tests, then
fix" land together. Output is plain text, most frequent patterns first, with the
number of uses, the number of distinct projects (by folder name) and up to three
shortened examples. Nothing is written to disk.
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

PROMPT_FIELDS = ("display", "prompt", "text", "content")
PROJECT_FIELDS = ("project", "cwd", "directory")
# Context that Claude Code adds around a typed prompt
ADDED_RE = re.compile(r"<(system-reminder|ide_\w+|local-command-\w+)>.*?</\1>", re.DOTALL)
COMMAND_RE = re.compile(r"<command-name>\s*(/?[^<\s]+)\s*</command-name>")
NOT_TYPED = ("<task-notification", "[Request interrupted")
WORD_RE = re.compile(r"[a-z][a-z'/-]*")


def first_string(record: dict, fields: tuple[str, ...]) -> str | None:
    for field in fields:
        value = record.get(field)
        if isinstance(value, str) and value.strip():
            return value
    return None


def pattern_key(prompt: str, words: int) -> str:
    return " ".join(WORD_RE.findall(prompt.lower())[:words])


def is_transcript(record: dict) -> bool:
    return "sessionId" in record and "type" in record


def typed_prompt(record: dict) -> str | None:
    """Return the prompt the user typed in a transcript record, if it holds one."""
    if record["type"] != "user":
        return None
    if any(record.get(flag) for flag in ("isMeta", "isSidechain", "isCompactSummary")):
        return None
    message = record.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, list):
        blocks = [b for b in content if isinstance(b, dict)]
        if any(b.get("type") == "tool_result" for b in blocks):
            return None
        content = "\n".join(b.get("text") or "" for b in blocks if b.get("type") == "text")
    if not isinstance(content, str):
        return None
    command = COMMAND_RE.search(content)
    if command:
        return "/" + command.group(1).lstrip("/")
    prompt = ADDED_RE.sub("", content).strip()
    if not prompt or prompt.startswith(NOT_TYPED):
        return None
    return prompt


def is_before(record: dict, since: datetime | None) -> bool:
    stamp = record.get("timestamp")
    if since is None or stamp is None:
        return False
    try:
        if isinstance(stamp, str):
            when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        else:
            when = datetime.fromtimestamp(stamp / 1000, timezone.utc)
    except (ValueError, TypeError, OverflowError, OSError):
        return False
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when < since


def find_files(paths: list[Path]):
    for path in paths:
        if path.is_dir():
            yield from sorted(path.rglob("*.jsonl"))
        else:
            yield path


def read_records(path: Path):
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(record, dict):
                yield record


def read_prompts(paths: list[Path], since: datetime | None = None):
    history = []
    session_projects: dict[str, str] = {}
    seen = set()
    for path in find_files(paths):
        for record in read_records(path):
            folder = first_string(record, PROJECT_FIELDS)
            project = Path(folder).name if folder else "(unknown)"
            if not is_transcript(record):
                prompt = first_string(record, PROMPT_FIELDS)
                if prompt is not None and not is_before(record, since):
                    history.append((record.get("sessionId"), prompt, project))
                continue
            session = record["sessionId"]
            if folder:
                project = session_projects.setdefault(session, project)
            prompt = typed_prompt(record)
            if prompt is None or is_before(record, since):
                continue
            # Resuming or forking a session copies its records to a new file
            uuid = record.get("uuid")
            if uuid in seen:
                continue
            if uuid:
                seen.add(uuid)
            yield prompt, project
    for session, prompt, project in history:
        if session not in session_projects:
            yield prompt, project


def find_patterns(
    prompts, words: int, min_count: int, min_words: int = 3, include_commands: bool = False
) -> list[dict]:
    groups: dict[str, dict] = defaultdict(lambda: {"count": 0, "projects": set(), "examples": []})
    for prompt, project in prompts:
        if not include_commands and prompt.lstrip().startswith("/"):
            continue
        if len(WORD_RE.findall(prompt.lower())) < min_words:
            continue
        key = pattern_key(prompt, words)
        if not key:
            continue
        group = groups[key]
        group["count"] += 1
        group["projects"].add(project)
        example = " ".join(prompt.split())[:100]
        if len(group["examples"]) < 3 and example not in group["examples"]:
            group["examples"].append(example)

    patterns = [
        {"pattern": key, "count": g["count"], "projects": len(g["projects"]), "examples": g["examples"]}
        for key, g in groups.items()
        if g["count"] >= min_count
    ]
    patterns.sort(key=lambda p: (-p["projects"], -p["count"], p["pattern"]))
    return patterns


def parse_day(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", type=Path, help="JSONL files, or folders that hold them")
    parser.add_argument("--since", type=parse_day, help="skip prompts before this day (YYYY-MM-DD)")
    parser.add_argument("--min-count", type=int, default=3, help="minimum uses to report (default 3)")
    parser.add_argument("--words", type=int, default=4, help="leading words that define a pattern (default 4)")
    parser.add_argument("--top", type=int, default=40, help="patterns to print (default 40)")
    parser.add_argument("--min-words", type=int, default=3, help="skip shorter prompts (default 3)")
    parser.add_argument("--include-commands", action="store_true", help="keep slash commands")
    args = parser.parse_args()

    missing = [str(p) for p in args.paths if not p.exists()]
    if missing:
        print(f"error: not found: {', '.join(missing)}", file=sys.stderr)
        return 1

    patterns = find_patterns(
        read_prompts(args.paths, args.since),
        args.words,
        args.min_count,
        args.min_words,
        args.include_commands,
    )
    if not patterns:
        print("No repeated prompts found")
        return 0
    for p in patterns[: args.top]:
        print(f"{p['count']:4d} uses  {p['projects']:3d} projects  {p['pattern']}")
        for example in p["examples"]:
            print(f"            - {example}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
