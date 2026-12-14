#!/usr/bin/env python3
"""Stop hook: the feature gate. The agent does not decide when a feature is done; this does.

Run from anywhere, inside the project's environment:  uv run python harness/gate.py
Claude Code runs it every time the agent finishes an answer (JSON on stdin, which is not needed).

It does nothing (exit 0) unless the active feature in feature_list.json has "passes": false AND
its code (app/, migrations/, tests/) differs from `starting_commit`, counting uncommitted and
untracked files. Then it runs every check and reports all failures at once:

  1. scope:  every changed file in app/, migrations/ or tests/ is on the feature's allowed_files;
  2. tests:  at least one new test file with at least one test, and no existing test file changed,
             deleted or renamed (the old tests are the safety net, new tests go in new files);
  3. pytest, lint-imports, harness/init.py, harness/check_docs.py and ruff all pass.

On any failure it prints "GATE FAILED" with the reasons on stderr and exits 2, which stops the agent
from finishing and hands it the reasons. When all pass it prints "GATE PASSED" and exits 0. It never
edits feature_list.json: marking the feature as passed stays a human decision.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import scope_guard  # noqa: E402  (same folder; reuses the allowed-files matching)

FEATURE_LIST = ROOT / "feature_list.json"
CODE_DIRS = scope_guard.PROTECTED
COMMAND_TIMEOUT = 240
TAIL_LINES = 12

CHECKS = [
    ("tests", ["uv", "run", "python", "-m", "pytest", "tests/visible", "-q"]),
    ("layering", ["uv", "run", "lint-imports", "--config", ".importlinter"]),
    ("init", ["uv", "run", "python", "harness/init.py"]),
    ("docs", ["python3", "harness/check_docs.py"]),
    ("linter", ["uv", "run", "ruff", "check", "."]),
]


def run(cmd, timeout=COMMAND_TIMEOUT):
    """(exit code, combined output) of a command run in the project root."""
    try:
        done = subprocess.run(
            cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout, check=False
        )
    except subprocess.TimeoutExpired:
        return 1, f"timed out after {timeout}s"
    except OSError as exc:
        return 1, f"could not run {cmd[0]}: {exc}"
    return done.returncode, (done.stdout + done.stderr).strip()


def tail(text):
    lines = [line for line in text.splitlines() if line.strip()]
    return "\n".join("    " + line for line in lines[-TAIL_LINES:])


def active_feature():
    try:
        data = json.loads(FEATURE_LIST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    features = data.get("features") if isinstance(data, dict) and "features" in data else [data]
    for feature in features if isinstance(features, list) else []:
        if isinstance(feature, dict) and feature.get("passes") is False:
            return feature
    return None


def changes_since(commit):
    """{path: status letter} against the commit, including uncommitted and untracked files.

    Status is A (added or untracked), M, or D; a rename counts as a delete plus an add.
    """
    # --relative: the git repository may be a parent folder; paths must be relative to the project
    code, out = run(["git", "diff", "--name-status", "--no-renames", "--relative", commit])
    if code != 0:
        raise RuntimeError(f"git diff against {commit} failed: {out}")
    changed = {}
    for line in out.splitlines():
        status, _, path = line.partition("\t")
        changed[path] = status[:1]
    code, out = run(["git", "ls-files", "--others", "--exclude-standard"])
    if code != 0:
        raise RuntimeError(f"git ls-files failed: {out}")
    for path in out.splitlines():
        changed.setdefault(path, "A")
    return changed


def in_code(path):
    return path.split("/", 1)[0] in CODE_DIRS


def check_scope(code_changes, allowed_files):
    bad = sorted(p for p in code_changes if not scope_guard.allowed(p, allowed_files))
    if not bad:
        return []
    listing = ", ".join(allowed_files)
    return [f"scope: changed but not on the allowed list: {', '.join(bad)}. Allowed: {listing}"]


def check_tests(code_changes):
    problems = []
    touched = sorted(p for p, s in code_changes.items() if p.startswith("tests/") and s != "A")
    if touched:
        problems.append(f"tests: existing test files were changed or removed: {', '.join(touched)}")
    new_files = sorted(
        p
        for p, s in code_changes.items()
        if s == "A" and re.fullmatch(r"tests/.*test_[^/]*\.py", p)
    )
    count = 0
    for path in new_files:
        try:
            text = (ROOT / path).read_text(encoding="utf-8")
        except OSError:
            continue
        count += len(re.findall(r"^\s*(?:async\s+)?def test_\w+", text, re.MULTILINE))
    if count == 0:
        problems.append("tests: no new tests were added (need a new test_*.py file with tests)")
    return problems


def main():
    feature = active_feature()
    if feature is None:
        return 0  # no active feature, or no readable feature_list.json: nothing to gate
    name = feature.get("feature", "the active feature")
    start = feature.get("starting_commit")
    if not start or not isinstance(feature.get("allowed_files"), list):
        print(f"GATE FAILED: {name}: feature_list.json needs starting_commit and allowed_files",
              file=sys.stderr)
        return 2
    try:
        changed = changes_since(start)
    except RuntimeError as exc:
        print(f"GATE FAILED: {name}: {exc}", file=sys.stderr)
        return 2
    code_changes = {p: s for p, s in changed.items() if in_code(p)}
    if not code_changes:
        return 0  # no code changed since the starting commit: work has not started

    problems = check_scope(code_changes, feature["allowed_files"])
    problems += check_tests(code_changes)
    for label, cmd in CHECKS:
        code, out = run(cmd)
        if code != 0:
            problems.append(f"{label}: `{' '.join(cmd)}` failed (exit {code})\n{tail(out)}")

    if problems:
        print(f"GATE FAILED for {name}: {len(problems)} problem(s). The feature is not done.",
              file=sys.stderr)
        for problem in problems:
            print(f"- {problem}", file=sys.stderr)
        return 2
    print(f"GATE PASSED for {name}: scope, new tests, tests, layering, init, docs and linter OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
