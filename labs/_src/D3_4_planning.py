# %% [markdown]
# # Lab 3.4 · Planning and re-planning
#
# Day 3 · Session 4 · 25 min. The loop you wrote on Day 1 is **reactive**: one model call decides one step, every step.
# A **plan-and-execute** agent asks the model once for a whole plan, checks the plan with code, runs it (independent
# steps together), and asks again only when a step fails. In this lab you validate plans, execute them in waves,
# re-plan after a failure, and compare model calls with the reactive loop.
#
# **Reference state.** A fresh copy of the port database. Five booking tasks, P1 to P5.
#
# **Which planner runs.** By default, a **scripted stand-in planner** (`standin.plan_for`, `standin.replan`)
# returns a fixed plan per task, including one bad plan for your validator to catch. With `AGENT_LIVE=1` and a
# key in `labs/.env`, the stretch asks the free model for a plan in the same schema.
#
# **Tasks**
# - [ ] 1 · A plan is data: validate it before it runs (6')
# - [ ] 2 · Execute in waves (6')
# - [ ] 3 · Re-plan after a failed step (6')
# - [ ] 4 · Count model calls: plan-and-execute or reactive? (5')
# - [ ] 5 · Read one plan for a mistake no check catches (2')
# - [ ] ✱ Stretch · A live planner (needs a key)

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
print("provider:", K.PROVIDER, "| planner:", "scripted stand-in", "| stretch:", S.mode())

# %%
import json
import re
from concurrent.futures import ThreadPoolExecutor

import port

TASKS = {
    "P1": "Agent code L1-4417. Book the earliest 2-day window for V-110 arriving 2026-11-05 to 2026-11-12. I confirm.",
    "P2": "Quote V-401 for 3 days with dangerous goods, and cite the rule.",
    "P3": "Agent code L1-4417. Book V-108 on B02 arriving 2026-11-09 for 2 days, or the earliest window after. I confirm.",
    "P4": "Agent code L1-4417. Cancel BK-24021 and tell me the fee. I confirm.",
    "P5": "Agent code L1-4417. Give me berth and arrival of BK-24017, BK-24019 and BK-24025.",
}
TOOLS = set(port.Port.READ_TOOLS) | set(port.Port.WRITE_TOOLS)
MAX_STEPS = 6
print(json.dumps(S.plan_for("P2"), indent=1))

# %% [markdown]
# ## 1 · Validate the plan before it runs (6')
#
# A plan is a list of steps `{id, tool, args, depends_on, purpose}`; `"$S1.berth_id"` in an argument means "the
# `berth_id` of step S1's result". Code can check a plan **before** any tool runs, which a reactive loop cannot.
#
# ✏️ **Exercise** · Write `validate(plan)`, returning a list of problems (empty when the plan is fine):
# 1. every tool is one of the booking assistant's tools; 2. at most `MAX_STEPS` steps; 3. every `depends_on` names an
# **earlier** step; 4. every `$Sx` reference names a step in `depends_on`; 5. every write step depends on at least one
# read step (check what you change before you change it).

# %%
def validate(plan: list[dict]) -> list[str]:
    # BEGIN SOLUTION
    problems, seen = [], {}
    if len(plan) > MAX_STEPS:
        problems.append(f"{len(plan)} steps; the budget is {MAX_STEPS}")
    for s in plan:
        if s["tool"] not in TOOLS:
            problems.append(f"{s['id']}: no tool named {s['tool']}")
        for d in s["depends_on"]:
            if d not in seen:
                problems.append(f"{s['id']}: depends on {d}, which is not an earlier step")
        for ref in re.findall(r"\$(S\d+)\.", json.dumps(s["args"])):
            if ref not in s["depends_on"]:
                problems.append(f"{s['id']}: uses {ref} without depending on it")
        if s["tool"] in port.Port.WRITE_TOOLS and not any(seen.get(d) in port.Port.READ_TOOLS for d in s["depends_on"]):
            problems.append(f"{s['id']}: writes ({s['tool']}) without reading first")
        seen[s["id"]] = s["tool"]
    return problems
    # END SOLUTION


for task in TASKS:
    print(task, validate(S.plan_for(task)) or "valid")
K.check(validate(S.plan_for("P1")) == [] and len(validate(S.plan_for("P4"))) >= 2,
        "P1 is valid; P4 is caught twice (an unknown tool, a write before any read)")

# %% [markdown]
# 🔍 Rule 5 asks for *a* read before a write, not the *right* one. P3 reads the vessel, then books B02 on a fixed
# date. Which read would have shown the clash before the write?

