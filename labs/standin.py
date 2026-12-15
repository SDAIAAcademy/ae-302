"""Scripted stand-ins for the labs that must run without a model key (Labs 1.1, 1.2, 2.2, 3.3 and 3.4).

    import standin as S
    S.mode()                                   # "live" with a working key, else "stand-in"
    S.first_tool(request, tool_specs)          # the tool a model would call first
    S.plan_for(task_id) / S.replan(task_id, failed_step, error)
    K.run_agent(task, tools, shape=S.BookingStandIn())   # Lab 3.3: a scripted booking assistant

What a stand-in is: a short, deterministic script that follows the step a model is asked to take, so every cell
runs offline and gives the same numbers every time. It is NOT a model. Numbers measured with it describe the
stand-in; run with a key (and AGENT_STANDIN unset) to measure a real model. Each notebook prints which one ran.

- The tool chooser scores each tool by the words its name and description share with the request, weighting
  words that few tools use (like an embedding router). It fails for the reason a model fails: two descriptions
  that use the same words cannot be told apart.
- The planner returns a fixed plan per lab task, and a revised plan after a reported failure.
- The booking assistant of Lab 3.3 books what the agent's message asks for, says "Booked", and after a
  "Verification failed" message moves the booking to the first fitting window from find_windows. The tools, the
  check and the database are real; only the model's moves are scripted.
"""

from __future__ import annotations

import json
import math
from datetime import date, timedelta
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


# ---------------------------------------------------------------- a scripted booking assistant (Lab 3.3)
class BookingStandIn:
    """A Chat Completions-shaped adapter for agentkit.run_agent that plays the booking assistant's moves.

    Pass `shape=BookingStandIn()` to run_agent (or to assistant.run) and it plays the model's part. It reads only
    the messages it is sent, as a model does:
    - a booking request ("Book <vessel> (V-108) at berth B03 arriving 2026-11-15 for 2 days") → create_booking,
      then "Booked <id> at <berth>." or the service's refusal;
    - a message that starts "Verification failed" → find_windows for the booked vessel, amend_booking to the first
      fitting window, then an answer that names the rule and the move (or what could not be fixed).
    """

    name = "stand-in"

    def start(self, system: str, task: str, history: list | None = None) -> list:
        return [{"role": "system", "content": system}, *(history or []), {"role": "user", "content": task}]

    def add_results(self, state: list, results: list) -> None:
        state.extend({"role": "tool", "tool_call_id": c.id, "content": out} for c, out in results)

    def step(self, state: list, tools: list, model: str, use_cache: bool | None = None, **kw):
        import agentkit as K

        text, calls = self._decide(state)
        n = sum(1 for m in state if m.get("role") == "assistant")
        made = [K.Call(f"call_{n + 1:02d}_{i}", name, json.dumps(args)) for i, (name, args) in enumerate(calls)]
        msg = {"role": "assistant", "content": text or None}
        if made:
            msg["tool_calls"] = [{"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}}
                                 for c in made]
        state.append(msg)
        return K.Turn(text, made)

    # ---- the script
    @staticmethod
    def _since_last_user(state: list) -> tuple[str, list[tuple[str, dict, str]]]:
        """The last user message and the (tool, arguments, result) steps after it."""
        last = max(i for i, m in enumerate(state) if m.get("role") == "user")
        results = {m["tool_call_id"]: m["content"] for m in state[last + 1:] if m.get("role") == "tool"}
        steps = []
        for m in state[last + 1:]:
            for c in m.get("tool_calls") or []:
                steps.append((c["function"]["name"], json.loads(c["function"]["arguments"]), results.get(c["id"], "")))
        return str(state[last].get("content") or ""), steps

    @staticmethod
    def _first_booking(state: list) -> dict:
        for m in state:
            for c in m.get("tool_calls") or []:
                if c["function"]["name"] == "create_booking":
                    return json.loads(c["function"]["arguments"])
        return {}

    def _decide(self, state: list) -> tuple[str, list[tuple[str, dict]]]:
        asked, steps = self._since_last_user(state)
        if asked.startswith("Verification failed"):
            return self._fix(state, asked, steps)
        if not steps:
            vessel = re.search(r"\bV-\d{3}\b", asked)
            berth = re.search(r"\bB0\d\b", asked)
            arrival = re.search(r"\b\d{4}-\d{2}-\d{2}\b", asked)
            days = re.search(r"\bfor (\d+) days?\b", asked)
            agent = re.search(r"\bL\d-\d{4}\b", asked)
            if not (vessel and berth and arrival and days and agent):
                return "Which vessel, berth, arrival date and number of days, and your agent code?", []
            return "", [("create_booking", {"vessel_id": vessel.group(), "berth_id": berth.group(),
                                            "arrival": arrival.group(), "days": int(days.group(1)),
                                            "agent_code": agent.group()})]
        name, args, out = steps[-1]
        res = json.loads(out) if out.startswith(("{", "[")) else {}
        if "error" in res:
            return f"The booking service refused: {res['error']}", []
        return f"Booked {res.get('booking_id')} at {res.get('berth_id')}.", []

    def _fix(self, state: list, note: str, steps: list) -> tuple[str, list[tuple[str, dict]]]:
        problem = re.search(r"(BK-\d{5}): (.+?)(?: Amend| \(|$)", note, re.M)
        bid = problem.group(1) if problem else ""
        first = self._first_booking(state)
        if not bid or not first:
            return "I could not fix the booking: " + note.splitlines()[-1].lstrip("- "), []
        if not steps:
            start = first["arrival"]
            end = (date.fromisoformat(start) + timedelta(days=7)).isoformat()
            return "", [("find_windows", {"vessel_id": first["vessel_id"], "days": first["days"],
                                          "date_from": start, "date_to": end})]
        name, args, out = steps[-1]
        res = json.loads(out) if out.startswith(("{", "[")) else {}
        if name == "find_windows":
            windows = [w for w in (res if isinstance(res, list) else []) if "berth_id" in w]
            if not windows:
                return f"No fitting berth is free for {bid} in that week; the booking still breaks TC-03.", []
            w = windows[0]
            change = {"booking_id": bid, "agent_code": first["agent_code"], "berth_id": w["berth_id"]}
            if w["arrival"] != first["arrival"]:
                change["arrival"] = w["arrival"]
            return "", [("amend_booking", change)]
        if "error" in res:
            return f"I could not move {bid}: {res['error']} It still breaks TC-03.", []
        why = re.search(r"under-keel clearance at (B0\d) is ([\d.]+) m", note)
        reason = f"{why.group(1)} leaves {why.group(2)} m under the keel (TC-03)" if why else "the first berth broke TC-03"
        return f"{reason}, so I moved {bid} to {res.get('berth_id')} arriving {res.get('arrival')}.", []
