#!/usr/bin/python3
"""Stop the Docker stacks of the treehouse worktrees that a Claude session used.

Claude Code runs this as a SessionEnd hook. A worktree's Compose stack otherwise
keeps running, and holding memory, long after the session that started it is
gone. The containers and volumes are kept, so the next `docker compose up` or
`run` in the worktree starts the stack again.

A worktree is left alone when a one-off command, such as a test run, is still
running in it, or when another session that was active recently also used it.

Try it without stopping anything:
    echo '{"transcript_path": "<file>.jsonl"}' | stop-slot-stack.py --dry-run
"""

import json
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

DOCKER = shutil.which("docker") or "/usr/local/bin/docker"
TREEHOUSE_DIR = Path.home() / ".treehouse"
PROJECTS_DIR = Path.home() / ".claude" / "projects"
LOG_FILE = Path.home() / ".claude" / "logs" / "stop-slot-stack.log"
RECENT_SECONDS = 30 * 60

# The conversation carries on after these, so the stack is still wanted.
CONTINUING_REASONS = {"clear", "resume"}

# Treehouse lays worktrees out as ~/.treehouse/<pool>/<slot>/<repo>.
WORKTREE = re.compile(r"\.treehouse/([\w.-]+/\d+/[\w.-]+)")
# Only commands that can start containers count: a script of the checkout, make,
# or Compose itself. A session that merely reads a file in a worktree must not
# stop the stack of the session that works there.
STARTS_CONTAINERS = re.compile(
    r"(?:^|[;&|(\n]|\w=\S*\s|\btime\s|\bbash\s|\bsh\s)\s*\./[\w./-]+\.sh\b"
    r"|(?:^|[;&|(\n])\s*make\s+[\w-]"
    r"|docker compose\b[^|;&\n]*\s(?:up|run|start|restart|exec)(?=\s|$)"
)


def worktrees_used(transcript: Path) -> set[str]:
    """Return the worktrees in which the session may have started containers."""
    worktrees = set()
    with transcript.open(errors="replace") as lines:
        for line in lines:
            if ".treehouse/" not in line or '"tool_use"' not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            content = (entry.get("message") or {}).get("content")
            for block in content if isinstance(content, list) else []:
                if block.get("type") != "tool_use" or block.get("name") != "Bash":
                    continue
                command = block["input"].get("command", "")
                if STARTS_CONTAINERS.search(command):
                    text = f"{command}\n{entry.get('cwd') or ''}"
                    worktrees.update(WORKTREE.findall(text))
    return worktrees


def session_transcripts(transcript: Path) -> set[Path]:
    """Return the session's transcript and those of its subagents."""
    subagents = transcript.with_suffix("") / "subagents"
    return {transcript, *subagents.rglob("*.jsonl")}


def worktrees_used_by_other_sessions(own: set[Path]) -> set[str]:
    """Return the worktrees used by any other session that was active recently."""
    cutoff = time.time() - RECENT_SECONDS
    worktrees = set()
    for transcript in PROJECTS_DIR.rglob("*.jsonl"):
        if transcript not in own and transcript.stat().st_mtime > cutoff:
            worktrees |= worktrees_used(transcript)
    return worktrees


def docker(*args: str) -> list[str]:
    result = subprocess.run(
        [DOCKER, *args], capture_output=True, text=True, timeout=120, check=True
    )
    return result.stdout.split()


def stop_worktree(worktree: str, dry_run: bool) -> str:
    """Stop the worktree's containers, unless a one-off command still runs."""
    path = TREEHOUSE_DIR / worktree
    in_worktree = f"label=com.docker.compose.project.working_dir={path}"
    one_off = "label=com.docker.compose.oneoff=True"
    running = docker("ps", "-q", "--filter", in_worktree)
    if not running:
        return "nothing running"
    if docker("ps", "-q", "--filter", in_worktree, "--filter", one_off):
        return "skipped, a one-off command is still running"
    if dry_run:
        return f"would stop {len(running)} containers"
    docker("stop", *running)
    return f"stopped {len(running)} containers"


def log(message: str) -> None:
    print(message)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a") as log_file:
        log_file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}\n")


def main(payload: dict, dry_run: bool) -> None:
    transcript = Path(payload.get("transcript_path") or "")
    if payload.get("reason") in CONTINUING_REASONS or not transcript.is_file():
        return
    own = session_transcripts(transcript)
    worktrees = set().union(*(worktrees_used(path) for path in own))
    if not worktrees:
        return
    shared = worktrees_used_by_other_sessions(own)
    for worktree in sorted(worktrees):
        if worktree in shared:
            outcome = "skipped, another recent session uses it"
        else:
            try:
                outcome = stop_worktree(worktree, dry_run)
            except (OSError, subprocess.SubprocessError) as error:
                outcome = f"failed: {error}"
        log(f"session {transcript.stem[:8]} {worktree}: {outcome}")


if __name__ == "__main__":
    if "--dry-run" in sys.argv or "--now" in sys.argv:
        main(json.load(sys.stdin), dry_run="--dry-run" in sys.argv)
    else:
        # Claude Code gives SessionEnd hooks very little time, so the work goes
        # to a detached process that outlives the session.
        worker = subprocess.Popen(
            [sys.executable, __file__, "--now"],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        worker.stdin.write(sys.stdin.buffer.read())
        worker.stdin.close()
