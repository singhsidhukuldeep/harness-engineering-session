# Chapter 6 · Take it to work (a post-read)

> **Goal:** know what to put in your team's repository, what to keep to yourself, and what runs by
> itself once the harness is there.
> **Time:** not in class. Read it after the session, before you add a harness to your own project.

In class, everything stayed on your laptop: you committed on today's branch and never pushed. At
work you share the harness with your team, so you need to decide what is shared and what is not.

**The rule: share the tools, keep the notes personal.**

---

## What to commit and push

| What the course builds | Where it lives | Commit and push? | Why |
|---|---|---|---|
| The map | `CLAUDE.md` | **Yes** | Everyone's Claude needs the same map |
| The rules | `docs/` (not the plans) | **Yes** | Team knowledge, like code |
| The skills and the reviewer | `.claude/skills/`, `.claude/agents/` | **Yes** | Team how-tos |
| The settings: permissions and hooks | `.claude/settings.json` | **Yes** | This is what makes the hooks run for everyone |
| The scripts | `harness/` | **Yes** | The tools themselves |
| The notes | `progress.md`, `session-handoff.md`, the plans in `docs/exec-plans/active/` and `done/` | **No** | One person's working memory. The harness creates the two notes when they are missing; Claude writes a plan when you plan a feature |
| What I'm working on now | `feature_list.json` | **No** | One person's current ticket and its allowed files. Two people on two tickets would fight over one shared file |
| Personal settings, scratch files | `.claude/settings.local.json`, `.harness/` | **No** | Personal |

Put the "No" rows in your `.gitignore`, so git leaves them out:

```gitignore
# One person's notes and current ticket: not shared
progress.md
session-handoff.md
docs/exec-plans/active/
docs/exec-plans/done/
feature_list.json

# Personal settings and scratch files
.claude/settings.local.json
.harness/
```

**If these files are already committed, `.gitignore` is not enough.** Git keeps tracking any file it
already has, and keeps showing its changes. In the course they *are* committed (the `/handoff` skill
commits the notes, and chapter 4 commits `feature_list.json`). So first tell git to stop tracking
them, while keeping your copies. Ask Claude:

```text
Stop tracking progress.md, session-handoff.md, the plans in docs/exec-plans/active and done, and feature_list.json in git, but keep the files on my disk. Then add them to .gitignore and commit.
```

That step is `git rm --cached`, followed by a commit. From then on git leaves them out. Their old
versions stay in git's history.

---

## What you do by hand, and only this

| When | What you do |
|---|---|
| Once, for the team | Someone adds the tools and the `.gitignore` above to the repository, and pushes them |
| Once per laptop | Install Claude Code and uv (and Git for Windows on Windows: the hooks run in Git Bash). Clone the repository, open it in VS Code, and say yes to "trust this folder" |
| For each ticket | Make a branch, and write `feature_list.json` yourself: the ticket, the files it may change, the current commit as its base, and `passes: false`. Claude can't: the scope guard refuses every edit to that file. Until you write it, there is no active feature, so the scope guard has nothing to check |
| At the end of a work session | Type `/handoff` |

---

## What runs by itself

Nobody starts these, and Claude doesn't choose to run them. When a conversation starts in the
project folder, Claude Code reads `.claude/settings.json`, and runs each hook listed there at its
moment:

| When | Claude Code runs | What happens |
|---|---|---|
| A conversation starts | `harness/session_start.py` | Shows Claude the notes, the last commits, the active plan, and what `init.py` says. The version you build in 2.2 first creates the notes if they are missing; the finished version also shows the active feature |
| Before every file edit | `harness/scope_guard.py` | Refuses an edit to a file under `app/`, `migrations/` or `tests/` that isn't on the active feature's list, and any edit to `feature_list.json` |
| Around every shell command | `harness/bash_guard.py` | Puts back any file under `app/`, `migrations/` or `tests/` that the command changed and that isn't on the active feature's list |
| Every time Claude finishes an answer | `harness/gate.py` | If the feature isn't passing yet and code has changed, it runs the checks. Any failure: "Not accepted", and Claude keeps working. All pass: it writes `passes: true` |
| A conversation ends, or is compacted | `harness/handoff.py` | Rewrites the facts half of the handover note, from git, and creates the note if it is missing. So a new person has their notes, at the latest, when their first conversation ends |

Claude Code also reads `CLAUDE.md` and the skill descriptions at the start of every conversation.

---

## Who updates what

| What | Who | How | When |
|---|---|---|---|
| The tools: scripts, hooks, map, rules, skills | Developers | Like code: edit, review, commit, push. Everyone else gets it when they pull, then starts a new conversation so new hooks load | Whenever the team improves the harness |
| `progress.md`, and Claude's notes in `session-handoff.md` | Claude | Through the `/handoff` skill | When you type `/handoff` |
| The facts half of `session-handoff.md` | `harness/handoff.py` | Automatically, from git | At the end of every conversation, and during `/handoff` |
| `feature_list.json` | You write it; the gate writes `passes` and the evidence | By hand, then the gate | Per ticket; the gate writes when the feature passes |

A finished feature's plan can be worth sharing anyway, for example pasted into its pull request.
That is a choice, not a rule.
