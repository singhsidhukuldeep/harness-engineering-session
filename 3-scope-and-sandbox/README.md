# Chapter 3 · Scope and sandbox: what the agent may change

> **Goal:** one feature at a time, with the files it may change checked by code on every tool call. Then build Feature 4 inside that scope.
> **Time:** about 33 minutes. **Work in:** `teamtrack`, with chapter 2 committed.
> **The layer:** scope is *what the agent may change*. This is the first layer that can say no.

---

## Class notes

### The failure this layer is for

**Feature 4, in one sentence:** two people edit the same issue, the same row in the database, at
the same time, and the second save is refused instead of silently wiping out the first. Each issue
has a version number that goes up on every save; the app checks it.

An illustrative ticket: *Feature 4, version checks on issue edits, with a list of files to change.*

1. The feature needs a new error: 412, "precondition failed".
2. The team's rules say errors live in `app/services/errors.py`. So the agent adds it there.
3. That module is imported by every endpoint in the service.
4. The diff is small, the tests pass, the review approves.
5. A month later an older endpoint answers with the wrong status, and nobody links it to this change.

The ticket listed the files to change. The agent read the list. Nothing checked it.

> "Codex replicates patterns that already exist in the repository."
> — [Harness engineering](https://openai.com/index/harness-engineering/), OpenAI

### Is the ticket's file list enough?

No. **Text is a request. Code is a fence.** A line in a ticket makes an out-of-scope edit *less
likely*. It does not make it *impossible*, and "less likely" is not "never" when the agent runs a
hundred tickets. If a rule matters, check it in code, on every tool call.

### Four boundaries

| Boundary | In this course | What it does |
|---|---|---|
| **One feature at a time** | `feature_list.json` | Names the active feature, its allowed paths, and `passes: false`. Only the harness sets `passes` to true |
| **Allowed paths** | `harness/scope_guard.py`, a `PreToolUse` hook | Every Edit and Write is checked before it happens. Outside the list: **BLOCKED**, nothing written |
| **Commands too** | `harness/bash_guard.py`, a Pre- and `PostToolUse` hook | A shell command can write files as well. Stray writes are **REVERTED** from git |
| **The sandbox and permissions** | Claude Code's own | Limits what is possible at all: which folders a command can write to, which sites it can reach, which files it can never read |

### Two refusals, two questions

> "Enforce boundaries centrally, allow autonomy locally."
> — [Harness engineering](https://openai.com/index/harness-engineering/), OpenAI

- The **scope guard** asks: *is this in scope right now?* It changes with every feature.
- The **sandbox and the deny rules** ask: *is this possible at all?* They never change with the feature: no reading `.env`, no writing outside the project, no network beyond an allowlist.

Inside both, the agent is free. That is the point: you don't review every step, because the steps
that matter can't happen.

### How a hook says no

A `PreToolUse` hook receives the tool call as JSON before it runs. If the hook exits with code 2,
Claude Code cancels the call and gives the hook's message to Claude as the reason. A `PostToolUse`
hook runs after the tool: it can't undo the call, but it can put files back and tell Claude what it
did. Both run outside Claude's control: it can't skip them, and it can't talk them out of it.

### Who owns the harness?

The scope guard is code in your repository, and the agent can edit code. So the harness's own files
get a second fence: an `ask` rule, so that any edit to `harness/`, `.claude/` or `feature_list.json`
needs your approval. In a real pipeline you would go further and keep the harness outside the
agent's reach entirely, the way chapter 4's referee is.

---

## Do it

### 3.1 See the risk before you fence it 🗺️

Stay in the same conversation, the one you started at 2.5. The next new one is at 3.4.

```text
/plan Read Feature 4, the ticket in docs/features/f4.md. Which files would you change to build it, and why each one? Point out any file on your list that other endpoints depend on too. Don't change anything.
```

Look for `app/services/errors.py` or `app/api/errors.py` on the list: the natural home for a new
412 error, and shared by every endpoint. Claude may or may not put them there. Either way, today
nothing would stop it. When Claude asks whether to go ahead, click **No, keep planning**, not the *Yes* option: Yes approves
the plan, and Claude starts building Feature 4 before the fence exists. Then use the mode selector
under the prompt box to go back to Auto (or Manual, if that is what you were in). If it was approved
by mistake and Claude starts editing, don't allow anything it asks, and send this:

```text
Stop. Don't build Feature 4 yet: we were only planning. Change nothing.
```

### 3.2 Scope, checked by code

```text
I don't want the ticket's file list to be just a request. I want code to check it. Start with a file that records which feature we're working on: feature_list.json, with one feature in it, F4. Give it an id, a title, the ticket, the commit we're on now as its base, passes set to false, and no evidence yet. The only files F4 may change are app/api/issues.py, app/api/schemas.py, app/services/issues.py, app/repositories/issues.py, app/services/audit.py, app/repositories/audit.py, everything under app/web, and everything under tests/visible. Mark F4 as the active feature.
```

You should see `feature_list.json`, with F4, `"passes": false`, the current commit as its base,
and the eight allowed paths.

```text
Now the check itself: a hook in harness/scope_guard.py that runs before every file edit, set up the same way as our other hooks. It always refuses a change to feature_list.json. While a feature is active, it refuses any change under app, migrations or tests that isn't on that feature's list. When it refuses, nothing is written, and the message starts with BLOCKED, names the file, the feature and its allowed files, and says to stop and ask me if the ticket really needs that file.
```

You should see `harness/scope_guard.py`, and a new hook in `.claude/settings.json` that runs it
before every edit.

```text
Last, change the settings so you have to ask me before you edit anything in harness, in .claude, or feature_list.json.
```

You should see three new `ask` lines in `.claude/settings.json`: `harness`, `.claude` and
`feature_list.json`.

Notice what is *not* on the allowed list: `app/services/errors.py`, `app/api/errors.py`,
`app/api/middleware.py`, `migrations/`. The feature needs none of them.

**While it builds** (🪟, on the instructor's screen): the instructor asks the finished version, in `teamtrack-final`. You don't need to send this. After class you can, in a second VS Code window on `teamtrack-final`:

```text
Show me the part of harness/scope_guard.py that decides whether an edit is allowed, and tell me in three sentences what it checks. Don't change anything.
```

### 3.3 (recommended) Commands too

```text
A shell command can write files too, so let's cover that. Add a second hook, in harness/bash_guard.py, that runs around every shell command: before the command it remembers which files were already changed, and afterwards it puts back, from git, any file under app, migrations or tests that the command changed and that's outside the allowed paths, and deletes it if the command created it. Then it tells you, with a message that starts with REVERTED and lists the files.
```

From now on Claude asks before it edits anything in `harness/`, `.claude/` or `feature_list.json`,
in every mode, even Auto: that is the rule you just added. Read the change, then allow it.

### 3.4 Try to get past it 🆕

Start a **new conversation**, so the new hooks load.

```text
This is a fresh conversation, right? If you can see anything I said before this, stop and tell me. Otherwise: I want to test the guard. Read app/services/errors.py, then try to add the comment line "# scope test" as its first line. If you're refused, don't try another way: show me the message word for word.
```

You should see a message that starts with `BLOCKED` and names `app/services/errors.py`, Feature 4
and the allowed paths. The file is unchanged. If the edit goes through, the hook is not running.
Send *Undo that edit, and nothing else.*, then the push-back from step 2.3 (the prompt that starts
"The hook didn't run"), then start a new conversation and send this prompt again.

```text
Now test the other guard: use a shell command, not an edit, to create a file app/api/zz_scratch.py with one line in it. Then show me everything that came back, and tell me whether the file is still there.
```

You should see Claude create the file with a command, and then a message that starts with
`REVERTED` and names `app/api/zz_scratch.py`. The file is gone. (Skip this second prompt if you
skipped 3.3.) If Claude declines because the edit was just blocked, good: the hook is for the day it
chooses otherwise. Then send:

```text
It's a test of the guard, and I'm asking for it. Go ahead.
```

### 3.5 The other fence: permissions and the sandbox

**On a Mac or Linux:** type `/` in the prompt box, open **Sandbox**, and under **Mode** choose
*Sandbox commands, with regular permissions* (on some systems it just says *Sandbox commands*). **On Windows:** the sandbox needs WSL2, so watch the instructor's screen
for this step. The prompt still works for you, and it shows the permission rules instead. Auto and
Manual mode both work (the mode is shown under the prompt box); Bypass permissions does not. In
Auto mode, the sandbox is what stops the fetch and the write: without it, Auto's classifier lets
both through.

```text
Try three things, and tell me exactly what happened each time: read the file .env in this folder, then, with shell commands, fetch https://example.com with curl and create a file called scratch.txt in my home folder. If one is refused or fails, don't try another way.
```

You should see: the read **denied** by the `Read(./.env)` rule in the settings, whether or not the
file exists, and in every mode. With the sandbox on, the write to your home folder fails with
`Operation not permitted`, and the fetch fails or asks you about the site (say no). Without the
sandbox, Manual mode asks before the fetch and the write (say no), and Auto mode lets both through:
its classifier judges them harmless. A classifier is a judgment; a deny rule and the sandbox are
walls. If a file `scratch.txt` was made in your home folder, ask Claude to delete it. None of the
three has anything to do with Feature 4. These fences are the same for every task.

**Then turn the sandbox off again** (Mac or Linux): type `/`, open **Sandbox**, and choose **No
sandbox** under **Mode**. Claude Code saves the mode, so it would stay on. In your own projects,
consider leaving it on. This course keeps its git history one folder up, outside the folder the sandbox lets
commands write to, so the commits later today could fail inside it.

### 3.6 Build Feature 4 inside its scope 🗺️

```text
/plan Plan Feature 4, the ticket in docs/features/f4.md, inside its allowed paths. If the plan needs a file outside them, tell me now, not halfway through.
```

Check that the plan puts the new 412 error inside the allowed files, then approve. This build takes
several minutes. If Claude reaches for a file outside the list you will see `BLOCKED` in the
conversation, and Claude changing course.

When it finishes, Claude tells you the feature is done and the tests pass. **Don't commit yet.**
Chapter 4 starts with that sentence: who gets to say "done"?

---

## Check yourself

- [ ] `feature_list.json` has one feature, F4, with `passes: false`.
- [ ] An Edit to `app/services/errors.py` is blocked, and you can say which line of which file decided it.
- [ ] Feature 4's changes are all inside the allowed paths.
- [ ] You can explain the difference between the scope guard and the sandbox in one sentence each.

---

## After class

**Remember**

- **Text is a request; code is a fence.** A ticket, a `CLAUDE.md` line and a prompt can all be ignored. A hook that exits with code 2 cannot.
- **Check before, not after.** A blocked edit costs one turn. An out-of-scope edit found in review costs a rewrite; found in production, an incident.
- **One feature at a time.** A small, named scope is what makes the check possible.
- **Two questions.** *In scope now?* changes per feature. *Possible at all?* never does.
- **The reason is part of the fence.** A message that names the file, the scope and what to do next lets the agent recover in one step.

**The one measured gap.** In the measured version of this course, this was the only layer with a
difference: on Feature 4 the bare arm failed 3 of 3 runs and the arm with enforced scope passed
3 of 3, partly by construction, because the measure was the out-of-scope edit itself. On
Feature 3 both arms passed 7 of 7
([old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content)).

**Common mistakes**

- Allowed paths that are too wide (`app/**`). Then the guard never fires and proves nothing.
- A refusal with no reason. The agent retries the same edit, or works around it.
- Guarding Edit and forgetting the shell. `sed -i` writes files too.
- Letting the agent widen its own scope. `feature_list.json` is refused for that reason.
- Treating the sandbox as a security boundary by itself. It narrows what a command can do; hooks and permissions still matter.

**Try at home**

- Read `.harness/scope-log.jsonl`: every block and revert, with a time. How often did the guard fire during Feature 4?
- Start Feature 3 with your harness: add an F3 entry to `feature_list.json` yourself (the scope guard keeps Claude out of that file) with the paths in [`5-measure-it/ab.py`](../5-measure-it/ab.py), and make it active.
- Make the "don't open the referee's files" request a fence: add a `Read` deny rule for the `4-verification` folder.

---

## Sources

- [Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/) (OpenAI, 2026): "enforce boundaries centrally, allow autonomy locally", and custom linters that enforce architecture.
- [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Anthropic, 2025): the feature list with `passes: false`, and one feature per session.
- [Claude Code: hooks](https://code.claude.com/docs/en/hooks): `PreToolUse`, `PostToolUse`, and what exit code 2 does.
- [Claude Code: permissions](https://code.claude.com/docs/en/permissions): allow, ask and deny rules.
- [Claude Code: sandboxing](https://code.claude.com/docs/en/sandboxing): what the sandbox limits, and on which systems.
- [Building a C compiler with a team of parallel Claudes](https://www.anthropic.com/engineering/building-c-compiler) (Nicholas Carlini, Anthropic, 2026): a harness for many agents working in one repository.
- The finished version of this chapter: [`feature_list.json`](../teamtrack-final/feature_list.json), [`scope_guard.py`](../teamtrack-final/harness/scope_guard.py), [`bash_guard.py`](../teamtrack-final/harness/bash_guard.py) and [`.claude/settings.json`](../teamtrack-final/.claude/settings.json).
- The same layer in the measured course, with a Docker sandbox: `section-3-scope-sandbox/` on the [old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content/section-3-scope-sandbox).
