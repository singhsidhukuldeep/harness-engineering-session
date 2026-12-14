# History

## 1. How to read this file

In March 2025 we started tagging every binding rule with an ID, so that reviews and incident notes
can cite the rule instead of pasting it. The tags look like this:

- `R1.1` to `R7.6` are house rules. The number before the dot is the house rule (R1 Tenant
  isolation, R2 Roles, R3 API conventions, R4 Idempotent creates, R5 Audit log, R6 Layering, R7
  Migrations); the number after the dot is the clause.
- `CV-01` and up are team conventions: binding, but not checked by an automated house-rule check.
- A tag followed by "(retired ...)" is a rule we no longer follow. We keep retired rules in the
  file so that old review comments still make sense. Do not apply them.

Untagged text is background: history, explanations, examples, and answers to questions. When
untagged text and a tagged rule disagree, the tagged rule wins, and please tell the team so we can
fix the text.

Each rule is tagged once, where it was first written down. Some rules are repeated later in plain
words (in the questions section, for example); the repetition carries no tag.

A note on length: we know this file is long. Several people have asked for it to be split up. The
last attempt stalled because nobody wanted to own the split. Until someone does, this is the file.

## 17. Team notes and history

Notes are dated and kept short. Newest at the bottom. They explain why the rules are what they are;
they are not rules themselves.

- 2024-03. First version of this file: how to run the service, and three rules (filter by org,
  viewers do not write, run the tests).
- 2024-05. A router imported a model directly and skipped the org filter. We added the layering
  rule and import-linter. See section 4.
- 2024-06. We had answered 403 for another org's issue in one endpoint. A customer noticed that 403
  and 404 differ and could tell which issue ids existed in other orgs. Since then: 404, as if it did
  not exist.
- 2024-08. We moved from offset to cursor pagination after a customer reported missing rows while
  paging through a busy project: rows inserted during paging shifted the offsets. Cursors page by
  ascending id, so new rows never shift a page.
- 2024-09. Deletes return 204 with no body. A client had been parsing the old 200 body and broke
  when we changed it; we decided that one rule for every delete is worth one broken client.
- 2024-11. Archiving a project became admin-only after a member archived the wrong project and
  nobody could find out who did it. The audit log entry for archiving came out of the same
  incident.
- 2025-01. A second Alembic head appeared after two people added migrations on the same day. Both
  migrations created the same column. We now ask everyone to run `alembic heads` first and to edit
  an unreleased migration instead of adding another one.
- 2025-03. Rule tags added to this file. Offset pagination for admin exports was dropped at the same
  time; there are no admin exports left that need it.
- 2025-04. Idempotency keys for creates, after a mobile client retried a timed-out `POST /projects`
  and created two projects. Keys are scoped per org and per endpoint so that two orgs can use the
  same key value.
- 2025-06. The audit log double-counted idempotent replays for a week, because the replay path
  called the service again. `run_once` now returns the stored response without running the create.
- 2025-08. The board started showing a tenant badge on every card, after a support engineer
  screenshotted the wrong org's board in a ticket.
- 2025-10. We tried an agent on a feature ticket. It copied the legacy /v1 handler because it was
  the shortest example of "list issues". That is why the legacy section says "do not copy" in bold
  in every review.
- 2026-01. The audit log is append-only; a request to add "delete audit entry" for a customer was
  turned down. Corrections are new rows.
- 2026-02. Issue creation still has no `Idempotency-Key`. It is on the roadmap; until then the R4
  check exempts `POST /projects/{project_id}/issues`.
- 2026-04. Somebody proposed splitting this file into smaller documents. Discussion is open.

### Incident write-up: cross-org issue ids (2024-06)

What happened: `GET /issues/{issue_id}` answered 403 for an issue of another org, and 404 for an id
that did not exist at all. A customer's script walked the ids from 1 upwards and printed which ones
answered 403; that was a list of every issue id in every other org.

Why: the handler loaded the issue by id alone, then compared its `org_id` with the caller's and
raised `Forbidden` when they differed. The query itself was not scoped to the org.

What we changed: every repository function takes `org_id` and filters on it, so another org's row
is never loaded in the first place; the service raises `NotFound` when the scoped query finds
nothing. The same answer for "does not exist" and "belongs to someone else" is the whole point.

What we check now: every endpoint and every method, called from an Acme session with Globex ids,
must answer 404. The check runs on new endpoints too, because it reads the endpoint list from the
OpenAPI schema.

### Meeting notes: splitting this file (2026-04)

Present: most of the backend team. Not decided; notes only.

- The file is past 800 lines. Agents read all of it at the start of every task, and the part they
  need for a given change is usually one or two sections.
- People skim it. Two recent review comments cited rules that were retired a year ago.
- Proposal A: keep one file, add a table of contents at the top. Objection: it is still one file
  to read and one file to keep current.
- Proposal B: a short entry file that says where each rule lives, plus a folder of focused
  documents (security, reliability, conventions, testing), plus a step-by-step guide for adding an
  endpoint. Objection: links between documents break when files move, and a rule can get lost in
  the move.
- Someone suggested a script that fails when a link is broken or when a tagged rule from this file
  is missing from the new documents. That would answer both objections to proposal B.
- Action: nobody yet.