# %% [markdown]
# ## 2 · Execute in waves (6')
#
# A **wave** is every step whose dependencies are done. Reads in one wave run at the same time; a write always runs
# alone.
#
# ✏️ **Exercise** · Write `resolve(args, results)` (replace each `"$Sx.field"` by that field of step Sx's result, the
# first item when the result is a list) and `waves(plan)` (the list of waves, each a list of steps).

# %%
def resolve(args: dict, results: dict) -> dict:
    # BEGIN SOLUTION
    out = {}
    for k, v in args.items():
        m = re.fullmatch(r"\$(S\d+)\.(\w+)", v) if isinstance(v, str) else None
        if m:
            r = results[m[1]]
            v = (r[0] if isinstance(r, list) else r)[m[2]]
        out[k] = v
    return out
    # END SOLUTION


def waves(plan: list[dict], done: set | None = None) -> list[list[dict]]:
    # BEGIN SOLUTION
    done, left, out = set(done or ()), list(plan), []
    while left:
        ready = [s for s in left if set(s["depends_on"]) <= done]
        if not ready:
            raise ValueError("circular dependencies")
        reads = [s for s in ready if s["tool"] not in port.Port.WRITE_TOOLS]
        wave = reads or ready[:1]
        out.append(wave)
        done |= {s["id"] for s in wave}
        left = [s for s in left if s["id"] not in done]
    return out
    # END SOLUTION


class StepFailed(Exception):
    def __init__(self, step: dict, error: str):
        super().__init__(f"{step['id']} {step['tool']}: {error}")
        self.step, self.error = step, error


def execute(plan: list[dict], p: port.Port, results: dict | None = None, trace: list | None = None) -> dict:
    """Run a validated plan wave by wave; stop at the first failed step. Returns the results by step id."""
    results, trace = (results if results is not None else {}), (trace if trace is not None else [])
    base = max((t["wave"] for t in trace), default=0)  # waves are numbered across re-plans
    for n, wave in enumerate(waves(plan, done=set(results)), start=base + 1):
        def run(s):
            try:
                return s, getattr(p, s["tool"])(**resolve(s["args"], results)), None
            except port.ToolError as e:
                return s, None, str(e)
        with ThreadPoolExecutor(max_workers=len(wave)) as pool:
            outcomes = list(pool.map(run, wave))
        for s, out, err in outcomes:
            trace.append({"wave": n, "step": s["id"], "tool": s["tool"], "ok": err is None})
            if err:
                raise StepFailed(s, err)
            results[s["id"]] = out
    return results


for task in ("P2", "P5"):
    trace = []
    execute(S.plan_for(task), port.Port(K.lab_dir(f"D3_4/{task}", reset=True)), trace=trace)
    print(task, [(t["wave"], t["step"], t["tool"]) for t in trace])
K.check([len(w) for w in waves(S.plan_for("P5"))] == [3], "P5's three reads run in one wave")

# %% [markdown]
# ## 3 · Re-plan after a failed step (6')
#
# In P3 the shipping agent asked for B02 on a date another booking holds. The executor stops at the failed step and
# hands the planner the step and the error; the planner returns new steps; the executor continues with the results it
# already has. A plan that fails validation goes back to the planner the same way, with the problems as the error.
#
# ✏️ **Exercise** · Write `plan_and_execute(task)`: plan, validate (a failed validation counts as a re-plan of
# `"plan"`), execute, and on `StepFailed` re-plan once per failure, at most `max_replans` times. Return the results,
# the trace and the number of **planner calls**.

# %%
def plan_and_execute(task: str, p: port.Port, max_replans: int = 2) -> tuple[dict, list, int]:
    # BEGIN SOLUTION
    plan, calls, results, trace = S.plan_for(task), 1, {}, []
    problems = validate(plan)
    if problems:
        plan, calls = S.replan(task, "plan", "; ".join(problems)), calls + 1
        if validate(plan):
            raise ValueError(f"{task}: the revised plan is still invalid: {validate(plan)}")
    for _ in range(max_replans + 1):
        try:
            return execute(plan, p, results, trace), trace, calls
        except StepFailed as e:
            if calls > max_replans:
                break
            plan, calls = S.replan(task, e.step["id"], e.error), calls + 1
            if not plan or validate(plan):
                break
    raise RuntimeError(f"{task}: stopped after {calls} planner calls; last trace {trace[-1:]}")
    # END SOLUTION


