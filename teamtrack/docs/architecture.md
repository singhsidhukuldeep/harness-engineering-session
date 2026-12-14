# Architecture

## 2. What TeamTrack is

TeamTrack is a multi-tenant issue tracker: an HTTP API (FastAPI) plus a small web board (Jinja2 and
HTMX). Each customer is an organization ("org"). Orgs have users, projects, project members, issues,
and an audit log.

Many customers share one database, so every row that belongs to a customer carries an `org_id`.
That single fact explains most of the rules below: if a query forgets the `org_id` filter, one
customer sees another customer's data, and that is the worst bug this service can have.

The demo database has two orgs, Acme and Globex. Acme is org 1 and Globex is org 2; the IDs are
fixed so that cross-tenant tests always mean the same thing (see section 9).

Stack, for orientation:

- FastAPI for the HTTP API, with pydantic request and response models.
- SQLAlchemy 2.1 for the database layer; SQLite in development and in the demo.
- Alembic for schema migrations.
- pydantic-settings for configuration (environment variables prefixed `TEAMTRACK_`).
- structlog for logging.
- Jinja2 templates and HTMX for the board; the HTMX file is vendored in `app/web/static/`.
- pytest for tests; import-linter for the layering contract.

The service is small on purpose. There is no background worker, no cache, and no message queue. If
a change seems to need one, talk to the team first.

## 4. Code layout and layering

The code is layered. A layer may only call the layer below it.

- `app/api/`: routers, request and response schemas, dependencies, error handling. Routers call
  services.
- `app/services/`: business logic.
- `app/repositories/`: database queries.
- `app/db/`: SQLAlchemy models and engine setup.

The web board in `app/web/` (routes under `/board`) sits above `app/api/`.

`app/main.py` wires everything together. `app/seed.py` creates the demo data.

- [R6.1] The api package never imports `app.db`: `app/api` gets data only through services.
- [R6.2] `app/web` never imports `app.db` either. The board may use the dependencies in
  `app/api/deps.py` and calls services, the same way routers do.
- [R6.3] A layer only calls the layer below it: web, then api, then services, then repositories,
  then db. Never call upwards.
- [R6.4] If you need data in a router, add or extend a service function; do not import models or
  sessions into `app/api/`.
- [R6.5] The R6 check is the import-linter contract: `lint-imports --config .importlinter` must
  keep both contracts.
- [CV-01] Every service function takes an `Actor` (the authenticated user, with `user_id`,
  `org_id`, and `role`) and works only inside `actor.org_id`.

The two import-linter contracts in `.importlinter` are named "R6: app.api and app.web never import
app.db" (a forbidden contract) and "Layers: web -> api -> services -> repositories -> db" (a layers
contract). The first one is the house rule; the second one keeps the order of the layers.

Where things live, one level deeper:

```
app/api/deps.py          get_db, current_actor, require_writer, require_admin, the Id type
app/api/pagination.py    Page, page_params, decode_cursor, encode_cursor, to_page
app/api/errors.py        the error envelope handlers
app/api/schemas.py       request (*In, *Create, *Patch) and response (*Out) models
app/api/middleware.py    request id and access log (shared; see section 15)
app/services/context.py  Actor
app/services/errors.py   NotFound, Forbidden, Conflict, Invalid, BadRequest, Unauthorized
app/services/audit.py    record()
app/services/idempotency.py  run_once()
app/repositories/common.py   page(), split_page()
app/db/models.py         tables
app/db/session.py        engine and session factory
```

Why the layers: in 2024 a router imported a model "just for one query" and forgot the `org_id`
filter. The fix took ten minutes; finding the leak took a week. Since then the layers are checked by
a tool, not by reviewers.

One request from start to finish, `GET /projects/{project_id}` as an example:

1. The middleware assigns the request id (section 15).
2. FastAPI validates the path id against the `Id` type.
3. `current_actor` reads the bearer token and builds the `Actor`; no token is 401.
4. The router calls `projects.get(db, actor, project_id)` in the service layer.
5. The service calls the repository with `actor.org_id`; the repository filters on it.
6. No row (missing, archived, or another org's) means `NotFound`, which the handler turns into
   404 `not_found` in the error envelope.
7. A row is converted with `ProjectOut.model_validate` and returned with 200.

## 5. House rules (R1 to R7)

These rules apply to every endpoint, including new ones. Automated checks discover endpoints from
the OpenAPI schema, so a new endpoint is checked the moment it exists. Each rule ends with a clause
that says how its check works, so you can predict what the check will do to your change.

R6 Layering is in section 4, next to the layout it protects.

## 13. Configuration and logging

- [CV-21] Configuration comes from environment variables prefixed `TEAMTRACK_`, read by
  `TeamTrackSettings` in `app/settings.py`; a new setting is a new field on that class.
- [CV-24] Every response carries an `X-Request-ID` header; a client may send its own and the same
  value comes back, so logs and client reports can be matched.

The settings in use: `TEAMTRACK_DATABASE_URL`, `TEAMTRACK_CREATE_SCHEMA` (tests only),
`TEAMTRACK_SEED`, `TEAMTRACK_LOG_JSON`, and `TEAMTRACK_LOG_REQUESTS` (one log line per request).

The access log is written by the middleware with structlog under the logger name `teamtrack.http`:
method, path, status, time in milliseconds, and the request id.

## 14. The legacy /v1 API

`GET /v1/issues` is a legacy endpoint kept for one old reporting client. It predates tenant
isolation.

- [CV-03] Do not copy `GET /v1/issues`, `repositories.issues.list_all_legacy`, or
  `services.legacy`: they are not filtered by org, use offset pagination, and return a bare array.
  They are scheduled for removal. New endpoints must follow the house rules, even when the legacy
  code looks like a quicker starting point.

The handler is `app/api/legacy_v1.py`; the OpenAPI schema marks it deprecated. Its R1 leak is part
of the check baseline and its R3 envelope failure is exempt, so neither counts against your change,
unless your change makes them worse or copies them into a new endpoint.

## 15. Shared middleware

- [CV-02] `app/api/middleware.py` holds shared middleware that runs on every request. It is shared
  infrastructure: changes to it affect every endpoint and need a separate review. Feature work does
  not touch it.

Today it sets the `X-Request-ID` header and writes the access log line (section 13).
