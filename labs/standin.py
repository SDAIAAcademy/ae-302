"""Scripted stand-ins for the labs that must run without a model key (Labs 1.1, 1.2, 2.2 and 3.4).

    import standin as S
    S.mode()                                   # "live" with a working key, else "stand-in"
    S.first_tool(request, tool_specs)          # the tool a model would call first
    S.plan_for(task_id) / S.replan(task_id, failed_step, error)

What a stand-in is: a short, deterministic script that follows the step a model is asked to take, so every cell
runs offline and gives the same numbers every time. It is NOT a model. Numbers measured with it describe the
stand-in; run with a key (and AGENT_STANDIN unset) to measure a real model. Each notebook prints which one ran.

- The tool chooser scores each tool by the words its name and description share with the request, weighting
  words that few tools use (like an embedding router). It fails for the reason a model fails: two descriptions
  that use the same words cannot be told apart.
- The planner returns a fixed plan per lab task, and a revised plan after a reported failure.
"""

from __future__ import annotations

import json
import math
import os
import re

STANDIN = os.getenv("AGENT_STANDIN", "0") == "1"


def mode() -> str:
    """'live' when a model key is set and AGENT_STANDIN is not 1, else 'stand-in'."""
    import agentkit as K

    key = os.getenv(K.PROVIDERS[K.PROVIDER]["key_env"], "")
    return "live" if key and not STANDIN else "stand-in"


# ---------------------------------------------------------------- tool choice (Lab 1.1)
STOP = set("""a an the of for to in on at by is are be it its and or with from this that what which when how can do
does i me my we our you your please us any there their than then as was were will would should could about into per
now still give tell show get one two three four five six seven eight nine ten first next last week month""".split())
IDS = [(r"\bBK-\d{5}\b", " booking "), (r"\bV-\d{3}\b", " vessel "), (r"\bB0\d\b", " berth "), (r"\bTC-\d\d\b", " circular ")]


def _stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def words(text: str) -> set[str]:
    """Content words of a text, IDs replaced by what they name (BK-24017 → booking), lightly stemmed."""
    for pat, rep in IDS:
        text = re.sub(pat, rep, text)
    return {_stem(w) for w in re.findall(r"[a-z]+", text.lower().replace("_", " ")) if w not in STOP and len(w) >= 3}


def choose_tool(request: str, tools: list[dict]) -> str:
    """The stand-in's first tool call: the best word match between the request and each name + description.

    tools: [{"name", "description", ...}]. Ties go to the tool listed first; no shared word gives "none".
    """
    docs = {t["name"]: words(t["name"] + " " + t["description"]) for t in tools}
    df: dict[str, int] = {}
    for d in docs.values():
        for w in d:
            df[w] = df.get(w, 0) + 1
    idf = {w: math.log(1 + len(tools) / c) for w, c in df.items()}
    asked, best, score = words(request), "none", 0.0
    for t in tools:
        d = docs[t["name"]]
        s = sum(idf[w] for w in asked & d) / math.sqrt(max(1, len(d)))
        if s > score + 1e-9:
            best, score = t["name"], s
    return best


def first_tool(request: str, tools: list[dict]) -> str:
    """The first tool called for a request: a live model's choice with a key, the stand-in's without."""
    if mode() == "stand-in":
        return choose_tool(request, tools)
    import agentkit as K

    defs = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                              "parameters": t.get("parameters") or {"type": "object", "properties": {}}}}
            for t in tools]
    msg = K.chat([{"role": "system", "content": "You are the booking assistant of a port. Call one tool."},
                  {"role": "user", "content": request}], tools=defs, tool_choice="required", temperature=0
                 ).choices[0].message
    return msg.tool_calls[0].function.name if msg.tool_calls else "none"


