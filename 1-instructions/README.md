# Chapter 1 · Instructions: a map, not a manual

> **Goal:** turn the team's 900-line `CLAUDE.md` into a short map, focused docs and one skill, with a script that proves no rule was lost. Then let Claude build Feature 1 with it.
> **Time:** about 33 minutes. **Work in:** `teamtrack`, on the day's branch from prompt 0.1.
> **The layer:** instructions are *what the agent knows*. This layer informs. It never blocks.

---

## Class notes

### The failure this layer is for

An illustrative ticket: *Feature 1, org-wide issue search, `GET /issues`.*

1. The agent looks for an example of "list issues" and finds `list_all_legacy` in `app/repositories/issues.py`.
2. It copies it: it is short, and it already paginates.
3. The tests create one org, so they pass.
4. The review approves: the new code looks like the code next to it.
5. After release, Acme sees Globex's issues.

The rule that forbids this is written down. It is rule `CV-03`, on line 592 of a 900-line file, and
the tenant rule it protects starts on line 205. The agent "read" the file. That did not help.

> "Anything it can't access in-context while running effectively doesn't exist."
> — [Harness engineering](https://openai.com/index/harness-engineering/), OpenAI

### Why not paste every rule into the prompt?

`CLAUDE.md` is loaded in full at the start of every session. It is the one file Claude always has.
That makes it tempting to put everything there, and three things go wrong:

1. **It crowds out the task.** Every session pays for all 900 lines, and the part a change needs is usually one or two sections.
2. **Too much guidance becomes no guidance.** When everything is marked important, nothing is. Retired rules sit next to live ones.
3. **It goes stale, and no script can check it.** One big file has no structure a program can verify.

The fix: **give the agent a map, not a manual.**

### Four ideas

| Idea | In Claude Code | What it does |
|---|---|---|
| **A map** | `CLAUDE.md`, under 120 lines | Says where each rule lives. It does not hold the rules |
| **Progressive disclosure** | Skills, in three tiers | Tier 1: the skill's name and description, always in context. Tier 2: `SKILL.md`, loaded when Claude picks the skill. Tier 3: files it links to, opened only when a step needs them |
| **A fixed prefix** | What every session starts with | The map and the list of skills: small, and the same every time |
| **Mechanical checks** | `harness/check_docs.py` | Links resolve, every rule lives in exactly one document, retired rules stay out. A script can check a map and focused docs; it can't check one big file |

### One rule for the split: reorganise, never add

The split moves text. It must not add a fact that the original file did not have, or the comparison
in chapter 5 stops being fair: the harness would know more, instead of knowing the same things in a
better shape. So the first thing you build is an inventory of the rules, before anything moves.

The team's manual tags every binding rule: `R1.1` to `R7.6` are the seven house rules, `CV-01` and
up are conventions, and a tag followed by "(retired …)" is a rule nobody follows any more. That
gives the script something to count.

---

## Do it

### 1.1 Tour the codebase 🗺️

Stay in the same conversation, the one you opened in `teamtrack` for prompt 0.2. The next new one is at 1.7.

```text
/plan I'm new here and I haven't read anything yet, so walk me through this codebase before I change it. In plain words, no code: what the app does, how the code is organised, the team's main rules in one line each, and anything in here a newcomer might copy by mistake and regret. Give me file:line for each point, keep it under 300 words, and don't change anything.
```

You should see: orgs and `org_id`; four layers (api, services, repositories, db) with the board on
top; the seven rules; and `list_all_legacy` at `app/repositories/issues.py:53`, with the legacy
`GET /v1/issues` endpoint. When Claude asks whether to go ahead, choose **No, keep planning**, then
switch the mode back with the selector under the prompt box.

Then look at the bait:

```text
Show me that legacy function you found, the whole thing. What does it do differently from the other functions in that file? Don't change anything.
```

You should see `list_all_legacy`: every issue, sorted, skip some, take some, and no `org_id` filter.
That is the function the failure story copies.

### 1.2 See what the manual costs

```text
How long is CLAUDE.md, in lines and roughly in tokens? Say I asked you to add one new endpoint that lists things: which parts of the file would you actually need, and what share of the file is that? And on which line is the rule about one org never seeing another org's data? Don't change anything.
```

You should see: 900 lines, around 11,000 tokens; the tenant rule at line 205; four or five of the
twenty sections, under a third of the file.

### 1.3 Make sure nothing can get lost: an inventory and a checker

```text
Before we split CLAUDE.md, I want to be sure no rule gets lost on the way. The file tags every rule, like [R1.2] or [CV-07], and marks some of them as retired. First, write the list of every tag to harness/rules.json, active and retired separately. Then write harness/check_docs.py, a small script we can run any time, that fails with a clear line for each problem it finds: CLAUDE.md is longer than 120 lines; a link in CLAUDE.md, docs or .claude points to a file or heading that isn't there; an active rule isn't defined, with its tag in square brackets, in exactly one document under docs; or a retired rule has come back. When everything is fine it prints one OK line with the counts. Run it now and tell me the counts and what it complains about.
```

You should see: **66 active tags and 4 retired** (`R2.5`, `R3.8`, `R7.5`, `CV-23`), and the checker
**failing**: the file is too long, no rule lives under `docs/` yet, and the retired rules are still
there. The reference checker reports 137 problems; yours may count differently. It fails now on
purpose. The split is finished when it passes.

If your counts are not 66 and 4, push back:

```text
I count 66 active rules and 4 retired ones. A tag counts once, where it's written in square brackets. Check rules.json again and tell me which tags you had wrong.
```

**The new `harness` folder.** It wasn't there before: Claude just created it for `rules.json` and
`check_docs.py`. It's our own folder for the scripts we build around the agent today (that's what
"harness" means). It's not a Claude Code standard, and Claude Code doesn't read it by itself: a script
in it runs only when you ask for it, or, from chapter 2, when a hook runs it. At the end of chapter 4
you add it to `CLAUDE.md`, so every new session knows it's there.

