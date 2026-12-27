# %% [markdown]
# # Lab 4.2 · Two agents, then five ways to quote
#
# Day 4 · Session 2 · 25 min. First, splitting work: a **researcher** with read tools gathers facts, a **drafter** with
# no tools writes the reply, and you compare the pair with one booking assistant. Then one capability, a berth hire
# quote, given to an agent in five ways: a tool, a skill, an MCP server, a subagent and code. You compare them by
# model calls, tokens, waiting time and upkeep.
#
# **Reference state.** `assistant.py`, `port.py`, `fiveways.py`, the twenty evaluation tasks. Nothing from Lab 4.1.
#
# **No key?** In parts 1 to 3 the agents run on the scripted model (`standin.ScriptedModel`). Asked for short notes, it
# keeps only the fields whose names the question uses, and it follows only the rules in its own prompt: two ways a
# handover loses facts. Set `AGENT_LIVE=1` with a key to measure a free model there.
#
# **Part 4 always uses fixed moves,** key or no key: it shows the cost when each way goes right, not how often a model
# gets it right. The only script it runs is the one you write.
#
# **Tasks**
# - [ ] 1 · The researcher, and a drafter that sees only its notes (5')
# - [ ] 2 · Pair against single: quality and tokens on six tasks (4')
# - [ ] 3 · A subagent the main agent can call (5')
# - [ ] 4 · One script for six vessels, then the five ways side by side (7')
# - [ ] 5 · Choose a way for three requests (4')
# - [ ] ✱ Stretch · Delegation as a task with a status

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
import fiveways as F
import port
import porttasks

TASKS = {t["id"]: t for t in porttasks.load_tasks("eval_tasks")}
SIX = ["T02", "T03", "T11", "T13", "T15", "T18"]  # read-only tasks: the pair has no write tools

RESEARCHER = ("You research for the port authority's booking desk. Use the tools to collect the facts the "
              "question needs. Reply with short notes only: each fact with its source (tool or circular ID). "
              "Do not write a reply to the customer.")
DRAFTER = ("You write the reply to a shipping agent for the port authority. Use only the notes given; if they do "
           "not answer the question, say what is missing. Cite circular IDs from the notes. Reply in the language "
           "of the question.")

# %% [markdown]
# ## 1 · The researcher, and a drafter that sees only its notes (5')
#
# `draft` is given: one model call with the question and the notes, and no tools. It cannot look anything up, so the
# handover is everything.
#
# ✏️ **Exercise** · Write `research(question, p)`: `K.run_agent` with the read tools and `RESEARCHER`, at most 6
# steps; return the notes and the run. Then compare the notes with the question.

# %%
def research(question: str, p: port.Port) -> tuple[str, K.Run]:
    # BEGIN SOLUTION
    r = K.run_agent(question, p.tools(port.Port.READ_TOOLS), system=RESEARCHER, max_steps=6, verbose=False)
    return r.final, r
    # END SOLUTION


def draft(question: str, notes: str) -> str:
    msg = f"Question from the shipping agent:\n{question}\n\nResearch notes:\n{notes}"
    return K.text_of(K.chat([{"role": "system", "content": DRAFTER}, {"role": "user", "content": msg}]))


question = TASKS["T18"]["prompt"]
notes, _ = research(question, port.Port(K.lab_dir("D4_2/try", reset=True)))
print("question:", question, "\n\nnotes:", notes, "\n\nreply:", draft(question, notes), sep="\n")

# %% [markdown]
# ## 2 · Pair against single (4')
#
# Given: each of the six tasks, on fresh ports, for the pair (research, then draft) and for the single booking
# assistant (`assistant.run`). Both are graded by `porttasks.grade`; input tokens come from `K.LEDGER`.
#
# 🔍 Run it. Pick one task where the pair failed and the single agent passed, and print its notes. Was the fact never
# found, or lost at the handover? A handover drops whatever the first agent did not think to write down.

