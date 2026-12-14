# Harness engineering for coding agents, with Claude Code

A coding agent is a loop: send the history to the model, run the tool it asks for, repeat. The
**harness** is everything around that loop: what the agent knows, what it remembers, what it may
change, and what proves it is done.

In this course the agent is **Claude Code**, and you build its harness yourself, one layer per
chapter, on a small multi-tenant issue tracker called **TeamTrack**. You don't write Python by
hand. You tell Claude Code what to build, and you check what it built.

| The agent fails because… | The layer you build | Chapter |
|---|---|---|
| a rule exists, but it isn't in front of the agent when it matters | **Instructions**: a short map, docs on disk, a skill | 1 |
| a new session remembers nothing of the last one | **State**: progress, a plan, a handoff, a check before code | 2 |
| nothing checks which files the agent changes | **Scope and sandbox**: allowed paths, enforced by code | 3 |
| the agent says "done" and grades its own work | **Verification**: a gate, hidden tests, planted bugs | 4 |

Then, in chapter 5, you measure whether the harness earned its place: the same ticket, with and
without it.

## What is in each folder

| Folder | What you do there |
|---|---|
| [`0-setup/`](0-setup/README.md) | **Before the session.** Install the tools and check them: [Windows](0-setup/windows.md), [Mac](0-setup/mac.md). The session opens here too: the check, a branch for the day, and a first look at TeamTrack |
| [`1-instructions/`](1-instructions/README.md) | Turn a 900-line `CLAUDE.md` into a map, docs and a skill, with a script that keeps them honest. Build Feature 1 |
| [`2-state-and-sessions/`](2-state-and-sessions/README.md) | Progress, an exec plan, a handoff, and hooks that load them. Build Feature 2 across two sessions |
| [`3-scope-and-sandbox/`](3-scope-and-sandbox/README.md) | One feature at a time, allowed paths checked on every tool call, the sandbox. Build Feature 4 inside its scope |
| [`4-verification/`](4-verification/README.md) | A gate on "done", a referee with hidden tests, planted bugs, an independent reviewer |
| [`5-measure-it/`](5-measure-it/README.md) | One A/B: a bare arm against the harness arm, judged the same way |
| [`teamtrack/`](teamtrack/README.md) | **The codebase you work in.** Open this folder in VS Code |
| [`teamtrack-final/`](teamtrack-final/README.md) | The finished version, to read and compare with. Don't work in it, and don't copy from it |

Each chapter's README has the class notes, every prompt you give Claude Code, what you should see,
notes for after class, and the sources. Helper files a chapter needs are in that chapter's folder.

---

## Setup (before the session: about 15 minutes)

Follow the page for your computer. Both end with the same check.

- **[Windows 10 or 11](0-setup/windows.md)**
- **[Mac](0-setup/mac.md)**

You need:

- **VS Code** with the **Claude Code** extension, signed in. Any paid Claude plan works, and so does
  an Anthropic API key. There is nothing else to pay for: TeamTrack calls no model and needs no key.
