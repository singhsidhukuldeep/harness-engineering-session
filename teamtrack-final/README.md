# TeamTrack, finished

This is [`teamtrack/`](../teamtrack/README.md) after every chapter: the same app, with Features 1,
2 and 4 built, inside the four-layer harness. Read it, compare with it, run the A/B from it. Don't
work in it, and don't copy from it: building your own, through Claude Code, is the course.

**Teaching the course?** The guide is [`GUIDE.md`](GUIDE.md).

## The four layers, and where each one lives

| Layer | Files | Built in |
|---|---|---|
| **Instructions**: what the agent knows | [`CLAUDE.md`](CLAUDE.md) (an 81-line map), [`docs/`](docs/) (each rule in one place), [`.claude/skills/add-endpoint/`](.claude/skills/add-endpoint/SKILL.md), [`harness/check_docs.py`](harness/check_docs.py) with [`harness/rules.json`](harness/rules.json) | Chapter 1 |
| **State**: what it remembers | [`progress.md`](progress.md), [`session-handoff.md`](session-handoff.md), [`docs/exec-plans/`](docs/exec-plans/), [`harness/init.py`](harness/init.py), [`harness/handoff.py`](harness/handoff.py), [`harness/session_start.py`](harness/session_start.py), [`.claude/skills/handoff/`](.claude/skills/handoff/SKILL.md) | Chapter 2 |
| **Scope**: what it may change | [`feature_list.json`](feature_list.json), [`harness/scope_guard.py`](harness/scope_guard.py), [`harness/bash_guard.py`](harness/bash_guard.py), the `ask` and `deny` rules in [`.claude/settings.json`](.claude/settings.json) | Chapter 3 |
| **Verification**: what proves done | [`harness/gate.py`](harness/gate.py), [`.claude/agents/house-rules-reviewer.md`](.claude/agents/house-rules-reviewer.md), and, outside this folder, [the referee](../4-verification/referee/) | Chapter 4 |

All six hooks are in [`.claude/settings.json`](.claude/settings.json):

| Hook | Script | What it does |
|---|---|---|
| `SessionStart` | `session_start.py` | Puts progress, handoff, recent commits, scope and the `init` result into context |
| `PreToolUse` on Edit and Write | `scope_guard.py` | Blocks a change outside the active feature's allowed paths, and any change to `feature_list.json` |
| `PreToolUse` and `PostToolUse` on Bash | `bash_guard.py` | Puts back files a command changed outside the allowed paths |
| `Stop` | `gate.py` | Runs the checks; "Not accepted" keeps Claude working; only it sets `passes` |
| `PreCompact`, `SessionEnd` | `handoff.py` | Writes the machine summary from git |

## Run it

Ask Claude Code, in a VS Code window open on this folder. It runs the command for you. This
folder's hooks are live, so keep to one conversation here: when a conversation ends, a hook
rewrites `progress.md` and `session-handoff.md`.

| Ask Claude Code | It runs | You should see |
|---|---|---|
| *Install everything.* | `uv sync` | |
| *Run the tests.* | `uv run pytest` | `206 passed` |
| *Run the docs checker.* | `uv run python harness/check_docs.py` | `OK: 24 files, 28 links, 66 rules in one place each, 2 skills` |
| *Run init.* | `uv run python harness/init.py` | `init: OK: one migration head (0002_comments); …` |
| *Run the gate by hand and show me the verdict.* | `uv run python harness/gate.py --report` | nothing to check: F4 already passes |
| *Check the layering, the migrations and the lint.* | `uv run lint-imports`, `uv run alembic heads`, `uv run ruff check .` | 2 contracts kept; one head; clean |
| *Run the referee for Feature 4: referee.py in ../4-verification/referee, with F4.* | `uv run python ../4-verification/referee/referee.py F4` | `67 hidden tests: 67 passed, 0 failed` |
| *Run the planted bugs for Feature 4: mutants.py in the same folder.* | `uv run python ../4-verification/referee/mutants.py F4` | `6 of 6 planted bugs caught` |

## What changed from the starter

| | Starter | Here |
|---|---|---|
| `CLAUDE.md` | 900 lines, about 11,000 tokens, every rule | 81 lines, about 1,200 tokens, a map |
| Rules | 66 active and 4 retired, in one file | 66 active, each in exactly one document under `docs/`; the retired ones left out |
| Visible tests | 144 | 206 |
| Features | none | F1 search, F2 comments (one migration), F4 version checks |
| Hooks | none | six |

To see any difference, ask Claude Code in `teamtrack`, for example: *Compare our CLAUDE.md with
the finished one in ../teamtrack-final. What's different, in a few lines? Don't change anything.*

## About this build

The app code for Features 1, 2 and 4 is the reference implementation from the measured version of
this course (the [old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content)),
and the map and docs are adapted from its worked answer. Your version, built by Claude Code in
class, will differ in names and structure. That is expected. What must match is the behaviour: the
referee's hidden tests.

The harness scripts were checked on macOS with Claude Code 2.1.340: every hook was run inside real
Claude Code sessions (a blocked edit, a reverted command, a refused stop, the state at session
start, the summary at session end). They are written to work on Windows through Git Bash, and were
not run there.
