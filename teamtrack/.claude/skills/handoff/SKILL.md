---
name: handoff
description: End-of-session handoff for TeamTrack. Updates the active plan and progress.md, writes the three handoff notes, refreshes the machine summary, and commits.
disable-model-invocation: true
---

### Handing off at the end of a session

The next session starts with no memory of this one. It reads `progress.md`,
`session-handoff.md` and the active plan, so what you write here is all it has. Write plainly and
only what is true; do not describe work you did not do or checks you did not run.

1. **Look at the real state first.** Run `git status --short` and `git log -5 --oneline`, and read
   `progress.md`, `session-handoff.md` and any file in `docs/exec-plans/active/`.
2. **Update the active plan** in `docs/exec-plans/active/` (one file per feature, named like the
   ticket, for example `f1.md`). Follow `docs/exec-plans/README.md`: goal, steps (tick what is
   done), decisions, surprises, and where to restart. If this session worked on a feature that has
   no plan yet, create one. If the feature is finished and merged, move the file to
   `docs/exec-plans/done/` instead.
3. **Update `progress.md`.** Move items between Done, In progress and Next so each list is true
   today, and change the "Last updated" date. Do not mark something done unless you ran its check.
4. **Write the three notes** in `session-handoff.md`, under "Agent notes", replacing the previous
   ones. Keep each to a few lines:
   - *What I was doing*: the work of this session and where it stopped.
   - *What's left*: the concrete next steps, the first one being the exact next action.
   - *What to watch out for*: traps, surprises, anything half-applied or unverified, and any check
     that failed.
   Edit only below the "Agent notes" heading. Never edit between the machine-summary markers.
5. **Refresh the machine summary:** `uv run python harness/handoff.py`.
6. **Commit.** First run `uv run python -m pytest tests/visible -q`; if it fails, say so in the
   notes and in the commit message. If you are on `main`, create a branch first. Stage the files
   this session changed plus the plan, `progress.md` and `session-handoff.md`, by name; do not use
   `git add -A`, and never stage `.env` files or other secrets. Write a commit message that says
   what changed and why, ending with the attribution line you were given for commits. Do not push.
7. **Report** what you committed (hash and branch) and anything you left uncommitted and why.
