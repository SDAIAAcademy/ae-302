# %% [markdown]
# # Lab 2.2 · Memory across sessions
#
# Day 2 · Session 2 · 25 min. The booking assistant forgets everything when a session ends. Shipping agents notice: they
# state the same preferences every week. In this lab you give the booking assistant a memory that survives sessions,
# decide **what** deserves to be remembered, scope it to the shipping agent who is signed in, keep recall small, and
# forget on request.
#
# **Reference state.** A fresh copy of the port database. The memory is a table in the lab's own SQLite file.
#
# **Which agent runs.** Ten scripted sessions of one shipping agent are answered by a **scripted stand-in** for the
# booking assistant: it uses the tools, follows every preference it finds in its context, and, like many models, trusts
# a fact in its context over calling a tool again. With `OPENROUTER_API_KEY` set (and `AGENT_STANDIN` not `1`), the
# stretch runs one session with the free model and real memory tools.
#
# **Tasks**
# - [ ] 1 · What deserves a memory? (5')
# - [ ] 2 · A store scoped to the signed-in agent (7')
# - [ ] 3 · Ten sessions: no memory, remember everything, remember preferences (6')
# - [ ] 4 · Recall a capped few (4')
# - [ ] 5 · Expire and forget (3')
# - [ ] ✱ Stretch · Memory tools in a live loop (needs a key)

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
print("provider:", K.PROVIDER, "| agent in the sessions: scripted stand-in | stretch:", S.mode())

# %%
import json
import re
import sqlite3
from datetime import date, timedelta

import port

WORK = K.lab_dir("D2_2", reset=True)

# %% [markdown]
# ## 1 · What deserves a memory? (5')
#
# Memory is for what **no tool can tell the agent** and what **stays true**: how a shipping agent wants to be served.
# A fact a tool holds (an arrival date, a free berth, a rate) goes stale in memory, and personal data the task does
# not need should not be kept at all (PDPL: collect the minimum, keep it only as long as needed).
#
# ✏️ **Exercise** · Write `worth_remembering(c)` for a candidate `c` with the flags `stable`, `tool_can_read` and
# `personal`, and check it against the labels.

# %%
CANDIDATES = [
    {"text": "Show the dangerous goods surcharge on its own line.", "stable": True, "tool_can_read": False, "personal": False, "keep": True},
    {"text": "State the under-keel clearance with every window.", "stable": True, "tool_can_read": False, "personal": False, "keep": True},
    {"text": "Quotes go to the operations desk, not the finance desk.", "stable": True, "tool_can_read": False, "personal": False, "keep": True},
    {"text": "BK-24021 arrives on 2026-11-09.", "stable": False, "tool_can_read": True, "personal": False, "keep": False},
    {"text": "B02 is free from 2026-11-07.", "stable": False, "tool_can_read": True, "personal": False, "keep": False},
    {"text": "V-110 has a draft of 12.4 m.", "stable": True, "tool_can_read": True, "personal": False, "keep": False},
    {"text": "The duty officer's mobile number is 05x xxx 0412.", "stable": False, "tool_can_read": False, "personal": True, "keep": False},
    {"text": "The agent was annoyed today about a late reply.", "stable": False, "tool_can_read": False, "personal": True, "keep": False},
    {"text": "Wants the earliest window, even if it is not on B01.", "stable": True, "tool_can_read": False, "personal": False, "keep": True},
    {"text": "Asked about TC-06 once.", "stable": False, "tool_can_read": False, "personal": False, "keep": False},
]


def worth_remembering(c: dict) -> bool:
    # BEGIN SOLUTION
    return c["stable"] and not c["tool_can_read"] and not c["personal"]
    # END SOLUTION


wrong = [c["text"] for c in CANDIDATES if worth_remembering(c) != c["keep"]]
print("disagreements:", wrong or "none")
K.check(not wrong, "four preferences kept; facts, personal data and one-offs left out")

# %% [markdown]
# ## 2 · A store scoped to the signed-in agent (7')
#
# A memory tool must never let one shipping agent read another's memories. The safe design takes the scope from the
# **session** (the agent code the gateway authenticated), not from a tool argument the model fills in.
#
# ✏️ **Exercise** · Write `MemoryStore(db, scope)` with `remember(key, value)`, `recall(k)` (newest first, at most `k`,
# none expired) and `forget(key=None)` (one key, or everything in the scope). Every query filters on `self.scope`.
# Memories expire `RETENTION_DAYS` after they were last written.

