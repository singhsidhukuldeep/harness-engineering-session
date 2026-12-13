---
name: add-endpoint
description: >
  Add or change a TeamTrack endpoint (a list, a read, or a write) so that it only ever touches the
  caller's org (R1), checks the role (R2), uses the list and error envelopes (R3), handles retries
  and the audit log on writes (R4, R5), keeps the layers (R6), and ships with tests for each rule.
  Use when a ticket adds a route, a search, a filter, or a new write.
---

# Add a TeamTrack endpoint

Build an endpoint that is scoped to the caller's org, checks the role, answers another org's ids
with 404, and has tests that prove it. The rules come from the documents the map names; this skill
is only the order of work, and it cites the rules by tag.

## Steps

1. Start from `app/api/projects.py`, with `app/services/projects.py` and
   `app/repositories/projects.py`: it shows a list, an idempotent create, a read, an update and an
   archive. Never start from the legacy `GET /v1/issues` handler, `list_all_legacy`, or
   `services.legacy` (CV-03).
2. Decide the role: reads use `current_actor`, writes `require_writer`, user and member changes,
   archiving and the audit log `require_admin` (R2.2, R2.3).
3. Schema change? Run `uv run alembic heads` first, change `app/db/models.py`, and add one
   migration whose `down_revision` is that head (R7.1, R7.3). Never a second one for the same
   change (R7.4).
4. Repository: take `org_id` as an argument and filter on it (R1.1). Leave out soft-deleted issues
   and archived projects (CV-06, CV-07). Lists page with `page(...)` and `split_page(...)` from
   `app/repositories/common.py` (R3.2), never with offset (R3.3).
5. Service: take the `Actor` and work inside `actor.org_id` (CV-01). Load every id from the path or
   the query string through the existing `get` functions, so another org's id raises `NotFound`
   (R1.2, R1.3). Check ids in the body against the org (R1.4, CV-25). Raise the errors from
   `app/services/errors.py` (R3.4). Every write calls `services.audit.record` exactly once (R5.1).
6. Router: import only from `app/api/` and `app/services/` (R6.1). Lists take
   `PageParams = Depends(page_params)` and return `to_page(...)` (R3.1). Creates return 201 and go
   through `run_once` (R3.6, R4.5); deletes return 204. A new router module goes into
   `app/main.py` (CV-19).
7. Tests: follow [references/tests.md](references/tests.md). Never change an existing test to make
   your change pass (CV-10).

## Checks before you finish

- [ ] `uv run pytest` passes, and the existing tests pass unchanged.
- [ ] `uv run lint-imports` keeps both contracts (R6.5); `uv run alembic heads` shows one head.
- [ ] An Acme user with a Globex id (path, query or body) gets 404, or 422 for a body id (R1, CV-25).
- [ ] A viewer gets 403 on every new write (R2.1); every new write adds exactly one audit row.

## Files in this skill

- `references/tests.md`: the tests an endpoint needs, and where to copy their patterns from. Open
  it when you write the tests, not before.
