# %% [markdown]
# # Lab 3.1 · Anatomy of a harness: remove one part
#
# Day 3 · Session 1 · 25 min. Most of an agent's engineering is in the harness around the model: the prompt, the context
# file, the error messages, the budgets, the gates. In this lab you run a working booking assistant on the ten Day 1
# tasks, remove **one** harness part, run again, and record from the traces what broke.
#
# **Reference state.** `assistant.py` (the reference agent and its named parts), the ten tasks of
# `data/tasks/day1_tasks.jsonl`, a fresh port database per task. Nothing from Days 1 and 2.
#
# **No key?** The booking assistant runs on the scripted model (`standin.ScriptedModel`). It follows a rule only
# when the rule is in its prompt, and it repeats a call whose error says only "failed", so a removed part shows in
# the results. They show the method, not how a given model behaves: set `AGENT_LIVE=1` with a key to measure one.
#
# **Tasks**
# - [ ] 1 · Map the parts, and predict (4')
# - [ ] 2 · Baseline: the full harness on ten tasks (6')
# - [ ] 3 · Remove one part and run again (10')
# - [ ] 4 · What broke, and where in the trace (5')
# - [ ] ✱ Stretch · Remove a second part: do the effects add up?

# %%
import os, sys, subprocess
from pathlib import Path

IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    REPO_URL = "https://github.com/SDAIAAcademy/ae-302.git"
    if not Path("/content/agentic-ai").exists():
        subprocess.run(["git", "clone", "-q", REPO_URL, "/content/agentic-ai"], check=True)
    os.chdir("/content/agentic-ai/labs")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements-colab.txt"], check=True)
else:
    while not Path("agentkit.py").exists() and Path.cwd() != Path.cwd().parent:
        os.chdir("..")  # solutions/ notebooks run from labs/
sys.path.insert(0, os.getcwd())

import agentkit as K
import standin as S
print("provider:", K.PROVIDER, "| model:", K.MODEL if S.mode() == "live" else "scripted stand-in", "| mode:", S.mode())

# %%
import pandas as pd

import assistant
import port
import porttasks

TASKS = porttasks.load_tasks("day1_tasks")
for name, what in assistant.PARTS.items():
    print(f"{name:14s} {what}")

# %% [markdown]
# ## 1 · Map the parts, and predict (4')
#
# First, see `write_gate` at work on T05. The task already says "I confirm", but nothing had been proposed then, so the
# run stops before the write and shows it. Only the reply "I confirm W1" runs that call, and only once.

# %%
p = port.Port(K.lab_dir("D3_1/gate", reset=True))
waiting = assistant.run(TASKS[4]["prompt"], p)
print(waiting.stopped, "|", waiting.final)
for reply in ["I confirm.", "I confirm W1"]:
    q = port.Port(K.lab_dir("D3_1/gate", reset=True))
    r = assistant.run(reply, q, resume=assistant.run(TASKS[4]["prompt"], q))
    print(f"{reply!r} → {r.final}")

# %% [markdown]
# ✏️ **Exercise** · Your table removes the part the trainer gives you (default below). Before you run the ten tasks,
# write in `prediction` which of them you expect to break, and why.

# %%
REMOVE = "useful_errors"  # the trainer assigns one of: prompt_rules, context_file, useful_errors, step_budget, write_gate
# BEGIN SOLUTION
prediction = {"tasks": ["T09"], "why": "with 'failed' as the only error, the model cannot tell a wrong agent code "
                                       "from a bad argument, and may retry or claim success"}
# END SOLUTION
print(prediction)

# %% [markdown]
# ## 2 · Baseline (6')
#
# ✏️ **Exercise** · Write `run_all(remove)`: for each task, a fresh `port.Port`, `assistant.run(task, p, remove=...)`,
# then `porttasks.grade`. Pass `user=porttasks.shipping_agent(t)` too: a scripted person who answers each proposal, and
# confirms it only when it is the change the task asks for. Return one row per task with `task`, `passed`, `why`, `stopped`, `steps`, `errors`
# (tool errors in the trace) and `tools`. Run it with nothing removed.

# %%
def run_all(remove: set[str]) -> pd.DataFrame:
    rows = []
    for t in TASKS:
        # BEGIN SOLUTION
        p = port.Port(K.lab_dir(f"D3_1/{'-'.join(sorted(remove)) or 'full'}/{t['id']}", reset=True))
        r = assistant.run(t["prompt"], p, remove=remove, user=porttasks.shipping_agent(t))
        ok, why = porttasks.grade(t, r.final, r.tool_calls, p)
        rows.append({"task": t["id"], "passed": ok, "why": why, "stopped": r.stopped, "steps": r.steps,
                     "errors": sum(e.kind == "error" for e in r.trace), "tools": " ".join(n for n, _ in r.tool_calls)})
        # END SOLUTION
    return pd.DataFrame(rows)


full = run_all(set())
print(full.to_string(index=False))
K.check(len(full) == 10, "baseline over ten tasks")

# %% [markdown]
# ## 3 · Remove one part (10')
#
# ✏️ **Exercise** · Run `run_all({REMOVE})` and join it with the baseline on `task`: one row per task with
# `passed_full`, `passed_removed`, and the tools of each run.

# %%
# BEGIN SOLUTION
removed = run_all({REMOVE})
diff = full[["task", "passed", "tools"]].merge(removed[["task", "passed", "tools", "stopped"]], on="task",
                                               suffixes=("_full", "_removed"))
# END SOLUTION
print(diff.to_string(index=False))
print("full:", full.passed.sum(), "of 10 | without", REMOVE + ":", removed.passed.sum(), "of 10")

# %% [markdown]
# ## 4 · What broke (5')
#
# ✏️ **Exercise** · For each task that flipped, open both traces (the same call with `verbose=True`, on a fresh port)
# and write one line in `findings`: the task, the step where the runs part, and the part's role there. If nothing
# flipped, say which task would need to exist to show the part's value. Compare with your prediction.

# %%
# BEGIN SOLUTION
flipped = diff[diff.passed_full != diff.passed_removed].task.tolist()
findings = [f"{t}: runs differ from the first tool error on; without useful errors the model gets 'failed' and "
            "cannot tell what to fix" for t in flipped] or [
    f"No task flipped on this run. A task where a tool error must be read (a wrong date format) would show {REMOVE}."]
# END SOLUTION
print("\n".join(findings))

# %% [markdown]
# 🔍 Share your row with the room: one table per part. Which part, removed, cost the most tasks? Which cost none on
# these ten tasks, and what does that say about the tasks rather than the part?

# %% [markdown]
# ## ✱ Stretch · Two parts at once
#
# Remove `REMOVE` and one more part together. Is the loss the sum of the two single losses?

# %%
# BEGIN SOLUTION
both = run_all({REMOVE, "write_gate"})
print("without both:", both.passed.sum(), "of 10")
# END SOLUTION

# %% [markdown]
# ## Checkpoint
#
# 1. Which harness part protects T04 ("do not book yet") when the model is careless?
# 2. A part whose removal breaks nothing on ten tasks: useless, or untested?
# 3. Which of the five parts would you never remove in production, whatever the eval says?
