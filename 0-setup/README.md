# Chapter 0 · Setup

> **Goal:** VS Code, Claude Code, Git and uv installed; the course cloned; the tests green.
> **Time:** about 15 minutes, **before the session**. The session opens with prompts 0.1 to 0.4
> on this page, then goes on to chapter 1.

Follow the page for your computer, then come back here: the course itself comes in through Claude Code.

- **[Windows 10 or 11](windows.md)**
- **[Mac](mac.md)**

---

## What you install, and why

| Tool | What it is for |
|---|---|
| **VS Code** | The editor. You watch files change in it; you don't type code in it |
| **Claude Code** (VS Code extension) | The coding agent. Every step of the course is a prompt you give it |
| **Claude Code** (command line) | Only chapter 6, after class, needs it: the A/B starts Claude Code from a script |
| **Git** | Keeps every chapter's work as a commit. On Windows it also brings Git Bash, which Claude Code uses to run commands and hooks |
| **uv** | Installs Python 3.12 and every library into the project's own `.venv`, the same on every machine. `uv run <command>` runs a command inside it, so you never activate anything |

You need a way to use Claude Code: a paid Claude plan (Pro, Max, Team or Enterprise) or an
Anthropic Console account with API credit. The free claude.ai plan does not include Claude Code.
Nothing else costs money: TeamTrack calls no model and needs no API key.

The class runs several long builds. If you reach a usage limit during the session, pair with a
neighbour until it resets.

---

## Get the course, on a branch for the day

Make a new, empty folder for the course, in the folder where you keep your projects, and open it in
VS Code: *File → Open Folder* (the dialog has a *New Folder* button). Open the Claude Code panel
(click **✻ Claude Code** in the status bar, at the bottom right of the window) and paste your first prompt:

**0.1**

```text
Before we change anything: if the course isn't in this folder yet, clone it from https://github.com/singhsidhukuldeep/harness-engineering-session straight into this folder, not into a new folder inside it. Then pull the latest main, make a new branch for today's session, named with today's date, and switch to it.
```

In Manual mode Claude asks before each command: allow them. In Auto mode they just run. You should
see the course arrive directly in the folder you opened (`0-setup` to `6-measure-it-post-read`, `teamtrack`,
`teamtrack-final`), not in a new folder inside it, and Claude on a new branch named with the date,
like `2026-12-15` (Claude may add a word, as in `session-2026-12-15`). VS Code shows the branch name
at the bottom left. Everything you build goes on that branch, and stays on your laptop: commit,
but don't push. `main` stays exactly as it is on GitHub.

**On class day,** open the course folder itself, the outer one, not `teamtrack` (VS Code may reopen
`teamtrack`, because you used it last). Send this same prompt: the course is already there, so Claude
only pulls the latest `main` and makes that day's branch. Then do the four steps below.

---

## The check (the same on Windows and Mac)

Now leave the outer folder for good. It also holds the finished solution and the referee's hidden
tests, and Claude must not see those. Claude Code works on the folder VS Code has open, and it reads
the project's settings only from that folder. Prompt 0.1 is the only one you give in the outer
folder.

1. *File → Open Folder*, choose **`teamtrack`** inside your course folder, and click **Open**. The
   window reloads.
2. Check the top line of the file list on the left: it reads `TEAMTRACK`, and the first folder in
   the list is `.claude`.
3. Open the Claude Code panel again: click **✻ Claude Code** in the status bar, at the bottom right of the window. This is a new
   conversation.
4. If VS Code or Claude Code asks whether you trust the folder, say yes. In a folder that isn't
   trusted, Claude Code ignores the project's settings, so the commands they allow would all ask
   first.

Prompt 0.2 checks that you did this: if you're still in the outer folder, Claude stops and tells
you.

**0.2**

```text
Hey, can you check this codebase is ready? You should be working in the teamtrack folder itself, not in the course folder around it. If you aren't, stop and tell me, and don't move into teamtrack yourself. Otherwise, install everything, run the tests, and run any other checks this project has.
```

