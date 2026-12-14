#!/usr/bin/env python3
"""Check that the project is in a workable state before anyone writes code.

Run from anywhere, inside the project's environment:  uv run python harness/init.py

Checks, in order, stopping at the first failure:
  1. exactly one Alembic migration head;
  2. `alembic upgrade head` works on a fresh, empty database;
  3. the app starts (lifespan runs) and GET /health answers {"status": "ok"}.

Prints one line, "OK: ..." or "FAILED: <reason>", and exits 0 or 1. It never touches the
project's own database: everything runs against a temporary SQLite file.
"""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def one_line(text, limit=300):
    """Collapse a message to a single short line."""
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def check_one_head():
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    heads = ScriptDirectory.from_config(config).get_heads()
    if len(heads) != 1:
        found = ", ".join(heads) or "none"
        return None, f"expected exactly one migration head, found {len(heads)}: {found}"
    return heads[0], None


def check_migrations_run(db_file):
    env = {**os.environ, "TEAMTRACK_DATABASE_URL": f"sqlite:///{db_file.as_posix()}"}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if result.returncode != 0:
        tail = (result.stderr.strip() or result.stdout.strip()).splitlines()
        reason = tail[-1] if tail else "no output"
        return f"alembic upgrade head failed on an empty database: {reason}"
    return None


def check_app_starts(db_file):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.settings import TeamTrackSettings

    settings = TeamTrackSettings(
        database_url=f"sqlite:///{db_file.as_posix()}", create_schema=False, seed=False
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/health")
    if response.status_code != 200 or response.json() != {"status": "ok"}:
        return f"GET /health answered {response.status_code} {one_line(response.text, 80)}"
    return None


def run():
    sys.path.insert(0, str(ROOT))
    head, problem = check_one_head()
    if problem:
        return problem, None
    with tempfile.TemporaryDirectory(prefix="teamtrack-init-") as tmp:
        db_file = Path(tmp) / "init.db"
        problem = check_migrations_run(db_file)
        if problem:
            return problem, None
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            problem = check_app_starts(db_file)
        if problem:
            return problem, None
    return None, head


def main():
    try:
        problem, head = run()
    except Exception as exc:  # any surprise is a failed check, reported on one line
        problem, head = f"{type(exc).__name__}: {exc}", None
    if problem:
        print(f"FAILED: {one_line(problem)}")
        return 1
    print(f"OK: one migration head ({head}), migrations run on an empty database, app starts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
