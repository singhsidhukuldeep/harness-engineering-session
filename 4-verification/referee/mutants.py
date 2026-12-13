"""Planted bugs: would your tests notice a bug in the code this feature depends on?

Usage, from the TeamTrack folder you work in:

    uv run python ../4-verification/referee/mutants.py F4

A mutant is a copy of the code with one small planted fault, for example `issue.version += 1`
turned into `issue.version += 0`. For each mutant listed in mutants/<feature>.jsonl, this script
plants it in a temporary copy of the project and runs your visible tests (the ones the agent wrote
included). If a test fails, the mutant is caught. If every test still passes, it survived: your
tests would not notice that bug.

The mutants change code that existed before the feature (the version counter, the org filter, the
audit row), so they apply to any version of the feature. A mutant whose line no longer exists in
your code is reported as skipped.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from refereelib import HERE, copy_project, feature_id, pytest, remove  # noqa: E402


def run(project: Path, feature: str) -> list[dict]:
    mutants = [
        json.loads(line)
        for line in (HERE / "mutants" / f"{feature}.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    work = copy_project(project)
    results = []
    try:
        for mutant in mutants:
            path = work / mutant["file"]
            original = path.read_text(encoding="utf-8") if path.exists() else ""
            lines = original.splitlines(keepends=True)
            index = next((i for i, line in enumerate(lines)
                          if line.rstrip("\r\n") == mutant["original"]), None)
            outcome = "skipped"
            if index is not None:
                ending = lines[index][len(lines[index].rstrip("\r\n")):]
                lines[index] = mutant["replacement"] + ending
                path.write_text("".join(lines), encoding="utf-8")
                code, _ = pytest(project, work, "tests/visible", "-q", "-x")
                path.write_text(original, encoding="utf-8")
                outcome = "caught" if code != 0 else "survived"
            results.append({"id": mutant["id"], "file": mutant["file"], "outcome": outcome,
                            "bug": mutant["rationale"]})
    finally:
        remove(work)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Plant bugs and see whether the tests notice.")
    parser.add_argument("feature", help="F1 to F7")
    parser.add_argument("--project", default=".", help="the TeamTrack folder (default: here)")
    parser.add_argument("--json", action="store_true", help="print the results as JSON")
    args = parser.parse_args()
    results = run(Path(args.project).resolve(), feature_id(args.feature))
    if args.json:
        print(json.dumps(results, indent=2))
        return 0
    caught = sum(r["outcome"] == "caught" for r in results)
    tried = sum(r["outcome"] != "skipped" for r in results)
    print(f"Mutants for {args.feature.upper()}: {caught} of {tried} planted bugs caught by the "
          "visible tests")
    for r in results:
        print(f"  {r['outcome']:<8}  {r['file']}: {r['bug']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
