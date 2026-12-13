"""handoff: the harness writes the facts of a session, whatever the agent did.

Usage, from the project folder:

    uv run python harness/handoff.py [--event NAME]

It rewrites only the "Machine summary" section of session-handoff.md, from git and the project:
the time, the active feature, recent commits, uncommitted files, the migration heads and the last
gate result. The "Notes from the agent" section belongs to the agent and is never touched. It also
appends one line to the Session log at the bottom of progress.md.

Hooks run it at SessionEnd and PreCompact (event names `session-end`, `compact`); the /handoff
skill runs it at the end of a wrap-up (`handoff`). It must stay fast: SessionEnd hooks get about
1.5 seconds, so it reads files and asks git, and never runs tests.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harnesslib import ROOT, STATE_DIR, active_feature, dirty_files, git, migration_heads  # noqa: E402

HANDOFF = ROOT / "session-handoff.md"
PROGRESS = ROOT / "progress.md"
MACHINE = "## Machine summary"
NOTES = "## Notes from the agent"

TEMPLATE = f"""# Session handoff

Two owners, one file. The harness rewrites the machine summary from git at every stop. The agent
writes its notes during wrap-up (`/handoff`). Neither one edits the other's section. The next
session reads this file first.

{MACHINE} (written by harness/handoff.py: do not edit)

{NOTES}

- Doing: nothing yet.
- Left: nothing yet.
- Watch out: nothing yet.
"""


def machine_summary(event: str) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    feature = active_feature()
    commits = git("log", "--oneline", "-5", "--", ".").strip().splitlines()
    dirty = sorted(dirty_files())
    heads = migration_heads()
    gate = STATE_DIR / "gate-last.json"
    gate_line = "not run yet"
    if gate.exists():
        result = json.loads(gate.read_text(encoding="utf-8"))
        gate_line = f"{result.get('verdict')} for {result.get('feature')} at {result.get('at')}"

    lines = [f"- Written: {now} ({event})"]
    if feature:
        lines.append(
            f"- Active feature: {feature['id']} ({feature.get('title', '')}), "
            f"passes: {str(feature.get('passes', False)).lower()}"
        )
    else:
        lines.append("- Active feature: none")
    lines.append("- Last commits:" + (" none" if not commits else ""))
    lines += [f"  - {c}" for c in commits]
    lines.append(f"- Uncommitted files: {len(dirty)}" + (":" if dirty else ""))
    lines += [f"  - {p}" for p in dirty[:15]]
    if len(dirty) > 15:
        lines.append(f"  - ... and {len(dirty) - 15} more")
    head_note = "one head" if len(heads) == 1 else f"{len(heads)} HEADS: fix before any code"
    lines.append(f"- Migration heads: {', '.join(heads) or 'none'} ({head_note})")
    lines.append(f"- Last gate: {gate_line}")
    return "\n".join(lines)


def write_handoff(event: str) -> None:
    text = HANDOFF.read_text(encoding="utf-8") if HANDOFF.exists() else TEMPLATE
    if MACHINE not in text or NOTES not in text:
        text = TEMPLATE + "\n" + text  # keep whatever was there, below a fresh skeleton
    before, rest = text.split(MACHINE, 1)
    heading_rest, after_notes = rest.split(NOTES, 1)
    heading = MACHINE + heading_rest.splitlines()[0]  # keep the "(written by ...)" note
    text = f"{before}{heading}\n\n{machine_summary(event)}\n\n{NOTES}{after_notes}"
    HANDOFF.write_text(text, encoding="utf-8")


def append_session_log(event: str) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    head = git("log", "-1", "--format=%h %s", "--", ".").strip() or "no commits"
    line = f"- {now} · {event} · last commit: {head} · uncommitted files: {len(dirty_files())}"
    text = PROGRESS.read_text(encoding="utf-8") if PROGRESS.exists() else "# Progress\n"
    if "## Session log" not in text:
        text = text.rstrip("\n") + "\n\n## Session log\n\nThe harness appends one line per stop.\n"
    PROGRESS.write_text(text.rstrip("\n") + "\n" + line + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--event", default="handoff", help="why it ran: handoff, session-end, ...")
    args = parser.parse_args()
    try:
        write_handoff(args.event)
        append_session_log(args.event)
    except Exception as error:  # never break the session because the handoff failed
        print(f"handoff: FAILED: {error}", file=sys.stderr)
        return 1
    print(f"handoff: machine summary written to session-handoff.md ({args.event})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
