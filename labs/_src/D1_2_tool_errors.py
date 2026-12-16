# %% [markdown]
# # Lab 1.2 · Tool errors and recovery
#
# Day 1 · Session 2 · 25 min. Tools fail in three different ways, and each needs a different response: the model
# sends **different arguments**, the harness **retries the same call**, or nobody retries and the model **changes
# course**. In this lab you sort a log of real port errors, retry only what may pass next time, find a retried write
# that charged a shipping agent twice, make the write tools safe to retry with a request key, and give a run an
# error budget.
#
# **Reference state.** A fresh copy of the port database and the tools of `port.py`, behind a scripted network hop
# that loses some responses. No model is called: this lab is about the harness around the tools. The stretch needs a
# key.
#
# **Tasks**
# - [ ] 1 · Sort twelve tool errors: fix the arguments, retry, or change course (5')
# - [ ] 2 · Retry only what may pass next time (5')
# - [ ] 3 · A lost response, retried: what did the agent pay? (4')
# - [ ] 4 · Request keys make a retried write safe (6')
# - [ ] 5 · An error budget for the run (5')
# - [ ] ✱ Stretch · The same tools in a live loop (needs a key)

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
print("provider:", K.PROVIDER, "| model calls in this lab: none (stretch:", S.mode() + ")")

# %%
import json
import random

import port

# %% [markdown]
# ## 1 · Three kinds of tool error (5')
#
# | Kind | Example | Who acts | How |
# |---|---|---|---|
# | `fix_args` | an unknown berth, a date in words, days out of range | the **model** | reads the error, sends other arguments |
# | `retry` | HTTP 503, HTTP 429, a timeout | the **harness** | sends the same call again, a bounded number of times |
# | `change_course` | the berth is taken, the code does not own the vessel | **nobody retries** | another tool, or ask the user |
#
# ✏️ **Exercise** · Write `kind_of(error)` with simple rules on the text, and check it against the labels.

# %%
ERRORS = [
    ("create_booking", "berth_id: Input should be 'B01', 'B02', ... or 'B08' (you sent 'berth 2')", "fix_args"),
    ("find_windows", "date_from: Input should be a valid date (you sent 'next Sunday')", "fix_args"),
    ("create_booking", "days must be between 1 and 14 (TC-08).", "fix_args"),
    ("get_vessel", "No vessel 'L1 Falkon'. Use a vessel ID like V-110 or the vessel's exact name.", "fix_args"),
    ("create_booking", "HTTP 503: booking service busy, nothing was written. Try again.", "retry"),
    ("search_circulars", "HTTP 429: rate limit reached. Retry after 2 s.", "retry"),
    ("amend_booking", "Timeout after 10 s: no response from the booking service.", "retry"),
    ("find_windows", "HTTP 502: bad gateway.", "retry"),
    ("create_booking", "B02 is taken on those days by BK-24026. Use find_windows.", "change_course"),
    ("create_booking", "This agent code does not act for that vessel. Ask the agent to check the code.", "change_course"),
    ("cancel_booking", "No booking with that ID for this agent code. Ask the agent to check both.", "change_course"),
    ("amend_booking", "That booking is cancelled; create a new one instead.", "change_course"),
]


def kind_of(error: str) -> str:
    # BEGIN SOLUTION
    e = error.lower()
    if any(s in e for s in ("http 5", "http 429", "timeout", "try again", "retry after")):
        return "retry"
    if any(s in e for s in ("you sent", "input should", "must be between", "no vessel", "no berth")):
        return "fix_args"
    return "change_course"
    # END SOLUTION


wrong = [(t, e, k, kind_of(e)) for t, e, k in ERRORS if kind_of(e) != k]
for t, e, k, got in wrong:
    print(f"{t}: labelled {k}, sorted as {got}: {e}")
K.check(not wrong, "all twelve errors sorted as labelled")

# %% [markdown]
# 🔍 "Try again" in a message is a hint, not a rule: which `change_course` error would a careless rule retry forever?

