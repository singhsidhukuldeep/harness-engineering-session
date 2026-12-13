"""Helpers shared by the harness scripts: the project root, git, the feature list, and globs.

Standard library only, so every hook starts fast. Paths are POSIX-style and relative to the project
root (the folder that holds this harness/ folder), on Windows too.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
FEATURE_LIST = ROOT / "feature_list.json"
STATE_DIR = ROOT / ".harness"  # scratch files written by hooks; git-ignored

# Product code: the only paths a feature's allowed list governs.
PRODUCT_PREFIXES = ("app/", "migrations/", "tests/")


def git(*args: str) -> str:
    """Run git in the project root and return stdout ('' when git fails)."""
    result = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"
    )
    return result.stdout if result.returncode == 0 else ""


def head_commit() -> str:
    return git("rev-parse", "HEAD").strip()


def dirty_files() -> set[str]:
    """Changed and untracked files (not ignored ones), relative to the project root."""
    changed = git("diff", "--name-only", "--relative", "HEAD").splitlines()
    untracked = git("ls-files", "--others", "--exclude-standard").splitlines()
    return {p.strip() for p in changed + untracked if p.strip()}


def changed_since(base: str | None) -> set[str]:
    """Files that differ from `base` (committed or not), plus untracked files."""
    files = dirty_files()
    if base:
        files |= {p for p in git("diff", "--name-only", "--relative", base).splitlines() if p}
    return files


def is_product(path: str) -> bool:
    return path.startswith(PRODUCT_PREFIXES)


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    """`**` spans folders, `*` stays inside one folder: `app/web/**` matches app/web/a/b.html."""
    out = ""
    i = 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r"\Z")


def allowed(path: str, patterns: list[str]) -> bool:
    return any(glob_to_regex(p).match(path) for p in patterns)


def load_features() -> dict[str, Any]:
    if not FEATURE_LIST.exists():
        return {"active": None, "features": []}
    return json.loads(FEATURE_LIST.read_text(encoding="utf-8"))


def save_features(data: dict[str, Any]) -> None:
    FEATURE_LIST.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def active_feature(data: dict[str, Any] | None = None) -> dict[str, Any] | None:
    data = data if data is not None else load_features()
    wanted = data.get("active")
    return next((f for f in data.get("features", []) if f.get("id") == wanted), None)


def relative_to_root(file_path: str, cwd: str | None = None) -> str | None:
    """A tool's file path, relative to the project root; None when it is outside the project."""
    path = Path(file_path)
    if not path.is_absolute():
        path = Path(cwd or ROOT) / path
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return None


_REVISION = re.compile(r"^revision\s*(?::\s*str\s*)?=\s*['\"]([^'\"]+)['\"]", re.M)
_DOWN = re.compile(r"^down_revision\s*(?::[^=]+)?=(.*)$", re.M)
_QUOTED = re.compile(r"['\"]([^'\"]+)['\"]")


def migration_heads() -> list[str]:
    """Alembic heads, read straight from migrations/versions/ (fast: no import of alembic).

    A head is a revision that no other revision names as its down_revision. A merge migration
    names several (a tuple), so it closes every head it merges.
    """
    revisions: dict[str, list[str]] = {}
    for file in sorted((ROOT / "migrations" / "versions").glob("*.py")):
        text = file.read_text(encoding="utf-8")
        rev, down = _REVISION.search(text), _DOWN.search(text)
        if rev:
            revisions[rev.group(1)] = _QUOTED.findall(down.group(1)) if down else []
    parents = {d for downs in revisions.values() for d in downs}
    return sorted(r for r in revisions if r not in parents)
