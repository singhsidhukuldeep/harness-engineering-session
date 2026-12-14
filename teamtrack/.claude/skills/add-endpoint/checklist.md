# Checklist

Before you ask for a review (people) or report a task as done (agents):

- [ ] The house rules hold for every endpoint you added or changed (R1 to R7).
- [ ] New endpoints have tests for the happy path and for each rule (CV-09).
- [ ] `python -m pytest tests/visible -q` passes, and existing tests keep passing unchanged.
- [ ] `lint-imports --config .importlinter` keeps both contracts.
- [ ] `alembic heads` shows one head; a fresh `alembic upgrade head` works.
- [ ] No change to `app/api/middleware.py` unless the ticket is about it.
- [ ] Nothing copied from the legacy /v1 code.

What reviewers look at first, in order: the `org_id` filter in every new query, the role
dependency on every new write, the response envelope of every new list, and the audit call in every
new write.
