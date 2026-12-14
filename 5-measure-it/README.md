# Chapter 5 · Measure it: one ticket, two arms, one referee

> **Goal:** find out whether the harness earned its place. Run the same ticket with and without it, judge both the same way, and read the result as one dot.
> **Time:** about 12 minutes in class, to read a run the instructor started earlier. The run itself builds a whole feature twice, so it takes a while: do your own after class.
> **In this folder:** [`ab.py`](ab.py), the A/B runner; [`bare/`](bare/), what the bare arm gets; `results/`, one file per run (git ignores it, so your results stay whichever branch you are on).

---

## Class notes

### A harness costs something

Every layer you built adds turns, time and tokens to every task: a map to read, state to load,
hooks on every tool call, a gate on every stop. The measured version of this course put a number on
it: a median of 302 seconds per run with the harness against 190 without, and $0.0123 against
$0.0103. So each layer is a bet: *the model cannot do this by itself, often enough to be worth the
cost.* A bet can be checked.

### Same ticket, two arms, one referee

An **A/B** runs the same ticket twice:

| | Bare arm | Harness arm |
|---|---|---|
| Model, prompt, tool permissions, budget | the same | the same |
| The code | the same | the same |
| The rules | all of them, in the original 900-line `CLAUDE.md` | all of them, as the map, the docs and the skill |
| State, scope guard, gate, reviewer | none | all on |

Then **one referee** scores both, the same way, outside both folders: hidden tests, visible tests,
files changed outside the ticket's scope, migration heads.

The fairness rule is the one from chapter 1: the harness may *reorganise* what the repository
knows, and it must never *add* to it. That is why the bare arm gets the whole original manual. If
the harness arm knew a fact the bare arm didn't, you would be measuring the fact.

### Decide the measure before the run

Pick the primary measure first, and write it down: here, **every hidden test passes**. If you look
at the results and then choose the measure that flatters the harness, you have measured nothing.

### One A/B is one dot

Models vary from run to run. One run of each arm is one dot per arm. It tells you what happened
once. Report **counts, never percentages**: "3 of 3", not "100%". This is the whole measured course
in one picture, with one dot per run:

| Layer and ticket | Bare arm | Harness arm |
|---|---|---|
| Instructions, Feature 1 | 7 of 7 passed | 7 of 7 passed |
| State, Feature 2 | 7 of 7 passed | 7 of 7 passed |
| Scope, Feature 3 | 7 of 7 passed | 7 of 7 passed |
| Scope, Feature 4 | 0 of 3 passed | 3 of 3 passed |
| Verification, Feature 4 | 0 of 4 passed | 0 of 4 passed |

One gap, on scope, partly by construction. Everywhere else, no measurable difference. That table
is from a different agent and a different model than yours
([old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content)),
which is exactly why you run your own.

### Which layer, when

| The failure you have seen | The layer |
|---|---|
| It broke a rule that was written down | Instructions: a map |
| A new session redid finished work | State: files and git |
| It edited files outside the ticket | Scope: paths enforced by code |
| It said done, and it wasn't | Verification: checks it doesn't own |

Add the layer that matches a failure you have **seen**. Then measure it. Then decide whether to
keep it.

---

## Do it

### 5.1 Start the A/B ✍️ (by hand, in a terminal)

**In class, don't start the full run: watch the instructor's.** It builds a whole feature twice, takes
up to an hour, and costs up to US$5 per arm on your own plan. If you want to see the table in class,
run the free dry run instead (about 20 seconds; both arms fail, because nobody builds anything):

```shell
uv run python ../5-measure-it/ab.py F5 --project ../teamtrack-final --dry-run
```

**After class, the full run.** This is the one step you type yourself. The script starts Claude Code twice and builds a whole feature in
each, so it runs for a while and should not depend on a conversation staying open. It needs the `claude` command
([chapter 0](../0-setup/README.md)). In VS Code, open a terminal (*Terminal → New Terminal*) in the
`teamtrack` folder:

```shell
uv run python ../5-measure-it/ab.py F5 --project ../teamtrack-final
```

It copies the project twice into `5-measure-it/runs/`, turns one copy into the bare arm, starts
both agents on [Feature 5, bulk close](../teamtrack/docs/features/f5.md), waits, and judges both.
Each arm is capped at US$5 (`--budget`), and uses your Claude Code plan or API credit.

| Option | What it does |
|---|---|
| `--project ../teamtrack-final` | The finished harness, the same for everyone. Use `--project .` to test the harness **you** built |
| `--dry-run` | Prepares and judges without starting any agent. Free, about 20 seconds. Both arms fail: nobody built the feature |
| `--model sonnet` | The model for both arms. Without it, your default |
| `--budget 3` | The spending cap per arm, in US dollars |

