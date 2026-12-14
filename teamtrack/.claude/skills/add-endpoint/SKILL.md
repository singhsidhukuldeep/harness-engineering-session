---
name: add-endpoint
description: Steps for adding an endpoint to TeamTrack
---

### Adding an endpoint, step by step

This is the order that works for us. Every step points at the rule it serves; the rules above are
the source, this is only the walk-through.

1. Pick the example to copy. For a list or a create, copy `GET /projects` and `POST /projects` in
   `app/api/projects.py`, with `app/services/projects.py` and `app/repositories/projects.py`.
   Never copy the legacy /v1 code (CV-03).
2. Decide the role. Reads use `current_actor`; writes use `require_writer`; user changes, member
   changes, archiving, and the audit log use `require_admin` (R2.2, R2.3).
3. If the schema changes, run `alembic heads`, change `app/db/models.py`, and add one migration with
   `down_revision` set to the head (R7.1, R7.3).
4. Repository: take `org_id` as an argument and filter on it (R1.1). Leave out soft-deleted issues
   and archived projects (CV-06, CV-07). For a list, page with `page(...)` and `split_page(...)`
   (R3.2).
5. Service: take the `Actor` and work inside `actor.org_id` (CV-01). Load path resources through
   the existing `get` functions so another org's id becomes `NotFound` (R1.2). Check body ids
   against the org (R1.4, CV-25). Call `services.audit.record` once per write (R5.1).
6. Router: import from `app/api/` and `app/services/` only (R6.1). Lists return the `Page` model
   via `to_page` (R3.1). Creates return 201 and go through `run_once` (R3.6, R4.5). Deletes return
   204 (R3.6).
7. Include a new router module in `app/main.py` (CV-19).
8. Tests: the happy path plus one test per house rule (CV-09).
9. Run the checklist above.

Checklist: [checklist.md](checklist.md)
