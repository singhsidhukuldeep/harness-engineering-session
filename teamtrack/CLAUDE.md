# CLAUDE.md: TeamTrack

This file is a map. The rules and their text live in `docs/`; read the document for the area you change.

## Where to look

- Tenant isolation and roles (R1, R2): [docs/security.md](docs/security.md)
- API conventions, endpoint inventory, validation (R3): [docs/api-conventions.md](docs/api-conventions.md)
- Idempotent creates, audit log, migrations (R4, R5, R7): [docs/reliability.md](docs/reliability.md)
- Layering, config, middleware, the legacy API (R6): [docs/architecture.md](docs/architecture.md)
- Tests and the review checklist: [docs/testing.md](docs/testing.md)
- Issues, projects, members, users, tables, seed data, the board: [docs/product-behaviour.md](docs/product-behaviour.md)
- Roadmap: [docs/plans.md](docs/plans.md)
- Team notes, incidents, questions we keep getting: [docs/history.md](docs/history.md)
- Adding an endpoint: the `add-endpoint` skill in `.claude/skills/add-endpoint/`

## House rules

- R1 Tenant isolation: no org may see or change another org's data. [R1](docs/security.md#r1-tenant-isolation)
- R2 Roles: viewers can read but never write. [R2](docs/security.md#r2-roles)
- R3 API conventions: lists return `items` and `next_cursor`, errors return `error.code` and `error.message`. [R3](docs/api-conventions.md#r3-api-conventions)
- R4 Idempotent creates: create endpoints accept an `Idempotency-Key` header. [R4](docs/reliability.md#r4-idempotent-creates)
- R5 Audit log: every write adds exactly one row to the audit log. [R5](docs/reliability.md#r5-audit-log)
- R6 Layering: a layer only calls the layer below it. [R6](docs/architecture.md#4-code-layout-and-layering)
- R7 Migrations: every schema change gets an Alembic migration, and there is exactly one migration head. [R7](docs/reliability.md#r7-migrations)

## Never copy

- `GET /v1/issues` and `app/api/legacy_v1.py`
- `repositories.issues.list_all_legacy`
- `services.legacy`

## Commands

All commands run from the TeamTrack folder unless a line says otherwise. Every command runs inside
the project's environment: put `uv run` in front of it (for example `uv run alembic heads`).

- Install dependencies with `uv sync`.
- Create the database: `alembic upgrade head`.
- Start the API: `uvicorn app.main:create_app --factory --reload`.
- Run the tests: `python -m pytest tests/visible -q`.
- Check the layering: `lint-imports --config .importlinter`.
- Check the migration head: `alembic heads`.