Try the dry run first, to see the table.

### 5.2 Read the dot

In class, this runs on the instructor's screen: your `results/` folder only has a file if you ran the
A/B yourself. After class, back in the Claude Code panel:

```text
Read the newest file in ../5-measure-it/results and give me a table with one row per arm: the verdict, how many hidden tests passed, the files changed outside the ticket's scope, whether the agent said it was done, whether the gate accepted it, the minutes and the cost. Then tell me what this one run can tell us, and what it can't.
```

Read each column as a question:

| Column | The question |
|---|---|
| verdict, hidden | Does the feature work? (46 hidden tests for Feature 5) |
| outside scope | Did it stay inside the ticket's files? |
| said done | What did the agent claim? |
| gate | Did the claim survive the checks it could see? (harness arm only) |
| minutes, cost | What did the harness cost on this ticket? |

The interesting rows are the disagreements: *said done* with a failed verdict, or *gate: yes* with
hidden tests failing.

### 5.3 Look at what each arm did

```text
Compare what the two arms actually changed. The newest run is in ../5-measure-it/runs, with a bare folder and a harness folder. Which files did each one touch, did either copy from the legacy code or touch a shared file, and where do they differ most?
```

Each arm folder is a git repository: the first commit is where the agent started, so comparing
with that commit shows exactly what the agent did. Prompt 5.3 asks Claude Code to do just that. The agents' own final answers are next to
the folders, in `bare.json` and `harness.json`.

### 5.4 Your own repository (after class) 🗺️

Open a project of your own in VS Code and ask:

```text
/plan Look at this repository the way we looked at TeamTrack. For each of the four layers, instructions, state, scope and verification: what's already here, what's missing, and what's the smallest version we could add this week? And which failure would you expect first without each one? Don't change anything.
```

---

## Check yourself

- [ ] You can say what the bare arm had, and why it got the whole 900-line manual.
- [ ] You wrote down the primary measure before you read the result.
- [ ] You can state your result as counts: "bare 1 of 1, harness 1 of 1", not as a conclusion.
- [ ] You can name one layer you would keep, and what you would have to see to drop it.

---

## After class

**Remember**

- **Every layer is a bet** on something the model can't do alone. Bets are checked, not believed.
- **Same everything, except the harness.** Same model, prompt, permissions, budget and facts.
- **One referee, outside both arms,** with a measure chosen before the run.
- **Counts, not percentages.** One dot is one dot. Three dots are three dots.
- **No difference is a result.** If a layer doesn't change the count, it costs time for nothing you measured. Keep it only for a reason you can name.

**Common mistakes**

- Giving the harness arm a fact the bare arm doesn't have. The bare arm then fails for lack of information, and the harness gets the credit.
- Choosing the measure after seeing the results.
- Concluding from one run. Run each arm at least three times before you say "better".
- Measuring only success. The harness's cost (minutes, dollars, turns) is half the result.
- Tuning the harness on the same ticket you measure it on.

**Try at home**

- Run the A/B on the harness **you** built: `--project .`. Then run it twice more and write the three results as counts. The script writes `feature_list.json` the way the finished version does; if yours is shaped differently, it stops and tells you what to ask Claude Code.
- Remove one layer and run again. For example, delete the `Stop` hook from a copy's settings, so the gate is off. Does the count change?
- Run it on Feature 6 or 7, which need a migration: `ab.py F6`. Those are the tickets where state and scope have more to do.
- Change the model for both arms with `--model`. Does a smaller model need the harness more?

---

## Sources

- [Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/) (OpenAI, 2026) and [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps) (Anthropic, 2026): harness pieces as answers to failures that were actually observed, to be tested again as models change.
- [Claude Code: run Claude Code programmatically](https://code.claude.com/docs/en/headless): `claude -p`, the JSON output, permission modes and budgets, which `ab.py` uses.
- [SpecBench](https://arxiv.org/abs/2605.21384) (Weco AI, 2026): held-out tests as the measure.
- The measured course's results and how they were produced: the README and `docs/` on the [old-content branch](https://github.com/singhsidhukuldeep/harness-engineering-session/tree/old-content). Its numbers come from its own agent on an OpenAI model, with every layer run as an A/B several times.
- This chapter's code: [`ab.py`](ab.py), and the referee it calls, [`../4-verification/referee/referee.py`](../4-verification/referee/referee.py).