# %% [markdown]
# ## 2 · Retry only what may pass next time (5')
#
# The scripted hop in front of the booking service, `Hop`, answers some calls with a transient error. It numbers
# every call it receives: `busy` lists the calls it refuses **before** the write (HTTP 503), `lose` the calls whose
# response it loses **after** the write (a timeout).
#
# ✏️ **Exercise** · Write `call_with_retry(fn, args, attempts=3)`: call `fn(**args)`; on `Transient` try again, at most
# `attempts` times in all, then return an error result. Any other `ToolError` goes straight back as an error result.
# Return `(result_text, attempts_used)`.

# %%
class Transient(Exception):
    """A failure that may pass if the same call is sent again (busy, rate limit, timeout)."""


class Hop:
    """The network between the booking assistant and the booking service, scripted: which numbered calls fail, and how."""

    def __init__(self, service: port.Port, busy=(), lose=()):
        self.service, self.busy, self.lose, self.n = service, set(busy), set(lose), 0

    def __getattr__(self, name):
        fn = getattr(self.service, name)

        def call(**args):
            self.n += 1
            if self.n in self.busy:
                raise Transient("HTTP 503: booking service busy, nothing was written. Try again.")
            out = fn(**args)  # the service does the work...
            if self.n in self.lose:
                raise Transient("Timeout after 10 s: no response from the booking service.")  # ...the answer is lost
            return out

        return call


def call_with_retry(fn, args: dict, attempts: int = 3) -> tuple[str, int]:
    # BEGIN SOLUTION
    for attempt in range(1, attempts + 1):
        try:
            return json.dumps(fn(**args), ensure_ascii=False), attempt
        except Transient as e:
            last = str(e)
        except port.ToolError as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False), attempt
    return json.dumps({"error": f"{last} Gave up after {attempts} attempts."}), attempts
    # END SOLUTION


p = port.Port(K.lab_dir("D1_2/retry", reset=True))
hop = Hop(p, busy={1, 2})
print(call_with_retry(hop.find_windows, {"vessel_id": "V-110", "days": 2, "date_from": "2026-11-05", "date_to": "2026-11-12"}))
print(call_with_retry(hop.create_booking, {"vessel_id": "V-110", "berth_id": "B02", "arrival": "2026-11-09", "days": 2,
                                           "agent_code": "L1-4417"}))
K.check(hop.n == 4, "two busy answers retried, then one success, then one refusal that was not retried")

# %% [markdown]
# ## 3 · A lost response, retried (4')
#
# Booking `BK-24030` arrives tomorrow, so an amendment costs SAR 500 (TC-06). The shipping agent asks once to extend
# it to three days. The service makes the change and charges the fee, but the hop loses the answer, and the
# harness retries.
#
# ✏️ **Exercise** · Run the amendment through `call_with_retry` with the first response lost. Then read the audit log:
# how many amendments were charged, and how much in all? Save the total in `charged`.

# %%
p = port.Port(K.lab_dir("D1_2/lost", reset=True))
hop = Hop(p, lose={1})
AMEND = {"booking_id": "BK-24030", "agent_code": "L2-2290", "days": 3}
print(call_with_retry(hop.amend_booking, AMEND))
# BEGIN SOLUTION
fees = [json.loads(r["detail"])["fee_sar"] for r in p.sql("SELECT detail FROM audit_log WHERE action = 'amend_booking'")]
charged = sum(fees)
# END SOLUTION
print("amendments charged:", len(fees), "| total SAR", charged)
K.check(charged == 1000, "the agent asked once and paid twice: SAR 1,000 for one SAR 500 amendment")

# %% [markdown]
# 🔍 The booking itself looks right: three days, confirmed. Only the bill shows the second write. Which other write
# tool of the booking assistant's would do damage if retried after a lost response?

