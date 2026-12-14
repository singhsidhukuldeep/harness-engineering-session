# Session handoff

## Machine summary

Rewritten by `uv run python harness/handoff.py`. Do not edit between the markers.

<!-- machine-summary:start (written by harness/handoff.py; do not edit) -->
Updated: 2026-12-14T16:58:45+05:30

Last five commits:
- 8ae0274 Post-read chapters carry the suffix in their folder names
- 1ec3d67 Chapter 6 is labelled a post-read everywhere, like chapter 5
- d1d6969 Measure it leaves the class: chapter 5 is the take-it-to-work post-read, chapter 6 the optional A/B
- 5f4afab The folder-check prompt as a copyable box at 2.3 and 4.2, in the guide and the chapter pages
- 1b0eb82 One prompt for when a hook, the guard or the gate does nothing: which folder were you started in?

Changed but not committed (git status --short):
- ` M` .claude/settings.json
- ` M` CLAUDE.md
- ` M` app/api/issues.py
- ` M` app/db/models.py
- ` M` app/repositories/issues.py
- ` M` app/seed.py
- ` M` app/services/issues.py
- `??` .claude/skills/
- `??` app/repositories/comments.py
- `??` docs/api-conventions.md
- `??` docs/architecture.md
- `??` docs/exec-plans/
- `??` docs/history.md
- `??` docs/plans.md
- `??` docs/product-behaviour.md
- `??` docs/reliability.md
- `??` docs/security.md
- `??` docs/testing.md
- `??` harness/
- `??` migrations/versions/0002_comments.py
- `??` progress.md
- `??` session-handoff.md
- `??` tests/visible/test_issue_search.py

Migration heads (1):
- 0002_comments
<!-- machine-summary:end -->

## Agent notes

Written by the agent (the /handoff skill), never by a script.

### What I was doing

Planned F2 (comments, ticket `docs/features/f2.md`) as two sessions and did session 1 only: model,
the one migration `0002_comments`, `repositories/comments.add`, seed comments 1-4. Stopped there on
purpose; no endpoints, service, schemas or board work exist yet.

### What's left

1. Open `docs/exec-plans/active/F2.md`, run `uv run alembic heads` (must show `0002_comments`).
2. Do the Session 2 steps in order: repository get/list/delete, service, schemas, router, wire in
   `app/main.py`, audit, board panel, `tests/visible/test_comments.py`.
3. Run tests, `lint-imports`, `alembic heads`; then move F2.md to `docs/exec-plans/done/`.

### What to watch out for

- `issues.get` does not hide issues of archived projects; the comment service must also call
  `projects.get` to return 404 (see F2.md Surprises).
- Do not add a second migration for F2 (R7.4); the schema is final.
- Seed comment bodies are placeholder text I chose; the ticket only fixes ids and authors.
- Unrelated uncommitted work (issue search, docs) was in the tree before this session and is not
  part of the F2 commit.

