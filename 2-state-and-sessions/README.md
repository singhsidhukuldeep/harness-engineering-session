# Chapter 2 · State and sessions: what the agent remembers

> **Goal:** give every new session what the last one knew: a progress file, an exec plan, a handoff, and a check that runs before any code. Then build Feature 2 across two sessions.
> **Time:** about 30 minutes. **Work in:** `teamtrack`, with chapter 1 committed.
> **The layer:** state is *what the agent remembers*. Claude Code remembers nothing between conversations, so memory has to live in files.

---

## Class notes

### The failure this layer is for

An illustrative ticket: *Feature 2, comments on issues, over two sessions.*

1. Session 1 writes the migration for the new `comments` table, then stops at its limit.
2. It leaves half an endpoint, uncommitted, and no note.
3. Session 2 starts with an empty context.
4. It sees no comments feature, and writes a second migration from the old head.
5. Two Alembic heads block the deploy (house rule 7).

Everything session 2 needed was on disk. It did not read it, because nothing told it to.

> "Each new session begins with no memory of what came before."
> — [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents), Anthropic

### Why not carry the old conversation over?

Claude Code can compact a long conversation into a summary and keep going. That helps, and it is not
enough: a summary is a squeezed copy with gaps, and nobody chose what it kept. The more reliable
pattern is a **planned stop**: end the session on purpose, write down the state, and start the next
session clean from what was written.

### Four files, one job each

| File | Job | Who writes it |
|---|---|---|
| `harness/init.py` | Is the project workable right now? One migration head, a fresh upgrade, a smoke test. Run it before any code | The harness |
| `progress.md` | Done, in progress, next | The agent |
| The exec plan, `docs/exec-plans/active/F2.md` | The steps, the decisions, the surprises, and where to restart | The agent |
| `session-handoff.md` | What the last session left behind | Two owners: the harness writes the facts, the agent writes its notes |

The articles call the first one `init.sh`. Here it is Python, so it runs the same on Windows and Mac.

### Two owners, one file

The handoff has two sections, and each has one author:

- **Machine summary**, from git: the last commits, the uncommitted files, the migration heads. A script writes it at every stop, *whatever the agent did*. An agent that ran out of budget mid-sentence still leaves an accurate summary.
- **Notes from the agent**: what it was doing, what is left, what to watch out for. Only the agent knows these.

Neither overwrites the other. Facts that a script can read from git should never depend on the
agent remembering to write them.

### Hooks: where Claude Code lets the harness in

A **hook** is a command Claude Code runs by itself at a fixed moment. You configure it in
`.claude/settings.json`. This chapter uses three:

| Hook | Runs when | Here it |
|---|---|---|
| `SessionStart` | a session starts, resumes, or is cleared or compacted | prints the state; whatever it prints lands in Claude's context |
| `PreCompact` | just before a conversation is compacted | writes the machine summary |
| `SessionEnd` | a session ends | writes the machine summary |

The test of a good exec plan, from OpenAI's plan guidance: *it should always be possible to restart
from only the plan and no other work.*

---

## Do it

### 2.1 The state files and two scripts

Stay in the same conversation, the one you started at 1.7. The next new one is at 2.3.

```text
Claude Code remembers nothing between conversations, so let's give the next session a way to pick up where this one stopped. I want four things. A progress.md with Done, In progress and Next; fill in what's true today. A session-handoff.md with two sections: a machine summary that only a script writes, and notes from the agent that you write. A folder docs/exec-plans, with active and done inside, for one plan per feature, and a short README that says what a plan holds: the goal, the steps, the decisions, the surprises, and where to restart. And two scripts in harness. init.py checks the project is in a workable state before anyone writes code: exactly one migration head, the migrations run on a fresh empty database, and the app starts; it prints one line, OK or FAILED with the reason. handoff.py rewrites only the machine summary, from git: the time, the last five commits, the files that are changed but not committed, and the migration heads; it never touches your notes; if session-handoff.md is missing, it creates it with both sections, labelled; and it has to be quick. Run both and show me what they print.
```

You should see one line from `init.py` that says OK and names the one migration head,
`0001_initial`, and a machine summary that lists
your two commits from chapter 1.

What was just made. Think of a shift change: Claude forgets everything between conversations, like
a new worker starting a new shift, so the old shift leaves notes.

| File | Think of it as | What's inside |
|---|---|---|
| `progress.md` | The whiteboard on the wall | Three lists, written by Claude: **Done**, **In progress**, **Next** |
| `session-handoff.md` | The handover note | **Top half:** facts, printed by a script from git (recent commits, changes not committed yet). **Bottom half:** Claude's own notes for the next shift |
| `docs/exec-plans/` | The job folder | One plan per feature. Empty for now: the first plan is written in 2.4 |
| `harness/init.py` | The safety check before work starts | Checks the project works. Prints `OK`, or `FAILED` and why |
| `harness/handoff.py` | The printer for the facts | Writes the top half of the handover note |

