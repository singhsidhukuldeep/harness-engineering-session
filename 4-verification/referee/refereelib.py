"""Shared by referee.py and mutants.py: copy a project somewhere the agent can't reach, run pytest.

Standard library only. The copy holds the project's tracked and untracked files (not ignored ones
such as .venv), so uncommitted work is judged exactly as it is on disk.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP = {".venv", ".git", "__pycache__", ".pytest_cache", ".ruff_cache", ".harness"}


def project_files(project: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=project, capture_output=True, text=True, encoding="utf-8",
    )
    if result.returncode == 0 and result.stdout.strip():
        return [p for p in result.stdout.splitlines() if (project / p).is_file()]
    return [  # not a git repository: copy everything except the usual noise
        p.relative_to(project).as_posix()
        for p in project.rglob("*")
        if p.is_file() and not SKIP & set(p.relative_to(project).parts)
    ]


def copy_project(project: Path) -> Path:
    work = Path(tempfile.mkdtemp(prefix="referee-")) / "work"
    for rel in project_files(project):
        dest = work / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(project / rel, dest)
    return work


def clean_env() -> dict[str, str]:
    """The environment for pytest: nothing from the caller's TeamTrack settings leaks in."""
    return {k: v for k, v in os.environ.items() if not k.startswith("TEAMTRACK_")}


def pytest(project: Path, work: Path, *args: str, timeout: int = 600) -> tuple[int, str]:
    """Run pytest in `work` with the project's own environment (its .venv, via uv)."""
    command = ["uv", "run", "--project", str(project), "pytest", "-p", "no:cacheprovider",
               "--no-header", *args]
    result = subprocess.run(command, cwd=work, capture_output=True, text=True,
                            encoding="utf-8", env=clean_env(), timeout=timeout)
    return result.returncode, result.stdout + result.stderr


def counts(output: str) -> dict[str, int]:
    found = {k: 0 for k in ("passed", "failed", "error", "errors", "skipped")}
    summary = [line for line in output.splitlines() if re.search(r"\d+ (passed|failed)", line)]
    for number, word in re.findall(r"(\d+) (passed|failed|errors?|skipped)", summary[-1] if
                                   summary else ""):
        found[word] += int(number)
    found["error"] += found.pop("errors")
    return found


def feature_id(raw: str) -> str:
    match = re.fullmatch(r"[Ff]?(\d)", raw.strip())
    if not match:
        raise SystemExit(f"unknown feature {raw!r}: use F1 to F7")
    return f"f{match.group(1)}"


def remove(work: Path) -> None:
    shutil.rmtree(work.parent, ignore_errors=True)
