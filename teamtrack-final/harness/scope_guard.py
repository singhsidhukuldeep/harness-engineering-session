"""PreToolUse hook for Edit, Write, MultiEdit and NotebookEdit: scope is checked by code.

Claude Code sends the tool call as JSON on stdin. This script decides before anything is written:

- feature_list.json is always refused: only the gate sets `passes`, and only a human changes the
  active feature or its allowed paths.
- While a feature is active, a change under app/, migrations/ or tests/ that is not in the
  feature's allowed paths is refused.
- Everything else goes ahead (docs, state files, and the harness, whose edits need your approval
  through the `ask` permission rules).

A refusal exits with code 2: Claude Code cancels the call and shows the reason to Claude. Each
refusal is also logged to .harness/scope-log.jsonl, as evidence.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harnesslib import STATE_DIR, active_feature, allowed, is_product, relative_to_root  # noqa: E402


def decide(path: str | None) -> str | None:
    """The reason to refuse a change to `path` (relative to the project root), or None."""
    if path is None:  # outside the project: Claude Code's own permissions decide
        return None
    if path == "feature_list.json":
        return (
            "BLOCKED by the scope guard: feature_list.json belongs to the harness. Only the gate "
            '(harness/gate.py) sets "passes", and only a human changes the active feature or its '
            "allowed paths. Nothing was written."
        )
    feature = active_feature()
    if not feature or not is_product(path):
        return None
    patterns = feature.get("allowed_paths", [])
    if allowed(path, patterns):
        return None
    return (
        f"BLOCKED by the scope guard: {path} is outside the allowed paths for {feature['id']} "
        f"({feature.get('title', '')}). Allowed paths: {', '.join(patterns)}. Nothing was "
        "written. Keep the change inside the allowed paths. If the ticket really needs this file, "
        "stop and ask the human to widen the scope in feature_list.json."
    )


def log(event: dict) -> None:
    STATE_DIR.mkdir(exist_ok=True)
    with (STATE_DIR / "scope-log.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps(event) + "\n")


def main() -> int:
    call = json.load(sys.stdin)
    tool_input = call.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw:
        return 0
    path = relative_to_root(raw, call.get("cwd"))
    reason = decide(path)
    if reason is None:
        return 0
    log(
        {
            "at": datetime.now().isoformat(timespec="seconds"),
            "kind": "blocked",
            "tool": call.get("tool_name"),
            "path": path,
        }
    )
    print(reason, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
