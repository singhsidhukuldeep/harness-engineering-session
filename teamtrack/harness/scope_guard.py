#!/usr/bin/env python3
"""PreToolUse hook: keep file edits inside the active feature's scope.

Run from anywhere, inside the project's environment:  uv run python harness/scope_guard.py
Claude Code sends the tool call as JSON on stdin. This hook:

1. Blocks every edit of feature_list.json.
2. Blocks an edit under app/, migrations/ or tests/ unless the file matches `allowed_files` of
   the active feature in feature_list.json (also blocked when there is no readable active feature).
3. Lets every other file through.

A block is exit code 2 and a message on stderr that starts with BLOCKED and names the file and
the allowed files. Only the edit tools are covered; a shell command can still write files.
"""

import fnmatch
import json
import os
import sys
from pathlib import Path

ROOT = Path(
    os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parent.parent
).resolve()
FEATURE_LIST = "feature_list.json"
PROTECTED = ("app", "migrations", "tests")


def relative_path(raw):
    """Path of the edited file relative to the project root, or None when outside it."""
    path = Path(raw)
    if not path.is_absolute():
        path = ROOT / path
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return None


def active_feature():
    """Return (feature dict, None), or (None, reason) when no usable active feature exists."""
    try:
        data = json.loads((ROOT / FEATURE_LIST).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, f"{FEATURE_LIST} does not exist"
    except (OSError, ValueError) as exc:
        return None, f"{FEATURE_LIST} cannot be read ({exc})"
    features = data.get("features") if isinstance(data, dict) and "features" in data else [data]
    for feature in features if isinstance(features, list) else []:
        if (
            isinstance(feature, dict)
            and feature.get("passes") is False
            and isinstance(feature.get("allowed_files"), list)
        ):
            return feature, None
    return None, f"{FEATURE_LIST} has no active feature (one with passes false)"


def allowed(rel, patterns):
    for pattern in patterns:
        if pattern.endswith("/**"):
            if rel.startswith(pattern[:-2]):
                return True
        elif fnmatch.fnmatchcase(rel, pattern):
            return True
    return False


def block(message):
    print(f"BLOCKED: {message}", file=sys.stderr)
    return 2


def check(raw_path):
    rel = relative_path(raw_path)
    if rel is None:
        return 0
    feature, reason = active_feature()
    name = feature.get("feature", "the active feature") if feature else "the active feature"
    listing = ", ".join(feature["allowed_files"]) if feature else "none (no active feature)"
    if rel == FEATURE_LIST:
        return block(
            f"{rel} cannot be edited by the agent. Allowed files for {name}: {listing}"
        )
    if rel.split("/", 1)[0] not in PROTECTED:
        return 0
    if feature is None:
        return block(f"{rel}: {reason}. Allowed files: {listing}")
    if allowed(rel, feature["allowed_files"]):
        return 0
    return block(f"{rel} is not allowed for {name}. Allowed files: {listing}")


def main():
    try:
        call = json.load(sys.stdin)
        tool_input = call.get("tool_input") or {}
        raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    except (ValueError, AttributeError):
        return 0  # not a tool call we can read; never break the session
    return check(raw) if raw else 0


if __name__ == "__main__":
    sys.exit(main())
