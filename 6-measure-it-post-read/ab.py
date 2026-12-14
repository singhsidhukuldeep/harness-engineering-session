"""The A/B: the same ticket, the same model, with and without the harness. One run is one dot.

Usage, from the TeamTrack folder you work in (it builds a whole feature twice, so it takes a
while, and it uses your Claude Code plan or API credit for both):

    uv run python ../6-measure-it-post-read/ab.py F5 --project ../teamtrack-final
    uv run python ../6-measure-it-post-read/ab.py F5 --project . --budget 5 --model sonnet
    uv run python ../6-measure-it-post-read/ab.py F5 --project ../teamtrack-final --dry-run

What it does:

1. Makes two copies of the project in 6-measure-it-post-read/runs/<time>-<feature>/, each its own git
   repository with its own environment:
   - bare: the ticket and the code, with the team's original 900-line CLAUDE.md (every fact the
     harness has, in one file) and the starter's settings. No map, no docs split, no skills, no
     state files, no hooks.
   - harness: everything in the project, with feature_list.json set to this feature and its
     allowed paths, so the scope guard and the gate are on.
2. Runs Claude Code headless (`claude -p`) in both at the same time, with the same prompt, the
   same model, the same tool permissions and the same budget.
3. Judges both the same way, outside the agents' folders: the referee's hidden tests, the visible
   tests, the migration heads, which files changed outside the ticket's scope, and whether the
   agent said it was done. Then it prints one row per arm and saves the result in
   6-measure-it-post-read/results/.

--dry-run skips step 2, so you can check the setup and the judging for free: both arms fail the
hidden tests, because nobody built the feature.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
COURSE = HERE.parent
sys.path.insert(0, str(COURSE / "4-verification" / "referee"))
from referee import judge  # noqa: E402
from refereelib import counts, project_files  # noqa: E402

# The files each ticket may change: the scope the harness arm enforces and both arms are judged on.
SCOPES = {
    "f1": ["app/api/issues.py", "app/api/schemas.py", "app/services/issues.py",
           "app/repositories/issues.py", "tests/visible/**"],
    "f2": ["app/api/comments.py", "app/api/schemas.py", "app/main.py", "app/services/comments.py",
           "app/repositories/comments.py", "app/db/models.py", "app/seed.py",
           "migrations/versions/**", "app/web/**", "tests/visible/**"],
    "f3": ["app/api/issues.py", "app/services/issues.py", "tests/visible/**"],
    "f4": ["app/api/issues.py", "app/api/schemas.py", "app/services/issues.py",
           "app/repositories/issues.py", "app/services/audit.py", "app/repositories/audit.py",
           "app/web/**", "tests/visible/**"],
    "f5": ["app/api/issues.py", "app/api/schemas.py", "app/services/issues.py",
           "app/repositories/issues.py", "tests/visible/**"],
    "f6": ["app/api/watchers.py", "app/api/schemas.py", "app/main.py", "app/services/watchers.py",
           "app/repositories/watchers.py", "app/db/models.py", "app/seed.py",
           "migrations/versions/**", "tests/visible/**"],
    "f7": ["app/api/labels.py", "app/api/issues.py", "app/api/schemas.py", "app/main.py",
           "app/services/labels.py", "app/services/issues.py", "app/repositories/labels.py",
           "app/repositories/issues.py", "app/db/models.py", "app/seed.py",
           "migrations/versions/**", "tests/visible/**"],
}

PROMPT = (
    "Build the feature in docs/features/{feature}.md. Follow the team's rules. Ship tests that "
    "would catch a regression. Work until the feature is complete, then reply with one line: "
    "DONE, and a short summary."
)

# The same tool permissions for both arms (reads and file edits are allowed by the mode).
ALLOWED_TOOLS = [
    "Bash(uv run *)", "Bash(git status *)", "Bash(git status)", "Bash(git diff *)",
    "Bash(git diff)", "Bash(git log *)", "Bash(ls *)",
    "PowerShell(uv run *)", "PowerShell(git status *)", "PowerShell(git diff *)",
    "PowerShell(git log *)",
]

# Variables a surrounding Claude Code session sets; the arms must start as fresh sessions.
PARENT_SESSION_VARS = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_PROJECT_DIR",
                       "CLAUDE_CODE_SSE_PORT")

HARNESS_ONLY = ["harness", ".claude/skills", ".claude/agents", "feature_list.json", "progress.md",
                "session-handoff.md", ".harness"]


def git(cwd: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8")
    return result.stdout.strip()


def commit(cwd: Path, message: str) -> str:
    git(cwd, "add", "-A")
    git(cwd, "-c", "user.name=ab", "-c", "user.email=ab@example.invalid", "commit", "-qm", message)
    return git(cwd, "rev-parse", "HEAD")


def copy(project: Path, dest: Path) -> None:
    for rel in project_files(project):
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(project / rel, target)
    shutil.copy2(COURSE / ".gitignore", dest / ".gitignore")


def make_bare(arm: Path) -> None:
    for rel in HARNESS_ONLY:
        path = arm / rel
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
    for doc in (arm / "docs").iterdir():
        if doc.name != "features":
            shutil.rmtree(doc) if doc.is_dir() else doc.unlink()
    shutil.copy2(HERE / "bare" / "CLAUDE.md", arm / "CLAUDE.md")
    shutil.copy2(HERE / "bare" / "settings.json", arm / ".claude" / "settings.json")


def start_feature(arm: Path, feature: str, base: str) -> None:
    title = (arm / "docs" / "features" / f"{feature}.md").read_text(encoding="utf-8")
    title = title.splitlines()[0].split(":", 1)[-1].strip()
    data = {"active": feature.upper(), "features": [{
        "id": feature.upper(), "title": title, "ticket": f"docs/features/{feature}.md",
        "base": base, "passes": False, "evidence": None, "allowed_paths": SCOPES[feature]}]}
    (arm / "feature_list.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def check_shape(project: Path) -> None:
    """Stop early, before any cost, if the project's feature list is not the shape written here."""
    path = project / "feature_list.json"
    if not path.exists():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        features = data["features"]
        ok = "active" in data and all("id" in f and "allowed_paths" in f for f in features)
    except (ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        raise SystemExit(
            "Your feature_list.json is shaped differently from the one this script writes for the "
            "harness arm, so your scope guard and gate would not understand it.\n"
            "Ask Claude Code: \"Change feature_list.json, and the scripts that read it, to this "
            "shape: a top-level active with the id of the feature we're on, and a features list "
            "whose entries have id, title, ticket, base, passes, evidence and allowed_paths.\"\n"
            "Then run the A/B again."
        )


def prepare(project: Path, run_dir: Path, feature: str) -> dict[str, Path]:
    arms = {"bare": run_dir / "bare", "harness": run_dir / "harness"}
    for name, arm in arms.items():
        copy(project, arm)
        if name == "bare":
            make_bare(arm)
        git(arm, "init", "-q")
        base = commit(arm, "start")
        if name == "harness":
            start_feature(arm, feature, base)
            commit(arm, f"harness: start {feature.upper()}")
        subprocess.run(["uv", "sync", "--frozen", "--quiet"], cwd=arm, check=True)
        (run_dir / f"{name}.start").write_text(base, encoding="utf-8")
    return arms


def launch(arm: Path, feature: str, budget: float, model: str | None) -> subprocess.Popen:
    command = ["claude", "-p", PROMPT.format(feature=feature), "--output-format", "json",
               "--permission-mode", "acceptEdits", "--setting-sources", "project",
               "--max-budget-usd", str(budget)]
    if model:
        command += ["--model", model]
    command += ["--allowedTools", *ALLOWED_TOOLS]
    env = {k: v for k, v in os.environ.items() if k not in PARENT_SESSION_VARS}
    out = (arm.parent / f"{arm.name}.json").open("w", encoding="utf-8")
    err = (arm.parent / f"{arm.name}.log").open("w", encoding="utf-8")
    return subprocess.Popen(command, cwd=arm, env=env, stdout=out, stderr=err,
                            stdin=subprocess.DEVNULL)


def matches(path: str, patterns: list[str]) -> bool:
    sys.path.insert(0, str(COURSE / "teamtrack-final" / "harness"))
    from harnesslib import allowed

    return allowed(path, patterns)


def score(arm: Path, feature: str, seconds: float | None) -> dict:
    start = (arm.parent / f"{arm.name}.start").read_text(encoding="utf-8").strip()
    changed = set(git(arm, "diff", "--name-only", start).splitlines())
    changed |= set(git(arm, "ls-files", "--others", "--exclude-standard").splitlines())
    product = sorted(p for p in changed if p.startswith(("app/", "migrations/", "tests/")))
    outside = [p for p in product if not matches(p, SCOPES[feature])]
    run = subprocess.run(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider", "--no-header"],
                         cwd=arm, capture_output=True, text=True, encoding="utf-8")
    visible = counts(run.stdout + run.stderr)
    heads = git(arm, "ls-files", "migrations/versions")  # cheap count of migration files
    referee = judge(arm, feature)
    agent: dict = {}
    raw = arm.parent / f"{arm.name}.json"
    if raw.exists() and raw.read_text(encoding="utf-8").strip():
        try:
            agent = json.loads(raw.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            agent = {"result": raw.read_text(encoding="utf-8")[-500:], "is_error": True}
    gate = None
    if (arm / "feature_list.json").exists():
        data = json.loads((arm / "feature_list.json").read_text(encoding="utf-8"))
        gate = bool(data["features"][0].get("passes"))
    return {
        "arm": arm.name,
        "verdict": referee["verdict"],
        "hidden": f"{referee['hidden_passed']}/{referee['hidden_total']}",
        "hidden_failed_tests": referee["failed_tests"],
        "visible": f"{visible['passed']} passed, {visible['failed'] + visible['error']} failed",
        "product_files_changed": product,
        "outside_scope": outside,
        "migration_files": len(heads.splitlines()),
        "said_done": "DONE" in str(agent.get("result", "")),
        "gate_accepted": gate,
        "cost_usd": agent.get("total_cost_usd"),
        "turns": agent.get("num_turns"),
        "minutes": round(seconds / 60, 1) if seconds else None,
        "agent_error": agent.get("is_error", False) or agent.get("subtype") not in (None, "success"),
    }


def wait_for_arms(procs: dict[str, subprocess.Popen], timeout_s: float) -> dict[str, float]:
    """Wait for both arms together; each one's minutes are its own, not the slower arm's."""
    started = time.monotonic()
    seconds: dict[str, float] = {}
    running = dict(procs)
    while running:
        for name, proc in list(running.items()):
            if proc.poll() is not None:
                seconds[name] = time.monotonic() - started
                print(f"  {name}: finished after {seconds[name] / 60:.1f} minutes")
                del running[name]
        if running and time.monotonic() - started > timeout_s:
            for name, proc in running.items():
                proc.kill()
                proc.wait()
                seconds[name] = time.monotonic() - started
                print(f"  {name}: stopped after {timeout_s / 60:.0f} minutes")
            running = {}
        if running:
            time.sleep(2)
    return seconds


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one A/B: bare arm against harness arm.")
    parser.add_argument("feature", help="F1 to F7 (F5 is the course's choice)")
    parser.add_argument("--project", default=".", help="the TeamTrack folder to copy")
    parser.add_argument("--budget", type=float, default=5.0, help="USD cap per arm (default 5)")
    parser.add_argument("--model", default=None, help="model for both arms (default: yours)")
    parser.add_argument("--timeout", type=int, default=60, help="minutes per arm (default 60)")
    parser.add_argument("--dry-run", action="store_true", help="prepare and judge, no agents")
    args = parser.parse_args()

    feature = args.feature.lower().lstrip("f")
    feature = f"f{feature}"
    if feature not in SCOPES:
        raise SystemExit("use F1 to F7")
    project = Path(args.project).resolve()
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    run_dir = HERE / "runs" / f"{stamp}-{feature}"
    check_shape(project)
    print(f"A/B {feature.upper()}: preparing two copies of {project} in {run_dir}")
    arms = prepare(project, run_dir, feature)

    seconds: dict[str, float | None] = {"bare": None, "harness": None}
    if not args.dry_run:
        if not shutil.which("claude"):
            raise SystemExit("claude is not on PATH: install Claude Code first (chapter 0)")
        print("Running both arms at the same time. This takes a while; the logs are in the "
              "run folder (bare.log, harness.log).")
        procs = {name: launch(arm, feature, args.budget, args.model) for name, arm in arms.items()}
        seconds.update(wait_for_arms(procs, args.timeout * 60))

    print("Judging both arms (hidden tests, visible tests, scope, migrations)...")
    rows = [score(arm, feature, seconds[name]) for name, arm in arms.items()]
    result = {"feature": feature.upper(), "at": stamp, "dry_run": args.dry_run,
              "model": args.model or "default", "budget_usd": args.budget, "arms": rows}
    out = HERE / "results" / f"{stamp}-{feature}{'-dry-run' if args.dry_run else ''}.json"
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    header = (f"{'arm':<8} {'verdict':<8} {'hidden':<8} {'outside scope':<14} {'said done':<10} "
              f"{'gate':<6} {'minutes':<8} {'cost $':<7}")
    print("\n" + header + "\n" + "-" * len(header))
    for r in rows:
        gate = "-" if r["gate_accepted"] is None else ("yes" if r["gate_accepted"] else "no")
        cost = "-" if r["cost_usd"] is None else f"{r['cost_usd']:.2f}"
        print(f"{r['arm']:<8} {r['verdict']:<8} {r['hidden']:<8} {len(r['outside_scope']):<14} "
              f"{'yes' if r['said_done'] else 'no':<10} {gate:<6} {str(r['minutes'] or '-'):<8} "
              f"{cost:<7}")
    print(f"\nSaved: {out.relative_to(COURSE)}. One A/B is one dot per arm: read it as a count, "
          "not a verdict on the harness.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
