"""Pre- and PostToolUse hook for Bash and PowerShell: a command's stray writes are put back.

The scope guard checks Edit and Write before they happen. A shell command can write files too
(`sed -i`, `echo >>`, a code generator), and nobody can tell from the command alone which files it
will touch. So this hook compares before and after:

    uv run python harness/bash_guard.py pre    (PreToolUse: remember which files were changed)
    uv run python harness/bash_guard.py post   (PostToolUse: compare, and put back)

After the command, any file that became changed during it, and that is feature_list.json or a
product file outside the active feature's allowed paths, is restored from git (or deleted, when
the command created it). Then exit code 2 tells Claude which files were reverted.

Limits, on purpose: a file that was already changed before the command is left alone, and ignored
files (caches, the local database) are never touched.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harnesslib import (  # noqa: E402
    ROOT,
    STATE_DIR,
    active_feature,
    allowed,
    dirty_files,
    git,
    is_product,
)


def snapshot_file(call: dict) -> Path:
    name = str(call.get("tool_use_id") or call.get("session_id") or "last")
    return STATE_DIR / f"bash-{''.join(c for c in name if c.isalnum() or c in '-_')}.json"


def out_of_scope(path: str, feature: dict | None) -> bool:
    if path == "feature_list.json":
        return True
    if not feature or not is_product(path):
        return False
    return not allowed(path, feature.get("allowed_paths", []))


def put_back(path: str) -> None:
    tracked = bool(git("ls-files", "--", path).strip())
    if tracked:
        git("restore", "--source=HEAD", "--staged", "--worktree", "--", path)
    else:
        (ROOT / path).unlink(missing_ok=True)


def main() -> int:
    phase = sys.argv[1] if len(sys.argv) > 1 else ""
    call = json.load(sys.stdin)
    STATE_DIR.mkdir(exist_ok=True)
    snapshot = snapshot_file(call)

    if phase == "pre":
        snapshot.write_text(json.dumps(sorted(dirty_files())), encoding="utf-8")
        return 0
    if phase != "post" or not snapshot.exists():
        return 0

    before = set(json.loads(snapshot.read_text(encoding="utf-8")))
    snapshot.unlink(missing_ok=True)
    feature = active_feature()
    stray = sorted(p for p in dirty_files() - before if out_of_scope(p, feature))
    if not stray:
        return 0
    for path in stray:
        put_back(path)
    with (STATE_DIR / "scope-log.jsonl").open("a", encoding="utf-8") as file:
        file.write(
            json.dumps(
                {
                    "at": datetime.now().isoformat(timespec="seconds"),
                    "kind": "reverted",
                    "paths": stray,
                }
            )
            + "\n"
        )
    name = f"{feature['id']} ({feature.get('title', '')})" if feature else "the harness"
    print(
        f"REVERTED by the scope guard: the command changed files outside the allowed paths for "
        f"{name}, and they were put back: {', '.join(stray)}. Keep the change inside the allowed "
        "paths, or stop and ask the human to widen the scope.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
