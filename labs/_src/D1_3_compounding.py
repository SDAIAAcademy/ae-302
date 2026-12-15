# %% [markdown]
# # Lab 1.3 · Steps compound: success and cost of a run
#
# Day 1 · Session 3 · 25 min. A run succeeds only if every step succeeds, so per-step success **multiplies**: six
# steps that each pass 95% of the time finish together 74% of the time. Each step is also a model call that re-sends
# everything said so far, so cost grows faster than the number of steps. In this lab you measure both from traces
# and choose between making a step better and making the chain shorter.
#
# **Reference state.** `data/reference/booking_runs.jsonl`: 400 recorded runs of one task, "book the earliest window
# for a vessel and quote the dues", 200 in each of two designs. **The log is synthetic** (generated with a fixed seed
# by `_tools/make_diagnostics.py`), so the numbers are the same for everyone. No model is called.
#
# | Design | Steps |
# |---|---|
# | A | get_vessel → find_windows → choose_window → create_booking → compute_dues → final_answer |
# | B | find_windows (reads the vessel itself) → choose_window → create_booking (returns the dues) → final_answer |
#
# **Tasks**
# - [ ] 1 · Per-step success from traces (5')
# - [ ] 2 · Multiply: run success from step success (5')
# - [ ] 3 · A better step or a shorter chain? (5')
# - [ ] 4 · The cost of a run (7')
# - [ ] 5 · Choose, with numbers (3')
# - [ ] ✱ Stretch · A retry inside one step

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
print("recorded runs, no model calls in this lab")

# %%
import json
import math

RUNS = [json.loads(line) for line in (K.DATA / "reference" / "booking_runs.jsonl").read_text(encoding="utf-8").splitlines()]
A = [r for r in RUNS if r["design"] == "A"]
B = [r for r in RUNS if r["design"] == "B"]
print(len(A), "runs of design A,", len(B), "runs of design B; synthetic:", all(r["synthetic"] for r in RUNS))
print(json.dumps(A[0]["steps"][:2]))

# %% [markdown]
# ## 1 · Per-step success from traces (5')
#
# A run stops at its first failed step, so step *k* is only tried by the runs that passed every step before it.
#
# ✏️ **Exercise** · Write `step_rates(runs)`: for each step name, in order, `(passed, tried, rate)` where `tried`
# counts the runs that reached that step.

# %%
def step_rates(runs: list[dict]) -> list[tuple[str, int, int, float]]:
    # BEGIN SOLUTION
    names = [s["name"] for s in max(runs, key=lambda r: len(r["steps"]))["steps"]]
    out = []
    for k, name in enumerate(names):
        tried = [r for r in runs if len(r["steps"]) > k]
        passed = sum(r["steps"][k]["passed"] for r in tried)
        out.append((name, passed, len(tried), passed / len(tried)))
    return out
    # END SOLUTION


RATES_A = step_rates(A)
for name, passed, tried, rate in RATES_A:
    print(f"{name:15s} {passed:3d} of {tried:3d}  {rate:.1%}")
K.check(len(RATES_A) == 6 and min(r for *_, r in RATES_A) > 0.85, "six steps, each above 85%")

# %% [markdown]
# 🔍 Every step passes at least nine times in ten. Guess the run success before you compute it.

# %% [markdown]
# ## 2 · Multiply (5')
#
# ✏️ **Exercise** · Write `run_success(rates)`: the product of the step rates. Compare it with the share of runs in `A`
# that succeeded. Then print `p ** n` for p = 0.99, 0.95, 0.90 and n = 5, 10, 20.

# %%
def run_success(rates: list[float]) -> float:
    # BEGIN SOLUTION
    return math.prod(rates)
    # END SOLUTION


observed_a = sum(r["success"] for r in A) / len(A)
predicted_a = run_success([r for *_, r in RATES_A])
print(f"product of step rates {predicted_a:.1%} | runs that succeeded {observed_a:.1%}")
K.check(abs(predicted_a - observed_a) < 1e-9, "when a run stops at its first failure, the product is the run success")

print(f"\n{'p':>5s}" + "".join(f"{'n=' + str(n):>8s}" for n in (5, 10, 20)))
for p in (0.99, 0.95, 0.90):
    print(f"{p:5.2f}" + "".join(f"{p ** n:8.0%}" for n in (5, 10, 20)))

# %% [markdown]
# 🔍 The product equals the observed rate exactly here, because each rate is measured only on the runs that reached
# that step. A step's rate measured **alone** (in a unit test) can be higher than its rate inside a run, where it gets
# the output of earlier steps. Measure in traces.