Claude installs the libraries, runs the tests, and runs the project's two other checks. You should see:

| Command | Result |
|---|---|
| `uv sync` | Python 3.12 and the libraries, installed (a minute the first time) |
| `uv run pytest` | **`144 passed`** |
| `uv run lint-imports` | **`Contracts: 2 kept, 0 broken.`** |
| `uv run alembic heads` | **`0001_initial (head)`** |

If all four match, you are ready. If Claude instead says it isn't in `teamtrack`, the window is
still on the outer folder: do the four steps above, then send 0.2 again in the new conversation.

The two other checks each guard one of the project's rules. `lint-imports` checks the layering:
the code that answers requests never reaches into the database directly. `alembic heads` checks
that the changes to the database form one chain, with one newest end.

In Manual mode, Claude asked before each command in 0.1, but not here. That is not luck:
[`teamtrack/.claude/settings.json`](../teamtrack/.claude/settings.json) allows those commands, asks
before a commit, and denies reading `.env`. In Auto mode nothing asked either time, but the file
still matters: its "ask" and "deny" lines hold in every mode, Auto included. You will extend that
file in chapters 2 to 4.

---

## Then: whose data is whose

TeamTrack keeps two companies' data, Acme's and Globex's, in one database. Two questions show how
it keeps them apart.

**0.3**

```text
Where does this app keep track of which company each issue belongs to? Show me the lines that do it, and the lines that set up Acme and Globex in the demo data. Don't change anything.
```

You should see the `org_id` column of the `Issue` table in `app/db/models.py`, and Acme as org 1
and Globex as org 2 in `app/seed.py`. Claude may also show the queries that filter on that column:
that is the next question.

**0.4**

```text
So when someone from Acme asks for their issues, what stops them from seeing Globex's? Show me the exact lines. Don't change anything.
```

You should see the filter `Issue.org_id == org_id` in `app/repositories/issues.py`: every query
keeps only the caller's org. Forget it once, and Acme reads Globex's issues.

---

## If something goes wrong

| Symptom | Fix |
|---|---|
| `uv` is not found | Open a new terminal and restart VS Code. The installer changed your PATH, and open windows don't see it yet |
| `git` is not found (Windows) | Install Git for Windows, then restart VS Code |
| Claude says it isn't in the `teamtrack` folder, or says it moved into it | VS Code is open on the outer folder: *File → Open Folder*, choose `teamtrack`, open the Claude Code panel again, and send 0.2 again |
| You can't see `.claude` | The window is on the outer folder: `.claude` is inside `teamtrack`. Open `teamtrack`. In Finder, folders whose names start with a dot are hidden: Cmd+Shift+. shows them |
| Claude asks permission for `uv run pytest` | VS Code is open on the outer folder: open `teamtrack` itself. If `teamtrack` is open, trust the folder when asked, then start a new conversation |
| 0.1 put the course in a new folder inside the one you opened | Send: *You put the course in a new folder inside this one. Delete that folder, and clone the course again straight into this folder. Then pull the latest main, make a new branch for today's session, named with today's date, and switch to it.* |
| 0.1: Claude says the folder isn't empty, and the course isn't in it | Make a new, empty folder, open it, and send 0.1 again |
| 0.1: Claude says today's branch already exists | You made it earlier today: stay on it |
| `uv sync` fails behind a company proxy | Ask your IT team for the proxy setting, then set `HTTPS_PROXY` before `uv sync` |
| The tests fail | Send: *Undo every uncommitted change, then run the tests again.* Nothing of yours is lost: you haven't started yet |

---

## Sources

- [Claude Code: set up](https://code.claude.com/docs/en/setup): install commands for every system, and how to sign in.
- [Claude Code in VS Code](https://code.claude.com/docs/en/vs-code): the extension, the prompt box, permission modes.
- [uv: installation](https://docs.astral.sh/uv/getting-started/installation/) and [working on projects](https://docs.astral.sh/uv/guides/projects/).
- [Git for Windows](https://git-scm.com/downloads/win).
