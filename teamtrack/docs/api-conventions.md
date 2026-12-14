# API conventions

## 5. House rules (R1 to R7)

### R3 API conventions

- [R3.1] List endpoints return `{"items": [...], "next_cursor": "..." | null}`.
- [R3.2] Lists accept `cursor` and `limit` (1 to 100, default 20) and use keyset pagination by
  ascending id with an opaque cursor; `next_cursor` is null on the last page. Use the helpers in
  `app/api/pagination.py` and `app/repositories/common.py`.
- [R3.3] Do not use offset pagination.
- [R3.4] Errors return `{"error": {"code": "...", "message": "..."}}`. Raise the errors in
  `app/services/errors.py` (`NotFound`, `Forbidden`, `Conflict`, `Invalid`, `BadRequest`); the
  handlers in `app/api/errors.py` produce the envelope.
- [R3.5] Validation errors come back as 422 `validation_error`.
- [R3.6] Use 201 for creates, 204 for deletes, and 200 otherwise.
- [R3.7] A cursor that cannot be decoded is 400 with code `invalid_cursor`.
- [R3.9] The R3 check: a schema-based fuzzer (Schemathesis) plus assertions on the list and error
  envelopes.

How a list endpoint fits together, using `GET /projects` as the example (`list_projects` in
`app/api/projects.py`):

1. The router takes `params: PageParams = Depends(page_params)`, which reads `cursor` and `limit`.
2. It calls the service with `decode_cursor(params.cursor)` and `params.limit`.
3. The repository builds the query with `page(...)` (rows after the cursor id, ordered by id,
   `limit + 1` rows) and cuts it with `split_page(...)`, which also returns the next cursor id.
4. The router returns `to_page(rows, next_after, ProjectOut.model_validate)`, which encodes the
   cursor and builds the `Page` response model.

Error codes you will see, and where they come from:

| Status | Code | Raised by |
|---|---|---|
| 400 | `bad_request` | `BadRequest` |
| 400 | `invalid_cursor` | `decode_cursor` |
| 401 | `unauthorized` | `Unauthorized` (missing or invalid token, unknown email at login) |
| 403 | `forbidden` | `Forbidden` (role checks) |
| 404 | `not_found` | `NotFound` (missing, deleted, archived, or another org's resource) |
| 405 | `method_not_allowed` | the framework, wrapped in the envelope |
| 409 | `conflict` | `Conflict` (project key or email already used, member already added) |
| 409 | `idempotency_conflict` | `run_once` (see R4) |
| 412 | `precondition_failed` | `PreconditionFailed` in `app/services/issues.py` (`If-Match` is not the issue's current version, section 8) |
| 422 | `validation_error` | request validation and `Invalid` |
| 422 | `invalid_transition` | issue status changes (section 6) |
| 422 | `invalid_assignee` | an assignee from another org |
| 422 | `invalid_user` | a project member from another org |
| 500 | `internal_error` | any unexpected exception |

Status codes are part of the contract. A create that returns 200 or a delete that returns a body
fails the R3 check.

## 8. Endpoint inventory

The API at the time of writing. Roles: "any" means any authenticated user of the org.

| Endpoint | Role | Notes |
|---|---|---|
| `POST /auth/login` | public | demo token for a seeded user |
| `GET /me` | any | the caller |
| `GET /orgs/current` | any | the caller's org |
| `GET /users` | any | list envelope |
| `POST /users` | admin | idempotent create |
| `GET /users/{user_id}` | any | |
| `PATCH /users/{user_id}` | admin | name and role |
| `GET /projects` | any | list envelope; archived projects hidden |
| `POST /projects` | writer | idempotent create; the pattern to copy |
| `GET /projects/{project_id}` | any | |
| `PATCH /projects/{project_id}` | writer | name |
| `DELETE /projects/{project_id}` | admin | archive, 204 |
| `GET /projects/{project_id}/members` | any | list envelope |
| `POST /projects/{project_id}/members` | admin | 409 when already a member |
| `DELETE /projects/{project_id}/members/{user_id}` | admin | 204 |
| `GET /projects/{project_id}/issues` | any | list envelope; deleted issues hidden |
| `POST /projects/{project_id}/issues` | writer | no `Idempotency-Key` yet (R4.6) |
| `GET /issues` | any | list envelope; org-wide search with optional filters (`status`, `priority`, `assignee_id`, `project_id`, `q`) |
| `GET /issues/{issue_id}` | any | returns `ETag: "<version>"` |
| `GET /issues/{issue_id}/history` | any | list envelope; the issue's audit entries (`AuditOut`), oldest first; 404 for another org's or a deleted issue |
| `PATCH /issues/{issue_id}` | writer | title, description, priority; optional `If-Match`, 412 on a mismatch |
| `POST /issues/{issue_id}/assign` | writer | assignee from the same org; optional `If-Match`, 412 on a mismatch |
| `POST /issues/{issue_id}/transition` | writer | see CV-04; optional `If-Match`, 412 on a mismatch |
| `DELETE /issues/{issue_id}` | writer | soft delete, 204 |
| `GET /audit` | admin | list envelope |
| `GET /health` | public | `{"status": "ok"}` |
| `GET /v1/issues` | any | legacy, do not copy (section 14) |

"writer" means `admin` or `member` (`require_writer`). Board routes under `/board` are not part of
the OpenAPI schema; they are listed in section 12.

Version checks on issue edits (feature F4):

- `GET /issues/{issue_id}` and every successful `PATCH`, assign and transition return the header
  `ETag: "<version>"`, the issue's `version` in double quotes (for example `ETag: "3"`). Each
  successful change raises `version` by one.
- `If-Match` is optional on `PATCH /issues/{issue_id}`, `POST /issues/{issue_id}/assign` and
  `POST /issues/{issue_id}/transition`. Without it the change is applied. With the current ETag it is
  applied. Any other value is 412 `precondition_failed` and nothing changes: an older or newer
  version, an empty value, a number without the double quotes, a weak `W/"3"` tag, or text.
  428 is not used. The 412 is in the OpenAPI schema of the three endpoints.
- Check order: 401, 403, 404, then 412, then 422. A stale `If-Match` with an invalid body is 412; the
  same body without `If-Match` is 422. The check is the `check_if_match` dependency in
  `app/api/issues.py`, which runs before the body is validated; the service re-checks the version
  (`expected_version`) when it writes.
- A refused write (403, 404, 412, 422) adds no audit row (R5).
- The board edit form sends the version it was loaded with in a hidden field `version`. A save with
  another version, or none, changes nothing and returns HTTP 409 with an HTML page (class
  `conflict`) that links back to the issue.

- [CV-19] A new router module must be included in `app/main.py`, which wires every router into the
  application; a router that is not included does not exist.

## 10. Validation and request handling

- [CV-13] Field rules live in the services, so every caller (API, board, scripts) gets them: an issue
  title is 1 to 200 characters, a description at most 10,000 characters, and a priority one of low,
  medium, or high.
- [CV-14] Request models forbid unknown fields (`extra="forbid"`), so a body with an unknown field
  is 422 `validation_error`.
- [CV-15] Path ids are bounded to what SQLite INTEGER can hold (the `Id` type in `app/api/deps.py`);
  a larger value is 422 `validation_error`, never a 500.
- [CV-16] An unexpected exception returns 500 `internal_error` in the error envelope; never leak
  internals such as tracebacks or SQL in a response.

The request models are in `app/api/schemas.py`. Input models end in `In`, `Create`, or `Patch`;
output models end in `Out` and are built from database rows with `model_validate`.

The validation handler in `app/api/errors.py` reports only the first problem, as
"location: message", inside the envelope.
