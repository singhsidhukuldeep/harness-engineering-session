"""The referee: hidden tests the agent never sees decide whether a feature works.

Usage, from the TeamTrack folder you work in:

    uv run python ../4-verification/referee/referee.py F4
    uv run python ../4-verification/referee/referee.py F4 --project ../teamtrack-final --json

It copies the project (your uncommitted work included) to a temporary folder, adds the hidden
tests for the feature there, and runs them. The agent's own folder never holds the hidden tests,
and nothing in it changes. The verdict is PASS only when every hidden test passes.

Hidden tests check the ticket's behaviour and the house rules on the new endpoints, including
combinations the visible tests rarely cover (for example a stale version on an issue of another
org). Some need an earlier feature: f2 and f4 assume F1 is built, f5 assumes F4.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from refereelib import HERE, copy_project, counts, feature_id, pytest, remove  # noqa: E402


def judge(project: Path, feature: str) -> dict:
    hidden = HERE / "hidden"
    work = copy_project(project)
    try:
        target = work / "tests" / "hidden"
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(hidden / "conftest.py", target / "conftest.py")
        shutil.copy2(hidden / "hidden_support.py", target / "hidden_support.py")
        shutil.copytree(hidden / feature, target / feature)
        code, output = pytest(project, work, f"tests/hidden/{feature}", "-q", "-rfE")
    finally:
        remove(work)
    found = counts(output)
    failed = re.findall(r"^(?:FAILED|ERROR) (tests/hidden/\S+)", output, re.M)
    total = found["passed"] + found["failed"] + found["error"]
    return {
        "feature": feature.upper(),
        "hidden_total": total,
        "hidden_passed": found["passed"],
        "hidden_failed": found["failed"] + found["error"],
        "failed_tests": failed,
        "verdict": "PASS" if code == 0 and total > 0 else "FAIL",
        "output_tail": "\n".join(output.strip().splitlines()[-15:]) if code and not total else "",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the hidden tests for one feature.")
    parser.add_argument("feature", help="F1 to F7")
    parser.add_argument("--project", default=".", help="the TeamTrack folder (default: here)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()
    result = judge(Path(args.project).resolve(), feature_id(args.feature))
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    print(f"Referee: {result['feature']}, hidden tests the agent never saw")
    print(f"  {result['hidden_total']} hidden tests: {result['hidden_passed']} passed, "
          f"{result['hidden_failed']} failed")
    for name in result["failed_tests"][:10]:
        print(f"  FAILED {name}")
    if result["output_tail"]:
        print("  The hidden tests could not run:\n" + result["output_tail"])
    print(f"Verdict: {result['verdict']}  (PASS needs every hidden test to pass)")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
