#!/usr/bin/env python3
"""SessionStart hook: give a new session the project's state before the first prompt.

Run from anywhere, inside the project's environment:  uv run python harness/session_start.py

1. Creates progress.md and session-handoff.md, empty and with their sections labelled, if either
   is missing (an existing file is never touched).
2. Prints, as plain text for the session's context: progress.md, session-handoff.md, the last few
   commits, the path of any active plan, and the one line harness/init.py prints.

It never fails the session: any problem becomes a line of output and the exit code stays 0.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import handoff  # noqa: E402  (same folder; reuses the skeleton and the git helper)

PROGRESS = ROOT / "progress.md"
PROGRESS_SKELETON = "# Progress\n\n## Done\n\n## In progress\n\n## Next\n"
ACTIVE_PLANS = ROOT / "docs" / "exec-plans" / "active"
COMMITS = 5
INIT_TIMEOUT = 45
FILE_LIMIT = 3500  # per file; the whole output must stay under 10,000 characters


def ensure_files():
    """Create the two state files if missing; return the names created."""
    created = []
    if not PROGRESS.exists():
        PROGRESS.write_text(PROGRESS_SKELETON, encoding="utf-8")
        created.append(PROGRESS.name)
    if not handoff.HANDOFF.exists():
        handoff.HANDOFF.write_text(handoff.skeleton(), encoding="utf-8")
        created.append(handoff.HANDOFF.name)
    return created


def read(path):
    text = path.read_text(encoding="utf-8").rstrip() or "(empty)"
    if len(text) > FILE_LIMIT:
        cut = f"\n... (cut at {FILE_LIMIT} characters; read {path.name} for the rest)"
        text = text[:FILE_LIMIT].rstrip() + cut
    return text


def last_commits():
    try:
        return "\n".join(handoff.git("log", f"-{COMMITS}", "--format=%h %s")) or "(no commits)"
    except Exception as exc:
        return f"(git unavailable: {exc})"


def active_plans():
    plans = sorted(ACTIVE_PLANS.glob("*.md")) if ACTIVE_PLANS.is_dir() else []
    plans = [p for p in plans if p.name.lower() != "readme.md"]
    if not plans:
        return "none (docs/exec-plans/active/ holds no plan)"
    return "\n".join(p.relative_to(ROOT).as_posix() for p in plans)


def init_line():
    try:
        result = subprocess.run(
            [sys.executable, str(HERE / "init.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=INIT_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return f"FAILED: init.py did not finish within {INIT_TIMEOUT} seconds"
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    if lines:
        return lines[-1]
    detail = (result.stderr.strip().splitlines() or ["no output"])[-1]
    return f"FAILED: init.py printed nothing ({detail})"


def section(title, body):
    return f"--- {title} ---\n{body}\n"


def main():
    if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to a legacy code page
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        created = ensure_files()
        parts = ["=== TeamTrack session start: project state, read before you begin ===\n"]
        if created:
            parts.append(f"(created empty: {', '.join(created)})\n")
        parts += [
            section("progress.md", read(PROGRESS)),
            section("session-handoff.md", read(handoff.HANDOFF)),
            section(f"last {COMMITS} commits", last_commits()),
            section("active plan", active_plans()),
            section("harness/init.py", init_line()),
        ]
        print("\n".join(parts))
    except Exception as exc:  # a hook must never block a session from starting
        print(f"session_start.py could not run: {type(exc).__name__}: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
