# Product behaviour

## 3. Running TeamTrack

The application is built by the factory in `app/main.py`; uvicorn calls `create_app` because of
`--factory`. The database URL comes from `TEAMTRACK_DATABASE_URL` and defaults to
`sqlite:///./teamtrack.db`. Alembic reads the same setting (see `migrations/env.py`), so
`alembic upgrade head` and the API always talk to the same file.

To load the demo data into an empty database, set `TEAMTRACK_SEED=true` before you start the API.
Seeding does nothing when the database already has orgs.

Demo login: `POST /auth/login` with `{"email": "admin@acme.test"}` returns a token. Send it as
`Authorization: Bearer <token>`. Demo users exist for each role in each org (`admin@`, `member@`,
`viewer@` at `acme.test` and `globex.test`).

A quick smoke test after starting the API:

1. `GET /health` answers `{"status": "ok"}`; it needs no token.
2. Log in as `admin@acme.test` and call `GET /me`; you get the Acme admin.
3. Call `GET /projects`; you get Acme's two projects in the list envelope.
4. Open `/board` in a browser and pick a demo user on the login page.

If `alembic upgrade head` fails with "table already exists", the database was probably created by
the test setting `TEAMTRACK_CREATE_SCHEMA`; delete the file and run the upgrade again.

First day on the team, in order:

1. Run the service and the smoke test above.
2. Read section 5 (house rules) completely, then section 11 (testing).
3. Read `app/api/projects.py` from top to bottom: it shows a list, an idempotent create, a read, an
   update, and an archive, each with the right role dependency.
4. Read `tests/visible/test_tenant_isolation.py`: it shows how an R1 test looks.
5. Pick a small ticket and follow "Adding an endpoint, step by step" in section 16.

## 6. Issues, projects, members, and users

### Issues

Issues have `status` (`open`, `in_progress`, `done`), `priority` (`low`, `medium`, `high`), an
optional assignee from the same org, and a `version` number.

- [CV-04] Allowed status changes: open to in_progress; in_progress to open or done; done to open.
  Anything else is 422 `invalid_transition`.
- [CV-05] Every change to an issue increases its `version` by one.
- [CV-06] Deleting an issue is a soft delete: it sets `deleted_at`, and deleted issues behave as if
  they do not exist (404 on read, hidden from lists).

Status changes go through `POST /issues/{issue_id}/transition`, not through `PATCH`. `PATCH` changes
the title, the description, and the priority. Assigning goes through
`POST /issues/{issue_id}/assign` with `{"assignee_id": ...}`; `null` removes the assignee.

New issues start as `open` with priority `medium` unless the request says otherwise, and record the
creator in `created_by`.

### Projects

- [CV-07] Projects are archived, not deleted. Archived projects behave as if they do not exist.
- [CV-18] Project keys are 2 to 10 uppercase letters and are unique within an org; reusing a key in
  the same org is 409 `conflict`.

`DELETE /projects/{project_id}` archives the project (it sets `archived_at`) and returns 204. The
creator of a project becomes a member of it automatically.

### Members

Project members link a user to a project. Listing members is open to every role in the org; adding
and removing members is admin-only (R2.2). A user from another org cannot be added (CV-25).

### Users

- [CV-17] Emails are stored in lowercase and are unique across all orgs; creating a user with an
  email that already exists is 409 `conflict`.

Every role can list and read users in its own org. Creating and updating users is admin-only. A
user's org never changes.

## 7. Tables

Every tenant-owned row carries `org_id`. The tables, from `app/db/models.py`:

