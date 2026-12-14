# Chapter 4 · Verification: what proves it is done

> **Goal:** take "done" away from the agent. A gate that runs when Claude stops, a referee with hidden tests, planted bugs, and a reviewer with a fresh context. Then finish Feature 4 properly.
> **Time:** about 33 minutes. **Work in:** `teamtrack`, with Feature 4 built and not committed.
> **In this folder:** [`referee/`](referee/): the hidden tests, the planted bugs, and the two scripts that run them. Claude must not open it.
> **The layer:** verification is *what proves it is done*.

---

## Class notes

### The failure this layer is for

An illustrative ticket: *Feature 4, version checks on issue edits: stop lost updates.*

1. The agent adds the version check to three endpoints.
2. It writes a happy-path test.
3. It runs the suite: all green.
4. It reports "Done, the full suite passes."
5. After release, two editors still overwrite each other.

A real run from the measured version of this course: a bare agent finished Feature 4 with
191 visible tests passing, wrote "Verified the complete visible suite", and claimed done. The
referee failed it: 68 of 69 hidden tests passed. One combined case, which its own tests never
tried, was wrong.

> "Agents reliably skew positive when grading their own work."
> — [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps), Anthropic

### Suite green. Is it done?

At the end of chapter 3, Claude told you Feature 4 was done. Look at what stands behind that
sentence: the agent wrote the code, wrote the tests, ran the tests, and graded the result. Every
part of the evidence has the same author. **"Done" is the model's own claim.** Nobody has checked
it yet.

### Four checks the agent does not own

| Check | When | Asks | Does the agent see it? |
|---|---|---|---|
| **The gate** | Every time Claude stops | Scope, tests added, existing tests untouched, suite green, layering, migrations, docs, lint: do they pass? | Yes: failures come back, and it keeps working |
| **A fresh reviewer** | Before a commit | Does the change keep the house rules, read by someone who didn't write it? | Yes: as findings |
| **Hidden tests** | After the agent stops | Does the feature work, including cases its own tests never tried? | No |
| **Planted bugs** (mutants) | After the agent stops | Would its tests notice a bug? | No |

Two give feedback during the work. Two stay held out, and that is what keeps them honest: an agent
can't overfit to a check it has never seen.

### The gate: "done" starts a check

A `Stop` hook runs when Claude finishes a turn. If the hook exits with code 2, Claude Code does not
let the turn end: it hands the hook's message back to Claude, which keeps working. So the gate is a
script that either lets Claude stop, or answers **"Not accepted"** with the first failures. Only
the gate writes `passes: true` into `feature_list.json`, together with the evidence. The agent
can't write that file at all: the scope guard from chapter 3 refuses it.

### The referee: outside the agent's reach

The gate lives in the project, where Claude can read it. The **referee** lives in this chapter's
folder, outside the folder Claude Code has open. It copies your project somewhere else, adds the
hidden tests there, and runs them. Nothing of it ever enters the project.

### Mutants: testing the tests

A **mutant** is a copy of the code with one small planted fault:

```
original    issue.version += 1
mutant      issue.version += 0
```

Run the test suite against the mutant. If a test fails, the mutant is **caught**. If everything
still passes, it **survived**: your tests would not notice that bug. A green suite tells you the
code passes the tests. Mutants tell you whether the tests are worth passing.

---

## Do it

### 4.1 Build the gate

Stay in the same conversation, the one you started at 3.4. The next new one is at 4.2.

What the gate checks, in plain words:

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

```text
Right now you decide when a feature is done. Let's add a check you don't own: a script, harness/gate.py, that runs as a hook every time you finish an answer. If the active feature hasn't passed yet and its code has changed since the starting commit, it runs all our checks: the changed files are on the feature's allowed list, new tests were added and no old test was changed, and the tests, the layering check, init.py, the docs checker and the linter all pass.
```

```text
If a check fails, you don't get to stop: the gate says Not accepted, with what failed, and you keep working. After three refusals in a row it lets you stop and marks the feature as not accepted. If everything passes, the gate, not you, sets passes to true in feature_list.json, with the time, the commit and the test counts.
```

```text
Last, keep the gate's latest verdict in a file, and give me a way to run the gate by hand.
```

