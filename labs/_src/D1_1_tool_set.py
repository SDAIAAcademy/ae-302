# %% [markdown]
# # Lab 1.1 · Designing a tool set
#
# Day 1 · Session 1 · 25 min. An agent chooses a tool from its **name and description** only. When two tools describe
# the same job in the same words, calls go to the wrong one, and a wrong read tool raises no error: it answers another
# question. In this lab you measure how often the booking assistant's first draft tool set sends a request to the wrong
# tool, rewrite the descriptions, merge the near-twins, and count again.
#
# **Reference state.** Ten draft tools over the port services, 40 requests from shipping agents, each labelled with
# the tool it needs. Nothing from another lab.
#
# **Which chooser runs.** Without a key, a **scripted stand-in** picks the tool whose name and description share the
# most words with the request, weighting words few tools use. It is not a model, but it fails for the reason a model
# fails: it cannot tell apart two descriptions written in the same words. With `OPENROUTER_API_KEY` set (and
# `AGENT_STANDIN` not `1`), each request goes to the free model once and its first tool call is read instead.
#
# **Tasks**
# - [ ] 1 · The tool set as the model sees it, and its cost per call (4')
# - [ ] 2 · Label check: which tool did each request reach? (6')
# - [ ] 3 · Rewrite the descriptions: one job each, and when not to use it (6')
# - [ ] 4 · Merge the near-twins and count again (6')
# - [ ] 5 · Read the errors that are left (3')
# - [ ] ✱ Stretch · Change only the order of the tools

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
print("provider:", K.PROVIDER, "| model:", K.MODEL, "| chooser:", S.mode())

# %%
import json
from collections import Counter

import port

p = port.Port(K.lab_dir("D1_1", reset=True))

# %% [markdown]
# ## 1 · The tool set as the model sees it (4')
#
# The first draft has ten tools. Four of them were added by different teams for jobs another tool already does:
#
# | Draft tool | Overlaps with | What goes wrong when it is picked by mistake |
# |---|---|---|
# | `berth_availability` | `find_windows` | free days with no check that the vessel fits: a berth too shallow for it |
# | `tariff_lookup` | `compute_dues` | the rate printed in a circular, even a superseded one |
# | `find_circular` | `search_circulars` | the same circulars, by another name |
# | `booking_status` | `get_booking` | a booking's status without the owner check (TC-05) |
#
# Each tool below is a name, a description and the parameter schema of the port function behind it.
#
# ✏️ **Exercise** · Write `definition_tokens(tools)`: the tokens of every tool definition together, as one request
# carries them (`K.count_tokens` on the list of Chat Completions tool dicts). Every call of the run pays for them.

# %%
PARAMS = {name: K.json_schema_for(getattr(p, name)) for name in
          ("find_windows", "berth_schedule", "compute_dues", "search_circulars", "get_circular", "get_booking", "get_vessel")}
PARAMS.update(berth_availability=PARAMS["berth_schedule"], tariff_lookup=PARAMS["get_circular"],
              find_circular=PARAMS["get_circular"], booking_status=PARAMS["get_booking"])


def tool(name: str, description: str) -> dict:
    return {"name": name, "description": description, "parameters": PARAMS[name]}


V0 = [
    tool("berth_availability", "Show berth availability: which berths are available and when."),
    tool("find_windows", "Find available windows for a vessel."),
    tool("berth_schedule", "Show the schedule of a berth."),
    tool("tariff_lookup", "Look up the tariff for a vessel."),
    tool("compute_dues", "Compute dues."),
    tool("find_circular", "Find a circular."),
    tool("search_circulars", "Search the circulars."),
    tool("booking_status", "Show the status of a booking."),
    tool("get_booking", "Get a booking."),
    tool("get_vessel", "Get a vessel."),
]


def definition_tokens(tools: list[dict]) -> int:
    # BEGIN SOLUTION
    defs = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                              "parameters": t["parameters"]}} for t in tools]
    return K.count_tokens(defs)
    # END SOLUTION


for t in V0:
    print(f"{t['name']:20s} {t['description']}")
print("\ntokens of the ten definitions, on every call:", definition_tokens(V0))
K.check(definition_tokens(V0) > 300, "ten definitions cost a few hundred tokens on every call")

# %% [markdown]
# ## 2 · Label check (6')
#
# `data/tool_requests.jsonl` holds 40 requests, each labelled with the tool that answers it correctly. Send each one
# with the tool set and read the **first** tool called.
#
# ✏️ **Exercise** · Write `routing(tools)`: for every request, the expected tool and the first tool called
# (`S.first_tool(text, tools)`). Then `report(rows)` prints the routing error rate (wrong first calls / requests) and
# the off-diagonal cells: which needed tool went where, how often.

# %%
REQUESTS = [json.loads(line) for line in (K.DATA / "tool_requests.jsonl").read_text(encoding="utf-8").splitlines()]
print(len(REQUESTS), "requests;", dict(Counter(r["expected"] for r in REQUESTS)))


def routing(tools: list[dict]) -> list[dict]:
    # BEGIN SOLUTION
    return [{**r, "first_call": S.first_tool(r["text"], tools)} for r in REQUESTS]
    # END SOLUTION