**How the two scripts work.** They are plain programs, not AI. Claude wrote them, but once written they run without Claude and follow fixed steps, so the same project always gives the same result. That is why the facts come from scripts and the notes from Claude.

`harness/init.py`, the safety check:

1. It looks in the `migrations` folder and counts the newest ends of the migration chain. If there isn't exactly one, it prints `FAILED` and the count, and stops.
2. It creates a brand-new, empty database in a temporary folder and runs every migration on it, from the first to the last. If one breaks, it prints `FAILED` and the error, and stops.
3. It starts the app on that new database (it may also ask the app's health page whether it's alive). If the app can't start, it prints `FAILED`, and stops.
4. If all three passed, it prints `OK`. The temporary database is thrown away: nothing in the project changes.

`harness/handoff.py`, the fact printer:

1. It asks git three questions: which branch am I on, what are the last five commits, which files are changed but not committed.
2. It reads the migration heads from the `migrations` folder.
3. It writes those answers, with the time, into the top half of `session-handoff.md`: it finds its own section and replaces only that, so Claude's notes stay untouched.

No AI and no memory: just git and the files. That's why it can't forget or make anything up.

Right now Claude ran the two scripts because you asked. In 2.2, hooks make them run by themselves.
All of these are committed with the chapter and stay on your laptop: don't push.

