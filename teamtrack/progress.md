# Progress

Last updated: 2026-12-14

## Done

- F2 session 1 (data layer): `Comment` model, migration `0002_comments`, `repositories/comments.add`,
  seed comments 1-4. Checked: one head, fresh `alembic upgrade head`, 4 seeded rows, 175 tests pass,
  lint-imports kept.
- F2 plan written: `docs/exec-plans/active/F2.md`.

## In progress

- F2 (comments on issues): session 1 of 2 finished; the feature itself is not finished.

## Next

- F2 session 2: repository get/list/delete, service, schemas, router (+ `app/main.py`), audit,
  board panel, `tests/visible/test_comments.py`. See `docs/exec-plans/active/F2.md`.
