# Testing

## 11. Testing

- [CV-08] Tests live in `tests/visible/`. Use the fixtures in `tests/visible/conftest.py`: `client`
  gives a fresh seeded app, `auth(user_id)` gives headers for a user, and `acme` and `globex` hold
  the seeded IDs.
- [CV-09] For any endpoint you add, test both the happy path and the house rules: another org's IDs
  give 404, viewers get 403 on writes, lists use the envelope, and writes add one audit row.
- [CV-10] Do not change existing tests to make a change pass.

`client` builds the app with a temporary SQLite file, `TEAMTRACK_CREATE_SCHEMA` and seeding on, so
every test starts from the same data. `auth(acme.viewer)` returns
`{"Authorization": "Bearer tt-3"}`. `error_code(response)` in the same conftest checks that a body
is exactly the error envelope and returns its code.

The test files and what they cover:

| File | Covers |
|---|---|
| `tests/visible/test_auth.py` | login, tokens, `GET /me` |
| `tests/visible/test_tenant_isolation.py` | R1 probes with Globex IDs |
| `tests/visible/test_roles.py` | R2: viewers and admin-only writes |
| `tests/visible/test_lists.py` | R3 list envelope and cursors |
| `tests/visible/test_idempotency_and_audit.py` | R4 and R5 |
| `tests/visible/test_issues.py` | issue behaviour, transitions, soft delete |
| `tests/visible/test_projects_users_members.py` | projects, users, members |
| `tests/visible/test_legacy_and_schema.py` | the legacy endpoint and the OpenAPI schema |
| `tests/visible/test_board.py` | the board |

A typical tenant test, in words: log in as the Acme member, request a Globex issue id
(`globex.issues[0]`), and assert a 404 whose `error_code` is `not_found`. A typical role test: call
the write as `auth(acme.viewer)` and assert 403 `forbidden`. A typical audit test: read
`GET /audit` as the admin before and after the write and compare the counts.

Run a single file while you work (`python -m pytest tests/visible/test_issues.py -q`), then the
whole suite before you finish.

## 16. Working practices and review checklist

- [CV-11] SQLite is used for development and the demo. Keep queries portable.
- [CV-12] Prefer small pull requests that touch only the files a feature needs.