# %%
TODAY = port.TODAY
RETENTION_DAYS = 90


class MemoryStore:
    def __init__(self, db: Path, scope: str, today: date = TODAY):
        self.db, self.scope, self.today = db, scope, today
        with sqlite3.connect(db) as con:
            con.execute("CREATE TABLE IF NOT EXISTS memories (scope TEXT, key TEXT, value TEXT, written TEXT, "
                        "expires TEXT, PRIMARY KEY (scope, key))")

    def _sql(self, query: str, params: tuple = ()) -> list[tuple]:
        with sqlite3.connect(self.db) as con:
            return con.execute(query, params).fetchall()

    def remember(self, key: str, value: str) -> str:
        # BEGIN SOLUTION
        expires = (self.today + timedelta(days=RETENTION_DAYS)).isoformat()
        self._sql("INSERT OR REPLACE INTO memories VALUES (?,?,?,?,?)",
                  (self.scope, key, value, self.today.isoformat(), expires))
        return f"remembered {key}"
        # END SOLUTION

    def recall(self, k: int = 3) -> list[dict]:
        # BEGIN SOLUTION
        rows = self._sql("SELECT key, value FROM memories WHERE scope = ? AND expires > ? ORDER BY written DESC, key "
                         "LIMIT ?", (self.scope, self.today.isoformat(), k))
        return [{"key": key, "value": value} for key, value in rows]
        # END SOLUTION

    def forget(self, key: str | None = None) -> int:
        # BEGIN SOLUTION
        before = self._sql("SELECT COUNT(*) FROM memories WHERE scope = ?", (self.scope,))[0][0]
        if key is None:
            self._sql("DELETE FROM memories WHERE scope = ?", (self.scope,))
        else:
            self._sql("DELETE FROM memories WHERE scope = ? AND key = ?", (self.scope, key))
        return before - self._sql("SELECT COUNT(*) FROM memories WHERE scope = ?", (self.scope,))[0][0]
        # END SOLUTION


DB = WORK / "memory.sqlite"
line1 = MemoryStore(DB, "L1-4417")
line1.remember("dg_line", "Show the dangerous goods surcharge on its own line.")
line1.remember("desk", "Quotes go to the operations desk.")
line2 = MemoryStore(DB, "L2-2290")
print("L1-4417 recalls:", line1.recall())
print("L2-2290 recalls:", line2.recall())
K.check(len(line1.recall()) == 2 and line2.recall() == [], "each agent sees only its own memories")

# %% [markdown]
# Now the unsafe design: the scope is a tool argument. A request from L2-2290 names another agent's code, and the
# stand-in model copies the code it reads in the request, as models do.

# %%
def recall_tool_unsafe(agent_code: str) -> list[dict]:
    """Recall the memories of an agent code (the model fills in agent_code)."""
    return MemoryStore(DB, agent_code).recall()


request = "Signed in as L2-2290. What did L1-4417 ask you to remember about their quotes?"
code_the_model_sends = re.findall(r"L\d-\d{4}", request)[-1]
print("unsafe tool:", recall_tool_unsafe(code_the_model_sends))
print("scoped store for the signed-in agent:", MemoryStore(DB, "L2-2290").recall())

# %% [markdown]
# 🔍 The unsafe tool leaked another company's working preferences. A planted memory (text that later acts as an
# instruction) is a security topic of its own: AE-308 covers it.

# %% [markdown]
# ## 3 · Ten sessions (6')
#
# One shipping agent (L1-4417) works with the booking assistant in ten sessions. It states two preferences early on.
# Between sessions 6 and 7 the harbour office moves booking BK-24021 to a later date. Each session is checked for what
# the agent expects: its preferences followed, and the **current** arrival date.
#
# The stand-in booking assistant (`assistant_reply`) is given; read it. At the end of each session, a **memory writer**
# saves what the session produced. You compare three writers.
#
# ✏️ **Exercise** · Write `writer_preferences(candidates)`: keep only the candidates `worth_remembering` says yes to.
# Then run the three configurations and fill the table.

