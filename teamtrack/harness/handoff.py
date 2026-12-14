#!/usr/bin/env python3
"""Rewrite the machine summary in session-handoff.md, and nothing else.

Run from anywhere:  uv run python harness/handoff.py [--quiet]   (standard library only: quick)
--quiet prints nothing; the hooks use it, because a hook's output can end up in the context.

The machine summary sits between two marker comments. It holds the time, the last five commits,
the files that are changed but not committed, and the migration heads, all read from git and from
migrations/versions. Everything outside the markers (the agent's notes) is left byte for byte as it
was. If session-handoff.md is missing it is created with both sections, labelled.
"""

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HANDOFF = ROOT / "session-handoff.md"
START = "<!-- machine-summary:start (written by harness/handoff.py; do not edit) -->"
END = "<!-- machine-summary:end -->"

MACHINE_HEADING = "## Machine summary"
NOTES_HEADING = "## Agent notes"
NOTES_HINT = "Written by the agent (the /handoff skill), never by a script."
NOTES_SECTIONS = ("What I was doing", "What's left", "What to watch out for")
NOT_WRITTEN = "(not written yet; run harness/handoff.py)"

REVISION = re.compile(r"""^revision\s*(?::[^=]+)?=\s*["']([^"']+)["']""", re.M)
DOWN_REVISION = re.compile(r"^down_revision\s*(?::[^=]+)?=\s*(.+)$", re.M)


def git(*args):
    result = subprocess.run(
        ["git", "-C", str(ROOT), *args], capture_output=True, text=True, timeout=30
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git {args[0]} failed")
    return result.stdout.splitlines()


def migration_heads():
    """Heads read straight from the revision files: revisions that no other revision follows."""
    revisions, parents = set(), set()
    for path in sorted((ROOT / "migrations" / "versions").glob("*.py")):
        text = path.read_text(encoding="utf-8")
        found = REVISION.search(text)
        if not found:
            continue
        revisions.add(found.group(1))
        down = DOWN_REVISION.search(text)
        if down:
            parents.update(re.findall(r"""["']([^"']+)["']""", down.group(1)))
    return sorted(revisions - parents)


def machine_summary():
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    try:
        commits = git("log", "-5", "--format=%h %s")
        changed = git("status", "--short", "--", ".")
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        commits, changed = [f"(git unavailable: {exc})"], []
    heads = migration_heads()
    lines = [f"Updated: {now}", "", "Last five commits:"]
    lines += [f"- {c}" for c in commits] or ["- (none)"]
    lines += ["", "Changed but not committed (git status --short):"]
    lines += [f"- `{c[:2]}` {c[3:]}" for c in changed] or ["- (nothing)"]
    lines += ["", f"Migration heads ({len(heads)}):"]
    lines += [f"- {h}" for h in heads] or ["- (none)"]
    return "\n".join(lines)


def block(summary=None):
    return f"{START}\n{summary if summary is not None else machine_summary()}\n{END}"


def new_file(summary=None):
    """A labelled session-handoff.md. `summary` replaces the live machine summary (for an empty
    skeleton); the notes sections are always created empty."""
    notes = "".join(f"### {title}\n\n" for title in NOTES_SECTIONS)
    return (
        "# Session handoff\n\n"
        f"{MACHINE_HEADING}\n\n"
        "Rewritten by `uv run python harness/handoff.py`. Do not edit between the markers.\n\n"
        f"{block(summary)}\n\n"
        f"{NOTES_HEADING}\n\n"
        f"{NOTES_HINT}\n\n"
        f"{notes}"
    )


def skeleton():
    return new_file(NOT_WRITTEN)


def main(argv=None):
    quiet = "--quiet" in (sys.argv[1:] if argv is None else argv)

    def say(message):
        if not quiet:
            print(message)

    if not HANDOFF.exists():
        HANDOFF.write_text(new_file(), encoding="utf-8")
        say(f"created {HANDOFF.name}")
        return 0
    text = HANDOFF.read_text(encoding="utf-8")
    start, end = text.find(START), text.find(END)
    if start != -1 and end > start:
        updated = text[:start] + block() + text[end + len(END):]
        action = "updated"
    else:  # markers lost: add the section at the end and leave everything else alone
        updated = text.rstrip("\n") + f"\n\n{MACHINE_HEADING}\n\n{block()}\n"
        action = "markers were missing; appended a machine summary to"
    if updated != text:
        HANDOFF.write_text(updated, encoding="utf-8")
    say(f"{action} {HANDOFF.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
