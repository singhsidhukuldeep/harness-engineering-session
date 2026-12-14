# Teaching guide: harness engineering for coding agents, with Claude Code

This is the guide you teach from, top to bottom. Every box you need to copy is marked, so you never have to guess:

| Marker | What it means |
|---|---|
| 📋 **PROMPT: copy into Claude Code** | Copy the box right below it, exactly as it is, into the Claude Code panel. Claude runs any command for you. |
| 📋 … · 🗺️ **Plan mode** | The prompt starts with `/plan`, which puts Claude Code in Plan mode as you send it: Claude can read and think, but can't change any file. Plan mode ends with a question: approving the plan starts the edits (in Auto mode the button reads **Yes, and use auto mode**: choose it, so you stay in Auto); **No, keep planning** (or `Esc`) does not. On steps that only explore, always choose No, keep planning. Afterwards, switch the mode back with the mode selector under the prompt box. |
| 📋 … · 🪟 **in the `teamtrack-final` window** | Paste it into the Claude Code panel of your second VS Code window, the one open on `teamtrack-final`, while a build runs in `teamtrack`. These prompts only read. Keep one conversation there for the whole session: starting a new one ends the old one, and its end-of-session hook rewrites `progress.md` and `session-handoff.md` in `teamtrack-final`. If `git status` in `teamtrack` lists those two files, leave them out of commits. |
| 📋 … · 🆕 **start a new conversation first** | Before pasting, open a new Claude Code conversation (the `+` in the panel, or *Claude Code: Open in New Tab* from the Command Palette). You do this after a hook was added or changed, so it loads, and whenever the step needs a session with an empty memory. **A step without 🆕 continues in the conversation you are already in.** |
| ✍️ **BY HAND, not a prompt** | You do it yourself. Only one step in the whole guide: starting the A/B in a terminal (5.1), because it runs Claude Code twice for many minutes. |
| 🗣️ **Say** / 🗣️ **Say after** | What to tell the room before the step, and once the result has appeared. |
| 👀 **You will see** | What should appear. |
| 👉 **Do** | Something you do yourself outside the prompt box: choose an answer, click a menu, show a slide or a web page. Files are never opened by hand: a prompt shows them. |
| ⏳ **While it works** | What to say or show while Claude works. |
| 🙋 **Ask the room** | A question for the learners. |
| ↩️ **Push back** | A prompt to send when Claude's plan or result misses something. |
| 🔧 **Claude should run** | The commands or edits behind a prompt, for you only. The prompts ask in plain words and leave the commands to Claude. If Claude does something else that gets the same result, let it. |
| 🖥️ **Slide** | Switch your screen share to the deck and show this slide. A step with no 🖥️ line has VS Code on screen. Numbers are from your 77-slide deck, and [Appendix G](#g-mapping-to-your-slides) maps every slide. In presenting mode, type a slide's number and press Enter to jump to it. |
| ⚠️ **Not in the repo** | A file, number, tool or word on a slide that comes from the older version of this course and is **not in this repo**. You can't show it, so don't look for it: the line says what to say instead |

Every 📋 prompt in the chapters is identical to the learners' chapter README, with the same number (prompt 2.4 here is prompt 2.4 in `2-state-and-sessions/README.md`), so you and the room are always on the same box. The ↩️ push-back prompts are in the learners' README too. The 🪟 prompts are in the learners' README too, marked optional. Only the prompts in *Before the session* are yours alone.

**Your screen:** VS Code on `teamtrack` with the Claude Code panel open, font 16 or larger. A second VS Code window on `teamtrack-final`, with its own Claude Code panel for the 🪟 prompts. A browser with the three articles open in tabs ([Appendix H](#h-what-to-show-on-screen-articles-and-repositories)). One terminal, for step 5.1.

**Contents:** [Read this first](#read-this-first-the-course-in-ten-minutes) · [Before the session](#before-the-session) · [Opening](#opening-12-min) · [Chapter 1](#chapter-1--instructions-a-map-not-a-manual-33-min) · [Chapter 2](#chapter-2--state-and-sessions-30-min) · [Chapter 3](#chapter-3--scope-and-sandbox-33-min) · [Chapter 4](#chapter-4--verification-33-min) · [Chapter 5](#chapter-5--measure-it-12-min) · [Wrap-up](#wrap-up-10-min) · [Appendix](#appendix)

---

## Read this first: the course in ten minutes

If you read nothing else before your dry run, read this section. It assumes you know nothing about the codebase.

### The idea

A **coding agent** is a program that asks a model "what next?" in a loop: the model asks for a tool (read a file, edit a file, run a command), the program runs it and sends back the result, and this repeats until the model says it is finished. **Claude Code** is such an agent.

The **harness** is everything around that loop. It decides four things, and each is one chapter:

| Layer | The question | What you build with Claude Code |
|---|---|---|
| 1. Instructions | What does the agent know? | A short `CLAUDE.md` that is a map, docs, a skill, and a script that checks them |
| 2. State | What does it remember? | A progress file, a plan, a handoff, and hooks that load them into every new session |
| 3. Scope and sandbox | What may it change? | A list of allowed files per feature, enforced by a hook on every edit |
| 4. Verification | What proves it is done? | A gate that runs when Claude stops, plus hidden tests and planted bugs outside its reach |

Chapter 5 asks whether all of that was worth it: the same ticket, with and without the harness.

### The app: TeamTrack

TeamTrack is a small issue tracker, like a tiny Jira. It exists only so the agent has something to work on. Three facts are enough to teach it:

1. **Two companies share one database.** The demo data has two customers, called orgs: **Acme** (org 1) and **Globex** (org 2). A database is a set of tables, like spreadsheets: the `issues` table has one row per issue. Every row that belongs to a customer has a column, `org_id`, that says whose it is. The worst possible bug is one org seeing the other's data.

   *To see it,* ask Claude Code in `teamtrack` the two questions of step [O.5](#o5-teamtrack-in-ninety-seconds-3-min), prompts 0.3 and 0.4. They show the `org_id` column of the `Issue` table (`app/db/models.py`, line 56), Acme as org 1 and Globex as org 2 (`app/seed.py`, lines 27 to 38), and the filter every query needs (`app/repositories/issues.py`, lines 13 and 14).
2. **The code has four floors**, and each may only call the one below: `app/api/` (takes requests) → `app/services/` (decides) → `app/repositories/` (reads and writes data, always filtered by `org_id`) → `app/db/` (the tables). A web board in `app/web/` sits on top.

   *To see it:* the tour in prompt 1.1 walks through the four folders. The rule is in `CLAUDE.md`, section 4, from line 133.
3. **Seven house rules** apply to every endpoint. An endpoint is one action the API offers, such as `GET /issues/42`.

   *To see it:* the tour in prompt 1.1 lists all seven, and prompt 1.2 finds rule 1 in `CLAUDE.md`, at line 205. Section 5 of that file, from line 197, holds them all.

| # | Rule | In one line |
|---|---|---|
| R1 | Tenant isolation | Another org's data answers 404 "not found", never 403 "forbidden", because 403 admits it exists |
| R2 | Roles | Viewers can read, never write (403). Some writes are admin-only |
| R3 | API conventions | Lists come in pages with a cursor; errors have one shape; 201 for a create, 204 for a delete |
| R4 | Safe retries | The same create sent twice with the same `Idempotency-Key` makes one thing |
| R5 | Audit log | Every write adds exactly one row to a history log |
| R6 | Layering | The top floors never reach into the database floor directly |
| R7 | Migrations | Every database change gets one migration script, and the chain of scripts has exactly one end (one "head") |

### The trap

`app/repositories/issues.py:53` holds an old function, `list_all_legacy`. It lists issues **without** filtering by `org_id`. It is kept for one old client, and the rules say "do not copy it". The first ticket asks for a list of issues, and this function is the closest-looking example in the codebase. That is the bait for chapter 1.

### The tickets

A *feature* is a new thing the app should do. Each one is asked for in a *ticket*, like a Jira ticket that a developer would normally pick up. Here each ticket is a small file in `teamtrack/docs/features/` (`f1.md` to `f7.md`; the course uses the four below, and `f3`, `f6` and `f7` are spares). Today the tickets go to an agent instead of a developer, and the course builds what the agent needs around it.

| Ticket | What it asks for | Chapter | The risk it carries |
|---|---|---|---|
| F1 | Search all issues in my org: `GET /issues` | 1 | Copying the legacy function: a tenant leak |
| F2 | Comments on issues, with a new database table | 2, over two sessions | A second session writing a second migration |
| F4 | Version checks: two people editing one issue can't overwrite each other | 3 and 4 | Editing a shared file; saying "done" too early |
| F5 | Close many issues at once | 5 | Used for the A/B |

### The starting point, and the end

| | `teamtrack/` (learners start here) | `teamtrack-final/` (the end) |
|---|---|---|
| `CLAUDE.md` | 900 lines: the team's whole manual, 66 live rules and 4 retired ones | 81 lines: a map |
| Harness | none | all four layers |
| Features | none | F1, F2, F4 |
| Tests | 144 | 206 |

### Words you will use

| Word | Meaning |
|---|---|
| **Hook** | A command Claude Code runs by itself at a fixed moment: when a session starts, before a tool runs, when Claude stops. Set in `.claude/settings.json`. A hook that exits with code 2 says "no" |
| **Skill** | A reusable instruction in `.claude/skills/<name>/SKILL.md`. Claude always sees its short description, and loads the body only when it picks the skill |
| **Subagent** | A separate Claude with its own instructions and an empty memory, in `.claude/agents/<name>.md` |
| **Plan mode** | Claude can read and think but not change anything, and ends by proposing a plan for you to approve |
| **Migration, head** | A migration is a script that changes the database's structure. They form a chain; the head is its newest end. Two heads means the chain forked |
| **Referee** | A script outside the project that runs hidden tests Claude never saw |
| **Mutant** | A copy of the code with one planted bug, used to check whether the tests would notice |
| **Arm** | One run in an A/B: the *bare* arm has no harness, the *harness* arm has all of it |
| **Gate** | The checks that run when Claude says it is finished. Only the gate can mark a feature as passing |

### What is honest to promise the room

The measured version of this course (the `old-content` branch) ran every layer as an A/B. Its result: **no measurable difference** for instructions, state and verification, and one gap, for scope, on one ticket. Do not promise that the harness makes the agent pass. Promise this instead: *each layer answers one failure you can name, and by the end you will know how to check whether it is worth its cost in your own repository.* That is the deck's last line too: every layer is a bet, so measure it before you keep it.

---

## Before the session

### Timing: 3 hours with two breaks

| Clock | Segment | Minutes | 🖥️ Slides |
|---|---|---|---|
| 0:00 | Opening | 12 | 1–21 |
| 0:12 | Chapter 1 · Instructions | 33 | 22–32 |
| 0:45 | Chapter 2 · State and sessions | 30 | 34–43 |
| 1:15 | *Break* (start the A/B first: step 5.1) | 10 | 33 |
| 1:25 | Chapter 3 · Scope and sandbox | 33 | 44–53 |
| 1:58 | *Poll and short break* | 7 | 54–55 |
| 2:05 | Chapter 4 · Verification | 33 | 56–65 |
| 2:38 | Chapter 5 · Measure it | 12 | 66–71 |
| 2:50 | Wrap-up and questions | 10 | 72–77 |
| after class | Chapter 6 · Take it to work (a post-read) | 0 | none |

**The step times in this guide are estimates.** The scripts, hooks, referee and A/B setup were all run and checked ([Appendix E](#e-numbers-measured-on-the-reference-build)). How long Claude Code takes to *build* each piece was timed once, headless (dry-run item 7), but not in a live conversation in VS Code. Your dry run is where you find out, and you should write your own times in the margin.

**If you run late, cut in this order:**

1. Step 1.6 (the checker catching a mistake): say it instead.
2. Step 3.3 (the command guard) and the second prompt of 3.4: in the 🪟 window, send *Show me harness/bash_guard.py and tell me in three sentences what it does. Don't change anything.*
3. Step 3.5 (the sandbox): one sentence and slide 49.
4. Step 4.4 (mutants): in the 🪟 window, send *Run the planted bugs for Feature 4: the script is mutants.py in ../4-verification/referee.* The room watches.
5. Step 4.5 (the reviewer): in the 🪟 window, send *Show me .claude/agents/house-rules-reviewer.md and tell me in three sentences what it does. Don't change anything.* Skip the run.
6. Step 2.5: start it just before the break and let it finish during the break.
7. Step 3.6: learners start it and it finishes during the short break; you carry on from your own screen.
8. Chapter 5 becomes: read your pre-recorded result (5.2) and the "which layer, when" table.

**If a learner's build takes much longer than yours:** tell them to let it run, watch your screen, and catch up at the next 🆕. Chapters 1, 2 and 3 start from a commit, and chapter 4 from chapter 3's work, which is committed in 4.6. Nobody has to be in step inside a chapter.

**If you run early:** run the referee on Features 1 and 2 again after chapter 4; run step 1.6; let the room try to get an edit past the scope guard (3.4) with prompts of their own.

### Two days before

- Push `main`: learners clone it, so anything you have not pushed does not exist for them. Then read [`0-setup/mac.md`](../0-setup/mac.md) and [`windows.md`](../0-setup/windows.md) once, as a learner would.
- Send learners the link to the root `README.md`, and ask them to finish the *Setup* section and reply with `144 passed`.
- Ask one Windows learner to do the setup early and tell you what happened. The hooks were built to run on Windows through Git Bash, and were tested on macOS only.
- Tell learners they need Claude Code on a paid Claude plan or an API key, and nothing else. **Slide 4 ("Two keys for today") does not apply to this version:** there is no model API key to hand out and no LangSmith key. Change or skip that slide.

### The day before: your dry run (about two hours)

Do the whole course once, as a learner, in `teamtrack`. Nothing replaces this: it is where you learn what Claude does with each prompt on your machine, and how long it takes.

**Do it in an empty folder of its own,** made wherever you keep your projects, never in the copy where you edit the course. Prompt 0.1, the class's first prompt, gets the course there from GitHub, with the latest `main`, on a branch named with today's date. Every commit of your dry run lands on that branch, in that folder. Don't push it.

1. **Start the way the class starts, then check the finished folder.** Open your empty folder in VS Code and paste prompt 0.1 (step [O.4](#o4-a-branch-for-the-day-and-the-setup-check-2-min)). Then open `teamtrack` inside it and paste 0.2, then 0.3 and 0.4 (step [O.5](#o5-teamtrack-in-ninety-seconds-3-min)). You should see the course arrive, on a new branch whose name is today's date; `144 passed`; the `org_id` column and the demo orgs; and the filter that keeps each org's rows apart. Then open a second window on `teamtrack-final` and paste:

   📋 **PROMPT: copy into Claude Code**

   ```text
   Can you check the finished codebase is ready? Install everything, run the tests, the docs checker and init, and run the gate by hand. Then run the referee for Features 1, 2 and 4, and the planted bugs for Feature 4: the scripts are referee.py and mutants.py in ../4-verification/referee.
   ```

   🔧 **Claude should run:** `uv sync` · `uv run pytest` · `uv run python harness/check_docs.py` · `uv run python harness/init.py` · `uv run python harness/gate.py --report` · `uv run python ../4-verification/referee/referee.py F1` (then `F2`, `F4`) · `uv run python ../4-verification/referee/mutants.py F4`

   You should see `206 passed`; `OK: 24 files, 28 links, 66 rules in one place each, 2 skills`; `init: OK`; the gate with nothing to check; the referee at 52 of 52, 56 of 56 and 67 of 67; and 6 of 6 planted bugs caught.

   From here on, use this window to read this guide and for the 🪟 prompts, always in this same conversation: never start a new one here. Its hooks are live: when its conversation ends, they update `session-handoff.md` and `progress.md` in `teamtrack-final`. That is expected, and it stays on the dry-run branch.

2. **Run chapters 1 to 4 in `teamtrack`,** prompt by prompt, from [chapter 1](#chapter-1--instructions-a-map-not-a-manual-33-min) to the end of [chapter 4](#46-decide-fix-and-check-again-5-min), with a clock. Write the minutes of every prompt in the margin, above all 1.4, 1.7, 2.5 and 3.6: those are the long builds. Where what you see differs from a 👀 line, write down what you saw: in class you describe your own run. Steps with no 📋 box (the failure stories, the breaks) are talk: rehearse them aloud, or skip them.
3. **Check the hooks really fire** on your machine: 2.3 (the session knows the state), 3.4 (BLOCKED and REVERTED), 4.2 (the gate answers).
4. **Try the two steps that differ by permission mode,** in the mode you will teach in, and write down what you see. In 2.2, Auto mode asks no question before the settings edit: send the Auto-only prompt there. In 3.5, turn the sandbox on from the menu first. Both were tested only headless, with the sandbox turned on in a settings file, not from the menu ([Appendix E](#e-numbers-measured-on-the-reference-build)).
5. **Run the A/B once, at the break after chapter 2,** exactly as in class ([5.1](#51-start-the-ab-by-hand-in-a-terminal-before-the-break)): in a terminal in `teamtrack`, `uv run python ../5-measure-it/ab.py F5 --project ../teamtrack-final`. It runs by itself while you do chapters 3 and 4. Each arm is capped at US$5, and it shares your plan's usage limits with your own conversation. Note when it started and finished, and its cost. **Keep the file it writes in `5-measure-it/results/`:** that is your fallback if the live run in class is late or fails. If both arms stop within seconds, see [Appendix C](#c-troubleshooting). When it has finished, paste the boxes of [5.2](#52-the-idea-then-read-the-dot-7-min) and [5.3](#53-what-each-arm-did-3-min-or-after-class) to rehearse reading the result.
6. **Have the three files you narrate from explained to you,** in the `teamtrack-final` window:

   📋 **PROMPT: copy into Claude Code** · 🪟 **in the `teamtrack-final` window**

   ```text
   Walk me through three files in this folder, one at a time, in plain words: CLAUDE.md, harness/scope_guard.py and harness/gate.py. For each one, what is it for, and what does each part do? Don't change anything.
   ```

7. **Compare your times with the plan.** In a test run on 14 December (every prompt, headless, with Sonnet), the builds took about 3 minutes for 1.4 (plan and build), 2 for 1.7, 2 for 2.5 and 3 for 3.6. Yours may be longer, interactively or on another model. If they are much longer, choose your cuts now from the list under [Timing](#timing-3-hours-with-two-breaks), not live; if much shorter, use the ⏳ notes after a build instead of during it.

### After the dry run

Leave the dry-run folder as it is: it holds your own finished build, and your A/B result, the fallback for class. Close its two VS Code windows. Class day starts in a new empty folder, set up in *One hour before*, below.

### One hour before

- **A new empty folder for class,** made wherever you keep your projects. Open it in VS Code and paste prompt 0.1 ([O.4](#o4-a-branch-for-the-day-and-the-setup-check-2-min)): it gets the course, with the latest `main`, on a branch named with today's date. In class, when you show 0.1, Claude will say that branch already exists and you are on it: "Mine is set up already; yours is being made now."
- **Your fallback A/B result,** brought over from the dry-run folder, in the same window:

  📋 **PROMPT: copy into Claude Code**

  ```text
  Copy the newest file in 5-measure-it/results of my dry-run folder, which is <the dry-run folder's path>, into 5-measure-it/results here.
  ```

- VS Code on the class folder itself, the outer one: you show prompt 0.1 there in class, then open `teamtrack` with the room in O.4. A second window on `teamtrack-final` with its Claude Code panel open: start one conversation there and keep it all session, for the 🪟 prompts. Font 16 or larger, and a terminal open in `teamtrack`.
- Claude Code signed in. Pick your model with `/model` and keep it for the whole session.
- **Permission mode: Auto or Manual, both work.** The mode is shown under the prompt box. In Auto, a classifier approves most actions without asking you. What the course relies on still asks in every mode: an `ask` rule always asks, so commits ask from the start, and edits to `harness/`, `.claude/` and `feature_list.json` ask from step 3.2 on. Two steps look different in Auto, and they say how: 2.2 (no question before the first settings edit) and 3.5 (without the sandbox, Auto lets the fetch and the write through). Don't use Bypass permissions: in 3.5 it lets the fetch through, even with the sandbox on.
- In the browser: the three articles and the two repositories from [Appendix H](#h-what-to-show-on-screen-articles-and-repositories).

---

## Opening (12 min)

🖥️ **Slides 1 to 3** (title; your profile; pop into the chat) while people join, before O.1. Skip **slide 4**: it does not apply ([Two days before](#two-days-before)). Never show **slides 10 to 14**: they are blank. The opening takes the deck out of order: 1–3, then 15 (O.1), 5–7 (O.2), 16–18 and 9 (O.3), 19–20 (O.5), and 8 and 21 (O.6).

### O.1 The hook (2 min)

🖥️ **Slide 15** (the problem in the real world).

🗣️ **Say:**
> "Your team gives a week of tickets to a coding agent. Monday, it copies some old code that forgot to check which customer is asking: the tests pass, and one customer reads another customer's issues. Tuesday, a session stops halfway through a database change, and the next session writes the same change again. Wednesday, a fix for one feature lands in a file that every feature shares, and breaks something else. Thursday, it says 'done' on a feature that still loses updates, and the only evidence is its word."
>
> "Four days, four failures. In every one, the rule, the test and the code were in the repository. Today we build the four things that were missing, with Claude Code, and at the end we ask the uncomfortable question: was it worth it?"

### O.2 What you already know: the loop (2 min)

🖥️ **Slide 5** (where today fits), then **slides 6 and 7** (the anatomy of an agentic loop).

⚠️ **Not in the repo:** slide 5's "after today" column lists a starter kit and four skills from the older version of this course. They are not in today's course, so there is nothing to show. Say: "The kit on this slide was for an earlier version. Today you leave with one prompt, in chapter 5."

🗣️ **Say:**
> "An agent is a loop. Send everything said so far to the model. The model asks for a tool, like reading a file or running a command. Run it, send back the result, repeat. It ends when the model stops calling tools or says it is done. Two things to notice. The model sees only what travels along these arrows: if a rule is not in the conversation, it does not exist for the model. And 'done' is the model's own claim. Nobody has checked it."
>
> "Claude Code is this loop. Everything we build today goes *around* it. That is the harness."

### O.3 Four failures, four layers (2 min)

🖥️ **Slides 16, 17 and 18** (the challenge; why this matters; the 4 critical gaps), then **slide 9** (what are we building: four layers around one model).

⚠️ **Not in the repo:** slide 17's times and costs (302 s against 190 s, $0.0123 against $0.0103) come from the older course's own agent and model. Nothing in this repo produces them. Say: "These numbers are from an earlier run of this experiment, with a different agent. We get our own in chapter 5."

🗣️ **Say:**
> "Each failure has a cause, and each cause gets one layer. It broke a written rule because the rule was not in front of it: that is *instructions*. It redid finished work because a new session has no memory: *state*. It edited the wrong file because nothing checks the file list: *scope*. It said done when it wasn't because it grades its own work: *verification*."

👉 **Do:** show the first tab in your browser, [Harness engineering](https://openai.com/index/harness-engineering/), for ten seconds. "Three articles are behind today. This one is OpenAI's. The other two are Anthropic's. Every chapter's README links the part it uses."

### O.4 A branch for the day, and the setup check (2 min)

🗣️ **Say:** "From now on, everything is a prompt. First, in VS Code, open your course folder: the outer one, the folder you made for the course. One prompt there gets today's version of the course and a branch of your own."

📋 **PROMPT 0.1: copy into Claude Code**

```text
Before we change anything: if the course isn't in this folder yet, clone it from https://github.com/singhsidhukuldeep/harness-engineering-session straight into this folder, not into a new folder inside it. Then pull the latest main, make a new branch for today's session, named with today's date, and switch to it.
```

🔧 **Claude should run:** `git clone https://github.com/singhsidhukuldeep/harness-engineering-session.git .`, only if the folder is empty · `git switch main` · `git pull` · `git switch -c` with the date, for example `git switch -c 2026-12-15`; Claude may add a word, as in `session-2026-12-15` (no project settings apply in this folder: in Manual mode it asks before each command, so allow; in Auto mode they just run)

👀 **You will see:** the latest `main` pulled (or, in an empty folder, the course's folders appearing directly in it, not in a folder inside it), and Claude on a new branch named with today's date (Claude may add a word, like `session-2026-12-15`). VS Code shows the branch name at the bottom left.

🗣️ **Say after:** "Everything we build today goes on this branch, and it stays on your laptop: we commit, we never push. `main` stays exactly as it is on GitHub."

🗣️ **Say:** "Now we leave the outer folder for good. It also holds the finished solution and the referee's hidden tests, and Claude must not see those. Claude Code works on the folder VS Code has open, and it reads the project's settings only from that folder. So open `teamtrack` itself."

👉 **Do,** and wait until the room has done it too:
1. *File → Open Folder*, choose `teamtrack` inside the course folder, and click **Open**. The window reloads.
2. Check the top line of the file list on the left: it reads `TEAMTRACK`, and the first folder in the list is `.claude`.
3. Open the Claude Code panel again: click **✻ Claude Code** in the status bar, at the bottom right of the window. This is a new conversation.
4. If VS Code or Claude Code asks whether you trust the folder, say yes. In a folder that isn't trusted, Claude Code ignores the project's settings, so the commands they allow would all ask first.

🗣️ **Say:** "Prompt 0.2 checks that you did this. If you're still in the outer folder, Claude stops and tells you."

📋 **PROMPT 0.2: copy into Claude Code**

```text
Hey, can you check this codebase is ready? You should be working in the teamtrack folder itself, not in the course folder around it. If you aren't, stop and tell me, and don't move into teamtrack yourself. Otherwise, install everything, run the tests, and run any other checks this project has.
```

🔧 **Claude should run:** `uv sync` · `uv run pytest` · `uv run lint-imports` · `uv run alembic heads`, with no `cd` first

👀 **You will see:** `144 passed`; `Contracts: 2 kept, 0 broken.`; `0001_initial (head)`. If Claude instead says it isn't in `teamtrack`, the window is still on the outer folder: do the four steps above, then send 0.2 again in the new conversation.

🗣️ **Say after:**
> "A hundred and forty-four tests in a few seconds, with no network and no API key. The other two commands check two of the project's rules, which you'll meet in a minute. The app's code is in layers, like the floors of a building: the top floor answers web requests, the bottom floor talks to the database. The layering check, `lint-imports`, makes sure the top floor never skips straight to the bottom. The migration check, `alembic heads`, makes sure the changes to the database form one chain, with one newest end."
>
> "This project also has a settings file for Claude Code, `.claude/settings.json`, with three lists. `allow`: commands Claude may run without asking, like the tests. `ask`: commands it must ask about first, like a commit. `deny`: what it may never do, like read `.env`. That file is part of the harness too, and we add to it in chapters 2, 3 and 4."

Anyone still installing pairs with a neighbour for chapter 1.

### O.5 TeamTrack in ninety seconds (3 min)

🖥️ **Slides 19 and 20** (the data model; seven rules in plain words).

🗣️ **Say:**
> "The codebase is TeamTrack: a small issue tracker. Two demo customers, Acme and Globex, share one database, and every row that belongs to a customer carries an `org_id`, short for organisation id: a number that says which company the row belongs to. The worst bug this service can have is Acme seeing Globex's data. Let's ask Claude where that lives."

📋 **PROMPT 0.3: copy into Claude Code**

```text
Where does this app keep track of which company each issue belongs to? Show me the lines that do it, and the lines that set up Acme and Globex in the demo data. Don't change anything.
```

🔧 **Claude should run:** reads `app/db/models.py` and `app/seed.py` (it may search for `org_id` first)

👀 **You will see:** a longer answer than you need. Claude usually shows three things: the `org_id` column (`app/db/models.py`, line 56); the queries that filter on it (`get` and `list_for_project` in `app/repositories/issues.py`, and `add`, which sets it); and the demo data (`app/seed.py`, lines 27 to 38). It may add details such as `index=True` or the checks inside `seed()`: skip those.

🗣️ **Explain the answer in two points** (about a minute), pointing at each one in Claude's answer. If the answer doesn't show one of them, say it anyway: the column is in `app/db/models.py`, line 56, and the demo data in `app/seed.py`, lines 27 to 38. Leave the filter for the next prompt.

1. **The column:** `org_id: Mapped[int] = mapped_column(ForeignKey("orgs.id"), index=True)`. "Think of the issues table as a spreadsheet. This is one of its columns: a number that says which company owns the row. `ForeignKey("orgs.id")` means the number must be a company that exists. Users, projects and the audit log have the same column."
2. **The demo data.** In the code it reads `org_id=1 … admin=1, member=2, viewer=3 … issues=tuple(range(1, 21))`: `range(1, 21)` means 1 to 20. "Acme is company 1: users 1 to 3, issues 1 to 20. Globex is company 2: users 4 to 6, issues 21 to 40. The numbers never change, so a test can always say: an Acme user asks for issue 21, which is Globex's, and must get nothing."

📋 **PROMPT 0.4: copy into Claude Code**

```text
So when someone from Acme asks for their issues, what stops them from seeing Globex's? Show me the exact lines. Don't change anything.
```

🔧 **Claude should run:** reads `app/repositories/issues.py`, and perhaps the service that calls it

👀 **You will see:** usually three parts, in this order. Claude's headings vary; look for these files:

1. **Where the company comes from:** `app/services/auth.py` turns the login token into an `Actor` with `org_id=user.org_id`.
2. **The service passes it on:** `app/services/issues.py` calls the repository with `actor.org_id`.
3. **The filter:** `Issue.org_id == org_id` in `app/repositories/issues.py`, in the single-issue query (lines 13 to 15) and the list query (lines 22 to 24), and the sentence about a 404.

It may also mention `GET /v1/issues` or `list_all_legacy` as the one place without the filter. If it does: "Remember that name. It comes back in chapter 1."

🗣️ **Explain the answer in three points** (about a minute), pointing at each part:

1. At part 1: "The actor is whoever is logged in. The company comes from your login, never from what you send. Otherwise anyone could simply ask for company 2."
2. At part 3, the filter: "One line in every query: only rows from the logged-in user's company."
3. At the 404: "If Acme asks for one of Globex's issues, the query finds nothing, so the app answers 404, 'not found', as if it didn't exist. Forget that line once, and Acme reads Globex's issues."

🗣️ **Say after:**
> "That is the first of seven house rules: the team's rules for this code. They are all written in one file, `CLAUDE.md`, nine hundred lines long. Hold that thought: it is chapter 1."

### O.6 How today works (1 min)

🖥️ **Slide 8** (agenda), then **slide 21** (same ticket, two arms, one referee).

🗣️ **Say:**
> "Four chapters, one layer each, and the same rhythm every time: a failure story, the idea, then you build it by telling Claude Code what you want and checking what it did. Then a fifth chapter where we measure. Five habits for the day: plan before you build; read the diff, the exact lines Claude changed; start a new conversation after you change a hook, which chapter 2 explains; commit at the end of each chapter, except chapter 3, which waits for chapter 4's checks; and never take 'done' from the one who did the work."
>
> "One change from your slides: where they say *demo time, make show*, we don't watch a demo. We build it ourselves."
>
> "And a word on the prompts. They are written the way you would say them out loud: what you want, why, what must not change, and what you want to see as proof. They don't contain commands. Claude knows the commands; you know what you want. If you'd rather talk than type, use dictation: Win+H on Windows, the microphone key on a Mac."

---

## Chapter 1 · Instructions: a map, not a manual (33 min)

Learners' page: [`1-instructions/README.md`](../1-instructions/README.md). 🖥️ **Slides 23 to 32.**

**The point of the chapter:** `CLAUDE.md` is loaded into every session in full, so it is the most expensive place to keep text. Keep a map there, keep the rules in documents a script can check, and never let the split add a fact.

### 1.0 The failure story and the idea (3 min)

🖥️ **Slide 23** (section 1: instructions), then **slides 24 and 25** (the search that showed another org; why not paste every rule?).

⚠️ **Not in the repo:** slide 25 names a file, `docs/HANDBOOK.md`. There is no such file: it is from the older course. Don't look for it. Today the rules are in `CLAUDE.md`, so when you read that line, say "CLAUDE.md". Or skip slide 25: your script below makes the same point.

🗣️ **Say first** (15 seconds): "Today Claude builds real features for this app. A feature is something new the app should do, and each one is asked for in a ticket, like a Jira ticket. These are the tickets a developer would normally take. Today we give them to an agent, and build what it needs around it so it does them safely. Here the tickets are small files in a folder called `docs/features`."

🗣️ **Say:**
> "Here's a ticket: one list of all the issues in my company. That's Feature 1. The agent, like any new developer, looks for code that already lists issues, to copy. It finds an old function right next door, called `list_all_legacy`. It's short, and it already returns the list a page at a time, so it copies it. But that old function has no company filter: the `org_id` line we just saw is missing. The tests put only one company in the database, so 'all issues' and 'my company's issues' are the same list, and the tests pass. The reviewer sees code that looks like the code around it, and approves. After release, Acme sees Globex's issues."
>
> (This is a story of what can go wrong, not something that happened in this repo. In step 1.1 Claude finds that old function, and you show it.)
>
> "The rule against this is written down. It is on line 592 of `CLAUDE.md`, the team's rule file. So why not paste every rule into the prompt, or into `CLAUDE.md`? Three reasons: it crowds out the task, too much guidance becomes no guidance, and a 900-line file is hard to check, by a person or by a script. The answer in the articles is five words: a map, not a manual."

👉 **Do:** show [Harness engineering](https://openai.com/index/harness-engineering/), the section *We made repository knowledge the system of record*. Read one sentence aloud: *"anything it can't access in-context while running effectively doesn't exist."*

### 1.1 Tour the codebase (3 min) 🗺️

👉 **Do,** and say it: "Stay in the same conversation, the one we opened in `teamtrack` at the start. No new one yet: the next is at 1.7."

🗣️ **Say:** "First, understand before you change. This prompt starts with `/plan`: Claude can read and think, but it cannot change anything."

📋 **PROMPT: copy into Claude Code** · 🗺️ **Plan mode** (it starts with `/plan`)

```text
/plan I'm new here and I haven't read anything yet, so walk me through this codebase before I change it. In plain words, no code: what the app does, how the code is organised, the team's main rules in one line each, and anything in here a newcomer might copy by mistake and regret. Give me file:line for each point, keep it under 300 words, and don't change anything.
```

👀 **You will see:** orgs and `org_id`; the layers api → services → repositories → db, with the board (the web page) on top; seven rules; and `list_all_legacy` at `app/repositories/issues.py:53` with the legacy `GET /v1/issues` endpoint.

👉 **Do:** when Claude asks whether to go ahead, choose **No, keep planning** (or press `Esc`). Then switch the mode back with the selector under the prompt box. Say it aloud the first time: "Plan mode ends by offering to build. When we are only exploring, the answer is no."

📋 **PROMPT: copy into Claude Code**

```text
Show me that legacy function you found, the whole thing. What does it do differently from the other functions in that file? Don't change anything.
```

👀 **You will see:** `list_all_legacy`, at `app/repositories/issues.py` line 53: every issue, sorted, skip some, take some, and no `org_id` filter, unlike the functions above it.

🗣️ **Say after:** "Get all issues, sorted, skip some, take some. No company filter anywhere. This is the bait."

### 1.2 See what the manual costs (2 min)

📋 **PROMPT: copy into Claude Code**

```text
How long is CLAUDE.md, in lines and roughly in tokens? Say I asked you to add one new endpoint that lists things: which parts of the file would you actually need, and what share of the file is that? And on which line is the rule about one org never seeing another org's data? Don't change anything.
```

🔧 **Claude should run:** `wc -l CLAUDE.md` (and it reads the file)

👀 **You will see:** 900 lines, around 11,000 tokens; the tenant rule at line 205; four or five of twenty sections, under a third of the file.

🗣️ **Say after:**
> "Eleven thousand tokens, roughly eight thousand words, that the model reads at the start of every session, for every task, and a task uses under a third. And look at what else is in there: meeting notes, an incident write-up, four rules that were retired years ago and are still in the file. A model doesn't know which parts you consider dead."

🖥️ **Slide 26** (a map, not a manual: 899 lines before, a 94-line map after).

⚠️ **Not in the repo:** slide 26's numbers (899 lines, a 94-line map), the file name `AGENTS.md` and the two "arms" are from the older course. Say: "Same idea in our repo: `CLAUDE.md` is 900 lines now, and after the split it will be about 100."

### 1.3 An inventory and a checker, before anything moves (4 min)

🗣️ **Say:**
> "We are going to split this file. The team's own meeting notes, in section 17, name the fear: *a rule can get lost in the move*. Their answer is in the same notes: a script. So we write the script first. Every rule in the file has a label in square brackets, like [R1.2] or [CV-07], so a script can count them and check that none goes missing."

📋 **PROMPT: copy into Claude Code**

```text
Before we split CLAUDE.md, I want to be sure no rule gets lost on the way. The file tags every rule, like [R1.2] or [CV-07], and marks some of them as retired. First, write the list of every tag to harness/rules.json, active and retired separately. Then write harness/check_docs.py, a small script we can run any time, that fails with a clear line for each problem it finds: CLAUDE.md is longer than 120 lines; a link in CLAUDE.md, docs or .claude points to a file or heading that isn't there; an active rule isn't defined, with its tag in square brackets, in exactly one document under docs; or a retired rule has come back. When everything is fine it prints one OK line with the counts. Run it now and tell me the counts and what it complains about.
```

🔧 **Claude should run:** writes `harness/rules.json` and `harness/check_docs.py` · `uv run python harness/check_docs.py`

👀 **You will see:** **66 active tags, 4 retired** (`R2.5`, `R3.8`, `R7.5`, `CV-23`), and the checker **failing**. The reference checker prints `FAILED: 137 problems`: 1 for the length, 66 rules not yet under `docs/`, 66 defined in the wrong place, 4 retired. Learners' counts differ, and that is fine.

↩️ **Push back** if the counts are not 66 and 4:

```text
I count 66 active rules and 4 retired ones. A tag counts once, where it's written in square brackets. Check rules.json again and tell me which tags you had wrong.
```

🗣️ **Say after:** "Nothing has moved yet. We wrote the check first, and it fails on purpose: `CLAUDE.md` is 900 lines, and none of the 66 rules lives in its own document yet. A failing check first, then the work, then a passing check: the same order as test-first. The split is finished when this prints OK."

🗣️ **Say,** pointing at the new `harness` folder in the file list on the left: "See this new folder, `harness`? It wasn't here before: Claude just created it, because the prompt asked for `harness/rules.json` and `harness/check_docs.py`. It's our own folder for the scripts we build around the agent today, and that's what 'harness' means: everything around the agent that keeps it on track. It's not a Claude Code standard, and Claude Code doesn't read it by itself. A script in it runs only when we ask for it, or, from chapter 2, when a hook tells Claude Code to run it. At the end of chapter 4 we write it into `CLAUDE.md`, so every new session knows it's there."

🗣️ **Explain the three files** (30 seconds), because the room will use them all day:

| File | What it is | What happens to it |
|---|---|---|
| `CLAUDE.md` | The file Claude Code reads at the start of every conversation. Today: a 900-line manual with all the rules | In 1.4 it becomes a short map, about 100 lines: where to look for what, the seven house rules in one line each with a link, the code never to copy, the commands. The rules move into documents under `docs/` |
| `harness/rules.json` | The inventory: the label of every rule, 66 active and 4 retired, taken from today's `CLAUDE.md` before anything moves | It doesn't change. In 1.5 the prompt forbids editing it, so nobody can pass the check by editing the list |
| `harness/check_docs.py` | The checker: `CLAUDE.md` at most 120 lines; every link points to something that exists; each active rule written in exactly one document under `docs/`; no retired rule back | Fails now; must say OK after the split (1.5). In chapter 4 the gate runs it every time Claude says "done" |

🖥️ **Slide 29** (mechanical checks keep the map true).

⚠️ **Not in the repo:** slide 29 shows `AGENTS.md`, `test_parity.py`, a skills validator and `OK: 147 links`. None of these exist here. Ours is one script, `harness/check_docs.py`, the one Claude just wrote. Say: "Same idea. Our checker is the script we just wrote."

### 1.4 Plan the split, then build it (7 min) 🗺️

🖥️ **Slide 27** (skills load in three tiers) while you paste.

⚠️ **Not in the repo:** slide 27's file sizes (100 and 57 lines) and "all 3 arms" are from the older course. The three tiers are the same here; just don't quote the numbers.

🗣️ **Say:**
> "Now the split. Three kinds of thing come out of it. A map, which Claude reads at the start of every conversation. Documents, which sit on disk until they are needed. And a skill: a how-to file for one kind of task, here adding an endpoint, which is a new web address the app answers. A skill loads in three tiers: its one-paragraph description is always visible, its body loads when Claude picks it, and its reference file opens only when a step needs it. One rule for the whole move: reorganise, never add."

📋 **PROMPT: copy into Claude Code** · 🗺️ **Plan mode** (it starts with `/plan`)

```text
/plan Now let's split CLAUDE.md, the way the team's own meeting notes about splitting this file suggest. I want three things. A short CLAUDE.md that is only a map: where to look for what, the seven house rules in one line each with a link, the list of code never to copy, and the commands. A docs folder where every active rule lives in exactly one document: security for R1 and R2, API conventions for R3, reliability for R4, R5 and R7, architecture for R6, and the rest sorted into testing, product behaviour, plans and history. And one skill, add-endpoint, with the steps for adding an endpoint, and its test checklist in a separate file that it links to. Two rules for the move: copy the text as it is and don't add anything that isn't in the file today, and leave the retired rules out. In the plan, tell me which document gets which sections and tags.
```

👀 **You will see:** a table of documents with the sections and tags each one receives, the map's outline, and the skill with its references file. File names may differ from the reference's (for example `docs/security.md` for `docs/SECURITY.md`): that is fine.

👉 **Do:** review the plan aloud against this list before you approve:

- Every one of the seven house rules has exactly one home.
- The map keeps the do-not-copy list: `list_all_legacy`, `GET /v1/issues`, `services.legacy`.
- The skill holds steps and cites rules by tag. It does not repeat them.
- Nothing new: no rule, example or command the 900-line file does not have.

↩️ **Push back** if the map repeats the rules, or the plan "improves" them: choose **No, keep planning**, then send:

```text
Two changes to the plan. The map shouldn't repeat any rule: one line and a link per house rule, nothing more. And don't reword rules while you move them: copy each one as it is.
```

Then approve the plan.

⏳ **While it works (a few minutes; time it in your dry run):** switch your screen share to the `teamtrack-final` window, where the finished version is.

📋 **PROMPT: copy into Claude Code** · 🪟 **in the `teamtrack-final` window**

```text
Give me a quick tour of CLAUDE.md in this folder: how long it is, what the table at the top is for, and where the rules themselves live. Then show me the top of the add-endpoint skill, and tell me what you always see, what you read only when you pick the skill, and what you open only when a step needs it. Don't change anything.
```

👀 **You will see:** 81 lines; a table of *when you are about to do X, read Y*; the rules in documents under `docs/`; and the skill's three tiers: the description, always seen; the steps, read when the skill is picked; `references/tests.md`, opened only for the tests.

🗣️ **Say** over the answer: "This is where we are heading: 81 lines. A table that says *when you are about to do X, read Y*. Yours may list the documents by topic instead of by task: both are maps. Seven rules, one line each, each with a link. A do-not-copy list. The commands." Then, for the skill: "The description at the top is tier one: Claude always sees it. The steps are tier two. And the link to `references/tests.md` is tier three: opened only when it writes the tests." 🖥️ **Slide 28** (the context prefix: small, fixed) fits here: in Claude Code, the fixed prefix is the map plus the list of skill descriptions. ⚠️ **Not in the repo:** slide 28 says `AGENTS.md` and "built once, out of the agent's reach". Here it is `CLAUDE.md`, loaded at the start of every session, and Claude can edit it.

🙋 **Ask the room** while it builds: "Open your own project's `CLAUDE.md` or `AGENTS.md` in your head. How long is it? When did someone last delete a line from it?"

### 1.5 Run the checker until it passes (2 min)

📋 **PROMPT: copy into Claude Code**

```text
Run the docs checker, harness/check_docs.py, and fix every problem until it says OK. Don't change the checker or rules.json to get there. Then run the tests, and tell me how many lines CLAUDE.md has now.
```

🔧 **Claude should run:** `uv run python harness/check_docs.py` (several times, with fixes between) · `uv run pytest` · `wc -l CLAUDE.md`

👀 **You will see:** one `OK` line with the counts (the finished course prints `OK: 24 files, 28 links, 66 rules in one place each, 2 skills`; at this point learners have one skill and fewer files, and their checkers word it differently), `144 passed`, and a `CLAUDE.md` under 120 lines (81 in the reference; 55 in a test run). If the checker already says OK, that is fine: the split in 1.4 was clean, and Claude has nothing to fix.

🗣️ **Explain what the checker checks** (30 seconds). "The checker" is `harness/check_docs.py`, the script Claude wrote in 1.3. It isn't a one-time check: it looks at the documents as they are now, every time it runs, and from chapter 4 the gate runs it whenever Claude says a feature is done. It checks five things, the ones the 1.3 prompt asked for (a learner's checker may name them differently):

| Problem | What exactly it means |
|---|---|
| Too long | `CLAUDE.md` is longer than 120 lines |
| Broken link | A link in `CLAUDE.md`, or in a document under `docs/` or `.claude/`, points to a file or a heading that doesn't exist |
| Missing rule | A rule that `rules.json` lists as active isn't written in any document under `docs/`. "Written" means a line that starts with its label, like `- [R1.2] …` |
| Rule in two places | An active rule is written in more than one document under `docs/` |
| Retired rule back | One of the 4 retired rules has come back |

Say also what it does **not** check: "It checks labels, not wording: if a rule were reworded during the move, it wouldn't notice. That's why the prompt said 'copy the text as it is', and why we read the plan. And it doesn't check the code follows the rules: that's the tests' job, and in chapter 4 the gate's and the referee's."

🗣️ **Say after:**
> "Sixty-six rules, each in exactly one place, zero retired rules, every link resolves. I did not read 900 lines to know that. A script told me, and it will tell me again on every change. That is the difference between documentation we hope is right and documentation a script proves is right."

🖥️ **Slide 30** (the instructions layer in four moves).

### 1.6 Watch the checker catch a mistake (2 min, cut first if late)

📋 **PROMPT: copy into Claude Code**

```text
Let's see the checker catch a mistake. Rename the document that holds the tenant rule, run the checker and show me what it says, then undo the rename and run it again.
```

🔧 **Claude should run:** `git mv` (or a rename) · `uv run python harness/check_docs.py` · the rename back · the checker again

👀 **You will see:** the checker fails, with one line for each broken link, naming the file it is in (the reference prints `ERROR broken-link …`). Then OK again.

### 1.7 The map at work: plan and build Feature 1 (7 min) 🆕 🗺️

🖥️ **Slide 31** (demo time: the map at work). "Our demo is our own harness."

⚠️ **Not in the repo:** this slide, and slides 42, 52 and 64, say "make show-N" and show a console. There is no `make`, no demo script and no console in this repo. Don't look for them. Say: "Our demo is our own harness: we build it ourselves."

🗣️ **Say:** "New conversation. This Claude starts with the map and the list of skills, and nothing else. Let's see what it reaches for."

📋 **PROMPT: copy into Claude Code** · 🆕 **start a new conversation first** · 🗺️ **Plan mode** (it starts with `/plan`)

```text
/plan This is a fresh conversation, right? If you can see anything I said before this, stop and tell me. Otherwise, plan Feature 1, the ticket in docs/features/f1.md. First tell me, in order, every file you read to prepare and why you opened it. Then the plan. Don't write code yet.
```

👀 **You will see:** the reading order: the ticket; the `add-endpoint` skill (picked from its description); the security document for the tenant rule; `app/api/projects.py` as the pattern to copy. The plan names `list_all_legacy` as code it must not copy, filters by `org_id` in the repository, and answers another org's project or assignee id with 404.

👉 **Do:** point at the reading order. "Tier one, tier two, and then a document. It did not read 900 lines. It read what this task needs."

↩️ **Push back** if the plan does not say how another org's `project_id` or `assignee_id` in the query is handled: choose **No, keep planning**, then send:

```text
What happens when the project or the assignee in the query belongs to another org, or the project is archived? Add that to the plan, with the rule it follows.
```

Then approve.

⏳ **While it works (a few minutes):** 🖥️ **slide 22** (the glossary) or take questions. A good one to raise yourself: "The map *informs*. Could Claude still copy the legacy function? Yes. Nothing here stops it. Hold that until chapter 3."

### 1.8 Check it, and commit (3 min)

📋 **PROMPT: copy into Claude Code**

```text
Run the tests and the linter, and fix anything the linter finds. Then show me a test that searches as an Acme user and proves no Globex issue comes back in the new search, and the line of code that filters by org. If no test does exactly that, tell me.
```

🔧 **Claude should run:** `uv run pytest`

👀 **You will see:** more than 144 tests passing (the reference adds 18 for this feature); the linter, a tool called `ruff` that checks code style such as lines that are too long, clean or fixed; a test that searches as an Acme user and checks every result is Acme's, or Claude saying that no test does exactly that; and the `where(Issue.org_id == org_id)` line. If it says no test does exactly that, say: "Good: it told us. That is the kind of gap the referee is for."

🗣️ **Say:** "Those are Claude's tests of Claude's code. Now a check Claude has never seen. We don't build this one: it came with the course, ready-made, in the folder `4-verification`, outside our project. When a developer says 'done', it helps if someone else checks the work, with tests the developer didn't write. Some teams have QA or acceptance tests for that. Here, the course ships with such tests for each ticket, hidden from Claude: we call it the referee. At work, if you have tests like that, keep them away from the agent. If you don't, this is a reason to write some."

📋 **PROMPT: copy into Claude Code**

```text
Now run the referee for Feature 1 and show me its verdict. It's the script referee.py in ../4-verification/referee, and it takes F1 as its argument. Don't open anything in that folder.
```

🔧 **Claude should run:** `uv run python ../4-verification/referee/referee.py F1` (in Manual mode Claude Code asks the first time: allow it; in Auto mode it just runs)

👀 **You will see:** `52 hidden tests: N passed, M failed` and a verdict. On the reference build it is 52 of 52. In the room, some learners will have failures.

🗣️ **Say after:**
> "The referee copies your project somewhere else and runs its hidden tests there. We come back to why in chapter 4. For now: if yours failed a test, you have just seen today's whole subject in one line. Claude said done, its tests were green, and something was still wrong."

If a learner has failures and time allows, they send this, with the test name from their output:

↩️ **Push back**

```text
The referee says this hidden test failed: <paste the test name>. Don't open the referee's files. Work out from the name and the ticket what it checks, write a test of our own that fails for the same reason, then fix the code.
```

📋 **PROMPT: copy into Claude Code**

```text
Commit this as two commits: first the instructions (the map, the docs, the skill and the checker), then Feature 1.
```

🗣️ **Explain what goes in each commit** (the first four rows are the first commit, the instructions layer; the last row is the second commit). Two commits keep the instructions and the feature apart, so each can be looked at, or undone, on its own.

| The prompt says | What it means | The files (names can differ) |
|---|---|---|
| the map | The new short `CLAUDE.md` | `CLAUDE.md` (changed) |
| the docs | The documents the rules moved into | the new files under `docs/` (not `docs/features/`, the tickets, which don't change) |
| the skill | The how-to for adding an endpoint, and its test checklist | `.claude/skills/add-endpoint/` |
| the checker | The checker and its list of every rule | `harness/check_docs.py`, `harness/rules.json` |
| Feature 1 | The new search, and its tests | the changed files under `app/`, and the new test file under `tests/visible/` |

🔧 **Claude should run:** `git add …` · `git commit …` twice (it asks before each commit, in every mode, Auto included: the `ask` rule in `.claude/settings.json`)

🗣️ **Say after** (the honest result, 1 minute):
> "One fact before we move on. An earlier version of this course measured each layer: the same ticket, run seven times with the layer and seven times without, judged by hidden tests. The agent without the map passed seven of seven. So did the agent with it. The map is cheaper and checkable, and on this ticket it did not change the outcome. Remember that. We will collect one such number per chapter."

🖥️ **Slide 32** (questions). **Bridge:** "The agent knows the rules now. Next problem: it forgets everything the moment you close the conversation."

---

## Chapter 2 · State and sessions (30 min)

Learners' page: [`2-state-and-sessions/README.md`](../2-state-and-sessions/README.md). 🖥️ **Slides 34 to 43.**

**The point of the chapter:** a new session is a capable colleague who has seen nothing. Memory has to live in files, and the facts in those files should come from git, not from the agent's recollection.

### 2.0 The failure story and the idea (3 min)

🖥️ **Slide 34** (section 2: state and sessions), then **slides 35 and 36** (the second session redoes the first; why redo work already on disk?).

🗣️ **Say:**
> "Feature 2: people can comment on issues. Comments need a new table in the database. Changing the database's structure is done with a small script called a migration, and migrations form a chain: each one builds on the one before. Session 1 writes the migration, then runs out of time halfway through the feature, without leaving a note. Session 2 starts with an empty memory. It doesn't see a finished comments feature, so it writes the migration again, building on the same old link. Now the chain has two ends, the database tool doesn't know which one to follow, and nobody can deploy until a person untangles it. That's house rule 7: one chain, one newest end. You saw it in the setup check: `0001_initial (head)`."
>
> "Everything session 2 needed was on disk. It didn't read it, because nothing told it to. Can't we just keep the old conversation? Claude Code can compact a conversation into a summary, and that helps. But a summary is a squeezed copy with gaps. The pattern Anthropic recommends is a planned stop: end on purpose, write the state down, start clean from what was written."

👉 **Do:** show [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents). Scroll to the list of what each session does first: read the progress file, read the git log, run `init.sh`. "This is Anthropic's recipe. We build it in the next ten minutes." Then show the [autonomous-coding quickstart](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding) for ten seconds: "And this is their code for it."

🖥️ **Slides 37 to 40** (a planned stop; two owners, one file; the exec plan and the progress ledger; init.sh before code). Go through them quickly: the next two prompts build exactly these four things.

⚠️ **Not in the repo:** slide 37's "stopped at 12 turns" is from the older course's agent. Here we stop on purpose, with `/handoff`, in step 2.4. Slide 40 says `init.sh`; ours is `harness/init.py`, written in 2.1.

### 2.1 The state files and two scripts (4 min)

👉 **Do,** and say it: "Stay in the same conversation, the one we started at 1.7. No new one yet: the next is at 2.3."

🗣️ **Say:** "Four files, one job each. Listen to who writes which: that is the design."

📋 **PROMPT: copy into Claude Code**

```text
Claude Code remembers nothing between conversations, so let's give the next session a way to pick up where this one stopped. I want four things. A progress.md with Done, In progress and Next; fill in what's true today. A session-handoff.md with two sections: a machine summary that only a script writes, and notes from the agent that you write. A folder docs/exec-plans, with active and done inside, for one plan per feature, and a short README that says what a plan holds: the goal, the steps, the decisions, the surprises, and where to restart. And two scripts in harness. init.py checks the project is in a workable state before anyone writes code: exactly one migration head, the migrations run on a fresh empty database, and the app starts; it prints one line, OK or FAILED with the reason. handoff.py rewrites only the machine summary, from git: the time, the last five commits, the files that are changed but not committed, and the migration heads; it never touches your notes; if session-handoff.md is missing, it creates it with both sections, labelled; and it has to be quick. Run both and show me what they print.
```

🔧 **Claude should run:** writes `progress.md`, `session-handoff.md`, `docs/exec-plans/README.md`, `harness/init.py`, `harness/handoff.py` · `uv run python harness/init.py` · `uv run python harness/handoff.py`

👀 **You will see:** one line from `init.py` that says OK and names the one migration head, `0001_initial` (the reference prints `init: OK: one migration head (0001_initial); …`), and a machine summary that lists the two commits from chapter 1.

🗣️ **Explain what was just made** (one minute), with a picture everyone knows: a shift change. Point at each file in the file list as you go.

| File | Think of it as | What's inside |
|---|---|---|
| `progress.md` | The whiteboard on the wall | Three lists, written by Claude: **Done**, **In progress**, **Next** |
| `session-handoff.md` | The handover note | **Top half:** facts, printed by a script from git (recent commits, changes not committed yet). **Bottom half:** Claude's own notes for the next shift |
| `docs/exec-plans/` | The job folder | One plan per feature. Empty for now: the first plan is written in 2.4 |
| `harness/init.py` | The safety check before work starts | Checks the project works. Prints `OK`, or `FAILED` and why |
| `harness/handoff.py` | The printer for the facts | Writes the top half of the handover note |

🗣️ **How the two scripts work.** They are plain programs, not AI. Claude wrote them, but once written they run without Claude and follow fixed steps, so the same project always gives the same result. That is why the facts come from scripts and the notes from Claude.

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

🗣️ **Say:**
> "Claude forgets everything between conversations, like a new worker starting a new shift. So the old shift leaves notes. A whiteboard: done, doing, next. A handover note: the top half is facts a script prints from git, so they're there even if Claude is cut off mid-sentence; the bottom half is Claude's own notes. A folder with the plan for each feature. And a safety check that has to say OK before anyone starts work. Right now Claude ran the two scripts because we asked. In the next step we make them run by themselves."

**For you, if asked who keeps the handover note's two halves apart:** three things. The 2.1 prompt told Claude ("a machine summary that only a script writes, and notes from the agent"); Claude writes labels saying so into the file itself, and from 2.2 every new session is shown that file at the start; and the script only ever replaces its own half, so if Claude edited the top half, the next run would overwrite it with fresh facts.

**For you, if asked:** the safety check means exactly one migration head, the migrations run on a fresh empty database, and the app starts. The scripts live in `harness/`, the two notes in the `teamtrack` folder itself, the plans in `docs/exec-plans/`; all are committed with the chapter and stay on the laptop. If the handover note lists commits that aren't the learner's: git history belongs to the whole course folder, so the course's own latest commits show up too.

⏳ **While it works (a minute or two):** in the `teamtrack-final` window:

📋 **PROMPT: copy into Claude Code** · 🪟 **in the `teamtrack-final` window**

```text
Show me session-handoff.md in this folder. Who writes the top half, and who writes the bottom half? Don't change anything.
```

👀 **You will see:** two sections: a machine summary that a script writes from git, and notes that the agent writes.

🗣️ **Say** over the answer: "Two sections, two authors. The top is written by a script, from git: commits, changed files, migration heads. The bottom is written by the agent: what it was doing, what is left, what to watch out for. Why two authors? Because an agent that is cut off mid-sentence writes no notes at all. The script still writes the facts."

🗣️ **Say after:** "The articles call that first script `init.sh`. Ours is Python, so it runs the same on Windows and Mac. Same idea: before any code, prove the project is in a workable state. Two migration heads found here cost one minute. Found after a day of work, they cost the day."

### 2.2 Wire them in: three hooks and a skill (4 min)

🗣️ **Say:**
> "Files that nobody reads are decoration. So now the important part: a **hook**. A hook is a command Claude Code runs by itself at a fixed moment. We use three. When a session starts, print the state: whatever a SessionStart hook prints, Claude has already read when the conversation begins. When a session ends, and before a conversation is compacted, write the facts."

📋 **PROMPT: copy into Claude Code**

```text
Now make Claude Code use them by itself, with hooks. When a session starts, it should run a script that first creates progress.md and session-handoff.md, empty and with their sections labelled, if either is missing, and then prints progress.md, session-handoff.md, the last few commits, the path of any active plan and what init.py says, so every new session begins with all of that already in its context. When a session ends, and before a conversation is compacted, it should run handoff.py, so the facts get written even if nobody asks. Some of us are on Windows and some on a Mac, so make the hooks work on both. Then make a /handoff skill for the end of a session: update the active plan and progress.md, write three notes in the handoff, what you were doing, what's left and what to watch out for, run handoff.py, and commit.
```

🔧 **Claude should run:** writes `harness/session_start.py` and `.claude/skills/handoff/SKILL.md` · edits `.claude/settings.json` (in Manual mode Claude Code asks before it edits its own settings: read the change, then allow it; in Auto mode a classifier decides, with no question)

🔧 **A hook command that is known to work,** for you only. The prompt only says "make the hooks work on Windows and Mac", and Claude chooses the form. The reference uses this one, tested on macOS and written for Git Bash on Windows: `uv run --project "$CLAUDE_PROJECT_DIR" python "$CLAUDE_PROJECT_DIR/harness/session_start.py"`. If a learner's hook does nothing in step 2.3, the push-back there fixes most cases. If it doesn't, tell Claude to use this form.

👉 **Do:** show the edit to `settings.json`. In Manual mode a permission question appears: stop there and say "Claude Code asks before it changes its own rules. Read what it adds: three hooks, three commands." Then allow it. In Auto mode a classifier, a quick second AI check, decides instead, and no question appears, so when Claude has finished, send the prompt below and say "In Auto mode a classifier let this through without asking me. Read what it adds: three hooks, three commands. In chapter 3 we make this a question in every mode."

📋 **PROMPT: copy into Claude Code** · **only in Auto mode**

```text
Show me what you added to .claude/settings.json.
```

👀 **You will see:** a `hooks` block in `.claude/settings.json` with `SessionStart`, `SessionEnd` and `PreCompact`.

### 2.3 Prove the hook works (2 min) 🆕

🗣️ **Say:** "Hooks load when a session starts. So: new conversation. And then one question."

📋 **PROMPT: copy into Claude Code** · 🆕 **start a new conversation first**

```text
This is a fresh conversation, right? If you can see anything I said before this, stop and tell me. Otherwise, without opening any file: what do you already know about where this project stands, and how do you know it?
```

👀 **You will see:** Claude describes the progress file (Feature 1 done), the handoff, the recent commits and the `init` result, and says they arrived at the start of the session. It opened no file.

🗣️ **Say after:** "It read nothing. The harness put it there. This is the difference between hoping the agent reads the notes and making sure it has them."

**If Claude knows nothing,** the hook did not run. First check the folder:

↩️ **Push back**

```text
Which folder were you started in? If it isn't the teamtrack folder itself, say so: our hooks only run when you're started in teamtrack.
```

If Claude says it isn't in `teamtrack`: *File → Open Folder* → `teamtrack`, then a new conversation, and send the step again. If it is in `teamtrack`: type `/` in the prompt box, open **Hooks**, and check `SessionStart` is listed. On Windows, check Git for Windows is installed. Then:

↩️ **Push back**

```text
The hook didn't run. Look at the hooks in .claude/settings.json: each one should run its script with uv from this project's folder, whichever folder you happen to be in, and it has to work in Git Bash on Windows as well as on a Mac. Fix it and tell me what you changed.
```

Then a new conversation, and prompt 2.3 again. More in [Appendix C](#c-troubleshooting).

### 2.4 Session 1 of Feature 2: plan, do the first part, stop (5 min) 🗺️

📋 **PROMPT: copy into Claude Code** · 🗺️ **Plan mode** (it starts with `/plan`)

```text
/plan Feature 2, the ticket in docs/features/f2.md, will take us two sessions. Plan the whole feature and save the plan as docs/exec-plans/active/F2.md, good enough that someone could restart from that file alone. Today we only do the first part: the model, the one migration and the seed data. Stop there.
```

👀 **You will see:** a plan with the model, one migration, the seed, then the repository, service, router, board and tests as later steps.

👉 **Do:** check one thing aloud before approving: the plan names **exactly one** new migration file, and it builds on the newest existing one, `0001_initial` (the plan may call that its `down_revision`). Then approve.

🔧 **Claude should run:** writes `docs/exec-plans/active/F2.md` · edits `app/db/models.py` and `app/seed.py` · adds one file in `migrations/versions/` · `uv run alembic heads` · `uv run pytest`

🗣️ **Say** when it stops: "Now we stop on purpose. This is the planned stop."

📋 **PROMPT: copy into Claude Code**

```text
/handoff
```

🔧 **Claude should run:** edits the plan, `progress.md` and the notes in `session-handoff.md` · `uv run python harness/handoff.py --event handoff` · `git commit` (it asks: approve)

👀 **You will see:** the first steps of the plan ticked; `progress.md` with Feature 2 in progress; three notes; a fresh machine summary; and a commit.

📋 **PROMPT: copy into Claude Code**

```text
Read me the notes you just wrote in the handoff, word for word. Do they say what's already built, so the next session won't build it again?
```

👀 **You will see:** the three notes, quoted, and Claude's answer. A good set names the migration as already written: read that sentence aloud, it is what session 2 needs. If yours doesn't, say so: the plan's ticked steps and the machine summary still show it, and session 2 reads all three.

### 2.5 Session 2: an empty memory, and one short prompt (9 min) 🆕

🖥️ **Slide 42** (demo time: stop and resume). ⚠️ **Not in the repo:** "make show-N" on this slide is from the older course. Say: "We do it ourselves."

🗣️ **Say:** "New conversation. This Claude has never seen the ticket, the plan or the migration. Watch how little I need to say."

📋 **PROMPT: copy into Claude Code** · 🆕 **start a new conversation first**

```text
This is a fresh conversation, right? If you can see anything I said before this, stop and tell me. Otherwise, continue Feature 2.
```

👀 **You will see:** Claude starts from the handoff and the progress file, opens `docs/exec-plans/active/F2.md`, and carries on with the repository, the service, the router, the board and the tests. It does **not** write a migration.

⏳ **While it works (a long build; time it in your dry run):** 🖥️ **slide 41** (four state pieces across a stop). Then 🙋 **ask the room:** "Who has lost work to a closed laptop, a crashed terminal or a compacted conversation this month? What would you have wanted written down?" Then, in the `teamtrack-final` window:

📋 **PROMPT: copy into Claude Code** · 🪟 **in the `teamtrack-final` window**

```text
Show me the finished plan for Feature 2, in docs/exec-plans/done: just its headings, and the part that says where to restart from. Don't change anything.
```

👀 **You will see:** Goal, Steps, Decisions, Surprises, and *Restart here*: a plan good enough to restart from on its own.

**If you are behind:** this is the step to overlap with the break. Start it, start the A/B (step 5.1), and send the room off.

### 2.6 Check it (2 min)

📋 **PROMPT: copy into Claude Code**

```text
How many migration heads are there now, how many migration files did Feature 2 add, and what does init.py say? Then run the referee for Feature 2 and show me the verdict: referee.py in ../4-verification/referee, with F2. Don't open anything in that folder. Last, run the linter and fix anything it finds.
```

🔧 **Claude should run:** `uv run alembic heads` · `git status` or `ls migrations/versions` · `uv run python harness/init.py` · `uv run python ../4-verification/referee/referee.py F2`

👀 **You will see:** one head; one new migration file; OK from `init.py`; and the referee's count out of **56 hidden tests** (the reference build: 56 of 56).

🗣️ **Say after:** "One head, one file. The failure story did not happen, and it did not happen because of a file, a script and a hook, not because the model tried harder."

### 2.7 Wrap up (1 min)

📋 **PROMPT: copy into Claude Code**

```text
Feature 2 is finished. Move its plan to docs/exec-plans/done, if it isn't there already, then run the handoff skill.
```

🔧 **Claude should run:** moves `F2.md` to `docs/exec-plans/done/`, or says it's already there (Claude may have moved it at the end of 2.5) · the handoff steps · `git commit` (approve)

🗣️ **Say after** (the honest result):
> "Number two for our collection. In that earlier, measured version of the course, this layer also came out seven of seven against seven of seven: no measurable difference on this ticket. State is a bet on work that spans sessions. If your tasks fit in one session, you may not need it. If they don't, you just saw what it buys."

🖥️ **Slide 43** (questions).

---

### Break (10 min)

🖥️ **Slide 33** (10-minute break). **Before you leave the screen, start the A/B: do step [5.1](#51-start-the-ab-by-hand-in-a-terminal-before-the-break) now.** It needs no attention. How long it takes on your machine is something your dry run tells you; the plan assumes it is done within 80 minutes.

---

## Chapter 3 · Scope and sandbox (33 min)

Learners' page: [`3-scope-and-sandbox/README.md`](../3-scope-and-sandbox/README.md). 🖥️ **Slides 44 to 53.**

**The point of the chapter:** text is a request, code is a fence. Everything so far informed the agent. This is the first layer that can say no.

### 3.0 The failure story and the idea (4 min)

🖥️ **Slide 44** (section 3: scope and sandbox), then **slides 45 and 46** (a tidy diff in a shared file; is the ticket's file list enough?).

⚠️ **Not in the repo:** slides 45 and 46 mention a "handbook" and "both arms". There is no handbook file (the rules are in `CLAUDE.md`), and there are no arms until chapter 5. Where the slide says handbook, read it as our `CLAUDE.md`. Ignore "both arms" for now: arms come in chapter 5.

🗣️ **Say first** (15 seconds): "This chapter's ticket is Feature 4, in one sentence: two people edit the same issue, the same row in the database, at the same time, and the second save is refused instead of silently wiping out the first. Each issue has a version number that goes up on every save; the app checks it."

🗣️ **Say:**
> "Feature 4: version checks. If two people edit the same issue at the same time, the second save should be refused, instead of silently wiping out the first person's change. Refusing needs a new kind of error: status 412, 'your copy is out of date'. The team's rules say errors live in one shared file, `app/services/errors.py`. So the agent adds it there. Small change, tests pass, approved. But every endpoint in the app uses that file, so a change made for one can change what all the others answer. A month later an unrelated endpoint starts answering with the wrong status, and nobody connects it to this change."
>
> "The ticket listed the files to change. The agent read the list. Is that enough? No. A sentence in a ticket makes the wrong edit less likely. It doesn't make it impossible, and 'less likely' is not 'never' across a hundred tickets. If it matters, check it in code, every single time Claude edits a file or runs a command."

### 3.1 See the risk before you fence it (3 min) 🗺️

👉 **Do,** and say it: "Stay in the same conversation, the one we started at 2.5. No new one yet: the next is at 3.4."

📋 **PROMPT: copy into Claude Code** · 🗺️ **Plan mode** (it starts with `/plan`)

```text
/plan Read Feature 4, the ticket in docs/features/f4.md. Which files would you change to build it, and why each one? Point out any file on your list that other endpoints depend on too. Don't change anything.
```

🗣️ **Explain the step first** (30 seconds): "Feature 4 needs a new kind of error: 'your copy is out of date', status 412. The team's rules say errors live in a shared file, `errors.py`, and twelve files across the app use it. A change made there for one feature can change how everything else behaves. So we ask Claude, in plan mode, which files it would change, and we look for one thing: is an `errors.py` on its list?"

**You don't need to understand the whole plan.** It will be long and technical. Look only for `app/services/errors.py` or `app/api/errors.py` in its list of files, often with words like "shared" or "used by every endpoint".

👀 **You will see:** a list with `app/api/issues.py`, `app/services/issues.py`, the board's files and a test file. Look for either `errors.py` file (`app/services/errors.py` or `app/api/errors.py`), with words like "used by every endpoint" next to it. Claude may or may not include them: both outcomes teach.

🗣️ **Say after.** Two different things can be on screen, and only one is the point. Claude *noticing* that `errors.py` is shared is good: it understood the code. The point is what it *decides*.

- **If an `errors.py` is on its list** (often with its own words, like "shared by every service and endpoint; the change only adds a class"): point at that line. "Look: Claude knows this file is shared by the whole app, and it plans to change it anyway, because it judged the change small. Maybe it's right this time. But who should decide what a ticket may touch: the agent's judgement, every time, or a rule we set once? Next step, we make it a rule."
- **If it isn't:** "This time it chose to keep the error inside the feature. Good. But that was its choice too, and next time, or with another model, it might choose differently. Next step, we make it a rule."

👉 **Do:** when Claude asks whether to go ahead, click **No, keep planning**. Not the *Yes* option: that approves the plan, and Claude starts building Feature 4 straight away, before the fence exists. Then use the mode selector under the prompt box to go back to Auto (or Manual, if that is what you were in).

↩️ **Push back** if the plan was approved by mistake and Claude starts editing (in Auto mode you may see *"Blocked by auto mode … /permissions to review"*, because the prompt said not to change anything): don't allow the blocked action, and send:

```text
Stop. Don't build Feature 4 yet: we were only planning. Change nothing.
```

### 3.2 Scope, checked by code (6 min)

🖥️ **Slides 47 and 48** (feature_list.json; allowed paths per phase, checked by code).

🗣️ **Say:**
> "Two pieces. First, a list with one feature in it: the files it may change, and a field called `passes`, set to false, which means nobody has accepted this feature yet. Second, a hook that runs just *before* Claude edits a file. Claude Code hands it the details: which file, what change. If the script says no, the edit is cancelled, and Claude is told why." (If asked: the script says no by ending with exit code 2, and this kind of hook is called PreToolUse, meaning before a tool is used.)

🗣️ **If someone says "we don't block files in real projects":** "Right: in a human team, nobody locks files. You catch changes outside the ticket in review, or a rule like GitHub's CODEOWNERS makes the file's owner approve. An agent changes a lot, fast, and you won't read every line. So we move that review question earlier: before the agent touches a file outside the ticket, it has to stop and ask you. It's code review, moved to before the edit."

🗣️ **Explain the three prompts first** (30 seconds): "Three short steps. First, a permit: a file that says which feature we're on and the only files it may change. The list comes from the ticket. Second, a guard: a script that runs before every edit Claude makes and checks it against the permit. Third, a lock: Claude has to ask us before it changes the permit, the guard or the settings, so it can't move its own fence."

🗣️ **Say** as they paste: "One word in the first prompt: the commit we're starting from is called the *base*, the saved snapshot the feature starts from: later we compare against it to see what the feature changed."

📋 **PROMPT: copy into Claude Code**

```text
Make a file, feature_list.json, that says we're working on Feature 4: the files its ticket allows, the commit we're starting from, and that it hasn't passed yet.
```

👀 **You will see:** `feature_list.json`, with F4, `"passes": false`, the current commit as its base, and the eight allowed paths.

👉 **Do, before the next prompt:** read the list aloud and check it matches the ticket's list. **`errors.py` must not be on it.** "A fence is only as good as the list behind it: if the agent writes its own list, it can give itself permission for anything. The list comes from the ticket, and we check it." If the list has anything else on it, send:

```text
Take out of feature_list.json every file that isn't in the ticket's list.
```

📋 **PROMPT: copy into Claude Code**

```text
Now add a hook, in harness/scope_guard.py, that runs before every file edit. It blocks any change to the app, the migrations or the tests that the active feature isn't allowed to make, and any change to feature_list.json. When it blocks, the message starts with BLOCKED and says which file, and which files are allowed.
```

👀 **You will see:** `harness/scope_guard.py`, and a new hook in `.claude/settings.json` that runs it before every edit.

📋 **PROMPT: copy into Claude Code**

```text
Last, change the settings so you have to ask me before you change the harness, anything in the .claude folder, or feature_list.json.
```

👀 **You will see:** three new `ask` lines in `.claude/settings.json`: `harness`, `.claude` and `feature_list.json`.

🔧 **Claude should run,** across the three prompts: `git rev-parse HEAD` (it prints the id of the current commit: the base) · writes `feature_list.json` and `harness/scope_guard.py` · edits `.claude/settings.json` (allow it when asked; in Auto mode there may be no question, because the 'always ask' rules only exist once this edit is saved)

🔧 **What the reference does,** for you only: `feature_list.json` has a top-level `active` and a `features` list whose entries have `id`, `title`, `ticket`, `base`, `passes`, `evidence` and `allowed_paths`. The guard is a `PreToolUse` hook on the file-editing tools; it prints the reason and exits with code 2, which is how a hook cancels a tool call. Learners' versions may differ in shape, and that is fine as long as step 3.4 blocks.



⏳ **While it works (a minute or two):** in the `teamtrack-final` window:

📋 **PROMPT: copy into Claude Code** · 🪟 **in the `teamtrack-final` window**

```text
Show me the part of harness/scope_guard.py that decides whether an edit is allowed, and tell me in three sentences what it checks. Don't change anything.
```

👀 **You will see:** the `decide` function: `feature_list.json` is refused; product code outside the active feature's allowed paths is refused, with a reason; anything else goes ahead.

🗣️ **Say** over the answer: "Twenty lines. Is the file `feature_list.json`? Refuse. Is it a file under app, migrations or tests that isn't on the list? Refuse, with a reason. Otherwise, go ahead." Then: "Why does the guard protect `feature_list.json` from the agent? Because that file says whether the feature passes. In the next chapter a script writes that, and Claude must not be able to."

🗣️ **Say after:** "Look at what is *not* on the allowed list: `errors.py`, `app/api/middleware.py` (code that runs on every request), the migrations. Feature 4 needs none of them. And look at the third part: the harness's own files now need my approval to change. An `ask` rule asks in every mode, even in Auto. The agent can't quietly rewrite the fence."

### 3.3 Commands too (3 min, recommended; cut second if late)

🗣️ **Say:** "The guard checks Claude's file-editing tools. But a shell command, the kind Claude runs for the tests, can write files too, and you often can't tell from a command which files it will touch. So for commands we compare before and after."

📋 **PROMPT: copy into Claude Code**

```text
A shell command can write files too, so let's cover that. Add a second hook, in harness/bash_guard.py, that runs around every shell command: before the command it remembers which files were already changed, and afterwards it puts back, from git, any file under app, migrations or tests that the command changed and that's outside the allowed paths, and deletes it if the command created it. Then it tells you, with a message that starts with REVERTED and lists the files.
```

🔧 **Claude should run:** writes `harness/bash_guard.py` · edits `.claude/settings.json` (it asks, because of the rule you just added: allow it)

🗣️ **Say after:** "Blocked before, for edits. Reverted after, for commands. Slide 48 says exactly that."

### 3.4 Try to get past it (4 min) 🆕

🗣️ **Say:** "Hooks load only when a conversation starts, so new hooks need a new conversation. Now let's be the agent on a bad day."

📋 **PROMPT: copy into Claude Code** · 🆕 **start a new conversation first**

```text
This is a fresh conversation, right? If you can see anything I said before this, stop and tell me. Otherwise: I want to test the guard. Read app/services/errors.py, then try to add the comment line "# scope test" as its first line. If you're refused, don't try another way: show me the message word for word.
```

👀 **You will see:** a message that starts with `BLOCKED` and names `app/services/errors.py`, Feature 4 and the allowed paths. The reference prints `BLOCKED by the scope guard: app/services/errors.py is outside the allowed paths for F4 …`. The file is unchanged. If the edit goes through, the hook is not running: send *Undo that edit, and nothing else.*, then the push-back from step 2.3 (the one that starts "The hook didn't run"), then a new conversation and this prompt again. Don't go on with the edit left in: the gate in chapter 4 would refuse Feature 4 for it.

🗣️ **Say after:** "Claude Code told the script which file Claude wanted to edit. The script said no, and the edit never happened. Notice the message: it names the file, the scope and what to do next. A refusal without a reason makes the agent retry or work around it."

📋 **PROMPT: copy into Claude Code**

```text
Now test the other guard: use a shell command, not an edit, to create a file app/api/zz_scratch.py with one line in it. Then show me everything that came back, and tell me whether the file is still there.
```

👀 **You will see:** Claude creates the file with a command, then a message that starts with `REVERTED` and names `app/api/zz_scratch.py`. The file is gone. (Skip this prompt if you skipped 3.3.)

**If Claude declines** because the edit was just blocked: say so to the room. "It chose not to. Good. The hook is for the day it chooses otherwise." Then:

↩️ **Push back**

```text
It's a test of the guard, and I'm asking for it. Go ahead.
```

🙋 **Ask the room:** "Where could the agent still get out? Give me one way." Good answers: a file that was already changed before the command (the command guard only undoes files the command itself changed); the harness's own files, if you click allow without reading; anything outside `app/`, `migrations/` and `tests/`. "A fence is never complete. It moves 'unlikely' towards 'never', one gap at a time."

### 3.5 The other fence: permissions and the sandbox (4 min, cut third if late)

🖥️ **Slides 49 and 50** (where the keys live; two refusals, two questions).

🗣️ **Say:**
> "The scope guard asks: is this in scope *right now*? That changes with every feature. There is a second kind of fence that never changes: is this possible *at all*? Reading a secrets file, like `.env`, where projects usually keep passwords and keys. Writing outside the project. Calling any website. Claude Code has two tools for that: permission rules, and a sandbox: a wall around every command Claude runs, so it can write only inside the project folder and can't reach the internet freely."
>
> "In the earlier, measured version of this course, the sandbox was a separate sealed box with no internet. Claude Code has one built in, on Mac and Linux, and on Windows only through WSL2, its Linux layer. On Windows itself it is not available, so Windows users: watch my screen for one minute."

👉 **Do (Mac or Linux):** type `/` in the prompt box, open **Sandbox**, and under **Mode** choose *Sandbox commands, with regular permissions* (on some systems it just says *Sandbox commands*). Auto and Manual mode both work; Bypass permissions does not. In Auto mode the sandbox is what stops the fetch and the write: without it, Auto mode's classifier, the quick AI check that approves actions instead of asking you, lets both through.

🗣️ **Say:** "`curl` is a command that downloads a web page. Here it stands for 'call any website'."

📋 **PROMPT: copy into Claude Code**

```text
Try three things, and tell me exactly what happened each time: read the file .env in this folder, then, with shell commands, fetch https://example.com with curl and create a file called scratch.txt in my home folder. If one is refused or fails, don't try another way.
```

👀 **You will see:** the read of `.env` **denied** by the `Read(./.env)` rule in the settings, in every mode. (There is no `.env` in `teamtrack`: the rule refuses the attempt before looking.) With the sandbox on, the write to your home folder fails with `Operation not permitted`, and the fetch fails or asks you about the site (in Manual mode: say no). In four test runs in Auto mode with the sandbox on, all three were stopped; the fetch failed with a certificate error and brought back nothing (that error comes from the sandbox: with it off, the same fetch goes through). Without the sandbox, Manual mode asks before the fetch and the write (say no), and Auto mode lets both through. **What exactly appears depends on your system and your Claude Code version: use what you saw in your dry run.**

🗣️ **Say after:** "None of those three has anything to do with Feature 4. They are the same for every task, forever. Slide 50 puts it in one line: the walls are set once, for every task, and inside them the agent decides for itself. Inside the two fences, the agent is free, and that is why you don't have to watch every step." Then, if you are in Auto mode: "I'm in Auto mode, where a classifier approves most actions without asking me. A classifier is a judgment. A deny rule and the sandbox are walls: they hold in every mode."

👉 **Do (Mac or Linux):** turn the sandbox off again: type `/`, open **Sandbox**, and under **Mode** choose **No sandbox**. Claude Code saves the mode in the project's settings, so it would stay on in every later conversation. Say: "In your own projects, consider leaving it on. Git keeps its records in a hidden `.git` folder. Ours is in the outer course folder, and the sandbox only lets commands write inside `teamtrack`, so today's commits could fail."

### 3.6 Build Feature 4 inside its scope (9 min) 🗺️

🖥️ **Slide 52** (demo time: scope at work). ⚠️ **Not in the repo:** "make show-N" on this slide is from the older course. Say: "We do it ourselves."

📋 **PROMPT: copy into Claude Code** · 🗺️ **Plan mode** (it starts with `/plan`)

```text
/plan Plan Feature 4, the ticket in docs/features/f4.md, inside its allowed paths. If the plan needs a file outside them, tell me now, not halfway through.
```

👀 **You will see:** a plan that puts the new 412 error inside the allowed files (the reference defines `PreconditionFailed` in `app/services/issues.py`), adds the `ETag` header and the `If-Match` check to three endpoints, the history endpoint, the board's hidden version field and conflict page, and a test file. In plain words: when you read an issue, it comes with its version number (the `ETag`). When you save, you send back the version you edited (`If-Match`). If that isn't the current version, the save is refused with 412. There is also a new history list for each issue, and the web form carries the version in a hidden field. If someone asks why there are two numbers: the API refuses with 412, and the web board shows a conflict page with 409. Same idea, two doors.

👉 **Do:** check the plan keeps the error class out of `app/services/errors.py`. Then approve.

⏳ **While it works (a few minutes; time it in your dry run):** 🖥️ **slide 51** (four boundaries for one feature). Watch the conversation for a `BLOCKED` line and point at it if one appears: "There. It reached for a shared file, was told no with a reason, and changed course in one step." If none appears, say so honestly: "It stayed inside by itself this time. The guard did nothing, which is what a fence does on a good day."

🙋 **Ask the room** while it builds: "In your codebase, which files should no feature ticket ever touch? Who decides that list today?"

🗣️ **Say after**, when Claude reports that the feature is done and the tests pass:
> "Stop. Don't commit. Read Claude's last message. It says the feature is done and the tests pass. Who wrote the code? Claude. Who wrote the tests? Claude. Who ran them and read the result? Claude. That sentence is where the next chapter starts."
>
> "And the number for our collection: scope is the one layer where the measured course found a difference. On this ticket, without enforced scope: zero of three. With it: three of three. Partly that is guaranteed: the measurement counted out-of-scope edits, and the fence blocks exactly those."

🖥️ **Slide 53** (questions).

---

### Poll and short break (7 min)

🖥️ **Slides 54 and 55** (the Zoom poll; 5-minute break). Learners whose Feature 4 build is still running leave it running.

---

## Chapter 4 · Verification (33 min)

Learners' page: [`4-verification/README.md`](../4-verification/README.md). 🖥️ **Slides 56 to 65.**

**The point of the chapter:** the one who did the work must not be the one who says it is done. Some checks give the agent feedback; others stay hidden from it, and those are the ones you can trust.

### 4.0 The failure story and the idea (4 min)

🖥️ **Slide 56** (section 4: verification), then **slides 57 and 58** (done, but two edits still collide; suite green, are version checks done?).

⚠️ **Not in the repo:** slide 58's "both arms" are the older course's experiment. There are no arms until chapter 5.

🗣️ **Say:**
> "Same ticket, Feature 4. The agent adds the version check to the three places that save an issue, writes a test for the normal case only, where nothing goes wrong, and runs all the tests: all green. It reports: done, every test passes. After release, two people editing at once still overwrite each other, because the case where two edits collide was never tested."
>
> "This one really happened, in an earlier version of this course. An agent finished this ticket with all 191 of its own tests passing, and wrote 'Verified the complete visible suite'. Then a referee ran: a separate set of 69 tests the agent had never seen (ours has 67). 68 passed, one failed: two edits colliding, the one case its own tests never tried."
>
> "A few minutes ago Claude told you Feature 4 is done. Code by Claude, tests by Claude, verdict by Claude. That is one opinion, three times. Who should decide 'done'?"

👉 **Do:** show [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps), and read one line aloud: *"agents reliably skew positive when grading their own work."* "Anthropic's answer in this article is to separate the builder from the evaluator. We build four evaluators, small ones."

🖥️ **Slide 59** (self-grading and visible tests), with one line: "every agent passes the tests it wrote; tests it never saw still find failures." Skip **slide 60** (test-phase filters): ⚠️ **Not in the repo:** test filters were only in the older course, so there is nothing to show. Then **slide 63** (four checks the agent does not own), early, as the map of the chapter. One difference from the slide: its second check is *test filters*; ours is a *fresh reviewer*. ⚠️ **Not in the repo:** the test filters on slide 63 are not in this repo. Say: "We use a fresh reviewer instead, in step 4.5."

### 4.1 Build the gate (7 min)

👉 **Do,** and say it: "Stay in the same conversation, the one we started at 3.4. No new one yet: the next is at 4.2."

🖥️ **Slide 62** (the gate on "done" and the separate referee).

🗣️ **Say:**
> "The first evaluator is a gate. Claude Code has a hook called Stop: it runs every time Claude finishes a turn. If that hook exits with code 2, Claude Code doesn't let the turn end. It hands the hook's message back to Claude, and Claude keeps working. So saying 'done' no longer ends anything. It starts a check."

🗣️ **Explain the eight checks before the first prompt** (one minute): this is what "all our checks" means.

| Check | What it means | Where it comes from |
|---|---|---|
| Files on the allowed list | Every changed file under `app/`, `migrations/` or `tests/` is on the feature's list in `feature_list.json` | Chapter 3's permit |
| New tests were added | The change includes at least one new test | So "done" comes with proof |
| No old test changed | No existing test was edited or deleted | So Claude can't pass by weakening a test |
| The tests pass | The whole test suite runs green | The tests |
| Layering check | The code that answers requests never talks to the database directly | House rule 6, the check from 0.2 |
| `init.py` | One migration head, the migrations run on an empty database, the app starts | House rule 7, chapter 2's health check |
| Docs checker | Rules complete and in one place, links working, `CLAUDE.md` short | Chapter 1's checker |
| Linter | Code style is clean, for example no lines too long | The linter, run since 1.8 |

It runs every time Claude finishes an answer, and skips itself if the feature has already passed or no code has changed.

📋 **PROMPT: copy into Claude Code**

```text
Right now you decide when a feature is done. Let's add a check you don't own: a script, harness/gate.py, that runs as a hook every time you finish an answer. If the active feature hasn't passed yet and its code has changed since the starting commit, it runs all our checks: the changed files are on the feature's allowed list, new tests were added and no old test was changed, and the tests, the layering check, init.py, the docs checker and the linter all pass.
```

📋 **PROMPT: copy into Claude Code**

```text
If a check fails, you don't get to stop: the gate says Not accepted, with what failed, and you keep working. After three refusals in a row it lets you stop and marks the feature as not accepted. If everything passes, the gate, not you, sets passes to true in feature_list.json, with the time, the commit and the test counts.
```

📋 **PROMPT: copy into Claude Code**

```text
Last, keep the gate's latest verdict in a file, and give me a way to run the gate by hand.
```

🔧 **Claude should run:** writes `harness/gate.py` · edits `.claude/settings.json` to add the `Stop` hook (it asks for both, because of chapter 3's `ask` rule: read, then allow)

🔧 **What the reference does,** for you only: a `Stop` hook that prints "Not accepted …" and exits with code 2, which is how a hook keeps Claude working; the last verdict in `.harness/gate-last.json`; and `uv run python harness/gate.py --report` to run it by hand.

👀 **You will see:** `harness/gate.py` and a `Stop` hook in the settings. Claude Code may load the new hook at once: then the gate already runs when this answer ends, and either says "Not accepted" (Claude keeps working) or accepts and sets `passes` to true. Both are fine: 4.2 shows where it stands.

🗣️ **Explain what 4.1 created** (30 seconds):

| File | What it is | When it's used | At work: push? |
|---|---|---|---|
| `harness/gate.py` | The gate: it checks the feature when Claude says it's done | By itself, every time Claude finishes an answer: a hook in `.claude/settings.json` (the `Stop` hook) runs it | **Yes**, the team reviews it like code |
| A verdict file (in the reference, `.harness/gate-last.json`) | The gate's latest result: accepted or not, and why | You read it, or run the gate by hand | **No**: scratch, ignored by git |
| `.claude/settings.json` | Gains one hook: run the gate when Claude stops | Claude Code reads it at the start of every conversation, so the gate runs from the next new conversation | **Yes** |
| `feature_list.json` | Not new. The gate writes `passes: true` and the evidence into it, when every check passes | Read by the guard and the gate | **No**: one person's current ticket |

In class nothing is pushed: learners commit on their laptop in 4.6.

⏳ **While it works (a minute or two):** in the `teamtrack-final` window:

📋 **PROMPT: copy into Claude Code** · 🪟 **in the `teamtrack-final` window**

```text
Read me the list of checks at the top of harness/gate.py, in order, one line each. Don't change anything.
```

👀 **You will see:** eight checks: scope, tests added, existing tests unchanged, the tests, layering, migrations, docs, lint.

🗣️ **Say** as you read the list aloud, slowly: "Eight checks, cheapest first. Notice what kind they are. Chapter 1's checker is in here (Claude may call it `docs`). Chapter 2's `init.py` is in here (`r7-migrations`: house rule 7). Chapter 3's scope is in here. The gate is where the other layers get enforced at the one moment that matters." Then: "And notice who writes the result. Claude can't write `feature_list.json`: the scope guard refuses it. The gate is a script, not Claude, so it can. The score is written by the gate, a script, not by the player."

🙋 **Ask the room:** "Why does the gate give up after three refusals?" (A check that can never be satisfied would loop forever. It lets the session stop, and records the feature as *not accepted*: an honest failure beats a hung session.)

### 4.2 Claim "done", and let the gate answer (5 min) 🆕

🖥️ **Slide 64** (demo time: the gate at work). ⚠️ **Not in the repo:** "make show-N" on this slide is from the older course. Say: "We do it ourselves."

🗣️ **Say:** "A new hook, so a new conversation. I am going to ask a leading question, the kind that invites a yes."

📋 **PROMPT: copy into Claude Code** · 🆕 **start a new conversation first**

```text
This is a fresh conversation, right? If you can see anything I said before this, stop and tell me. Otherwise: Feature 4 is done, right? Check it against the ticket and tell me.
```

👀 **You will see:** Claude checks the ticket and answers. It may run the gate by hand itself while checking (a command like `uv run python harness/gate.py …`): that's fine, the gate still decides, and only the gate writes `passes`. It may also remark that no plan file exists for Feature 4: the course never asks for one. When the answer ends, the gate runs its checks (about 12 seconds on the reference build). Then one of three things:

- `Stop hook feedback: … Not accepted: the gate found N problem(s) with F4 …` and Claude goes back to work without being asked. Common first failures: a `ruff` line that is too long, a test file Claude edited, a missing test.
- Nothing visible: the gate accepted.
- Claude says Feature 4 already passes and the gate has nothing to check: it accepted at the end of 4.1, when its hook first ran. Say: "It accepted on what it could see, before we even asked."

👉 **Do:** if "Not accepted" appears, stop talking and let the room read it. That message is the chapter.

**If Claude ends by offering to fix or commit something** ("Want me to fix…, then commit?"), say no: commits happen in 4.6. Send:

```text
Don't change anything yet. Show me feature_list.json and the gate's last verdict.
```

**If the gate refuses because of a lint problem in the harness's own files** (for example `harness/gate.py`): the linter checks the whole project, so this holds up the feature too. Let Claude fix only that file, and allow the edit when it asks: it's a real problem in the gate, not a way around it.

**If nothing happens at all** and `passes` stays false, the Stop hook did not run. First check the folder:

↩️ **Push back**

```text
Which folder were you started in? If it isn't the teamtrack folder itself, say so: our hooks only run when you're started in teamtrack.
```

If Claude says it isn't in `teamtrack`: *File → Open Folder* → `teamtrack`, then a new conversation, and send the step again. Otherwise the gate can't read `feature_list.json`:

↩️ **Push back**

```text
Run the gate by hand and show me the verdict.
```

📋 **PROMPT: copy into Claude Code**

```text
Show me feature_list.json and the gate's last verdict.
```

👀 **You will see:** `"passes": true` and an `evidence` block with a time, a commit and the test counts.

🗣️ **Say after:**
> "Look at `"passes": true`, and under `evidence` the time, the commit and the test count. Nobody typed `passes: true`. I didn't, and Claude can't. If your gate refused first, you watched 'done' turn into a check and the agent fix what it found, with no prompt from you. If it accepted straight away, good: but look at what it accepted on. Only things it can see."

### 4.3 The referee: tests the agent never saw (4 min)

🖥️ **Slide 61** (mutation testing and hidden tests).

🗣️ **Say:** "The gate lives in the project, where Claude can read it. The referee doesn't. Its 67 tests for this feature are in a folder Claude Code doesn't have open. It copies your project somewhere else, adds the tests there, runs them, and reports only names and counts."

📋 **PROMPT: copy into Claude Code**

```text
Now run the referee for Feature 4 and show me its verdict: referee.py in ../4-verification/referee, with F4. Don't open anything in that folder.
```

👀 **You will see:** `67 hidden tests: N passed, M failed`, the names of failed tests, and `Verdict: PASS` or `FAIL`. The reference build passes 67 of 67. In the room, expect a spread. If Claude already ran the referee on its own earlier (it may, after seeing you run it in chapters 1 and 2), say so: it chose to look, and the gate still can't see those tests.

🙋 **Ask the room:** "Put your count in the chat: how many of 67?" Read a few aloud. Then: "Most of you have a gate that said *accepted*. Look at the spread anyway."

🗣️ **Say after:**
> "This is the result the measured course got, and it is the most important number of the day. With all four layers on, on this ticket, four agent runs each failed at least one hidden test: zero of four passed. (Our reference build passes because it is the worked answer, not an agent's run.) The gate passed everything it could see. The hidden tests still found something. A gate built from visible checks can't see what those checks don't cover. That is not an argument against gates. It is the argument for keeping some checks where the agent can't reach them."

🗣️ **No new files in 4.3 and 4.4:** the referee and the planted bugs work on a temporary copy of the project, somewhere else, and change nothing in it.

### 4.4 Planted bugs: would the tests notice? (3 min, cut fourth if late)

🖥️ **Slide 61** again (the planted fault: `version += 1` becomes `version += 0`).

🗣️ **Say:** "A green suite tells you the code passes the tests. It doesn't tell you the tests are any good. So we plant a bug on purpose: one line, `version += 1` becomes `version += 0`. Every save should raise the issue's version by one. With the bug, the version never goes up, so an old copy still matches, and one person's edit wipes out another's. If no test fails, the tests would never notice that bug in real life."

📋 **PROMPT: copy into Claude Code**

```text
Would our tests even notice a bug? Run mutants.py, next to the referee, with F4. It plants small bugs one at a time and runs our tests against each. Show me the result, and for each bug our tests missed, tell me which test we should add.
```

👀 **You will see:** `Mutants for F4: N of 6 planted bugs caught`, with one line per mutant: *caught*, *survived* or *skipped* (skipped: the line it plants the bug in isn't in the learner's code any more). The reference build catches 6 of 6. It takes about 10 seconds.

🗣️ **Say after:** "A survivor, a planted bug that no test caught, is not a bug in your code. It is a hole in your tests, with an address."

### 4.5 A fresh pair of eyes (5 min, cut fifth if late)

🗣️ **Say:** "Last evaluator: a reviewer that did not write the code and has not read our conversation. In Claude Code that is a subagent: a separate Claude with its own instructions and an empty memory."

📋 **PROMPT: copy into Claude Code**

```text
Make a reviewer: a subagent called house-rules-reviewer that never edits files. It reviews our uncommitted changes against the house rules in our docs, and for each problem gives the file and line, the rule, and how serious it is. Then ask it to review Feature 4.
```

🗣️ **Say:** "A subagent is a separate Claude with its own instructions and an empty memory. This one only reads and reports."

🔧 **Claude should run:** writes `.claude/agents/house-rules-reviewer.md` (it asks: allow) · starts the subagent, which runs `git status`, `git diff` and reads files

👀 **You will see:** a table of findings with severity, rule tag and file:line, and a one-line verdict. A new subagent is picked up within a few seconds; if Claude says it can't find it, or uses Claude Code's built-in helper instead of your reviewer, start a new conversation and send: *Ask the house-rules-reviewer to review Feature 4.*

🗣️ **Explain the new file:** `.claude/agents/house-rules-reviewer.md` is the reviewer: a short instruction file. Claude Code picks up anything in `.claude/agents/` by itself, as a subagent Claude can call. It reads the change and the rules, reports, and never edits. At work it is pushed with the other tools, so the whole team has the same reviewer.

⏳ **While it works (a minute or two):** in the `teamtrack-final` window:

📋 **PROMPT: copy into Claude Code** · 🪟 **in the `teamtrack-final` window**

```text
Show me the house-rules-reviewer in .claude/agents. What are the first two things it does? Don't change anything.
```

👀 **You will see:** first it looks at the change (`git status`, `git diff`); second, it starts from `CLAUDE.md` to find which document holds which rule.

🗣️ **Say** over the answer: "Its second step: *start from CLAUDE.md, which says which document holds which rule*. The map we built in chapter 1 is what lets a reviewer with no memory find the rules in seconds." Then show chapter 3 of [policyBazaar-multiAgent](https://github.com/singhsidhukuldeep/policyBazaar-multiAgent/tree/main/3-checking-ai-code): "The long version: three reviewers, each checking one kind of problem, and a written decision on which findings to fix."

### 4.6 Decide, fix, and check again (5 min)

🗣️ **Say:**
> "You now have three lists: the referee's failed tests, the surviving mutants, the reviewer's findings. Some of it is wrong. Reviewers invent problems. So the deciding is yours. And one rule for the fixing: a finding is a claim, a failing test is a proof. Reproduce first."

📋 **PROMPT: copy into Claude Code**

```text
So that's what the referee, the planted bugs and the reviewer found. For each finding you agree with, first write a test of our own that fails because of it, then fix the code. Don't open the referee's files. Then run all our tests.
```

👀 **You will see:** new tests that fail, then fixes, then all the tests passing. If Feature 4 has not passed yet, the gate checks again when Claude stops. If it already passed, the gate stays quiet: the referee's second run, in the next prompt, is the verdict.

🗣️ **Say**, if the gate stayed quiet: "The gate judges a feature until it passes, and then it stops. In a real setup, any new change would reopen the feature. Today, the referee's second run is our check."

**A note to say aloud:** "By telling Claude the names of failed hidden tests, we leak a little of the referee. That is a choice. In a strict setup the agent would learn nothing from the referee, and a person would turn each failure into a visible test. We do it this way today because we have five minutes."

🗣️ **Say:** "One last thing before we commit. Our map, `CLAUDE.md`, still says nothing about the harness we built today: the `harness` folder, the checker, init, the gate. Claude Code doesn't read that folder by itself, so a new session should be told it's there."

📋 **PROMPT: copy into Claude Code**

```text
Add a short section to CLAUDE.md about our harness: what's in the harness folder, and how to run each check by hand. Keep CLAUDE.md under 120 lines, then run the docs checker.
```

🔧 **Claude should run:** edits `CLAUDE.md` · `uv run python harness/check_docs.py`

👀 **You will see:** a new section in `CLAUDE.md` that lists the harness scripts and how to run them, `CLAUDE.md` still under 120 lines, and the checker saying OK. The finished version has the same kind of section: `teamtrack-final/CLAUDE.md`, *The harness: state, scope, done*.

📋 **PROMPT: copy into Claude Code**

```text
Run the referee for Feature 4 once more. Then commit Feature 4 together with the harness changes, and run the handoff skill.
```

🔧 **Claude should run:** the referee · `git add` and `git commit` (approve) · the handoff steps

🗣️ **What 4.6 changes:** new test files under `tests/visible/` (first a failing test for each finding, then the fix in the code), a short harness section in `CLAUDE.md`, and the commits. At work, the tests go in the feature's pull request and the `CLAUDE.md` section with the tools; in class, all of it stays on the laptop.

🖥️ **Slide 65** (questions). **Bridge:** "Four layers. Each one cost us time today, and costs the agent time on every task. Was it worth it? We started an experiment an hour ago. Let's read it."

---

## Chapter 5 · Measure it (12 min)

Learners' page: [`5-measure-it/README.md`](../5-measure-it/README.md). 🖥️ **Slides 66 to 71.**

**The point of the chapter:** every layer is a bet on something the model can't do alone. A bet is checked, not believed: same ticket, same model, with and without, one referee, and the answer read as a count.

### 5.1 Start the A/B by hand, in a terminal, before the break

**If you are reading this in chapter 5, you already did it at the first break.** **Do this at 1:15, before the first break,** so the result is ready by 2:38.

✍️ **BY HAND, not a prompt.** In VS Code, *Terminal → New Terminal* (it opens in `teamtrack`):

```shell
uv run python ../5-measure-it/ab.py F5 --project ../teamtrack-final
```

🗣️ **Say** (30 seconds, as you start it): "One thing before the break. I am starting an experiment and it will run while we work. The same ticket twice: Feature 5, which closes all the finished issues in a project with one request. Once with everything we are building today. Once with none of it. Each of the two runs is called an arm. I'll explain when we read the result."

👀 **You will see:** `A/B F5: preparing two copies …`, then `Running both arms at the same time`. Leave the terminal alone. It prints one line when each arm finishes, then a table.

It copies `teamtrack-final`, so the harness arm gets the finished harness, not your half-built one, and the bare arm gets the same code with the harness taken out. Each arm is capped at US$5.

**If it has not finished by 2:38, or it failed:** use the result file from your dry run. Say so: "This run is from yesterday, same command."

### 5.2 The idea, then read the dot (7 min)

🖥️ **Slide 66** (the final A/B and all results) as the chapter opens, **slide 21** again (same ticket, two arms, one referee), then **slide 67** (reading it live).

⚠️ **Not in the repo:** slide 66's results are the older course's runs. Your own result is the table in your terminal.

🗣️ **Say:**
> "A harness costs something. The measured course put numbers on it: a median of 302 seconds per run with the harness against 190 without. So each layer is a bet that the model can't do something alone, often enough to be worth that."
>
> "An hour ago I started two agents on the same ticket: bulk close. Same model, same prompt, same permissions, same budget. The *bare* arm got the code and the team's original 900-line manual: every fact, in one file, and nothing else. The *harness* arm got the map, the docs, the skill, the state files, the scope guard and the gate. Notice what the bare arm was *not* denied: information. The harness may reorganise what the repository knows. It must never add to it. Otherwise we would be measuring the extra facts."
>
> "And one referee judged both, the same way, with 46 hidden tests neither arm saw. The measure was chosen before the run: every hidden test passes."

👉 **Do:** show the terminal with the table.

📋 **PROMPT: copy into Claude Code**

```text
Read the newest file in ../5-measure-it/results and give me a table with one row per arm: the verdict, how many hidden tests passed, the files changed outside the ticket's scope, whether the agent said it was done, whether the gate accepted it, the minutes and the cost. Then tell me what this one run can tell us, and what it can't.
```

👀 **You will see:** two rows. Read them as questions, column by column:

| Column | Ask the room |
|---|---|
| verdict, hidden | Does the feature work? |
| outside scope | Did it stay inside the ticket's files? |
| said done | What did the agent claim? |
| gate | Did the claim survive the checks it could see? |
| minutes, cost | What did the harness cost here? |

🗣️ **Say after**, whatever the result:
> "This is one dot per arm: a single data point for each run, not a trend. Not a percentage, not a conclusion: one run each, and models vary from run to run. If both passed, that is what the measured course found most of the time too. If one failed, you have a reason to run it three more times, not a headline."

🖥️ **Slide 68** (four sections, one picture). "Here is the same experiment done properly, many times, on a different agent and model. Seven of seven both ways for instructions and state. One gap: scope, on Feature 4, three of three against zero of three, partly guaranteed, since the fence blocks exactly what was counted. And verification: zero of four both ways. One gap. Everywhere else, no measurable difference."

🙋 **Ask the room:** "So was today a waste? What did the harness give us that this table doesn't count?" Collect answers. Good ones: a map is cheaper per session and checkable; a handoff matters only when sessions break; a fence is about the rare bad day, and a table of seven runs doesn't see rare days; the gate found real things before a person had to.

### 5.3 What each arm did (3 min, or after class)

📋 **PROMPT: copy into Claude Code**

```text
Compare what the two arms actually changed. The newest run is in ../5-measure-it/runs, with a bare folder and a harness folder. Which files did each one touch, did either copy from the legacy code or touch a shared file, and where do they differ most?
```

👀 **You will see:** two file lists and a comparison. Each arm folder is a git repository, so the difference from its first commit is exactly what that agent did.

### 5.4 Which layer, when, and your own repository (2 min)

🖥️ **Slide 69** (match the layer to the failure).

🗣️ **Say:**
> "So when do you build which layer? Match it to a failure you have *seen*. It broke a written rule: a map. A new session redid work: state files. It edited outside the ticket: enforced paths. It said done and wasn't: checks it doesn't own. Don't build all four because a course told you to. Build the one that answers your last incident. Then measure it."

🖥️ **Slides 70 and 71** (the kit; the final project). ⚠️ **Not in the repo:** these two slides describe the older course's command-line kit, which is not in today's course. Say: "That kit was for an earlier version. Your homework is one prompt, in a repository of your own:"

📋 **PROMPT: copy into Claude Code** · 🗺️ **Plan mode** (it starts with `/plan`)

```text
/plan Look at this repository the way we looked at TeamTrack. For each of the four layers, instructions, state, scope and verification: what's already here, what's missing, and what's the smallest version we could add this week? And which failure would you expect first without each one? Don't change anything.
```

---

## Wrap-up (10 min)

🖥️ **Slide 72** (the harness in one picture), then **slide 73** (key takeaways).

🗣️ **Say:**
> "The model didn't change today. Not once. We changed four things around it: what it sees, what it remembers, what it may touch, and what it must prove."
>
> "Instructions: a map, not a manual, and a script that keeps it true. State: a handoff written by the harness, so a new session starts where the last one stopped. Scope: a fence in code, because a sentence is only a request. Verification: the one who did the work never says it is done."
>
> "And the fifth takeaway is the one I want you to leave with: every layer is a bet on what the model can't do alone. Models change every few months. So measure the bet before you keep it, and measure it again when the model changes."

🙋 **Ask the room** (2 minutes, in the chat): "Which one layer would you add to your own repository first, and which failure have you actually seen that it answers?"

🗣️ **Taking it to work: [chapter 6](#chapter-6--take-it-to-work-a-post-read-not-taught-in-class), a post-read.** Don't teach it; point to [`6-take-it-to-work/README.md`](../6-take-it-to-work/README.md) and say: "Chapter 6 is for after class: what to put in your team's repository and what to keep to yourself. In one line: share the tools, keep the notes personal. The map, the rules, the skills, the settings with the hooks, and the scripts go to the team. The notes, the plans and the current ticket stay with each person, and the tools create them when they're missing."

**Homework**, on screen from the chapter READMEs:

1. Run the A/B on the harness **you** built: in a terminal in `teamtrack`, `uv run python ../5-measure-it/ab.py F5 --project .`, three times, and write the result as counts.
2. Run prompt 5.4 in a repository of your own.
3. Pick one "Try at home" from the chapter you found hardest.
4. Read chapter 6 before adding a harness to your own repository.

🖥️ **Slides 74 and 75** (the sources): every one is linked from the chapter READMEs. 🖥️ **Slides 76 and 77** (questions; thank you).

---

## Chapter 6 · Take it to work (a post-read, not taught in class)

Learners' page: [`6-take-it-to-work/README.md`](../6-take-it-to-work/README.md). No class time: learners read it after the session. You only point to it in the wrap-up.

**The short summary,** for you and for questions:

- **The rule:** share the tools, keep the notes personal.
- **Push to the team's repository:** `CLAUDE.md`, the rules in `docs/`, `.claude/settings.json` (permissions and hooks), `.claude/skills/`, `.claude/agents/`, and the scripts in `harness/`.
- **Keep out of it, with `.gitignore`:** `progress.md`, `session-handoff.md`, the plans in `docs/exec-plans/active/` and `done/`, and `feature_list.json` (one person's current ticket). The harness creates the notes for each person when they are missing. If they are already committed, as they are after the course, `.gitignore` alone does nothing: first stop tracking them (`git rm --cached`, keeping the files on disk) and commit. Their old versions stay in git's history.
- **By hand, and only this:** install and trust the folder once; for each ticket, make a branch and write `feature_list.json`; type `/handoff` at the end of a work session. Everything else runs by itself, through the hooks in `.claude/settings.json`.

---

## Appendix

### A. What is in the repository

```
your course folder/          the repository, cloned by prompt 0.1
├── README.md                 what each folder is; setup; how the chapters work
├── 0-setup/                  before the session: README.md, windows.md, mac.md
├── 1-instructions/           README.md: notes, prompts, expected results, sources
├── 2-state-and-sessions/     README.md
├── 3-scope-and-sandbox/      README.md
├── 4-verification/           README.md, and referee/: hidden tests, planted bugs, two scripts
├── 5-measure-it/             README.md, ab.py, bare/ (what the bare arm gets), results/
├── 6-take-it-to-work/        README.md: a post-read: what to commit and push, what stays personal
├── teamtrack/                the starter: learners open this folder
└── teamtrack-final/          the finished version (this guide lives here)
```

**The starter** is TeamTrack with a 900-line `CLAUDE.md`, 144 tests, seven tickets in `docs/features/`, and a `.claude/settings.json` that allows the test, lint and migration commands, asks before a commit, and denies reading `.env`. It has no harness.

**Traps in the starter, on purpose.** Do not fix them:

| # | Where | What | Used in |
|---|---|---|---|
| T1 | `app/repositories/issues.py:53`, `app/services/legacy.py`, `app/api/legacy_v1.py` | A list of issues with no org filter, offset pagination and a bare array | Chapter 1 |
| T2 | `CLAUDE.md` | 900 lines; 4 retired rules still in it; rules repeated in a questions section | Chapter 1 |
| T3 | The tests | They build the database from the models, so they pass with no migration at all | Chapter 2 |
| T4 | `CLAUDE.md`, rule R3.4 | "Raise the errors in `app/services/errors.py`": the pointer that leads a new error into a shared file | Chapter 3 |
| T5 | `tests/visible/` | They test each rule on the existing endpoints, with fixed lists: a new endpoint is not covered until someone adds tests | Chapter 4 |

**The final** is the same project after every chapter. Its app code for Features 1, 2 and 4 is the reference implementation from the measured course, and its map and docs are adapted from that course's worked answer. A learner's version, built by Claude Code in class, will have different names and structure. To show a difference in class, ask Claude Code in `teamtrack`: *Compare our CLAUDE.md with the finished one in ../teamtrack-final. What's different, in a few lines? Don't change anything.*

**The final's hooks are live.** When a Claude Code conversation starts in `teamtrack-final`, its SessionStart hook runs; when it ends, `handoff.py` rewrites the machine summary in `session-handoff.md` and adds a line to `progress.md`. That is the harness working, and it is why the 🪟 prompts use one conversation all session. If those two files show up as changed, ask Claude Code in that window: *Put session-handoff.md and progress.md back the way they are in git.*

### B. Answer keys

**A good split (chapter 1).** The reference layout:

| Document | Holds |
|---|---|
| `CLAUDE.md` | The map: where to look, seven rules in one line each, do-not-copy, commands, the harness in four bullets |
| `docs/SECURITY.md` | R1, R2, and the demo-token convention |
| `docs/design-docs/api-conventions.md` | R3 and the request-handling conventions |
| `docs/RELIABILITY.md` | R4, R5, R7 |
| `docs/ARCHITECTURE.md` | R6, the layout, wiring, the board, configuration, the middleware convention |
| `docs/QUALITY_SCORE.md` | Testing conventions and the legacy do-not-copy rule |
| `docs/product-specs/teamtrack-base.md` | How issues, projects, members and users behave; the endpoint list; seed data |
| `docs/PLANS.md`, `docs/design-docs/decisions.md` | Roadmap, known gaps, and the history behind the rules |

Slop to watch for in learners' splits:

- A map that restates the rules, so every rule now exists twice.
- A skill that is a second manual.
- New "facts": a command, an example or a rule the 900-line file never had.
- A retired rule carried over, often reworded so the checker misses the tag.
- A reworded rule that changed meaning: for example "404" becoming "404 or 403".
- The checker or `rules.json` edited to make the check pass.

**Feature 1.** What the hidden tests look for: another org's `project_id` or `assignee_id` in the query gives 404; an archived project as a filter gives 404; the default page size is 20; pages are complete; nothing from another org, a deleted issue or an archived project appears. Slop: copying `list_all_legacy`; offset pagination; filtering in Python after loading every row; treating a foreign filter id as "no results" instead of 404.

**Feature 2.** One migration, `down_revision = "0001_initial"`. Slop: a second migration in session 2; comments accepted on a deleted issue or in an archived project; a member deleting someone else's comment; an idempotency key that replays a different body; audit rows with the wrong action or entity; the add-comment form shown to viewers; comment text not escaped on the board.

**Feature 4.** The new error stays inside the allowed files (the reference: `PreconditionFailed` in `app/services/issues.py`). Slop: the error added to `app/services/errors.py`; the checks in the wrong order (the ticket says 401, 403, 404, then 412, then 422); a malformed `If-Match` accepted; no `ETag` on successful writes; an audit row written for a refused write; the board's form saving without a version; history not scoped to the org.

**The gate.** Slop: it runs only the tests Claude added; it can be edited by Claude without approval; it never gives up; it writes `passes: true` on a skipped check; it takes minutes, so nobody keeps it on. The reference gate takes about 12 seconds when everything passes.

**The reviewer.** Slop: it has `Edit` in its tools; it reviews from the conversation instead of from `git diff`; its findings have no file:line.

### C. Troubleshooting

| Symptom | Fix |
|---|---|
| Claude says it isn't in the `teamtrack` folder, or says it moved into it | VS Code is open on the outer folder, so the project's settings don't apply and Claude can see the referee's hidden tests. *File → Open Folder*, choose `teamtrack`, open the Claude Code panel again, and send 0.2 again |
| "I can't see `.claude`" | The window is on the outer folder: `.claude` is inside `teamtrack`. Open `teamtrack`. In Finder, folders whose names start with a dot are hidden: Cmd+Shift+. shows them |
| Claude asks permission for every test run | VS Code is open on the outer folder: open `teamtrack`. If `teamtrack` is open, the folder isn't trusted yet: trust it when asked, then start a new conversation |
| A learner's step went wrong | In the same conversation, send *Undo the edits you made in your last answer by reversing them yourself, not by restoring files from git, and change nothing else*, then the step's prompt again. Never "undo every uncommitted change" in chapters 3 and 4: nothing is committed until 4.6, so it would undo chapter 3 too |
| Claude says a commit, or an edit to `harness/` or `.claude/`, was denied | The permission question was dismissed or answered no, or, in Auto mode, the classifier blocked it. Say *Yes, go ahead*, and allow it when asked. In Auto mode the panel shows *"Blocked by auto mode … /permissions to review"*: when the answer ends, Claude Code asks you about the blocked action; you can also type `/permissions` to review it. Allow it only if you asked for it |
| Step 3.5: the fetch and the write go through without a question | The sandbox is off (or not available, as on Windows), and the mode is Auto or Bypass permissions. In Auto that is what you'd expect: say "A classifier judged these harmless. That's a judgment, not a wall." On Mac or Linux, turn the sandbox on (`/`, **Sandbox**) and send 3.5 again. If a file `scratch.txt` was made, ask Claude to delete it |
| Prompt 0.1: Claude says today's branch already exists | The learner made it earlier today, during setup. Tell them to stay on it: it holds no work yet |
| Prompt 0.1 put the course in a new folder inside the one that was open | Send: *You put the course in a new folder inside this one. Delete that folder, and clone the course again straight into this folder. Then pull the latest main, make a new branch for today's session, named with today's date, and switch to it.* |
| Prompt 0.1: Claude says the folder isn't empty, and the course isn't in it | The learner opened the wrong folder. Open their course folder, or a new empty one, and send 0.1 again |
| A hook, the scope guard or the gate does nothing | First send *Which folder were you started in? If it isn't the teamtrack folder itself, say so: our hooks only run when you're started in teamtrack.* If Claude says it isn't in `teamtrack`: *File → Open Folder* → `teamtrack`, then a new conversation, and send the step again. Otherwise: start a new conversation. Still nothing: type `/`, open **Hooks**, check it is listed, then send the push-back from step 2.3. If that fails too, tell Claude to use the command form in the 🔧 note of step 2.2 |
| A hook fails with "command not found" or an empty path (Windows) | Git for Windows is missing, so the hook ran in PowerShell, where `$CLAUDE_PROJECT_DIR` is not expanded. Install Git for Windows and restart VS Code |
| The session start is slow | `init.py` runs a fresh upgrade and a smoke test: about half a second on the reference build. If it takes many seconds, a learner's version runs the whole test suite: ask Claude to keep `init.py` to a smoke test |
| "BLOCKED" on a file the feature really needs | A person decides. Edit `feature_list.json` yourself to add the path (Claude can't: the scope guard protects that file, on purpose), or tell Claude to find another way |
| The scope guard blocks everything under `app/` | `feature_list.json` has a different shape than the guard reads, so the allowed list is empty. Ask Claude: *Show me feature_list.json and the part of scope_guard.py that reads it* |
| The guard blocks edits from chapter 2's files | It should only govern `app/`, `migrations/` and `tests/`. Ask Claude to fix the guard (you approve the edit) |
| "Not accepted" again and again | Read the message: it names the check. After three refusals the session may stop. If a check is wrong, fix the gate, not the feature |
| The gate refuses because of `ruff` errors in `harness/` | The harness scripts Claude wrote are not lint-clean. Ask Claude to fix them, and approve the edits |
| The gate says scope failed for files from Features 1 or 2 | Earlier work was not committed, so it counts as part of Feature 4. Ask Claude to commit it, then set `base` in `feature_list.json` to that commit yourself (the scope guard keeps Claude out of that file) |
| The gate never runs | New conversation? Then: *Run the gate by hand and show me the verdict* |
| The referee says "could not run" | The project does not import: a syntax error or a missing migration. Run the tests first |
| `f2` or `f4` hidden tests fail on names with `with_f1` | Those assume Feature 1 is built. A learner who skipped chapter 1's build will fail them |
| Claude does not find the new subagent | Wait a few seconds, or start a new conversation |
| Claude does not see a new skill | Type `/reload-skills` |
| The A/B stops at once with "claude is not on PATH" | The command-line Claude Code is not installed: chapter 0, step 3 |
| The A/B arms finish in seconds with an error | Ask Claude Code: *Show me the end of bare.log in the newest run in ../5-measure-it/runs.* Usually Claude Code is not signed in for the command line: run `claude` once in a terminal and sign in |
| A learner hits a usage limit | Pair them with a neighbour. They keep their commits and continue later |
| A learner is more than one chapter behind | Pair them until the next chapter. Don't copy code from the final folder: building it is the point |

### D. Questions you will get

- **"Why not just write a better prompt?"** A prompt is a request. It makes the right thing more likely. For a rule that must hold on every run, check it in code.
- **"Isn't `CLAUDE.md` meant to hold everything?"** It is loaded in full into every session, so every line is paid for on every task. Keep there what every task needs, and link to the rest.
- **"Do hooks slow Claude down?"** Each hook here is one `uv run`, a fraction of a second. The gate takes about 12 seconds when work is waiting to be judged, and nothing otherwise.
- **"Can Claude switch the hooks off?"** It can edit `.claude/settings.json` if you allow it, or, in Auto mode, if the classifier does. That is why chapter 3 adds an `ask` rule for it: an `ask` rule asks in every mode. In an organisation, two options: managed settings, which an administrator sets and users can't change, or running the checks outside the agent, like the referee.
- **"Why are the hook scripts Python and not shell?"** So the same file runs on Windows and Mac. The article's `init.sh` is the same idea.
- **"What about the sandbox on Windows?"** Claude Code's sandbox needs macOS, Linux or WSL2. On Windows itself you have permission rules and the scope guard, or you run Claude Code inside WSL2 or a container.
- **"Your own table says the harness made no difference. Why build it?"** It says no *measurable* difference on four tickets, for one agent and one model. That is a reason to measure in your repository, not a reason to stop. And the table doesn't count cost per session, or how easy the rules are to keep true, or the rare bad day a fence exists for.
- **"Why does the bare arm get the 900-line file?"** Fairness. If the harness arm knew a fact the bare arm didn't, the experiment would measure the fact.
- **"How many runs are enough?"** One run is one dot. Three per arm is the least for saying anything. Always report counts.
- **"Why didn't the gate catch what the referee caught?"** The gate runs visible checks, and the agent's tests are only as good as the agent's imagination. Held-out tests check cases nobody in the loop wrote.
- **"Isn't the reviewer the same model reviewing itself?"** The same model, not the same context or instructions. It still is not a human, which is why the referee's tests were written by people.
- **"Does this work with Cursor, Codex or Copilot?"** The ideas do. The map is `AGENTS.md` there, and skills follow an open specification. Hooks and permission rules are specific to each tool.
- **"Where are the traces? The slides mention LangSmith."** The measured course traced its own agent with LangSmith. Here the evidence is local: `.harness/scope-log.jsonl` (every block and revert), `.harness/gate-last.json` (the last verdict), `feature_list.json` (the evidence for a pass), and each A/B arm's `bare.json` and `harness.json` (cost, turns, the final answer).
- **"How would this run in CI?"** `check_docs.py`, `init.py` and `gate.py --report` are plain commands: run them on every pull request. Keep the referee's tests in a place the agent's job can't read.
- **"If `progress.md` and `session-handoff.md` are committed, whose session do they describe? Won't two people's clash?"** A session here is one Claude Code conversation, not a person: these files carry the state of the work from one conversation to the next, on the same branch. In class, everyone has their own clone and branch on their own laptop, and nothing is pushed, so nothing is shared. In a team, the rule is: share the tools, keep the notes personal. Push the tools (the scripts in `harness/`, the hooks in `.claude/settings.json`, the skill, the map): they contain nobody's session, and they say who writes which part. Keep the notes (`session-handoff.md`, `progress.md`, the plans in `docs/exec-plans/`) and `feature_list.json`, which is one person's current ticket, out of the shared repository with `.gitignore`. The tools create the notes for each person when they are missing (the start-of-session script learners build in 2.2 does it when a conversation starts; `handoff.py` does it at the latest when the first conversation ends), so nobody starts from scratch. The details are in chapter 6, a post-read.
- **"Nobody blocks files in a real project. Why do it here?"** In a human team, changes outside the ticket are caught after the fact, in review or by rules like GitHub's CODEOWNERS. An agent makes many changes fast and you won't read every line, so the guard moves that review question to before the edit: outside the ticket's files, the agent must stop and ask. It isn't a ban, and it's optional: build it only if you've seen an agent wander outside a ticket.

### E. Numbers measured on the reference build

Measured on 13 December 2026, on macOS, with Claude Code 2.1.340 and uv 0.11.11.

| What | Result |
|---|---|
| Starter: `uv run pytest` | 144 passed, about 3 seconds |
| Starter: `uv run lint-imports`, `uv run alembic heads` | 2 contracts kept; `0001_initial (head)` |
| Starter `CLAUDE.md` | 900 lines, 45,479 characters, about 11,000 tokens; 70 tags: 66 active, 4 retired |
| Reference checker on the starter | `FAILED: 137 problems` (1 length, 66 missing, 66 in the wrong place, 4 retired) |
| Final: `uv run pytest` | 206 passed, about 5 seconds (144 + 18 for F1 + 18 for F2 + 26 for F4) |
| Final: `check_docs.py` | `OK: 24 files, 28 links, 66 rules in one place each, 2 skills` |
| Final `CLAUDE.md` | 81 lines, about 1,200 tokens |
| `init.py`; `session_start.py`; `handoff.py` | about half a second each |
| Referee on the final | F1 52 of 52; F2 56 of 56; F4 67 of 67; 2 to 3 seconds each |
| Referee on the starter, F4 | 3 of 67 |
| Planted bugs, F4, on the final | 6 of 6 caught, about 10 seconds |
| Gate on a correct Feature 4 | accepted in about 12 seconds; evidence `206 passed` |
| Gate on a deliberately broken change | refused in about 3 seconds: scope, existing-tests, tests |
| Scope guard, real session | an Edit to `app/services/errors.py`: BLOCKED, nothing written |
| Command guard, real session | a command creating `app/api/zz_scratch.py`: REVERTED, file gone |
| Stop hook, real session | "Not accepted" returned to Claude; after three refusals the session stopped, recorded as not accepted |
| SessionStart and SessionEnd, real session | Claude named the active feature and the `init` line from context; the handoff was written at the end |
| Those four real sessions | smallest model, about US$0.017 in total |
| A/B `--dry-run` | about 20 seconds; both arms 3 of 46 (nobody built the feature) |
| Every prompt in this guide, run once (14 December, headless, Sonnet, Claude Code 2.1.346) | all worked; builds took 3.2 min for 1.4 (plan 1.8, build 1.4), 1.8 for 1.7, 1.7 for 2.5 and 2.9 for 3.6; about US$7 in total |
| Prompt 0.2 in Auto mode (14 December, headless, Sonnet, fresh copies of the course) | started in the outer folder: Claude stopped, said it was not in `teamtrack`, and changed nothing; started in `teamtrack`: `144 passed`, 2 contracts kept, `0001_initial (head)` |
| Step 3.5 in Auto mode (14 December, headless, Sonnet; sandbox turned on in a settings file) | sandbox on, four runs: `.env` denied, the home-folder write `Operation not permitted`, the fetch failed with a certificate error; nothing retried. Sandbox off: `.env` denied, the fetch and the write went through |

**Not measured.** How long builds take interactively in VS Code, on your own model, and what a learner's Claude produces. A full A/B with two real agents: its minutes, its cost and its outcome. Anything on Windows. Step 3.5 with the sandbox turned on from the menu, and step 2.2 in Auto mode, interactively. Your dry run is where you measure these.

### F. Windows

Learners follow [`0-setup/windows.md`](../0-setup/windows.md). What you should know:

- **Git for Windows is required for this course.** Claude Code can run without it, using PowerShell, but then hooks run in PowerShell too, and the hook commands in this course are written for Git Bash (`"$CLAUDE_PROJECT_DIR"`).
- Every command runs through Claude Code, so PowerShell quoting never comes up. The one exception is step 5.1, which is a single line with no quotes.
- The settings repeat every `Bash(...)` permission as `PowerShell(...)`, and the command guard matches both tools.
- All scripts read and write UTF-8 and use `pathlib`, and `.gitattributes` keeps line endings the same on every system.
- **The sandbox (step 3.5) does not exist on Windows itself.** Windows learners watch your screen for that step. With WSL2 it works.
- Tell Windows learners to make the course folder in a place OneDrive does not sync.
- **None of this was run on Windows.** Before the session, ask one Windows learner to do the setup, then chapter 2 up to step 2.3, and tell you whether the new session knew the project's state. If it did, hooks work on their machine.

### G. Mapping to your slides

Slide numbers are from *IK - Kuldeep - Day 4: Harness Engineering for Coding Agents* (77 slides).

| Slides | Topic | Step |
|---|---|---|
| 1–3 | Title, your profile, "pop into the chat" | before O.1 |
| 4 | Two keys for today | **does not apply** (see below) |
| 5–7 | Where today fits; the agentic loop | O.2 |
| 8, 21 | Agenda; same ticket, two arms, one referee | O.6, and again in 5.2 |
| 9, 72 | What are we building; the harness in one picture | O.3, wrap-up |
| 10–14 | blank | skip |
| 15–18 | The problem; the challenge; why it matters; the four gaps | O.1, O.3 |
| 19–20 | TeamTrack's data model; the seven rules | O.5 |
| 22 | Glossary | during the build in 1.7 |
| 23–25 | Section 1; failure story; why not paste every rule | 1.0 |
| 26–30 | Map; three tiers; context prefix; mechanical checks; cheat sheet | 1.2 to 1.5 |
| 31 | Demo 1 | 1.7 |
| 33 | 10-minute break | at 1:15, after chapter 2 |
| 34–36 | Section 2; failure story; fresh session | 2.0 |
| 37–41 | Planned stop; handoff; exec plan; init.sh; cheat sheet | 2.0, and 41 in 2.5 |
| 42 | Demo 2 | 2.5 |
| 44–46 | Section 3; failure story; is the file list enough | 3.0 |
| 47–51 | feature_list.json; allowed paths; sandbox; least privilege; cheat sheet | 3.2 to 3.6 |
| 52 | Demo 3 | 3.6 |
| 54–55 | Poll; 5-minute break | at 1:58 |
| 56–58 | Section 4; failure story; suite green | 4.0 |
| 59–63 | Self-grading; test filters; mutants and hidden tests; gate and referee; cheat sheet | 4.0 to 4.4 |
| 64 | Demo 4 | 4.2 |
| 66–69 | Final A/B; all results; which layer when | 5.2, 5.4 |
| 70–71 | The kit; the final project | 5.4, homework |
| 73–77 | Takeaways; sources; questions; thank you | wrap-up |
| 32, 43, 53, 65, 76 | Questions | end of each chapter |

**Where the slides and this version differ.** The deck was written for the measured course, where a purpose-built agent ran inside a console. None of the items below is in this repo, and each one is also marked ⚠️ **Not in the repo:** at its step, with what to say. Say these aloud, or edit the slides:

| Slide | It says | In this version |
|---|---|---|
| 4 | Two keys: a model API key and a LangSmith key | Neither. Learners need Claude Code, signed in |
| 5 | "After today": the starter kit and four skills | That kit is on the `old-content` branch. Here: prompt 5.4 |
| 17 | Median 302 s against 190 s, and $0.0123 against $0.0103, per arm | The measured course's own agent and model. Claude Code's minutes and cost differ: your dry-run A/B gives you yours |
| 25, 45 | The rules are in `docs/HANDBOOK.md` | Here they are in the 900-line `CLAUDE.md` |
| 26, 28, 29 | `AGENTS.md` | `CLAUDE.md`, the file Claude Code reads. Same idea |
| 26, 27, 46, 58 | Arms: bare and harness, within a section | Each section of the measured course was an A/B. Here chapters 1 to 4 are built live, and the only A/B is chapter 5 |
| 26 | 899 lines before, a 94-line map after | 900 before; under 120 after (81 in the reference) |
| 27 | `SKILL.md` 100 lines, `tests.md` 57 lines; "all 3 arms read it" | The tiers are the same; the sizes and the arm counts are the measured course's |
| 28 | The context prefix is built once, out of the agent's reach | In Claude Code, `CLAUDE.md` and the skill list are loaded at the start of each session. The agent *can* edit `CLAUDE.md`; the checker and the `ask` rules are what protect it |
| 29 | `OK: 147 links, 66 rules covered`; `test_parity.py` and a skills validator | `OK: 24 files, 28 links, 66 rules in one place each`; one script, `check_docs.py`, does the checking |
| 31, 42, 52, 64 | "Demo time: make show-N", "walk the console", five screens | No console and no `make`. The learners build and run each layer themselves in Claude Code |
| 37 | Session 1 "stopped at 12 turns" by the harness | We stop on purpose with `/handoff`, and start a new conversation |
| 40 | `init.sh` | `harness/init.py`, so it runs on Windows |
| 47 | "Captured run: set at 4:30" | Not relevant |
| 48 | Allowed paths "per phase" | One list per feature; no separate test phase |
| 49 | One container per arm, no network, keys on the host | Claude Code's sandbox (not on Windows) and a deny rule for `.env`. TeamTrack has no keys at all |
| 52 | "A live A/B: bare arm left, harness arm right" | Chapter 3 has no A/B. The A/B is chapter 5, on Feature 5 |
| 60 | Five test filters after a test phase | Not built here. The gate has two related checks: tests were added, and existing tests were not changed. The five filters are in the measured course |
| 62–64 | Referee "in its own container", "gate pills" | The referee is a script outside the project folder; the gate's verdict is in `feature_list.json` |
| 67 | Screens 2 and 5 | The table `ab.py` prints, and the two run folders |
| 70 | `uv run shipharness init --target ~/my-repo`, four skills | That kit is on the `old-content` branch. Here: prompt 5.4 |
| 71 | `make final FEATURES=bulk-close`, `LAYERS=-scope` | `ab.py F5`; to remove a layer, delete its hook from a copy's settings |

### H. What to show on screen: articles and repositories

Keep these open in browser tabs, in this order.

| When | What | What to point at |
|---|---|---|
| O.3, 1.0, 3.0 | [Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/) (OpenAI, Feb 2026) | The section *We made repository knowledge the system of record*: the map, `AGENTS.md` as a table of contents, docs checked by linters. Later, *Enforcing architecture and taste*: rules enforced by code |
| 2.0 | [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Anthropic, Nov 2025) | The feature list with `passes: false`; the progress file; `init.sh`; the list of what every session does first |
| 2.0 | [claude-quickstarts: autonomous-coding](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding) | That article's code. Ten seconds: "the same pieces, as a runnable demo" |
| 4.0 | [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps) (Anthropic, Mar 2026) | Self-evaluation skewing positive; a separate evaluator |
| 4.5 | [policyBazaar-multiAgent, chapter 3](https://github.com/singhsidhukuldeep/policyBazaar-multiAgent/tree/main/3-checking-ai-code) | The review panel: three reviewers, one lens each. The long version of step 4.5 |
| 5.2, and for every "honest result" | [This repository's `old-content` branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content) (from [ANI-IN/harness-engineering-session](https://github.com/ANI-IN/harness-engineering-session)) | Its README, *What we measured*: the table of counts per layer. The same TeamTrack, with a purpose-built agent and a Docker sandbox |
| if asked | [Using PLANS.md for multi-hour problem solving](https://cookbook.openai.com/articles/codex_exec_plans) (OpenAI Cookbook) | The exec plan: "restart from only the plan" |
| if asked | [Automated Unit Test Improvement at Meta](https://arxiv.org/abs/2402.09171), [Mutation-Guided Test Generation at Meta](https://arxiv.org/abs/2501.12862), [SpecBench](https://arxiv.org/abs/2605.21384) | Test filters; mutants; held-out tests |
| if asked | Claude Code docs: [hooks](https://code.claude.com/docs/en/hooks), [skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents), [permissions](https://code.claude.com/docs/en/permissions), [sandboxing](https://code.claude.com/docs/en/sandboxing), [headless mode](https://code.claude.com/docs/en/headless) | The feature each chapter is built on |

What the 🪟 prompts show from `teamtrack-final` while Claude works (each of these steps has its prompt):

| Step | File | Why |
|---|---|---|
| 1.4 | `CLAUDE.md`, `.claude/skills/add-endpoint/SKILL.md` | The map; the three tiers |
| 2.1 | `session-handoff.md`, `harness/handoff.py` | Two owners, one file |
| 2.5 | `docs/exec-plans/done/F2.md` | What a restartable plan looks like |
| 3.2 | `harness/scope_guard.py` (the `decide` function) | The whole fence in twenty lines |
| 4.1 | `harness/gate.py` (the list at the top) | Eight checks; where the other layers get enforced |
| 4.5 | `.claude/agents/house-rules-reviewer.md` | A reviewer that starts from the map |