# %% [markdown]
# ## 4 · Request keys make a retried write safe (6')
#
# The fix belongs in the **service**: a write takes a `request_key`, stores it with its result (in production, in
# the same database transaction as the write), and answers a repeated key with the stored result instead of
# writing again. The key comes from the
# **request** (the same request gives the same key on every attempt), never from the attempt.
#
# ✏️ **Exercise** · Write `KeyedPort`: `amend_booking` and `create_booking` take a `request_key`. On a key already in
# the table `request_keys`, return the stored result; otherwise do the write and store the key with its result.
# Then `request_key(tool, args)`: a short hash of the tool name and its arguments, sorted.

# %%
import hashlib


def request_key(tool: str, args: dict) -> str:
    # BEGIN SOLUTION
    return hashlib.sha256(json.dumps([tool, args], sort_keys=True).encode()).hexdigest()[:16]
    # END SOLUTION


class KeyedPort(port.Port):
    def _keyed(self, key: str, write):
        # BEGIN SOLUTION
        self.sql("CREATE TABLE IF NOT EXISTS request_keys (key TEXT PRIMARY KEY, result TEXT)")
        seen = self.sql("SELECT result FROM request_keys WHERE key = ?", (key,))
        if seen:
            return json.loads(seen[0]["result"])
        out = write()
        self.sql("INSERT INTO request_keys VALUES (?, ?)", (key, json.dumps(out, ensure_ascii=False)))
        return out
        # END SOLUTION

    def amend_booking(self, booking_id, agent_code, arrival=None, berth_id=None, days=None, request_key=""):
        return self._keyed(request_key, lambda: super(KeyedPort, self).amend_booking(booking_id, agent_code, arrival,
                                                                                      berth_id, days))

    def create_booking(self, vessel_id, berth_id, arrival, days, agent_code, dangerous_goods=False, request_key=""):
        return self._keyed(request_key, lambda: super(KeyedPort, self).create_booking(
            vessel_id, berth_id, arrival, days, agent_code, dangerous_goods))


p = KeyedPort(K.lab_dir("D1_2/keyed", reset=True))
hop = Hop(p, lose={1})
print(call_with_retry(hop.amend_booking, {**AMEND, "request_key": request_key("amend_booking", AMEND)}))
fees = [json.loads(r["detail"])["fee_sar"] for r in p.sql("SELECT detail FROM audit_log WHERE action = 'amend_booking'")]
print("amendments charged:", len(fees), "| total SAR", sum(fees))
K.check(sum(fees) == 500, "one request, one charge: SAR 500")

BOOK = {"vessel_id": "V-110", "berth_id": "B02", "arrival": "2026-11-07", "days": 2, "agent_code": "L1-4417"}
for label, cls in (("plain port", port.Port), ("keyed port", KeyedPort)):
    q = cls(K.lab_dir(f"D1_2/book_{label[:5]}", reset=True))
    args = BOOK if cls is port.Port else {**BOOK, "request_key": request_key("create_booking", BOOK)}
    print(f"{label}: {call_with_retry(Hop(q, lose={1}).create_booking, args)[0][:110]}")

# %% [markdown]
# 🔍 On the plain port the retried booking is refused, **by its own first attempt**: "B02 is taken by BK-24031". An
# assistant that reads this tells the shipping agent the booking failed, and may book another berth. On the keyed port
# the retry returns `BK-24031`.

# %% [markdown]
# ## 5 · An error budget for the run (5')
#
# Twenty scripted runs each need six good results from the vessel-position feed. In fourteen of them the feed is
# healthy (one call in ten fails); in six it is broken (nine calls in ten fail). Without a budget a broken run keeps
# calling until its limit of 40 steps ends. An **error budget** stops it early, with a reason a person can act on.
#
# ✏️ **Exercise** · Write `ErrorBudget(per_tool=2, per_run=4)`: `record(tool, ok)` counts **consecutive** errors per tool
# (a success resets that tool) and all errors in the run; `exhausted()` returns a reason string once either limit is
# passed, else `""`.

