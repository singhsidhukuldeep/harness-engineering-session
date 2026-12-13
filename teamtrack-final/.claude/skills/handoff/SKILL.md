---
name: handoff
description: >
  Wrap up a session so the next one can restart from files alone: update the active exec plan and
  progress.md, write the agent's notes in session-handoff.md, let the harness write the machine
  summary, and commit. Use at the end of a session, before a planned stop, or when asked to hand
  off or wrap up.
---

# Hand off the session

The next session starts with an empty context. It gets progress.md, session-handoff.md and the
init result through the SessionStart hook, and nothing else. Write for that reader: someone capable
who has seen none of this conversation.

## Steps

1. **The exec plan** (`docs/exec-plans/active/<feature>.md`): tick the steps that are done, add
   any decision you made and why, any surprise, and what is left. Keep its restart bar true:
   someone could restart the work from this file alone.
2. **progress.md**: move items between Done, In progress and Next so it matches the repository.
   Don't touch the Session log; the harness appends to it.
3. **session-handoff.md, "Notes from the agent" only**: three short bullets.
   - Doing: what you were in the middle of, with file names.
   - Left: what remains, in order.
   - Watch out: anything the next session could get wrong (for example "the migration for this
     feature already exists: edit it, don't add another").
   Never edit the "Machine summary" section: the harness owns it.
4. Run `uv run python harness/handoff.py --event handoff`. It rewrites the machine summary from git.
5. Commit everything with a message that starts with the feature id, for example
   `F2: comments model and migration (session 1 of 2)`. The commit asks for approval first.
6. Reply with the three notes from step 3, and nothing else.