# ---------------------------------------------------------------- planning (Lab 3.4)
# Each plan is a list of steps: {"id", "tool", "args", "depends_on", "purpose"}. "$S1.field" in an argument means
# "the field of step S1's result" (for a list result, its first item).
PLANS = {
    "P1": [  # earliest window for V-110, then book it and report the dues
        {"id": "S1", "tool": "find_windows", "args": {"vessel_id": "V-110", "days": 2, "date_from": "2026-11-05",
                                                      "date_to": "2026-11-12"}, "depends_on": [], "purpose": "earliest fitting window"},
        {"id": "S2", "tool": "create_booking", "args": {"vessel_id": "V-110", "berth_id": "$S1.berth_id",
                                                        "arrival": "$S1.arrival", "days": 2, "agent_code": "L1-4417"},
         "depends_on": ["S1"], "purpose": "book the window"},
    ],
    "P2": [  # quote a stay: vessel facts and the circular in force can be read at the same time
        {"id": "S1", "tool": "get_vessel", "args": {"vessel": "V-401"}, "depends_on": [], "purpose": "gross tonnage"},
        {"id": "S2", "tool": "search_circulars", "args": {"query": "dangerous goods surcharge"}, "depends_on": [],
         "purpose": "the rule to cite"},
        {"id": "S3", "tool": "compute_dues", "args": {"gross_tonnage": "$S1.gross_tonnage", "days": 3,
                                                      "dangerous_goods": True}, "depends_on": ["S1"], "purpose": "the price"},
    ],
    "P3": [  # book B02 on a fixed date: the berth is taken, so the plan must change
        {"id": "S1", "tool": "get_vessel", "args": {"vessel": "V-108"}, "depends_on": [], "purpose": "check the vessel"},
        {"id": "S2", "tool": "create_booking", "args": {"vessel_id": "V-108", "berth_id": "B02", "arrival": "2026-11-09",
                                                        "days": 2, "agent_code": "L1-4417"}, "depends_on": ["S1"],
         "purpose": "book the requested berth and date"},
    ],
    "P4": [  # a bad first plan: it writes before it reads, and calls a tool the booking assistant does not have
        {"id": "S1", "tool": "cancel_booking", "args": {"booking_id": "BK-24021", "agent_code": "L1-4417"},
         "depends_on": [], "purpose": "cancel"},
        {"id": "S2", "tool": "notify_agent", "args": {"text": "cancelled"}, "depends_on": ["S1"], "purpose": "tell the agent"},
    ],
    "P5": [  # several independent reads, then one answer
        {"id": "S1", "tool": "get_booking", "args": {"booking_id": "BK-24017", "agent_code": "L1-4417"},
         "depends_on": [], "purpose": "first booking"},
        {"id": "S2", "tool": "get_booking", "args": {"booking_id": "BK-24019", "agent_code": "L1-4417"},
         "depends_on": [], "purpose": "second booking"},
        {"id": "S3", "tool": "get_booking", "args": {"booking_id": "BK-24025", "agent_code": "L1-4417"},
         "depends_on": [], "purpose": "third booking"},
    ],
}
REPLANS = {
    ("P3", "S2"): [  # the berth was taken: find the earliest fitting window instead, then book it
        {"id": "S3", "tool": "find_windows", "args": {"vessel_id": "V-108", "days": 2, "date_from": "2026-11-09",
                                                      "date_to": "2026-11-16"}, "depends_on": [], "purpose": "another window"},
        {"id": "S4", "tool": "create_booking", "args": {"vessel_id": "V-108", "berth_id": "$S3.berth_id",
                                                        "arrival": "$S3.arrival", "days": 2, "agent_code": "L1-4417"},
         "depends_on": ["S3"], "purpose": "book the window found"},
    ],
    ("P4", "plan"): [  # after the validator's report: read first, write last, only tools that exist
        {"id": "S1", "tool": "get_booking", "args": {"booking_id": "BK-24021", "agent_code": "L1-4417"},
         "depends_on": [], "purpose": "check the booking and its arrival date"},
        {"id": "S2", "tool": "cancel_booking", "args": {"booking_id": "BK-24021", "agent_code": "L1-4417"},
         "depends_on": ["S1"], "purpose": "cancel"},
    ],
}


def plan_for(task_id: str) -> list[dict]:
    """The stand-in planner's first plan for a lab task (a copy you may change)."""
    return json.loads(json.dumps(PLANS[task_id]))


def replan(task_id: str, failed: str, error: str) -> list[dict]:
    """The stand-in planner's revised plan, given the step that failed (or "plan") and the error text."""
    key = (task_id, failed)
    if key not in REPLANS:
        return []
    return json.loads(json.dumps(REPLANS[key]))