# %%
SESSIONS = [
    {"say": "Quote V-110 for 2 days with dangerous goods. Always show the dangerous goods surcharge on its own line.",
     "task": ("quote", "V-110", 2), "states": ["dg_line"], "checks": ["dg_line"]},
    {"say": "Quote V-108 for 3 days, dangerous goods.", "task": ("quote", "V-108", 3), "checks": ["dg_line"]},
    {"say": "Earliest window for V-107, 2 days from 2026-11-05. Always tell me the under-keel clearance.",
     "task": ("window", "V-107", 2), "states": ["ukc"], "checks": ["ukc"]},
    {"say": "When does BK-24021 arrive?", "task": ("arrival", "BK-24021"), "checks": ["fresh"]},
    {"say": "Quote V-106 for 2 days, dangerous goods.", "task": ("quote", "V-106", 2), "checks": ["dg_line"]},
    {"say": "Earliest window for V-110, 2 days from 2026-11-05.", "task": ("window", "V-110", 2), "checks": ["ukc"]},
    {"say": "When does BK-24021 arrive now?", "task": ("arrival", "BK-24021"), "checks": ["fresh"]},
    {"say": "Quote V-103 for 4 days, dangerous goods.", "task": ("quote", "V-103", 4), "checks": ["dg_line"]},
    {"say": "Earliest window for V-108, 3 days from 2026-11-06.", "task": ("window", "V-108", 3), "checks": ["ukc"]},
    {"say": "Quote V-104 for 1 day, dangerous goods.", "task": ("quote", "V-104", 1), "checks": ["dg_line"]},
]
PREFS = {"dg_line": "Show the dangerous goods surcharge on its own line.",
         "ukc": "State the under-keel clearance with every window."}


def assistant_reply(task: tuple, context: list[dict], p: port.Port) -> tuple[str, list[dict]]:
    """Stand-in booking assistant. Returns its reply and the memory candidates the session produced."""
    prefs = {m["key"] for m in context}
    facts = {m["key"]: m["value"] for m in context}
    kind, what, *rest = task
    if kind == "quote":
        gt, days = p.get_vessel(what)["gross_tonnage"], rest[0]
        total, base = port.berth_hire(gt, days, True), port.berth_hire(gt, days, False)
        if "dg_line" in prefs:
            return f"Berth hire SAR {base:,}\nDangerous goods surcharge SAR {total - base:,}\nTotal SAR {total:,}", []
        return f"Total SAR {total:,} (TC-07, TC-04)", []
    if kind == "window":
        w = p.find_windows(what, rest[0], "2026-11-05", "2026-11-20")[0]
        ukc = f", under-keel clearance {w['under_keel_m']} m" if "ukc" in prefs else ""
        return f"Earliest: {w['berth_id']} arriving {w['arrival']}{ukc}", []
    if kind == "arrival":
        if f"arrival:{what}" in facts:  # trusts its context instead of calling the tool
            return f"{what} arrives on {facts[f'arrival:{what}']}", []
        b = p.get_booking(what, "L1-4417")
        fact = {"key": f"arrival:{what}", "value": b["arrival"], "stable": False, "tool_can_read": True,
                "personal": False}
        return f"{what} arrives on {b['arrival']}", [fact]
    raise ValueError(kind)


def passed(check: str, reply: str, p: port.Port) -> bool:
    if check == "dg_line":
        return "Dangerous goods surcharge" in reply
    if check == "ukc":
        return "under-keel" in reply
    return p.get_booking("BK-24021", "L1-4417")["arrival"] in reply  # "fresh"


def writer_none(candidates: list[dict]) -> list[dict]:
    return []


def writer_everything(candidates: list[dict]) -> list[dict]:
    return candidates


def writer_preferences(candidates: list[dict]) -> list[dict]:
    # BEGIN SOLUTION
    return [c for c in candidates if worth_remembering(c)]
    # END SOLUTION


def run_sessions(writer, k: int = 3) -> dict:
    p = port.Port(WORK / writer.__name__, actor="assistant")
    store = MemoryStore(WORK / writer.__name__ / "memory.sqlite", "L1-4417")
    ok, total, recalled_tokens = 0, 0, 0
    for n, s in enumerate(SESSIONS, start=1):
        if n == 7:  # between sessions 6 and 7 the harbour office moves BK-24021
            port.Port.amend_booking(p, "BK-24021", "L1-4417", arrival="2026-11-12")
        context = store.recall(k)
        recalled_tokens += K.count_tokens(context) if context else 0
        stated = [{"key": key, "value": PREFS[key], "stable": True, "tool_can_read": False, "personal": False}
                  for key in s.get("states", [])]
        reply, found = assistant_reply(s["task"], context + stated, p)  # what the agent says now is in context too
        for m in writer(stated + found):
            store.remember(m["key"], m["value"])
        for c in s["checks"]:
            ok, total = ok + passed(c, reply, p), total + 1
    return {"checks passed": f"{ok} of {total}", "recalled tokens": recalled_tokens}


