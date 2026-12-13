"""init: can this project be worked on right now? Run it before writing any code.

Usage, from the project folder:

    uv run python harness/init.py

The articles call this file init.sh. It is Python here so that it runs the same on Windows and
macOS. Three checks, cheapest first, and it stops at the first failure:

1. Exactly one Alembic migration head (house rule 7). Two heads mean two sessions each wrote a
   migration: stop and fix that before anything else.
2. `alembic upgrade head` works on a fresh, empty database (a temporary file, never your own).
3. A smoke test: the app starts with the demo data, GET /health answers, and the Acme admin sees
   only Acme's projects.

Prints `init: OK ...` (exit 0) or `init: FAILED ...` (exit 1).
"""

from __future__ import annotations

import os
import sys
import tempfile
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harnesslib import ROOT, migration_heads  # noqa: E402


def check_heads() -> str:
    heads = migration_heads()
    if len(heads) != 1:
        raise RuntimeError(
            f"{len(heads)} migration heads ({', '.join(heads) or 'none'}); there must be "
            "exactly one. Two sessions probably each added a migration: keep one, edit it, "
            "delete the other."
        )
    return heads[0]


def check_fresh_upgrade(tmp: Path) -> None:
    from alembic import command
    from alembic.config import Config

    os.environ["TEAMTRACK_DATABASE_URL"] = f"sqlite:///{(tmp / 'init.db').as_posix()}"
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    command.upgrade(config, "head")


def check_smoke(tmp: Path) -> None:
    sys.path.insert(0, str(ROOT))
    warnings.simplefilter("ignore")  # third-party deprecation noise would clutter hook output
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.seed import ACME
    from app.settings import TeamTrackSettings

    settings = TeamTrackSettings(
        database_url=f"sqlite:///{(tmp / 'smoke.db').as_posix()}", create_schema=True, seed=True
    )
    with TestClient(create_app(settings)) as client:
        health = client.get("/health")
        if health.status_code != 200:
            raise RuntimeError(f"GET /health answered {health.status_code}")
        projects = client.get("/projects", headers={"Authorization": f"Bearer tt-{ACME.admin}"})
        if projects.status_code != 200:
            raise RuntimeError(f"GET /projects as the Acme admin answered {projects.status_code}")
        ids = {p["id"] for p in projects.json()["items"]}
        if not ids <= set(ACME.projects):
            raise RuntimeError(f"the Acme admin sees projects that are not Acme's: {sorted(ids)}")


def main() -> int:
    try:
        head = check_heads()
        with tempfile.TemporaryDirectory() as tmp:
            check_fresh_upgrade(Path(tmp))
            check_smoke(Path(tmp))
    except Exception as error:  # report any failure as one line: this runs inside hooks
        print(f"init: FAILED: {error}")
        return 1
    print(
        f"init: OK: one migration head ({head}); a fresh `alembic upgrade head` works; "
        "smoke test passed (GET /health, GET /projects as the Acme admin)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