**While it builds** (🪟, on the instructor's screen): the instructor asks the finished version, in `teamtrack-final`. You don't need to send this. After class you can, in a second VS Code window on `teamtrack-final`:

```text
Show me session-handoff.md in this folder. Who writes the top half, and who writes the bottom half? Don't change anything.
```

### 2.2 Wire them into Claude Code: three hooks and a skill

```text
Now make Claude Code use them by itself, with hooks. When a session starts, it should run a script that first creates progress.md and session-handoff.md, empty and with their sections labelled, if either is missing, and then prints progress.md, session-handoff.md, the last few commits, the path of any active plan and what init.py says, so every new session begins with all of that already in its context. When a session ends, and before a conversation is compacted, it should run handoff.py, so the facts get written even if nobody asks. Some of us are on Windows and some on a Mac, so make the hooks work on both. Then make a /handoff skill for the end of a session: update the active plan and progress.md, write three notes in the handoff, what you were doing, what's left and what to watch out for, run handoff.py, and commit.
```

In Manual mode, Claude Code asks before it edits its own settings: read what it wants to add, then
allow it. In Auto mode a classifier decides instead of asking, and usually lets the edit through,
so when Claude has finished, ask:

```text
Show me what you added to .claude/settings.json.
```

Either way, you should see three hooks: `SessionStart`, `SessionEnd` and `PreCompact`.

### 2.3 Prove the hook works 🆕

Start a **new conversation**. Hooks load when a session starts.

```text
This is a fresh conversation, right? If you can see anything I said before this, stop and tell me. Otherwise, without opening any file: what do you already know about where this project stands, and how do you know it?
```

You should see Claude describe the progress file (Feature 1 done), the handoff and the `init`
result, and say they came from the session start. It read no file: the hook put them there.

If it knows nothing, the hook did not run. First check the folder:

```text
Which folder were you started in? If it isn't the teamtrack folder itself, say so: our hooks only run when you're started in teamtrack.
```

If Claude says it isn't in `teamtrack`: *File → Open Folder* → `teamtrack`, then a new
conversation, and send 2.3 again. If it is in `teamtrack`: type `/` and open *Hooks* to check that
`SessionStart` is listed, then send:

```text
The hook didn't run. Look at the hooks in .claude/settings.json: each one should run its script with uv from this project's folder, whichever folder you happen to be in, and it has to work in Git Bash on Windows as well as on a Mac. Fix it and tell me what you changed.
```

Then start a new conversation and ask again.

### 2.4 Session 1 of Feature 2: plan, do the first part, stop 🗺️

```text
/plan Feature 2, the ticket in docs/features/f2.md, will take us two sessions. Plan the whole feature and save the plan as docs/exec-plans/active/F2.md, good enough that someone could restart from that file alone. Today we only do the first part: the model, the one migration and the seed data. Stop there.
```

Check the plan names exactly **one** new migration file, and that it builds on the newest existing
one, `0001_initial` (the plan may call that its `down_revision`), then
approve. When Claude has written the plan file, the model, the migration and the seed, wrap up:

```text
/handoff
```

You should see the plan's first steps ticked, `progress.md` updated, three notes in the handoff,
a fresh machine summary, and a commit that Claude asks you to approve. Then read the notes:

```text
Read me the notes you just wrote in the handoff, word for word. Do they say what's already built, so the next session won't build it again?
```

A good set names the migration as already written. If yours doesn't, the plan's ticked steps and the
machine summary still show it, and the next session reads all three.

### 2.5 Session 2: an empty memory, and one short prompt 🆕

Start a **new conversation**. This session has never seen the plan, the ticket or the migration.

```text
This is a fresh conversation, right? If you can see anything I said before this, stop and tell me. Otherwise, continue Feature 2.
```

That is the whole prompt. You should see Claude start from the handoff and the progress file,
open `docs/exec-plans/active/F2.md`, and carry on with the endpoints, the board and the tests. It
does **not** write a migration: the handoff says one exists. This is a long build: give it
several minutes.

**While it builds** (🪟, on the instructor's screen): the instructor asks the finished version, in `teamtrack-final`. You don't need to send this. After class you can, in a second VS Code window on `teamtrack-final`:

```text
Show me the finished plan for Feature 2, in docs/exec-plans/done: just its headings, and the part that says where to restart from. Don't change anything.
```

### 2.6 Check it

```text
How many migration heads are there now, how many migration files did Feature 2 add, and what does init.py say? Then run the referee for Feature 2 and show me the verdict: referee.py in ../4-verification/referee, with F2. Don't open anything in that folder. Last, run the linter and fix anything it finds.
```

You should see one head, one new migration file, OK from `init.py`, and the referee's verdict on
**56 hidden tests**. If a hidden test fails, send the prompt from step 1.8 with the test's name.

### 2.7 Wrap up

```text
Feature 2 is finished. Move its plan to docs/exec-plans/done, if it isn't there already, then run the handoff skill.
```

---

## Check yourself

- [ ] A new conversation knows the project's state before it opens a file.
- [ ] There is **one** migration head, and Feature 2 added **one** migration file.
- [ ] `session-handoff.md` has a machine summary you did not write and notes Claude did.
- [ ] Feature 2 is committed, and its plan is in `docs/exec-plans/done/`.

---

## After class

**Remember**

- **A new session is a new colleague.** It is capable, and it has seen nothing. Write state for that reader.
- **Plan the stop.** A session that ends on purpose, with a handoff and a commit, beats one that runs until it is cut off.
- **Facts from git, notes from the agent.** Whatever a script can read, a script should write. The agent's notes are for what only it knows.
- **Read state, then run init, then code.** Two migration heads found before any code is a one-minute fix. Found after, it is a blocked deploy.
- **The plan is the restart point.** If you could not restart from the plan alone, the plan is not finished.

**An honest result.** In the measured version of this course, both arms passed this section 7 of 7:
no measurable difference on this ticket. State is a bet on work that spans sessions: long features,
small budgets, interruptions. Decide whether that is your situation before you build this layer
([old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content)).

**Common mistakes**

- Letting the agent write the facts. It will write what it believes, not what git says.
- A progress file nobody updates. Tie it to a ritual (`/handoff`) and a hook, or it drifts.
- A plan that lists goals but not the next step. The restart line is the part that gets used.
- Changing a hook and testing it in the same conversation. Start a new one.

**Try at home**

- Close VS Code in the middle of a feature, without `/handoff`. Open it again and send *Continue.* What did the machine summary save you, and what was missing?
- Add the failing-tests count to the machine summary. Keep `handoff.py` under a second: `SessionEnd` hooks get very little time.
- Read `claude-progress.txt` and `init.sh` in Anthropic's [autonomous-coding quickstart](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding), and compare them with your files.

---

## Sources

- [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Justin Young, Anthropic, 2025): the progress file, `init.sh`, "read the git logs and progress files to get up to speed", and why compaction alone is not enough.
- [Autonomous coding agent demo](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding) (Anthropic): that article's code. Open `prompts/` to see the session-start instructions.
- [Using PLANS.md for multi-hour problem solving](https://cookbook.openai.com/articles/codex_exec_plans) (Aaron Friel, OpenAI Cookbook, 2025): the exec plan, and the rule that a plan must be enough to restart from.
- [Claude Code: hooks](https://code.claude.com/docs/en/hooks): `SessionStart`, `SessionEnd`, `PreCompact`, and how a hook's output reaches Claude.
- [Claude prompting best practices: workflows across multiple context windows](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#workflows-across-multiple-context-windows).
- The finished version of this chapter: [`progress.md`](../teamtrack-final/progress.md), [`session-handoff.md`](../teamtrack-final/session-handoff.md), [`docs/exec-plans/`](../teamtrack-final/docs/exec-plans/), [`init.py`](../teamtrack-final/harness/init.py), [`handoff.py`](../teamtrack-final/harness/handoff.py), [`session_start.py`](../teamtrack-final/harness/session_start.py) and [the /handoff skill](../teamtrack-final/.claude/skills/handoff/SKILL.md).
- The same layer in the measured course: `section-2-state-lifecycle/` on the [old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content/section-2-state-lifecycle).