# %%
rows, all_notes = [], {}
for tid in SIX:
    t = TASKS[tid]
    K.LEDGER.reset()
    p = port.Port(K.lab_dir(f"D4_2/pair/{tid}", reset=True))
    all_notes[tid], rr = research(t["prompt"], p)
    reply = draft(t["prompt"], all_notes[tid])
    pair_ok, _ = porttasks.grade(t, reply, rr.tool_calls, p)
    pair_tokens = K.LEDGER.input_tokens
    K.LEDGER.reset()
    q = port.Port(K.lab_dir(f"D4_2/single/{tid}", reset=True))
    r = assistant.run(t["prompt"], q)
    single_ok, _ = porttasks.grade(t, r.final, r.tool_calls, q)
    rows.append({"task": tid, "pair_ok": pair_ok, "single_ok": single_ok, "pair_tokens": pair_tokens,
                 "single_tokens": K.LEDGER.input_tokens})
cmp = pd.DataFrame(rows)
print(cmp.to_string(index=False))
print("passed: pair", cmp.pair_ok.sum(), "| single", cmp.single_ok.sum(),
      "| tokens: pair", cmp.pair_tokens.sum(), "| single", cmp.single_tokens.sum())

# %% [markdown]
# ## 3 · A subagent the main agent can call (5')
#
# The pair above is a fixed path: your code runs one agent, then the other. A **subagent** is different: the main agent
# decides to call it, as it would call a tool. It works in its own conversation, with its own prompt and tools, and
# only its answer comes back.
#
# ✏️ **Exercise** · Write the body of `quote_desk`: `K.run_agent` on the request, with the tools `get_vessel` and
# `compute_dues` of a fresh port, the prompt `DESK_PROMPT`, at most 6 steps, and `shape=shape` (part 4 passes its fixed
# moves through it). Return only the final text. The docstring is what the main agent reads.

# %%
DESK_PROMPT = F.BASE + "\n\n" + F.INSTRUCTIONS


def quote_desk(request: str, shape="chat") -> str:
    """Ask the quote desk, a separate agent, for berth hire quotes. Returns one short answer with circular IDs.

    Args:
        request: the vessels, the days and whether they carry dangerous goods.
    """
    # BEGIN SOLUTION
    p = port.Port(K.lab_dir("D4_2/desk"))
    r = K.run_agent(request, p.tools(["get_vessel", "compute_dues"]), system=DESK_PROMPT, shape=shape, max_steps=6,
                    verbose=False)
    return r.final
    # END SOLUTION


print(quote_desk(F.ONE.question))
K.check("12,960" in quote_desk(F.ONE.question), "the desk quotes SAR 12,960 for L2 Tide")

# %% [markdown]
# ## 4 · One script, then the five ways side by side (7')
#
# In the fifth way the model writes one script that calls the tools, and sees only what the script prints. An example,
# for another question: which L2 vessel has the deepest draft, and how deep?

# %%
EXAMPLE = """
drafts = {}
for name in ["L2 Wave", "L2 Gulf", "L2 Ferry", "L2 Breeze", "L2 Tide"]:
    drafts[name] = get_vessel(name)["draft_m"]
deepest = max(drafts, key=drafts.get)
print(deepest, drafts[deepest])
"""
print(F.run_script(EXAMPLE))

# %% [markdown]
# ✏️ **Exercise** · Write `SCRIPT` for the six vessels. The values of the question (`vessels`, `days` and
# `dangerous_goods`) are set above your lines by `F.script_for`. For every name in `vessels`, call `get_vessel(name)`, then
# `compute_dues(gross_tonnage, days, dangerous_goods)`; collect each `berth_hire_sar` in a list, and
# `print(json.dumps(...))` that list.
#
# `F.run_script` starts a separate process with no keys in its environment variables, a copy of the port data and a time
# limit of 20 seconds. That is **not** a sandbox, an isolated place where a wrong or hostile script can do no harm
# outside it: this process can still read and change your files, a `.env` file with a key included, and use the network.
# Run only scripts you have read.

