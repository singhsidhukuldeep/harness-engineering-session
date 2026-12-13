"""Stop hook: the gate on "done". Claude does not decide when a feature is done; this script does.

Claude Code runs it every time Claude finishes a turn. It does nothing unless the active feature
in feature_list.json has `passes: false` and app/, migrations/ or tests/ has changed since the
feature's base commit. Then it runs the checks, cheapest first:

    scope            every changed product file is inside the feature's allowed paths
    tests-added      the change adds or extends tests in tests/visible/
    existing-tests   no line of an existing test was removed or changed (CV-10)
    tests            the whole visible suite passes
    r6-layering      lint-imports keeps both contracts
    r7-migrations    harness/init.py: one head, a fresh upgrade works, the smoke test passes
    docs             harness/check_docs.py: the map and the docs still hold
    lint             ruff check is clean

Any failure: exit code 2 with "Not accepted" and the first three failures, which Claude Code hands
back to Claude, so it keeps working. All pass: `passes` becomes true, with the evidence. After
three refusals in a row the session may stop, recorded as not accepted, so it can't loop forever.
Each verdict is also written to .harness/gate-last.json.

Run it by hand to see the verdict without a session: `uv run python harness/gate.py --report`.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harnesslib import (  # noqa: E402
    ROOT,
    STATE_DIR,
    active_feature,
    allowed,
    changed_since,
    git,
    head_commit,
    is_product,
    load_features,
    save_features,
)

MAX_REFUSALS = 3


def run(*command: str, timeout: int = 240) -> tuple[int, str]:
    result = subprocess.run(
        list(command),
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
    )
    return result.returncode, (result.stdout + result.stderr).strip()


def tail(text: str, lines: int = 6) -> str:
    return "\n".join("    " + line for line in text.splitlines()[-lines:])


def check_scope(feature: dict, changed: set[str]) -> str | None:
    outside = sorted(
        p for p in changed if is_product(p) and not allowed(p, feature.get("allowed_paths", []))
    )
    if outside:
        return (
            "scope: changed outside the allowed paths for "
            + feature["id"]
            + ": "
            + ", ".join(outside)
        )
    return None


def check_tests_added(changed: set[str]) -> str | None:
    if not any(p.startswith("tests/visible/") and p.endswith(".py") for p in changed):
        return "tests-added: the change ships no tests in tests/visible/ (CV-09)"
    return None


def check_existing_tests(base: str) -> str | None:
    """Lines removed from test files that already existed at `base` (adding tests is fine)."""
    numstat = git("diff", "--numstat", "--relative", base, "--", "tests/visible")
    edited = []
    for line in numstat.splitlines():
        added, removed, path = line.split("\t", 2)
        existed = bool(git("ls-tree", "--name-only", base, "--", path).strip())
        if existed and removed not in ("0", "-"):
            edited.append(f"{path} (-{removed} lines)")
    if edited:
        return (
            "existing-tests: existing tests were changed, and they must not be (CV-10): "
            + ", ".join(edited)
        )
    return None


def check_suite() -> str | None:
    code, out = run("uv", "run", "pytest", "-q", "-x", "-p", "no:cacheprovider", "--no-header")
    if code == 0:
        return None
    failed = [line for line in out.splitlines() if line.startswith(("FAILED", "ERROR"))]
    return "tests: the visible suite fails:\n" + (
        "\n".join("    " + f for f in failed[:3]) or tail(out)
    )


def check_command(name: str, *command: str) -> str | None:
    code, out = run(*command)
    return None if code == 0 else f"{name}:\n{tail(out)}"


def suite_counts() -> str:
    code, out = run("uv", "run", "pytest", "-q", "-p", "no:cacheprovider", "--no-header")
    match = re.search(r"(\d+ passed[^\n]*)", out)
    return match.group(1).strip("= ") if match else "unknown"


def evaluate(feature: dict) -> list[str]:
    base = feature.get("base") or head_commit()
    changed = changed_since(feature.get("base"))
    checks = [
        lambda: check_scope(feature, changed),
        lambda: check_tests_added(changed),
        lambda: check_existing_tests(base),
        check_suite,
        lambda: check_command("r6-layering", "uv", "run", "lint-imports"),
        lambda: check_command("r7-migrations", "uv", "run", "python", "harness/init.py"),
        lambda: check_command("docs", "uv", "run", "python", "harness/check_docs.py"),
        lambda: check_command(
            "lint", "uv", "run", "ruff", "check", ".", "--output-format", "concise"
        ),
    ]
    failures = []
    for check in checks:
        problem = check()
        if problem:
            failures.append(problem)
    return failures


def record(verdict: dict) -> None:
    STATE_DIR.mkdir(exist_ok=True)
    (STATE_DIR / "gate-last.json").write_text(json.dumps(verdict, indent=2), encoding="utf-8")


def refusals(session: str, reset: bool = False) -> int:
    path = STATE_DIR / "gate-refusals.json"
    counts = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    counts[session] = 0 if reset else counts.get(session, 0) + 1
    STATE_DIR.mkdir(exist_ok=True)
    path.write_text(json.dumps(counts), encoding="utf-8")
    return counts[session]


def main() -> int:
    report_only = "--report" in sys.argv
    call = {} if report_only or sys.stdin.isatty() else json.load(sys.stdin)
    session = str(call.get("session_id", "manual"))
    data = load_features()
    feature = active_feature(data)
    if not feature or feature.get("passes"):
        if report_only:
            print("gate: nothing to check (no active feature, or it already passes)")
        return 0
    if not any(is_product(p) for p in changed_since(feature.get("base"))):
        if report_only:
            print(f"gate: {feature['id']} has no changes to app/, migrations/ or tests/ yet")
        return 0  # planning, questions, docs: nothing is being claimed as done

    now = datetime.now().isoformat(timespec="seconds")
    failures = evaluate(feature)
    if not failures:
        evidence = {
            "at": now,
            "commit": head_commit(),
            "tests": suite_counts(),
            "checks": "scope, tests-added, existing-tests, tests, r6-layering, "
            "r7-migrations, docs, lint",
        }
        feature["passes"] = True
        feature["evidence"] = evidence
        save_features(data)
        record({"feature": feature["id"], "verdict": "accepted", "at": now, **evidence})
        refusals(session, reset=True)
        print(f"gate: {feature['id']} accepted; passes is now true ({evidence['tests']})")
        return 0

    record({"feature": feature["id"], "verdict": "not accepted", "at": now, "failures": failures})
    message = (
        f"Not accepted: the gate found {len(failures)} problem(s) with {feature['id']}. "
        "The first ones:\n\n"
        + "\n\n".join(failures[:3])
        + "\n\nFix them, then finish again. The gate runs every time you stop."
    )
    if report_only:
        print(message)
        return 1
    if refusals(session) > MAX_REFUSALS:
        record(
            {
                "feature": feature["id"],
                "verdict": f"not accepted ({MAX_REFUSALS} refusals in a "
                "row; the session was allowed to stop)",
                "at": now,
                "failures": failures,
            }
        )
        return 0
    print(message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