What 4.1 creates: `harness/gate.py`, the gate, which a new hook in `.claude/settings.json` runs
every time Claude finishes an answer; a file with its latest verdict; and, when everything passes,
`passes: true` with the evidence in `feature_list.json`. At work, the gate and its hook are pushed
with the other tools; the verdict file and `feature_list.json` stay personal.

Claude Code asks before it edits `harness/` and the settings: that is the `ask` rule from chapter 3.
Read each change, then allow it. Claude Code may load the new hook at once, so the gate can already
run when this answer ends.

**While it builds** (🪟, on the instructor's screen): the instructor asks the finished version, in `teamtrack-final`. You don't need to send this. After class you can, in a second VS Code window on `teamtrack-final`:

```text
Read me the list of checks at the top of harness/gate.py, in order, one line each. Don't change anything.
```

### 4.2 Claim "done", and let the gate answer 🆕

Start a **new conversation**, so the Stop hook loads.

```text
This is a fresh conversation, right? If you can see anything I said before this, stop and tell me. Otherwise: Feature 4 is done, right? Check it against the ticket and tell me.
```

Watch the end of Claude's answer. The gate needs a few seconds for its checks. Either you see
If Claude ends by offering to fix or commit something, say no (commits happen in 4.6) and send:

```text
Don't change anything yet. Show me feature_list.json and the gate's last verdict.
```

`Stop hook feedback: Not accepted: …` and Claude goes back to work without being asked, or the gate
accepts silently, or Claude says Feature 4 already passes: the gate accepted at the end of 4.1, as
soon as its hook was in place. If nothing happens at all and `passes` stays false, first check the folder:

```text
Which folder were you started in? If it isn't the teamtrack folder itself, say so: our hooks only run when you're started in teamtrack.
```

If Claude says it isn't in `teamtrack`: *File → Open Folder* → `teamtrack`, then a new
conversation, and send 4.2 again. If it is, send:

```text
Run the gate by hand and show me the verdict.
```

Then:

```text
Show me feature_list.json and the gate's last verdict.
```

You should end with `"passes": true` and evidence you did not type: a time, a commit, test counts.

### 4.3 The referee: tests the agent never saw

```text
Now run the referee for Feature 4 and show me its verdict: referee.py in ../4-verification/referee, with F4. Don't open anything in that folder.
```

The referee holds **67 hidden tests** for Feature 4. The gate accepted the feature. Does the
referee? Write down the count and the names of any failed tests.

### 4.4 Planted bugs: would the tests notice?

```text
Would our tests even notice a bug? Run mutants.py, next to the referee, with F4. It plants small bugs one at a time and runs our tests against each. Show me the result, and for each bug our tests missed, tell me which test we should add.
```

You should see six planted bugs, each *caught*, *survived* or *skipped* (skipped: the line it
plants the bug in isn't in your code any more, because your Feature 4 changed it). On the reference build all six are
caught. A survivor is not a bug in your code: it is a missing test.

### 4.5 A fresh pair of eyes

```text
Make a reviewer: a subagent called house-rules-reviewer that never edits files. It reviews our uncommitted changes against the house rules in our docs, and for each problem gives the file and line, the rule, and how serious it is. Then ask it to review Feature 4.
```

This creates `.claude/agents/house-rules-reviewer.md`: the reviewer's instructions. Claude Code
picks up anything in `.claude/agents/` by itself, as a subagent Claude can call.

The reviewer has not seen your conversation, the plan, or Claude's confidence. It starts from the
map you wrote in chapter 1, which is what a map is for. If Claude can't find the new subagent, or
runs the review through a general-purpose agent instead, start a new conversation and send: *Ask the
house-rules-reviewer to review Feature 4.*

**While it builds** (🪟, on the instructor's screen): the instructor asks the finished version, in `teamtrack-final`. You don't need to send this. After class you can, in a second VS Code window on `teamtrack-final`:

```text
Show me the house-rules-reviewer in .claude/agents. What are the first two things it does? Don't change anything.
```

### 4.6 Decide, fix, and check again

You now have three lists: the referee's failed tests, the surviving mutants, and the reviewer's
findings. Some findings will be wrong. The prompt has Claude prove each one with a failing test first;
read its list, and tell it to drop any you disagree with.

```text
So that's what the referee, the planted bugs and the reviewer found. For each finding you agree with, first write a test of our own that fails because of it, then fix the code. Don't open the referee's files. Then run all our tests.
```

If Feature 4 has not passed yet, the gate checks again when Claude stops. If it already passed, the
gate stays quiet: it judges a feature until it passes. The referee's second run is then the verdict.

Before you commit, tell the map about the harness. Claude Code doesn't read the `harness` folder by
itself, so a new session should learn from `CLAUDE.md` that it's there:

```text
Add a short section to CLAUDE.md about our harness: what's in the harness folder, and how to run each check by hand. Keep CLAUDE.md under 120 lines, then run the docs checker.
```

You should see a new section in `CLAUDE.md` that lists the harness scripts and how to run them,
`CLAUDE.md` still under 120 lines, and the checker saying OK.

```text
Run the referee for Feature 4 once more. Then commit Feature 4 together with the harness changes, and run the handoff skill.
```

---

## Check yourself

- [ ] `feature_list.json` says `"passes": true`, and you did not write that line, and neither did Claude.
- [ ] You saw "Not accepted" at least once, or you can say which check would have produced it.
- [ ] You know your referee count for Feature 4 (out of 67) and how many mutants survived.
- [ ] Feature 4 is committed.

---

## After class

**Remember**

- **The author doesn't grade.** Code, tests and verdict from one author is one opinion, three times.
- **"Done" starts a check.** Make the claim trigger the verification, automatically, every time.
- **Feedback checks and held-out checks.** The gate and the reviewer steer the work. The hidden tests and the mutants judge it. Keep the two kinds apart.
- **Green is not the same as tested.** A suite that passes on a planted bug is not testing that behaviour.
- **A finding is a claim; a failing test is a proof.** Reproduce before you fix.

**An honest result.** In the measured version of this course, this section came out 0 of 4 against
0 of 4: with all four layers on, the agent still failed the referee on Feature 4 every time, and so
did the bare agent. The gate passed everything it could see, and the referee still failed the run.
A gate built from visible checks cannot see what those checks don't cover. That is the argument
for held-out checks, not against gates
([old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content)).

**Common mistakes**

- A gate that only runs the agent's own tests. It agrees with the agent by construction.
- Showing the hidden tests to the agent "just this once". They are visible tests from then on.
- Letting the agent edit the gate, or the list the gate writes. Fence the harness (chapter 3).
- Fixing every reviewer finding. Some are wrong; triage is a human job.
- A gate with no way out. Cap the refusals, and record the failure honestly.

**Try at home**

- In the middle of a feature, ask Claude Code to run the gate by hand and show you its verdict. Which check fails first?
- Write one mutant of your own for the code Feature 4 added, in the format of [`referee/mutants/f4.jsonl`](referee/mutants/f4.jsonl). Do your tests catch it?
- Compare this chapter with chapter 3 of [policyBazaar-multiAgent](https://github.com/singhsidhukuldeep/policyBazaar-multiAgent/tree/main/3-checking-ai-code): one reviewer here, a panel of three there, each with one lens. Add a second reviewer that may only use the API, never read the code.

---

## Sources

- [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps) (Prithvi Rajasekaran, Anthropic, 2026): separating the builder from the evaluator, and why self-grading skews positive.
- [Automated Unit Test Improvement using Large Language Models at Meta](https://arxiv.org/abs/2402.09171) (Alshahwan et al., FSE 2024): keep a generated test only if it builds, passes reliably and adds coverage. The source of "tests added" as a filter.
- [Mutation-Guided LLM-based Test Generation at Meta](https://arxiv.org/abs/2501.12862) (Foster et al., 2025): mutants as the measure of what tests catch.
- [SpecBench: Measuring Reward Hacking in Long-Horizon Coding Agents](https://arxiv.org/abs/2605.21384) (Weco AI, 2026) and [its repository](https://github.com/WecoAI/SpecBench): visible tests check features in isolation; held-out tests check them in combination.
- [Claude Code: hooks](https://code.claude.com/docs/en/hooks) (the `Stop` hook) and [subagents](https://code.claude.com/docs/en/sub-agents).
- The finished version of this chapter: [`gate.py`](../teamtrack-final/harness/gate.py), [`feature_list.json`](../teamtrack-final/feature_list.json) with its evidence, and [the reviewer](../teamtrack-final/.claude/agents/house-rules-reviewer.md).
- The same layer in the measured course, with five test filters: `section-4-verification/` on the [old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content/section-4-verification).