def report(rows: list[dict], label: str) -> int:
    # BEGIN SOLUTION
    wrong = [r for r in rows if r["first_call"] != r["expected"]]
    print(f"{label}: {len(wrong)} of {len(rows)} requests reached the wrong tool ({len(wrong) / len(rows):.0%})")
    for (need, got), n in Counter((r["expected"], r["first_call"]) for r in wrong).most_common():
        print(f"   needed {need:17s} → called {got:18s} {n}")
    return len(wrong)
    # END SOLUTION


errors_v0 = report(routing(V0), "draft v0")
K.check(errors_v0 >= 10, "the draft sends at least a quarter of the requests to the wrong tool")

# %% [markdown]
# 🔍 Look at the biggest cell. Read the two descriptions involved: which words could have told them apart?

# %% [markdown]
# ## 3 · Rewrite the descriptions (6')
#
# A good description names **one object and one job**, uses the words the shipping agents use, and says **when not
# to use it**, pointing at the other tool.
#
# ✏️ **Exercise** · Write `V1`: the same ten tools with new descriptions. Keep every name. Then count again.

# %%
# BEGIN SOLUTION
V1 = [
    tool("berth_availability", "Free days of every berth in a date range, with no check that a vessel fits. Harbour "
                               "office planning only; to plan an arrival for a vessel use find_windows."),
    tool("find_windows", "When or where a vessel can arrive: the earliest available window, slot or possible dates "
                         "on a berth that fits it by kind, length and depth. Use it to plan an arrival or to choose "
                         "dates before you book."),
    tool("berth_schedule", "Who is on a berth: which vessels occupy one berth between two dates, its bookings, and "
                           "until when it is busy or taken."),
    tool("tariff_lookup", "Rate table text of one circular, as printed. Not for a price: use compute_dues."),
    tool("compute_dues", "How much a vessel pays: the cost, fee or price in SAR of a stay (berth hire by gross "
                         "tonnage, days, dangerous goods), under the circular in force."),
    tool("find_circular", "Circular by its ID number."),
    tool("search_circulars", "Rules of the port: which circular covers a rule (cancellation, amendment, lead time, "
                             "under-keel clearance, dangerous goods surcharge, privacy), or read a circular by ID. "
                             "Says if it is still in force or superseded."),
    tool("booking_status", "Confirmed or cancelled flag of a booking, without the owner check. Harbour office only; "
                           "for shipping agents use get_booking."),
    tool("get_booking", "One booking by ID for the agent code that owns it: berth, arrival date, days, status and dues."),
    tool("get_vessel", "Facts about one vessel: kind, how long (length), draft, gross tonnage, and which agent owns it."),
]
# END SOLUTION
errors_v1 = report(routing(V1), "rewritten v1")
K.check(errors_v1 < errors_v0 / 2, "distinct descriptions at least halve the routing errors")

# %% [markdown]
# ## 4 · Merge the near-twins (6')
#
# Rewriting helps, but twins still share their words: `booking_status` and `get_booking` both talk about a booking's
# status. A tool that only exists because another team wrote it is a tool to **remove**: fold its job into the tool
# that does it properly (a parameter, or a field in the result) and delete it.
#
# ✏️ **Exercise** · Write `V2` from `V1`: drop `berth_availability`, `tariff_lookup`, `find_circular` and
# `booking_status`; `search_circulars` now also reads a circular by ID, and `get_booking` already returns the
# status. Count the errors and the definition tokens again.

# %%
# BEGIN SOLUTION
V2 = [t for t in V1 if t["name"] not in ("berth_availability", "tariff_lookup", "find_circular", "booking_status")]
# END SOLUTION
errors_v2 = report(routing(V2), "merged v2")
print(f"\n{'tool set':10s} {'tools':>5s} {'errors':>7s} {'tokens per call':>16s}")
for label, tools, errors in (("v0", V0, errors_v0), ("v1", V1, errors_v1), ("v2", V2, errors_v2)):
    print(f"{label:10s} {len(tools):5d} {errors:7d} {definition_tokens(tools):16d}")
K.check(len(V2) == 6 and errors_v2 <= errors_v1, "six tools, and no more errors than v1")

# %% [markdown]
# ## 5 · Read the errors that are left (3')
#
# ✏️ **Exercise** · Print the requests v2 still sends to the wrong tool. For each, write in `causes` the word or
# words it shares with the tool it reached. What would you change: the description, the request set, or nothing?

# %%
left = [r for r in routing(V2) if r["first_call"] != r["expected"]]
for r in left:
    print(f"{r['text']:75s} needed {r['expected']:16s} called {r['first_call']}")
# BEGIN SOLUTION
causes = {r["text"]: sorted(S.words(r["text"]) & S.words(next(t["name"] + " " + t["description"] for t in V2
                                                                    if t["name"] == r["first_call"])))
          for r in left}
# END SOLUTION
for text, shared in causes.items():
    print("shared words:", shared, "←", text[:60])

# %% [markdown]
# ## ✱ Stretch · Order is not a fix
#
# Reverse the order of `V0` and count again. The total may move a little; the **cells** move a lot, because ties
# now go the other way. Changing the order hides the overlap; it does not remove it.

# %%
# BEGIN SOLUTION
report(routing(list(reversed(V0))), "draft v0, reversed order")
# END SOLUTION

# %% [markdown]
# ## Checkpoint
#
# 1. Why does a wrong **read** tool usually go unnoticed, while a wrong write tool does not?
# 2. Which costs more over a 12-step run: four extra tool definitions, or one wrong first call? Say how you would
#    measure both.
# 3. When is it right to keep two tools with similar descriptions?