| Table | Columns worth knowing | Notes |
|---|---|---|
| `orgs` | `id`, `name`, `slug` | `slug` is unique (`acme`, `globex`) |
| `users` | `id`, `org_id`, `email`, `name`, `role` | `email` is unique across orgs |
| `projects` | `id`, `org_id`, `name`, `key`, `archived_at` | unique (`org_id`, `key`) |
| `project_members` | `project_id`, `user_id`, `added_at` | composite primary key |
| `issues` | `id`, `org_id`, `project_id`, `title`, `status`, `priority`, `assignee_id`, `version`, `deleted_at` | soft delete |
| `audit_log` | `id`, `org_id`, `actor_id`, `action`, `entity`, `entity_id`, `at` | append-only |
| `idempotency_keys` | `org_id`, `key`, `endpoint`, `request_hash`, `status_code`, `response_json` | unique (`org_id`, `key`, `endpoint`) |

`project_members` has no `org_id` column; its rows are reached through a project, and the project
lookup is scoped to the org. Keep it that way: never query `project_members` without first loading
the project through the service.

Timestamps are timezone-aware UTC (`utcnow` in `app/db/base.py`).

## 9. Seed data

`app/seed.py` creates the demo data with stable IDs, so cross-tenant tests are reproducible. The IDs
are exposed as `ACME` and `GLOBEX` (`SeedOrg` records) and through the test fixtures `acme` and
`globex`.

| | Acme | Globex |
|---|---|---|
| org id | 1 | 2 |
| slug | `acme` | `globex` |
| admin, member, viewer user ids | 1, 2, 3 | 4, 5, 6 |
| project ids | 1 (Website, `WEB`), 2 (Mobile, `MOB`) | 3 (Billing, `BIL`), 4 (Platform, `PLT`) |
| issue ids | 1 to 20 | 21 to 40 |

Each project has ten issues with the same ten titles ("Login page times out", "Export to CSV drops
the last row", and so on). The first ten issues of each org belong to its first project. Priorities
cycle low, medium, high; every second issue is assigned to the org's member. The admin and the
member of each org are members of both of its projects.

Do not change the seed IDs. The tests and the house-rule checks depend on them.

## 12. The web board

The board lives in `app/web/` and is served under `/board`: a login page that lets you pick a demo
user, a list of projects, one board per project with a column per status, and an issue page with an
edit form. Templates are in `app/web/templates/` and static files in `app/web/static/`.

The board keeps the selected user's demo token in the `tt_session` cookie and calls the same
services as the API. It reuses the role rule (R2.4) and the tenant rule: a Globex issue id on an
Acme session is answered 404.

- [CV-20] Board cards carry `data-org` and `data-issue-id` attributes. Keep them when you change the
  templates: `tests/visible/test_board.py` finds cards by these attributes.

The edit form on the issue page sends the version it was loaded with in a hidden field named
`version`. A save whose version is not the issue's current one, or that has no valid version,
changes nothing and returns HTTP 409 with an HTML page (an element with class `conflict`) that says
the issue was changed by someone else and links back to the issue. A save with the current version
works as before. This is the board side of the version checks in `docs/api-conventions.md`
(section 8); the board's transition route does not send a version.

Board routes, for reference: `GET /board/login`, `POST /board/login`, `GET /board`,
`GET /board/projects/{project_id}`, `POST /board/projects/{project_id}/issues`,
`GET /board/issues/{issue_id}`, `POST /board/issues/{issue_id}/transition`, and
`POST /board/issues/{issue_id}/edit`.

## 19. Glossary

- **Actor**: the authenticated user making a request, with `user_id`, `org_id`, and `role`
  (`app/services/context.py`).
- **Archive**: what deleting a project does; archived projects behave as if they do not exist.
- **Audit row**: one entry in `audit_log`; every write adds exactly one.
- **Cursor**: the opaque value in `next_cursor`; pass it back as `cursor` to get the next page.
- **Envelope**: the fixed shape of a list (`items`, `next_cursor`) or an error (`error.code`,
  `error.message`).
- **Head**: the newest Alembic revision; there must be exactly one.
- **House rule**: one of R1 to R7; each has an automated check.
- **Idempotency key**: the value of the `Idempotency-Key` header on a create.
- **Org**: a customer organization; the tenant.
- **Soft delete**: what deleting an issue does; it sets `deleted_at`.
- **Writer**: a user whose role is `admin` or `member`.