### 1.4 Plan the split, then build it 🗺️

```text
/plan Now let's split CLAUDE.md, the way the team's own meeting notes about splitting this file suggest. I want three things. A short CLAUDE.md that is only a map: where to look for what, the seven house rules in one line each with a link, the list of code never to copy, and the commands. A docs folder where every active rule lives in exactly one document: security for R1 and R2, API conventions for R3, reliability for R4, R5 and R7, architecture for R6, and the rest sorted into testing, product behaviour, plans and history. And one skill, add-endpoint, with the steps for adding an endpoint, and its test checklist in a separate file that it links to. Two rules for the move: copy the text as it is and don't add anything that isn't in the file today, and leave the retired rules out. In the plan, tell me which document gets which sections and tags.
```

Before you approve the plan, check:

- [ ] Every one of the seven house rules has exactly one home.
- [ ] The map keeps the do-not-copy list (`list_all_legacy`, `GET /v1/issues`, `services.legacy`).
- [ ] The skill holds steps and cites rules by tag. It does not repeat the rules.
- [ ] Nothing new: no rule, example or command that the 900-line file does not have.

If the plan falls short, choose **No, keep planning** and push back. For example:

```text
Two changes to the plan. The map shouldn't repeat any rule: one line and a link per house rule, nothing more. And don't reword rules while you move them: copy each one as it is.
```

Then approve. Claude writes the map, the docs and the skill. This takes a few minutes.

