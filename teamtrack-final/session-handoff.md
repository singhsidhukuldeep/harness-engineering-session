# Session handoff

Two owners, one file. The harness rewrites the machine summary from git at every stop. The agent
writes its notes during wrap-up (`/handoff`). Neither one edits the other's section. The next
session reads this file first.

## Machine summary (written by harness/handoff.py: do not edit)

- Written: not yet. The harness fills this in at the first stop: the time, the active
  feature, the last commits, the uncommitted files, the migration heads, the last gate result.

## Notes from the agent

- Doing: nothing; F4 was accepted by the gate and committed.
- Left: F5 is next, in chapter 5.
- Watch out: F4 added `PreconditionFailed` inside `app/services/issues.py`, not in the shared
  `app/services/errors.py`, because errors.py is outside F4's allowed paths.