# %% [markdown]
# ## 3 · A better step or a shorter chain? (5')
#
# Two changes are on the table:
#
# - **Fix the weakest step.** Session 2's request keys and clearer errors would raise `create_booking` to 98%.
# - **Shorten the chain (design B).** `find_windows` reads the vessel itself and `create_booking` returns the dues, so
#   `get_vessel` and `compute_dues` go.
#
# ✏️ **Exercise** · Predict the run success of each change **from A's rates only**. Then check the shorter chain against
# design B's own traces.

# %%
rate = {name: r for name, *_, r in RATES_A}
# BEGIN SOLUTION
fixed = run_success([0.98 if n == "create_booking" else r for n, r in rate.items()])
shorter = run_success([rate[n] for n in ("find_windows", "choose_window", "create_booking", "final_answer")])
# END SOLUTION
observed_b = sum(r["success"] for r in B) / len(B)
print(f"A as it is             {predicted_a:.1%}")
print(f"A, create_booking 98%  {fixed:.1%}")
print(f"B predicted from A     {shorter:.1%} | B observed {observed_b:.1%}")
K.check(fixed > predicted_a and shorter > predicted_a, "both changes help")

# %% [markdown]
# ## 4 · The cost of a run (7')
#
# Each step is one model call. Its **input** is the system prompt, the tool definitions and everything said so far;
# its output is short. So input tokens grow with every step, and the input of a whole run grows roughly with the
# **square** of its length.
#
# Prices below are **example prices** for a mid-sized hosted model, in SAR per million tokens. AE-203 showed how to read
# a provider's real price page; AE-312 goes deeper into cost and capacity.
#
# ✏️ **Exercise** · Write `run_cost(run)`: SAR for all the calls of one run. Then print, for each design, the mean
# input and output tokens per run, the mean SAR per run, and the SAR spent on runs that failed.

# %%
PRICE_IN, PRICE_OUT = 10.0, 40.0  # SAR per million tokens (example prices)

print("design A, run", A[0]["run"], "input tokens per step:", [s["input_tokens"] for s in A[0]["steps"]])


def run_cost(run: dict) -> float:
    # BEGIN SOLUTION
    tin = sum(s["input_tokens"] for s in run["steps"])
    tout = sum(s["output_tokens"] for s in run["steps"])
    return (tin * PRICE_IN + tout * PRICE_OUT) / 1e6
    # END SOLUTION


COST = {}
for label, runs in (("A", A), ("B", B)):
    tin = sum(s["input_tokens"] for r in runs for s in r["steps"]) / len(runs)
    tout = sum(s["output_tokens"] for r in runs for s in r["steps"]) / len(runs)
    sar = sum(run_cost(r) for r in runs) / len(runs)
    failed = sum(run_cost(r) for r in runs if not r["success"])
    COST[label] = sar
    print(f"design {label}: {tin:8,.0f} input and {tout:4,.0f} output tokens per run | SAR {sar:.3f} per run | "
          f"SAR {failed:.2f} spent on {sum(not r['success'] for r in runs)} failed runs")
K.check(COST["B"] < 0.7 * COST["A"], "two steps fewer cost well over a third less")

# %% [markdown]
# 🔍 Design B has two thirds of A's steps but costs much less than two thirds of A. Which tokens did the two removed
# steps carry? Write the input of an *n*-step run as a sum and see why.

# %% [markdown]
# ## 5 · Choose, with numbers (3')
#
# ✏️ **Exercise** · Fill the table for 10,000 runs a month: successful runs and SAR. Use design A's mean cost for the
# fixed A (same steps, same tokens). Which do you build first, and what would you measure after?

# %%
# BEGIN SOLUTION
options = {"A as it is": (predicted_a, COST["A"]), "A, create_booking fixed": (fixed, COST["A"]),
           "B, shorter chain": (observed_b, COST["B"])}
# END SOLUTION
print(f"{'option':26s} {'successful runs':>16s} {'SAR per month':>14s}")
for name, (success, sar) in options.items():
    print(f"{name:26s} {success * 10_000:16,.0f} {sar * 10_000:14,.0f}")

# %% [markdown]
# ## ✱ Stretch · A retry inside one step
#
# If a step's failures are independent (a transient error, Session 2), one retry turns a pass rate *p* into
# 1 − (1 − p)². Apply one retry to `create_booking` only and recompute A's run success. Why is this not true for a
# failure caused by a wrong tool choice?

# %%
# BEGIN SOLUTION
p = rate["create_booking"]
retried = run_success([1 - (1 - p) ** 2 if n == "create_booking" else r for n, r in rate.items()])
print(f"create_booking {p:.1%} → {1 - (1 - p) ** 2:.1%} with one retry; run success {predicted_a:.1%} → {retried:.1%}")
# END SOLUTION

# %% [markdown]
# ## Checkpoint
#
# 1. A twelve-step run has steps that each pass 97% of the time. About how often does it finish?
# 2. Why does input, not output, dominate the cost of a long run?
# 3. Name two ways to remove a step from the booking assistant's booking chain without losing what that step did.