### Review comments we reuse

Reviewers paste these often enough that we keep them here. Each one names the rule it enforces.

- "This query has no `org_id` filter. Pass the org from the `Actor` into the repository and filter
  on it." (R1.1)
- "Another org's resource must look missing: raise `NotFound`, not `Forbidden`." (R1.2, R1.3)
- "The assignee id comes from the body; check it belongs to the caller's org." (R1.4)
- "Writes need `require_writer` (or `require_admin` for user, member, and archive changes)."
  (R2.2, R2.3)
- "Lists return `items` and `next_cursor`; please use `page_params` and `to_page`." (R3.1, R3.2)
- "No offset pagination, please; page by id with a cursor." (R3.3)
- "Raise `Invalid` here; the handler builds the envelope." (R3.4)
- "A create returns 201 and a delete 204." (R3.6)
- "This create needs `Idempotency-Key` through `run_once`." (R4.1, R4.5)
- "This write has no audit row." (R5.1)
- "Routers do not import models; add a service function." (R6.4)
- "There are two migration heads now; rebase your migration on the current head." (R7.2, R7.3)
- "This edits a migration that is already released; add a new one instead." (R7.4)
- "Please do not start from the /v1 handler." (CV-03)
- "This changes `app/api/middleware.py`; that needs its own review." (CV-02)
- "Please add tests for the other org and for the viewer." (CV-09)
- "This test was changed to make the change pass; please restore it." (CV-10)

Notes from the reliability review (2025-07), copied here so they are not lost:

- Retries are normal: mobile clients retry on timeouts, and the board resubmits forms when the user
  double-clicks. Every create must be safe to repeat; that is what R4 is for.
- The audit log is how support answers "who did this". A write without an audit row is a write
  nobody can explain later.
- One migration head is not a style preference. Two heads stop every deploy until someone merges
  them by hand.

Notes from the security review (2025-09):

- Tenant isolation is checked on every endpoint and every method, with Globex IDs from an Acme
  session. New endpoints are probed the moment they appear in the OpenAPI schema.
- IDs in bodies are the easy thing to forget: an assignee id or a member's user id must be checked
  against the caller's org (R1.4), and the answer for a foreign one is 422 (CV-25).
- The demo token is not authentication. It is fine for the demo; it is not fine anywhere else.

## 18. Questions we keep getting

**Can I return 403 when a user asks for another org's project?**
No. Answer 404, exactly as if the project did not exist (R1.2, R1.3).

**My endpoint returns a plain list. Is that fine for small lists?**
No. Every list uses the envelope with `items` and `next_cursor`, even when it is short today (R3.1).

**Can I page with offset and limit for an export?**
No. Offset pagination is not allowed anywhere (R3.3). The rule that used to allow it for admin
exports is retired.

**Where do I check the role?**
In the router, with `require_writer` or `require_admin` from `app/api/deps.py` (R2.3). Services
assume the router has done it.

**Do reads need an audit row?**
No. Reads add nothing; only writes add exactly one row (R5.1, R5.2).

**The legacy /v1 handler is shorter than the project handlers. Can I start from it?**
No (CV-03). Start from `app/api/projects.py`, `app/services/projects.py`, and
`app/repositories/projects.py`.

**I added a column. Do I need a migration if the tests pass?**
Yes. The tests build their database from the models, so they pass without a migration; the R7 check
and every real database do not (R7.1).

**Can I add a second migration to fix my first one?**
Only if the first one was released. Otherwise edit it (R7.4).

**Can I add a helper to `app/api/middleware.py`?**
Not as part of a feature. It runs on every request and needs a separate review (CV-02).

**Why does `PATCH /issues/{issue_id}` not change the status?**
Status changes have rules (CV-04), so they have their own endpoint:
`POST /issues/{issue_id}/transition`.

**A test fails after my change. Can I update the expected value?**
Not to make your change pass (CV-10). If the test is wrong, raise it with the team first.

**Is the Acme admin allowed to see Globex data?**
No. Roles work inside an org; no role crosses orgs.

**What does a viewer get on `DELETE /issues/{issue_id}` for an issue of their own org?**
403 `forbidden` (R2.1). For an issue of another org: 404 (R1 first).

**How do I know whether a create endpoint must accept `Idempotency-Key`?**
Every create endpoint must (R4.1). The one exception today is issue creation, which is on the
roadmap (R4.6).

**What status code for a create?**
201. For a delete, 204. Everything else, 200 (R3.6).

**Can a service take the org id as a parameter from the request?**
No. Services read `actor.org_id` (CV-01); an org id from the request would let a caller pick
another org.

**My list endpoint filters by a project id from the query string. What if the project belongs to
another org?**
404, the same as a path id (R1.2). Load the project through the service first, then list.

**Does an idempotent replay need an audit row?**
No. A replay returns the stored response and adds nothing (R5.3).

**Two creates with the same key but different bodies?**
409 `idempotency_conflict` (R4.3).

**Which errors should my service raise?**
The classes in `app/services/errors.py`; never build an error response by hand (R3.4).

**What happens to issues of an archived project?**
The project behaves as if it does not exist (CV-07), so its issues cannot be reached through it.

**Can I store a timestamp without a timezone?**
No. Columns are timezone-aware and filled with `utcnow`.