RUNS = {}
for task in TASKS:
    p = port.Port(K.lab_dir(f"D3_4/run_{task}", reset=True))
    results, trace, calls = plan_and_execute(task, p)
    RUNS[task] = (trace, calls)
    last = results[max(results, key=lambda k: int(k[1:]))]
    print(f"{task}: {calls} planner call(s), {len(trace)} tool calls, last result {json.dumps(last)[:90]}")
K.check(RUNS["P3"][1] == 2 and RUNS["P4"][1] == 2, "P3 re-planned after a failure; P4 after validation")

# %% [markdown]
# ## 4 · Count model calls (5')
#
# Reactive loop: one model call per tool call, plus one for the answer. Plan-and-execute: the planner calls, plus one
# for the answer. Each call's input is about 2,600 tokens plus about 700 for every tool result it has seen (the
# numbers of Lab 1.3); count a re-plan as seeing every result of the run, an upper bound.
#
# ✏️ **Exercise** · Fill `calls_and_tokens(task)` for both designs and print the table. The waves are in the table
# too: they set how long the run waits on tools.

# %%
def calls_and_tokens(task: str) -> dict:
    trace, planner_calls = RUNS[task]
    steps = len(trace)
    # BEGIN SOLUTION
    reactive_calls = steps + 1
    reactive_tokens = sum(2_600 + 700 * k for k in range(reactive_calls))
    plan_calls = planner_calls + 1
    plan_tokens = 2_600 * planner_calls + 700 * steps * (planner_calls - 1) + (2_600 + 700 * steps)
    # END SOLUTION
    return {"tool calls": steps, "waves": len({t["wave"] for t in trace}),
            "reactive calls": reactive_calls, "reactive tokens": reactive_tokens,
            "plan calls": plan_calls, "plan tokens": plan_tokens}


rows = {t: calls_and_tokens(t) for t in TASKS}
cols = list(rows["P1"])
print(f"{'task':5s}" + "".join(f"{c:>17s}" for c in cols))
for t, r in rows.items():
    print(f"{t:5s}" + "".join(f"{r[c]:17,d}" for c in cols))
K.check(all(r["plan calls"] <= r["reactive calls"] for r in rows.values()), "never more model calls than reactive")

# %% [markdown]
# 🔍 Where does plan-and-execute save least? A task the planner cannot foresee (each step depends on what the last one
# found) re-plans after almost every step, and then it is a reactive loop with extra overhead.

# %% [markdown]
# ## 5 · A mistake no check catches (2')
#
# ✏️ **Exercise** · Read P1's plan. It passes every rule, books the first window `find_windows` returns, and the agent
# said "I confirm". What did the agent confirm, and what did the plan book? Write one sentence in `answer`.

# %%
print(json.dumps(S.plan_for("P1"), indent=1))
# BEGIN SOLUTION
answer = ("The agent confirmed booking 'the earliest window' before seeing it; the plan books whatever berth and date "
          "find_windows returns, so the write should wait for a confirmation of the actual berth and date, "
          "as the write gate of assistant.py does.")
# END SOLUTION
print(answer)

# %% [markdown]
# ## ✱ Stretch · A live planner (needs a key)
#
# With a key, ask the free model for a plan in the same schema (`K.structured`), validate it, and execute it. How often
# does your validator reject the model's first plan for P4?

# %%
# BEGIN SOLUTION
if S.mode() == "live":
    from pydantic import BaseModel

    class Step(BaseModel):
        id: str
        tool: str
        args: dict
        depends_on: list[str]
        purpose: str

    class Plan(BaseModel):
        steps: list[Step]

    tools_text = "\n".join(f"- {n}" for n in sorted(TOOLS))
    for task in ("P2", "P4"):
        plan = K.structured(f"Task: {TASKS[task]}\nTools:\n{tools_text}\nWrite a plan. Use $S1.field to pass a result "
                            f"on. Today is {port.TODAY}.", Plan, system=port.SYSTEM_PROMPT)
        steps = [s.model_dump() for s in plan.steps]
        print(task, validate(steps) or "valid", json.dumps(steps)[:300])
else:
    print("stand-in mode (AGENT_LIVE is not 1), so the live planner is skipped")
# END SOLUTION

# %% [markdown]
# ## Checkpoint
#
# 1. Name two checks code can run on a plan that it cannot run on a reactive loop's next step.
# 2. When does re-planning cost more than the reactive loop?
# 3. Why does a write run alone, even when it has no dependency on the reads beside it?
