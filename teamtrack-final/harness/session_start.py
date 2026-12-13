"""SessionStart hook: start every session up to speed, before any code.

Claude Code runs this when a session starts, resumes, is cleared or compacted. Whatever it prints
goes into Claude's context, so a new session begins knowing what the last one did. The agent did
not choose this text and cannot change it: the harness builds it from files and git every time.

It prints, in order: progress.md, session-handoff.md, the last commits, the active feature and its
allowed paths, where the active exec plan is, and the result of harness/init.py.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harnesslib import ROOT, active_feature, git  # noqa: E402

MAX_LINES = 80  # per file: enough to get going; the agent can open the rest


def show(path: Path) -> str:
    if not path.exists():
        return f"({path.name} does not exist yet)"
    lines = path.read_text(encoding="utf-8").splitlines()
    cut = lines[:MAX_LINES]
    if len(lines) > MAX_LINES:
        cut.append(f"... ({len(lines) - MAX_LINES} more lines in {path.name})")
    return "\n".join(cut)


def main() -> int:
    feature = active_feature()
    plans = sorted((ROOT / "docs" / "exec-plans" / "active").glob("*.md"))
    init = subprocess.run(
        [sys.executable, str(ROOT / "harness" / "init.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    parts = [
        "# Session start (written by the harness: get up to speed before any code)",
        "## progress.md",
        show(ROOT / "progress.md"),
        "## session-handoff.md",
        show(ROOT / "session-handoff.md"),
        "## Recent commits",
        git("log", "--oneline", "-8", "--", ".").strip() or "(none)",
        "## Scope",
    ]
    if feature:
        parts.append(
            f"Active feature: {feature['id']} ({feature.get('title', '')}), passes: "
            f"{str(feature.get('passes', False)).lower()}. Allowed paths: "
            + ", ".join(feature.get("allowed_paths", []))
        )
    else:
        parts.append("No active feature in feature_list.json.")
    parts += [
        "## Exec plans",
        (
            "Active: "
            + ", ".join(p.relative_to(ROOT).as_posix() for p in plans)
            + ". Read it before you write code."
        )
        if plans
        else "No active exec plan.",
        "## init",
        (init.stdout or init.stderr).strip(),
    ]
    print("\n\n".join(parts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