# %%
# BEGIN SOLUTION
SCRIPT = """
hires = []
for name in vessels:
    vessel = get_vessel(name)
    hires.append(compute_dues(vessel["gross_tonnage"], days, dangerous_goods)["berth_hire_sar"])
print(json.dumps(hires))
"""
# END SOLUTION
printed = F.run_script(F.script_for(F.SIX, SCRIPT))
print(printed)
K.check(printed == "[14100, 15600, 18300, 8550, 9900, 11700]", "six hires, in the order of the vessels")

# %% [markdown]
# Now both questions, one vessel and six, in all five ways. The model calls and tokens should match the slide (the code
# row moves a little with the length of your script); the times are your machine's.
#
# - `model_calls`: counted.
# - `tokens_1`, `tokens_6`: input and output added over all calls, estimated from the real requests and replies at
#   characters / 3.5; prompt caching is not counted.
# - `main_context_6`: the longest conversation the main agent sent.
# - `tool_ms_6`: measured on this machine: tools, server and script process, not the model.
# - `model_wait_s`: **not measured.** Calls × `SECONDS_PER_CALL`, your assumption. If you have time, change it and
#   run the cell again.

# %%
SECONDS_PER_CALL = 2.0  # an assumption: replace it with what your model takes

ways = pd.DataFrame(F.compare(quote_desk, SCRIPT, seconds_per_call=SECONDS_PER_CALL, ways=F.WAYS + ("one list tool",)))
print(ways.to_string(index=False))
K.check(bool(ways.right.all()), "every way gives SAR 12,960 and SAR 78,150")
print()
print(pd.DataFrame(F.UPKEEP).to_string(index=False))

# %% [markdown]
# 🔍 Read the table:
#
# - The skill costs one more call, and its instructions are short here (about as long as a tool definition). It pays
#   when the instructions are long and rarely needed.
# - The MCP server's extra tokens come from how this server writes its tool descriptions, not from the protocol.
# - The last row is one more tool, which takes a list of vessels. Compare it with the script before you build a place
#   to run scripts.
# - The fixed moves ask for all vessels in one turn. A model that asks one at a time makes more calls in the first four
#   ways.

# %% [markdown]
# ## 5 · Choose a way (4')
#
# ✏️ **Exercise** · For each request, name one way (`tool`, `skill`, `MCP server`, `subagent` or `code`) and a reason from
# the tables. More than one answer can be defended: the reason counts.

# %%
REQUESTS = {
    "A": "Two other desks have their own agents. All three agents need the berth schedule, and one team maintains it.",
    "B": "Applications for dangerous goods follow a written procedure of four pages. One request in fifty needs it.",
    "C": "Shipping agents send long emails. The assistant needs three facts from each, and must not be steered by the rest.",
}
# BEGIN SOLUTION
CHOICES = {
    "A": ("MCP server", "one server to maintain, and each agent connects to it instead of copying the code"),
    "B": ("skill", "long instructions, rarely needed: only the one-line description is always in the context"),
    "C": ("subagent", "it reads the email in its own conversation, with no tools, and returns three facts"),
}
# END SOLUTION
for k, (way, reason) in CHOICES.items():
    print(f"{k} · {way}: {reason}")
K.check(set(CHOICES) == set(REQUESTS) and all(w in F.WAYS and len(r) > 20 for w, r in CHOICES.values()),
        "a way and a reason for each request")

# %% [markdown]
# ## ✱ Stretch · Delegation as a task
#
# Agent-to-agent protocols hand over a **task** with a status (submitted, working, completed, failed) rather than a
# function call. Wrap `research` so it returns `{"status", "notes", "steps"}` and let `draft` refuse to write when
# the status is not `completed`.

# %% [markdown]
# ## Checkpoint
#
# 1. What did the drafter not know that the single agent knew?
# 2. Which way used the fewest tokens for six vessels, and what would you have to maintain for it?
# 3. Which column of the table is an assumption, and which way does a slower model hurt most?