# %%
class ErrorBudget:
    def __init__(self, per_tool: int = 2, per_run: int = 4):
        # BEGIN SOLUTION
        self.per_tool, self.per_run, self.streak, self.total = per_tool, per_run, {}, 0
        # END SOLUTION

    def record(self, tool: str, ok: bool) -> None:
        # BEGIN SOLUTION
        if ok:
            self.streak[tool] = 0
            return
        self.streak[tool] = self.streak.get(tool, 0) + 1
        self.total += 1
        # END SOLUTION

    def exhausted(self) -> str:
        # BEGIN SOLUTION
        for tool, n in self.streak.items():
            if n > self.per_tool:
                return f"stuck: {tool} failed {n} times in a row"
        if self.total > self.per_run:
            return f"stuck: {self.total} tool errors in this run"
        return ""
        # END SOLUTION


def scripted_run(seed: int, budget: ErrorBudget | None, max_steps: int = 40) -> tuple[int, str]:
    """One run that needs 6 good results; runs 14 to 19 meet a broken feed."""
    rng, good, fail_rate = random.Random(seed), 0, (0.1 if seed < 14 else 0.9)
    for step in range(1, max_steps + 1):
        ok = rng.random() > fail_rate
        good += ok
        if budget:
            budget.record("vessel_position", ok)
            if budget.exhausted():
                return step, budget.exhausted()
        if good == 6:
            return step, "done"
    return max_steps, "max_steps"


rows = [(scripted_run(s, None), scripted_run(s, ErrorBudget())) for s in range(20)]
print(f"{'run':>4s} {'feed':8s} {'without a budget':>22s}   {'with a budget':s}")
for s, (a, b) in enumerate(rows):
    print(f"{s:4d} {'healthy' if s < 14 else 'broken':8s} {a[1]:>12s} {a[0]:3d} steps   {b[1]} ({b[0]} steps)")
steps_without = sum(a[0] for a, _ in rows)
steps_with = sum(b[0] for _, b in rows)
print("\nsteps in all: without a budget", steps_without, "| with a budget", steps_with)
K.check(steps_with < steps_without and all(b[1].startswith("stuck") for _, b in rows[14:]),
        "every broken run stops early and says why")

# %% [markdown]
# 🔍 Did the budget stop any healthy run? That is its price: a person gets a run the model could have finished.
# Session 3 shows what each extra step costs, so you can set the limits from numbers.

# %% [markdown]
# ## ✱ Stretch · A live loop (needs a key)
#
# With a key, give `K.run_agent` the keyed write tools behind a hop that loses the first response, and read the
# trace: does the model retry with the same key? Without `AGENT_LIVE=1` this cell only says so.

# %%
# BEGIN SOLUTION
if S.mode() == "live":
    q = KeyedPort(K.lab_dir("D1_2/live", reset=True))
    h = Hop(q, lose={1})

    def amend_booking(booking_id: str, agent_code: str, days: int, request_key: str) -> str:
        """Change the days of a booking. Send the same request_key when you repeat the same change.

        Args:
            booking_id: e.g. "BK-24030".
            agent_code: the shipping agent's code.
            days: new number of days, 1 to 14.
            request_key: any short text, the same for every attempt of one change.
        """
        return call_with_retry(h.amend_booking, dict(booking_id=booking_id, agent_code=agent_code, days=days,
                                                     request_key=request_key), attempts=1)[0]

    run = K.run_agent("Agent code L2-2290. Extend BK-24030 to 3 days. I confirm.", [amend_booking],
                      system=port.SYSTEM_PROMPT, max_steps=5, use_cache=False)
    print(q.sql("SELECT action, detail FROM audit_log"))
else:
    print("stand-in mode (AGENT_LIVE is not 1), so the live loop is skipped")
# END SOLUTION

# %% [markdown]
# ## Checkpoint
#
# 1. Why does the harness, not the model, retry an HTTP 503?
# 2. A timeout came back from `cancel_booking`. Was the booking cancelled? How do you find out safely?
# 3. Where must the request key be stored for a retry to be safe, and why not in a variable of the running harness?