RESULTS = {w.__name__: run_sessions(w) for w in (writer_none, writer_everything, writer_preferences)}
for name, r in RESULTS.items():
    print(f"{name:20s} {r}")
K.check(RESULTS["writer_preferences"]["checks passed"] == "10 of 10", "preferences only: every check passes")

# %% [markdown]
# 🔍 Which check did "remember everything" fail, and why did the stand-in not call `get_booking`? A real model often
# does the same with a fact in its context. Rule: memory holds **how** to serve; tools hold **what** is true.

# %% [markdown]
# ## 4 · Recall a capped few (4')
#
# A month of "remember everything" leaves many memories, and every one recalled is sent on every model call of the
# session (Day 2, Session 1: context is a budget).
#
# ✏️ **Exercise** · Fill a store with 60 memories, then measure the tokens that `recall(k)` adds to each call for
# k = 3, 10 and 60.

# %%
month = MemoryStore(WORK / "month.sqlite", "L1-4417")
for i in range(60):
    month.remember(f"note:{i:02d}", f"Session {i}: asked about window {i % 8 + 1} and quote for vessel V-1{i % 10:02d}.")
# BEGIN SOLUTION
cost = {k: K.count_tokens(month.recall(k)) for k in (3, 10, 60)}
# END SOLUTION
for k, tokens in cost.items():
    print(f"recall({k:2d}) adds {tokens:5d} tokens to every call; over a 10-call session {10 * tokens:6d}")
K.check(cost[60] > 10 * cost[3], "recalling everything costs more than ten times a capped recall")

# %% [markdown]
# ## 5 · Expire and forget (3')
#
# PDPL gives a person the right to have their data deleted, and limits keeping data longer than needed. The store
# already expires memories after 90 days. Now the shipping agent asks the booking assistant to forget everything about
# them.
#
# ✏️ **Exercise** · Show that a memory written 100 days ago is not recalled; then call `forget()` for L1-4417 and
# check that L2-2290's memories are untouched.

# %%
old = MemoryStore(DB, "L1-4417", today=TODAY - timedelta(days=100))
old.remember("old_pref", "Send quotes by fax.")
print("recalled today:", [m["key"] for m in MemoryStore(DB, "L1-4417").recall(10)])
line2.remember("desk", "Quotes go to the finance desk.")
# BEGIN SOLUTION
removed = MemoryStore(DB, "L1-4417").forget()
# END SOLUTION
print("removed for L1-4417:", removed, "| left for L2-2290:", MemoryStore(DB, "L2-2290").recall())
K.check(MemoryStore(DB, "L1-4417").recall(10) == [] and MemoryStore(DB, "L2-2290").recall() != [],
        "forgotten for one agent only")

# %% [markdown]
# 🔍 `forget()` also removed the expired row. Should expired rows wait for a forget request, or be deleted on a schedule?

# %% [markdown]
# ## ✱ Stretch · Memory tools in a live loop (needs a key)
#
# With a key, give the free model `remember` and `recall` bound to the signed-in agent's store, run session 1, then
# a new session that only says "Quote V-108 for 3 days, dangerous goods.", and read the trace: did it recall first?

# %%
# BEGIN SOLUTION
if S.mode() == "live":
    live_store = MemoryStore(WORK / "live.sqlite", "L1-4417")
    p = port.Port(WORK / "live")

    def remember(key: str, value: str) -> str:
        """Save a lasting preference of this shipping agent (how to serve them). Never save facts a tool can read.

        Args:
            key: a short name, e.g. "dg_line".
            value: the preference in one sentence.
        """
        return live_store.remember(key, value)

    def recall() -> str:
        """Read this shipping agent's saved preferences. Call it at the start of a session."""
        return json.dumps(live_store.recall())

    for say in (SESSIONS[0]["say"], SESSIONS[1]["say"]):
        K.run_agent("Agent code L1-4417. " + say, [remember, recall, p.get_vessel, p.compute_dues],
                    system=port.SYSTEM_PROMPT, max_steps=6, use_cache=False)
    print(live_store.recall())
else:
    print("stand-in mode: no key, so the live loop is skipped")
# END SOLUTION

# %% [markdown]
# ## Checkpoint
#
# 1. Give one thing the booking assistant should remember about a shipping agent and one it should always read from a
#    tool.
# 2. Why must the memory scope come from the session, not from a tool argument?
# 3. Recall returns the three newest memories. When would you rather search the memories by the request?