**While it builds** (🪟, on the instructor's screen): the instructor asks the finished version, in `teamtrack-final`. You don't need to send this. After class you can, in a second VS Code window on `teamtrack-final`:

```text
Give me a quick tour of CLAUDE.md in this folder: how long it is, what the table at the top is for, and where the rules themselves live. Then show me the top of the add-endpoint skill, and tell me what you always see, what you read only when you pick the skill, and what you open only when a step needs it. Don't change anything.
```

### 1.5 Run the checker until it passes

```text
Run the docs checker, harness/check_docs.py, and fix every problem until it says OK. Don't change the checker or rules.json to get there. Then run the tests, and tell me how many lines CLAUDE.md has now.
```

You should see: one `OK` line (the finished course prints
`OK: 24 files, 28 links, 66 rules in one place each, 2 skills`; at this point you have one skill and
fewer files, and yours will word it differently),
`144 passed`, and a `CLAUDE.md` under 120 lines. If the checker already says OK, the split was clean:
Claude has nothing to fix.

### 1.6 (if there is time) Watch the checker catch a mistake

```text
Let's see the checker catch a mistake. Rename the document that holds the tenant rule, run the checker and show me what it says, then undo the rename and run it again.
```

You should see the checker fail, with one line for every link that broke, naming the file it is
in. Then OK again.

### 1.7 The map at work: plan and build Feature 1 🆕 🗺️

Start a **new conversation**, so Claude begins with only the map and the list of skills.

```text
/plan This is a fresh conversation, right? If you can see anything I said before this, stop and tell me. Otherwise, plan Feature 1, the ticket in docs/features/f1.md. First tell me, in order, every file you read to prepare and why you opened it. Then the plan. Don't write code yet.
```

You should see the three tiers at work: Claude starts from the map (already in context), picks the
`add-endpoint` skill from its description, opens the security document for the tenant rule, and
names `list_all_legacy` as code it must not copy. Check the plan filters by `org_id` in the
repository and answers another org's project or assignee id with 404. If it doesn't say, push back
before you approve:

```text
What happens when the project or the assignee in the query belongs to another org, or the project is archived? Add that to the plan, with the rule it follows.
```

Then approve: Claude builds the feature and its tests.

### 1.8 Check it, and commit

```text
Run the tests and the linter, and fix anything the linter finds. Then show me a test that searches as an Acme user and proves no Globex issue comes back in the new search, and the line of code that filters by org. If no test does exactly that, tell me.
```

```text
Now run the referee for Feature 1 and show me its verdict. It's the script referee.py in ../4-verification/referee, and it takes F1 as its argument. Don't open anything in that folder.
```

The referee isn't something you build: it came with the course, ready-made. It keeps **52 hidden
tests** for Feature 1, prepared in advance and kept outside your project folder, so Claude never
sees them. At work, the same idea is tests someone else wrote, kept away from the agent. Chapter 4
explains why that matters; for now, read the verdict. If a hidden test fails, send
this with the test's name from the output. You can reuse it in every chapter:

```text
The referee says this hidden test failed: <paste the test name>. Don't open the referee's files. Work out from the name and the ticket what it checks, write a test of our own that fails for the same reason, then fix the code.
```

```text
Commit this as two commits: first the instructions (the map, the docs, the skill and the checker), then Feature 1.
```

What goes where: the first four rows below are the first commit, the last row the second.

| The prompt says | What it means | The files (names can differ) |
|---|---|---|
| the map | The new short `CLAUDE.md` | `CLAUDE.md` (changed) |
| the docs | The documents the rules moved into | the new files under `docs/` (not `docs/features/`, the tickets, which don't change) |
| the skill | The how-to for adding an endpoint, and its test checklist | `.claude/skills/add-endpoint/` |
| the checker | The checker and its list of every rule | `harness/check_docs.py`, `harness/rules.json` |
| Feature 1 | The new search, and its tests | the changed files under `app/`, and the new test file under `tests/visible/` |

---

## Check yourself

- [ ] `CLAUDE.md` is under 120 lines, and the docs checker prints `OK`.
- [ ] You can say where the tenant rule lives now, and how Claude finds it.
- [ ] `GET /issues` exists, the tests pass, and nothing in it comes from the legacy code.
- [ ] Two commits: the instructions, then the feature.

---

## After class

**Remember**

- **A map, not a manual.** `CLAUDE.md` is loaded every session, so it is the most expensive place to put text. Keep it to what every task needs, and point to the rest.
- **Three tiers.** A skill's description is always in context; its body loads when it is picked; its references load when a step needs them. Write the description for the moment Claude decides whether to pick it.
- **Reorganise, never add.** If the harness knows more than the repository did, you are measuring the new facts, not the harness.
- **If a script can't check it, it will go stale.** Links, rule coverage and retired rules are cheap to check on every change.
- **This layer informs; it does not block.** Claude can still ignore a rule it has read. Chapters 3 and 4 add the layers that can say no.

**An honest result.** The measured version of this course ran this section as an A/B seven times:
the bare agent, which had the same rules in one handbook, passed 7 of 7, and so did the agent with
the map. The map is cheaper to load, checkable and easier to keep true, but on this ticket it did
not change the outcome. Measure before you claim more
([old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content)).

**Common mistakes**

- Splitting first and checking later. Without the inventory you cannot tell whether a rule was lost.
- A map that repeats the rules "for convenience". Then there are two copies, and they drift.
- A skill that is a second manual. A skill is an order of work that cites rules; the rules stay in the docs.
- Letting Claude "improve" a rule while moving it. Moving and changing are two separate commits.

**Try at home**

- Run `check_docs.py` as a pre-commit hook or in CI, so a broken link fails the build.
- Open your own project's `CLAUDE.md` (or `AGENTS.md`). How many lines does a typical task need? Ask Claude, the way step 1.2 does.
- Add a second skill, `change-schema`, from the manual's "Changing the schema, step by step".

---

## Sources

- [Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/) (Ryan Lopopolo, OpenAI, 2026): "a map, not a manual"; `AGENTS.md` as a table of contents; docs checked by linters. Read the section *We made repository knowledge the system of record*.
- [Claude Code: how Claude remembers your project](https://code.claude.com/docs/en/memory): how `CLAUDE.md` is loaded.
- [Claude Code: skills](https://code.claude.com/docs/en/skills) and the [Agent Skills specification](https://agentskills.io/specification): the three tiers.
- [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Justin Young, Anthropic, 2025): context is a limited resource.
- The finished version of this chapter: [`teamtrack-final/CLAUDE.md`](../teamtrack-final/CLAUDE.md) (81 lines), [`teamtrack-final/docs/`](../teamtrack-final/docs/), [`the add-endpoint skill`](../teamtrack-final/.claude/skills/add-endpoint/SKILL.md) and [`check_docs.py`](../teamtrack-final/harness/check_docs.py).
- The same exercise in the measured course: `section-1-instructions/` on the [old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content/section-1-instructions).
