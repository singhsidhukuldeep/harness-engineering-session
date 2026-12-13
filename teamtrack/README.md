# TeamTrack

A small multi-tenant issue tracker: an HTTP API (FastAPI) and a web board (Jinja2 and HTMX). Each
customer is an **org**. The demo data has two orgs, **Acme** and **Globex**, sharing one database.
Every row that belongs to a customer carries an `org_id`, and keeping the two orgs apart is the
service's most important rule.

This is the codebase you work in during the course. You don't write Python by hand: you ask Claude
Code to change it, and you check what it did. The team's rules are in [`CLAUDE.md`](CLAUDE.md). It
holds everything the team knows, in one 900-line file. Chapter 1 starts there.

## Run it

Ask Claude Code, in a VS Code window open on this folder. It runs the command for you.

| Ask Claude Code | It runs |
|---|---|
| *Install everything.* | `uv sync`: Python 3.12 and every library |
| *Run the tests.* | `uv run pytest` (no network, about 5 seconds) |
| *Check the layering.* | `uv run lint-imports` (house rule 6) |
| *How many migration heads are there?* | `uv run alembic heads` (house rule 7) |
| *Start the app with the demo data, and tell me where the board is.* | `uv run alembic upgrade head`, then `uv run uvicorn app.main:create_app --factory --reload` with `TEAMTRACK_SEED=true` |

With the API running, open http://127.0.0.1:8000/board and pick a demo user. http://127.0.0.1:8000/docs
lists every endpoint.

## What's here

```
app/api/            routers, request and response schemas, dependencies, error handling
app/web/            the web board under /board
app/services/       business logic; every function takes an Actor (who is asking)
app/repositories/   database queries; every customer query takes org_id
app/db/             SQLAlchemy models and engine setup
migrations/         Alembic migrations (one head, always)
tests/visible/      the tests you run and extend
docs/features/      the tickets: F1 to F7
CLAUDE.md           the team's manual (900 lines; chapter 1 turns it into a map)
.claude/            Claude Code settings for this project: what runs without asking
```

## The tickets

| Ticket | What | Where in the course |
|---|---|---|
| [F1](docs/features/f1.md) | Org-wide issue search, `GET /issues` | Chapter 1 |
| [F2](docs/features/f2.md) | Comments on issues, with a database migration | Chapter 2 (over two sessions) |
| [F4](docs/features/f4.md) | Version checks on issue edits: stop lost updates | Chapters 3 and 4 |
| [F5](docs/features/f5.md) | Bulk close | Chapter 5 (the A/B) |
| [F3](docs/features/f3.md), [F6](docs/features/f6.md), [F7](docs/features/f7.md) | Safe retries, watchers, labels | Homework |
