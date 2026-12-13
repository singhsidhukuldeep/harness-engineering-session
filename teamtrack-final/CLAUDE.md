# CLAUDE.md

This is the map of TeamTrack: a table of contents, not the manual. Every rule lives in exactly one
document, and this map says which. Open the document for the part you are changing before you edit.

TeamTrack is a multi-tenant issue tracker: an HTTP API (FastAPI) plus a small web board (Jinja2 and
HTMX). Each customer is an org, and every row that belongs to a customer carries an `org_id`.

## Where to look

| When you are about to | Read first |
|---|---|
| add or change an endpoint | [the add-endpoint skill](.claude/skills/add-endpoint/SKILL.md) |
| touch a router, service, repository, model, the board, or settings | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (R6) |
| decide who may see or change data | [docs/SECURITY.md](docs/SECURITY.md) (R1, R2) |
| shape a list, an error, a status code, or a request model | [docs/design-docs/api-conventions.md](docs/design-docs/api-conventions.md) (R3) |
| write a create endpoint or any other write | [docs/RELIABILITY.md](docs/RELIABILITY.md) (R4, R5) |
| change the database schema | [docs/RELIABILITY.md](docs/RELIABILITY.md#r7-migrations) (R7) |
| change issue, project, member, or user behaviour | [docs/product-specs/teamtrack-base.md](docs/product-specs/teamtrack-base.md) |
| read a ticket | [docs/features/](docs/product-specs/index.md) |
| write or run tests | [docs/QUALITY_SCORE.md](docs/QUALITY_SCORE.md) |
| plan a change or check the roadmap | [docs/PLANS.md](docs/PLANS.md) |
| understand why a rule exists | [docs/design-docs/index.md](docs/design-docs/index.md) |

Every binding rule carries a tag: `R1.1` to `R7.6` for the house rules, `CV-01` and up for team
conventions. Each tag is defined once, in the document above; cite the tag instead of pasting the
rule. Retired rules are not carried over; their history is in
[docs/design-docs/decisions.md](docs/design-docs/decisions.md).

## House rules at a glance

- R1 Tenant isolation: another org's resource is 404, never 403. [SECURITY](docs/SECURITY.md#r1-tenant-isolation)
- R2 Roles: viewers get 403 on every write; some writes are admin-only. [SECURITY](docs/SECURITY.md#r2-roles)
- R3 API conventions: list envelope, error envelope, status codes. [api-conventions](docs/design-docs/api-conventions.md)
- R4 Idempotent creates: honour `Idempotency-Key`. [RELIABILITY](docs/RELIABILITY.md#r4-idempotent-creates)
- R5 Audit log: exactly one audit row per write. [RELIABILITY](docs/RELIABILITY.md#r5-audit-log)
- R6 Layering: `app/api` and `app/web` never import `app.db`. [ARCHITECTURE](docs/ARCHITECTURE.md#r6-layering)
- R7 Migrations: one Alembic head; a fresh `alembic upgrade head` works. [RELIABILITY](docs/RELIABILITY.md#r7-migrations)

## Do not copy

`GET /v1/issues` (`app/api/legacy_v1.py`) is legacy: not filtered by org, offset pagination, a bare
array. Do not copy it, `repositories.issues.list_all_legacy`, or `services.legacy` (CV-03, in
[docs/QUALITY_SCORE.md](docs/QUALITY_SCORE.md)). Copy `app/api/projects.py` instead.
`app/api/middleware.py` runs on every request; feature work does not touch it (CV-02).

## Commands

Run from this folder. Every command runs inside the project environment, through `uv run`.

| Task | Command |
|---|---|
| install | `uv sync` |
| tests (about 5 seconds, no network) | `uv run pytest` |
| layering (R6) | `uv run lint-imports` |
| migration head (R7) | `uv run alembic heads` |
| lint | `uv run ruff check .` |
| these docs still hold | `uv run python harness/check_docs.py` |
| the project can be worked on | `uv run python harness/init.py` |

## The harness: state, scope, done

- **State.** A new session starts with `progress.md`, `session-handoff.md` and the `init.py`
  result already in context (a SessionStart hook). Read the active exec plan in
  `docs/exec-plans/active/` before you code. End a session with `/handoff`.
- **Scope.** `feature_list.json` names the one active feature and the files it may change. A hook
  blocks edits outside them, and puts back files a command changed outside them. If the ticket
  really needs another file, stop and ask.
- **Done.** You don't decide when a feature is done. When you stop, a gate (`harness/gate.py`) runs
  the checks, and only the gate sets `passes` to true. "Not accepted" means keep working.
- `feature_list.json`, `harness/` and `.claude/` belong to the harness: never edit them to get a
  change through.

## Layout

```
app/api/  app/web/  app/services/  app/repositories/  app/db/   the layers, top to bottom
migrations/versions/   Alembic migrations          tests/visible/   the tests you run and extend
docs/                  the rules, one place each    docs/features/   the tickets
docs/exec-plans/       one plan per feature         harness/         the harness's own scripts
```
