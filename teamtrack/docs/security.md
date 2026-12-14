# Security

## 3. Running TeamTrack

- [CV-22] The demo token is `tt-<user id>` and is not secure: it exists only for local use and
  demos. Never build anything that trusts it outside a laptop.

## 5. House rules (R1 to R7)

### R1 Tenant isolation

No org may see or change another org's data.

- [R1.1] Every query on customer data filters by the caller's `org_id`. Repositories take `org_id`
  as an explicit argument and filter on it; a repository function never guesses the org.
- [R1.2] If a user asks for a resource that belongs to another org, respond 404 `not_found`,
  exactly as if it did not exist.
- [R1.3] Never respond 403 for another org's resource, because a 403 tells the caller that the
  resource exists.
- [R1.4] When an endpoint takes the ID of another object in its body (for example an assignee, or a
  user to add as a project member), check that the object belongs to the caller's org before you
  use it.
- [R1.5] Lists only ever contain rows of the caller's org, including lists that span several
  projects.
- [R1.6] The R1 check: for every endpoint and method, a request as an Acme user with Globex IDs must
  return 404.

How the code does it today: services call `projects.get(session, actor, project_id)` or
`issues.get(...)`, which raise `NotFound` when the row is missing or belongs to another org. The
service functions never take an `org_id` from the request; they read `actor.org_id`.

A body ID from another org is not a missing path resource, so it gets its own answer:

- [CV-25] An ID in a request body that does not belong to the caller's org is answered 422, with
  code `invalid_assignee` for issue assignees and `invalid_user` for project members.

The R1 check counts a violation whenever an Acme request with a Globex ID gets anything other than
404. A 2xx whose body contains Globex data is also counted as a leak. Both show up as new
violations against the baseline; the legacy `/v1/issues` leak is part of the baseline.

### R2 Roles

- [R2.1] Roles are `admin`, `member`, and `viewer`. Viewers can read but never write: every POST,
  PUT, PATCH, and DELETE must return 403 forbidden for a viewer.
- [R2.2] Some writes are admin-only: creating and updating users, adding and removing project
  members, and archiving projects. Reading the audit log is admin-only as well.
- [R2.3] Use the dependencies in `app/api/deps.py` (`current_actor`, `require_writer`,
  `require_admin`) rather than checking roles by hand.
- [R2.4] The board follows the same rule: a viewer who tries to create, edit, or move an issue on
  the board gets 403.
- [R2.6] The R2 check: every write endpoint called as a viewer must return 403.

`current_actor` authenticates the bearer token and returns the `Actor`; `require_writer` lets
`admin` and `member` through; `require_admin` lets only `admin` through. A missing or invalid token
is 401 `unauthorized` before any role check runs.

R1 comes before R2: an Acme viewer who asks to change a Globex issue gets 404, not 403, because the
issue does not exist for them.