- **Git.** On Windows, [Git for Windows](https://git-scm.com/downloads/win): Claude Code runs its
  shell commands and its hooks through Git Bash.
- **uv**, which installs Python 3.12 and every library into the project folder.

Then make a new, empty folder for the course, in the folder where you keep your projects, open it
in VS Code, and give Claude Code [prompt 0.1](0-setup/README.md#get-the-course-on-a-branch-for-the-day).
It gets the course into that folder, with the latest `main`, on a branch named with the date. Then
open the `teamtrack` folder inside it and run the check, prompt 0.2: it must end with
**`144 passed`**. The tests need no network and no key, and take about 5 seconds.

From then on, open the **`teamtrack`** folder in VS Code, not the outer folder; prompt 0.1 is the
only one you give in the outer folder. Claude Code works on the folder
you open, and the project's `.claude/` settings only apply there. The outer folder also holds the
finished solution and the referee's hidden tests, which Claude should not see. Prompt 0.2 checks
this: if you're still in the outer folder, Claude stops and tells you.

---

## How the chapters work

- **Every step is a prompt for Claude Code.** Copy the box into the Claude Code panel. The prompts
  are written the way you would say them: they say what you want and why, and leave the commands to
  Claude. Claude runs the commands, so you never type one. There is one exception, in chapter 5: the A/B is started by hand in
  a terminal, because it runs Claude Code twice for many minutes. In class, only the instructor runs it.
- 🗺️ means **Plan mode**. Those prompts start with `/plan`, which switches Claude Code to Plan mode
  as you send them: Claude can read and think, but it can't change a file. Plan mode ends with a
  question. Approve the plan and Claude starts building (in Auto mode, choose **Yes, and use auto mode**,
  so you stay in Auto), or choose **No, keep planning**. On steps
  that only explore, always choose No, keep planning (or press `Esc`). To leave Plan mode
  afterwards, use the mode selector under the prompt box.
- 🆕 means **start a new conversation first** (the `+` in the Claude Code panel). You do this after
  you add or change a hook, so it loads, and whenever the chapter wants a session with an empty
  memory. **A step without 🆕 continues in the conversation you are already in.**
- **Skills and subagents** you create appear by themselves within a few seconds. If a skill does
  not, type `/reload-skills`.
- **Your work goes on a branch of its own.** The session's first prompt
  ([0.1](0-setup/README.md#get-the-course-on-a-branch-for-the-day)), given in your course folder,
  pulls the latest `main` and makes one, named with the date. `main` stays exactly as it is on
  GitHub.
- 🪟 marks a prompt the **instructor** sends in a second window, open on `teamtrack-final`, to show
  the finished version while your build runs. **You don't need to send these, or open a second
  window:** watch the instructor's screen. To try them after class: *File → New Window*, then
  *File → Open Folder* → `teamtrack-final`.
- **Commit at the end of each chapter,** except chapter 3: its work is committed at the end of
  chapter 4, once it has been checked. Later chapters compare your work against the last commit.
  Claude Code asks before it commits: that is a rule in `.claude/settings.json`.
- **Commit, but don't push.** Everything you build, the harness files, `progress.md`,
  `session-handoff.md` and the plans included, is committed like code, on today's branch, and stays
  on your laptop. The course repository on GitHub is the instructor's: don't push to it. (At work,
  the rule is: share the tools, keep the notes personal. Push the tools: the scripts in `harness/`,
  the hooks in `.claude/settings.json`, the skill and the map. Keep the notes, and `feature_list.json`, out of the shared
  repository with `.gitignore`: `session-handoff.md`, `progress.md`, the plans in
  `docs/exec-plans/`, and `feature_list.json`. The tools create the notes for each person: at the start of a conversation, the
  start-of-session script makes both notes, empty and labelled, when they are missing.)

| Ask Claude Code | It runs |
|---|---|
| *Run the tests.* | `uv run pytest` (about 5 seconds) |
| *Check the layering.* | `uv run lint-imports` |
| *How many migration heads are there?* | `uv run alembic heads` |
| *Run the referee for Feature 1: referee.py in ../4-verification/referee, with F1.* | `uv run python ../4-verification/referee/referee.py F1` |
| *Undo the edits you made in your last answer by reversing them yourself, not by restoring files from git, and change nothing else.* | reverses its own edits from that answer, and deletes the files it created |

| If… | then… |
|---|---|
| `uv` is not found | open a new terminal, and restart VS Code, after installing it |
| Claude asks permission for every test run | VS Code is open on the outer folder: open `teamtrack`, and trust the folder when asked |
| Claude says it couldn't commit, or couldn't edit `harness/` or `.claude/` | you didn't allow it: say *Yes, go ahead*, then allow. In Auto mode, when Claude's answer ends, Claude Code asks you about the blocked action: allow it |
| prompt 0.1: Claude says today's branch already exists | you made it earlier today: stay on it |
| a hook you just made does nothing | start a new conversation; if it still does nothing, type `/`, open **Hooks** and check it is listed |
| a hook fails on Windows with "command not found" | Git for Windows is missing: hooks run in Git Bash |
| Claude does not see a new skill | type `/reload-skills` |
| the scope guard blocks something you want | you decide: edit `feature_list.json` yourself (Claude can't: the guard protects it), or tell Claude no |
| the gate keeps refusing | read its message: it names the check that failed. After three refusals it lets the session stop |

### If a step goes wrong

In the same conversation, undo that step, then run its prompt again:

```text
Undo the edits you made in your last answer by reversing them yourself, not by restoring files from git, and change nothing else.
```

Don't ask Claude to undo every uncommitted change, or to restore files from git: in chapters 3 and 4
nothing is committed until the end of chapter 4, so that would undo chapter 3 as well.

If you fall a whole chapter behind, pair with a neighbour and follow on their screen. Each chapter
builds on the ones before (chapter 3's hooks are set up like chapter 2's, and chapter 4's gate runs
chapter 1's checker and chapter 2's init), so if you skipped a chapter, follow the instructor's
screen for the rest of the day and build it yourself after class. Don't copy from `teamtrack-final`: building it yourself, through Claude Code,
is the point.

---


## Taking it to work

The rule: share the tools, keep the notes personal.

| What the course builds | Where it lives | At work: commit and push? | Why |
|---|---|---|---|
| The map | `CLAUDE.md` | **Yes** | Everyone's Claude needs the same map |
| The rules | `docs/` (not the plans) | **Yes** | Team knowledge, like code |
| The skills and the reviewer | `.claude/skills/`, `.claude/agents/` | **Yes** | Team how-tos |
| The settings: permissions and hooks | `.claude/settings.json` | **Yes** | That's what makes the hooks run for everyone |
| The scripts | `harness/` | **Yes** | The tools themselves |
| The notes | `progress.md`, `session-handoff.md`, the plans in `docs/exec-plans/active/` and `done/` | **No**: list them in `.gitignore` | One person's working memory; the start-of-session script creates them when missing |
| What I'm working on now | `feature_list.json` | **No**: list it in `.gitignore` | One person's current ticket and its allowed files; two people on two tickets would fight over one shared file |
| Personal settings, scratch files | `.claude/settings.local.json`, `.harness/` | **No** (already ignored) | Personal |

What a developer does by hand, and only this:

1. **Once per laptop:** install Claude Code and uv (and Git for Windows on Windows), clone the repository, open it in VS Code, and say yes to "trust this folder".
2. **For each ticket:** make a branch, and write `feature_list.json` yourself: the ticket, the files it may change, the current commit as its base, and `passes: false`. Claude can't: the scope guard refuses every edit to that file.
3. **At the end of a work session:** type `/handoff`.

Everything else is automatic. When a conversation starts, Claude Code reads `.claude/settings.json` and runs the hooks listed there: the start-of-session script (creates missing notes, then shows the state), the scope guard before every edit, the command guard around every shell command, the gate every time Claude finishes an answer, and `handoff.py` when a conversation ends. The tools are updated like code: edit, review, push; everyone else gets them when they pull, and starts a new conversation so new hooks load.
## Where this comes from

The four layers, and most of the ideas inside them, come from three articles. Each chapter links
the parts it uses.

- [Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/) (OpenAI, February 2026): a map instead of a manual, docs as the system of record, rules enforced by code.
- [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Anthropic, November 2025): a feature list, a progress file, `init.sh`, one feature per session. Its code is the [autonomous-coding quickstart](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding).
- [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps) (Anthropic, March 2026): why an agent must not grade its own work.

Two repositories you can open next to this one:

- **The measured version of this course**, on this repository's
  [`old-content` branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content)
  (originally [ANI-IN/harness-engineering-session](https://github.com/ANI-IN/harness-engineering-session)).
  It wraps a small agent of its own in the same four layers, runs every layer as an A/B on the same
  TeamTrack, and publishes the counts. TeamTrack, its tickets, the 900-line manual and the hidden
  tests in this course come from there.
- **[policyBazaar-multiAgent](https://github.com/singhsidhukuldeep/policyBazaar-multiAgent)**: the
  earlier session, where Claude Code improved a multi-agent system chapter by chapter. Its
  chapter 3 (checking AI-written code with `/self-verify` and a review panel) is the long version
  of this course's chapter 4.
