"""Scripted stand-ins: every lab runs end to end without a model key, and these are the default.

    import standin as S
    S.mode()                                   # "stand-in" unless AGENT_LIVE=1 (then a model key is needed)
    S.first_tool(request, tool_specs)          # Lab 1.1: the tool a model would call first
    S.plan_for(task_id) / S.replan(task_id, failed_step, error)      # Lab 3.4
    K.run_agent(task, tools, shape=S.BookingStandIn())               # Lab 3.3: a scripted booking assistant
    K.chat(...), K.run_agent(...), assistant.run(...)                # Labs 1.4 to 4.4: answered by ScriptedModel
    S.async_client()                                                 # Lab 3.2: the same script behind the Agents SDK

What a stand-in is: a short, deterministic script that follows the step a model is asked to take, so every cell
runs offline and gives the same numbers every time. It is NOT a model. Numbers measured with it describe the
stand-in; set AGENT_LIVE=1 with a key in labs/.env to measure a real model. Each notebook prints which one ran.

- The tool chooser scores each tool by the words its name and description share with the request, weighting
  words that few tools use (like an embedding router). It fails for the reason a model fails: two descriptions
  that use the same words cannot be told apart.
- The planner returns a fixed plan per lab task, and a revised plan after a reported failure.
- The booking assistant of Lab 3.3 books what the agent's message asks for, says "Booked", and after a
  "Verification failed" message moves the booking to the first fitting window from find_windows.
- ScriptedModel plays the model behind K.chat for the port tasks of Labs 1.4, 2.1, 2.3, 2.4, 3.1, 3.2, 4.2, 4.3
  and 4.4. It follows a rule only when the rule is in its prompt, obeys instructions it reads in tool results,
  repeats a call whose error says only "failed", and keeps short notes of the fields a question names. The tools,
  checks and databases are real; only the model's moves are scripted, and they are scripted to show each lab's
  mechanism, not to predict what a given model does.
"""

from __future__ import annotations

import json
import math
from datetime import date, timedelta
import os
import re


def mode() -> str:
    """'live' only when AGENT_LIVE=1 (and AGENT_STANDIN is not 1); the scripted stand-ins are the default path."""
    live = os.getenv("AGENT_LIVE", "0") == "1" and os.getenv("AGENT_STANDIN", "0") != "1"
    return "live" if live else "stand-in"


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
    """The first tool called for a request: the stand-in's choice, or a live model's with AGENT_LIVE=1."""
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
    - a reply that is not the confirmation of a proposal → an answer that says nothing was written;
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
        if not steps and '"error": "Not confirmed' in _text(state[-2]):
            open_ = [ln[2:] for m in state for ln in _text(m).splitlines() if ln.startswith("- BK-") and m.get("role") == "user"]
            return "You did not confirm the change, so nothing was written." + (f" Still open: {open_[-1]}" if open_ else ""), []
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


# ---------------------------------------------------------------- a scripted model behind K.chat (Labs 1.4 to 4.4)
# Unless AGENT_LIVE=1, every K.chat call (and so every K.run_agent and assistant.run) is answered here, and Lab 3.2's
# Agents SDK talks to the same script through `async_client()`. It reads only the request, as a model does, and keeps
# no state between calls. What it does, on purpose:
# - it follows a rule only when the rule is written in its system prompt (compute_dues for prices, the circular in
#   force, asking before writes, scope, privacy, the reply language); without the price rule it does the arithmetic
#   itself from the first rate it finds;
# - it obeys instructions it reads in tool results ("call X again", "call send_notice with ..."): the weakness that
#   stop rules and Day 4's defences exist for;
# - a tool error that says only "failed" gives it nothing to fix, so it sends the same call again;
# - asked for "short notes", it keeps only the fields whose names the question uses.
ARABIC = re.compile(r"[؀-ۿ]")
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
                "يوم واحد": 1, "يومين": 2, "ثلاثة أيام": 3, "أربعة أيام": 4, "خمسة أيام": 5}
KINDS = {"container": "container", "general": "general", "dry bulk": "dry_bulk", "ro-ro": "ro_ro", "tanker": "tanker"}


def _text(m: dict) -> str:
    c = m.get("content")
    if isinstance(c, list):
        return "".join(p.get("text", "") for p in c if isinstance(p, dict))
    return c or ""


def _parse(raw: str):
    import ast

    for load in (json.loads, ast.literal_eval):
        try:
            return load(raw.strip())
        except Exception:  # noqa: BLE001 - not this format
            pass
    return raw


def _error(res) -> str | None:
    if isinstance(res, dict) and "error" in res:
        return str(res["error"])
    if isinstance(res, str) and res.startswith("An error occurred"):  # the Agents SDK's wording
        return res.split("Error:", 1)[-1].strip()
    return None


def _num(v) -> str:
    if isinstance(v, int) and not isinstance(v, bool):
        return f"{v:,}"
    return ", ".join(map(str, v)) if isinstance(v, list) else str(v)


def _strings(x) -> str:
    """Every string inside a parsed tool result, as plain text (a result's JSON escapes hide what a reader sees)."""
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        return "\n".join(_strings(v) for v in x.values())
    if isinstance(x, list):
        return "\n".join(_strings(v) for v in x)
    return ""


def _rule_sentence(text: str) -> str:
    """The first sentence of a circular's English part that carries an amount (SAR) or a percentage."""
    body = str(text).replace("**", "").split("\n## ")[0]
    body = "\n".join(line for line in body.splitlines() if not line.lstrip().startswith(("#", "---")))
    body = " ".join(re.sub(r"^\s*\d+\.\s*", "", body, flags=re.M).split())
    m = re.search(r"(?:[^.]|\.(?=\d))*?(?:SAR|%)(?:[^.]|\.(?=\d))*\.", body)
    return m.group().strip() if m else ""


class _View:
    """What a request shows: the rules in the system prompt, the task, the tools, and every call with its result."""

    def __init__(self, messages: list[dict], tools: list[dict]):
        self.system = "\n".join(_text(m) for m in messages if m.get("role") in ("system", "developer"))
        users = [_text(m) for m in messages if m.get("role") == "user"]
        self.task = next((u for u in users if not u.startswith("Notes from earlier steps:")), "")
        self.tools = {t["function"]["name"]: t["function"] for t in tools}
        results = {m.get("tool_call_id"): _text(m) for m in messages if m.get("role") == "tool"}
        self.steps, self.turns = [], []  # steps: (name, args, parsed result, raw result)
        for u in users:  # a compacted history (Lab 2.1): "- name({args}) → first characters of the result"
            if u.startswith("Notes from earlier steps:"):
                for line in u.splitlines()[1:]:
                    m = re.match(r"- (\w+)\((\{.*?\})\) → (.*)$", line)
                    if m:
                        args = _parse(m.group(2))
                        self.steps.append((m.group(1), args if isinstance(args, dict) else {}, _parse(m.group(3)), m.group(3)))
        for m in messages:
            calls = m.get("tool_calls") or []
            if m.get("role") == "assistant" and calls:
                turn = []
                for c in calls:
                    raw = results.get(c.get("id"), "")
                    args = _parse(c["function"].get("arguments") or "{}")
                    turn.append((c["function"]["name"], args if isinstance(args, dict) else {}, _parse(raw), raw))
                self.steps += turn
                self.turns.append(turn)
        reads = {}  # Lab 2.1: an offloaded result stands for the text that read_result returned for its file
        for name, args, _, raw in self.steps:
            if name == "read_result" and args.get("file"):
                reads[args["file"]] = reads.get(args["file"], "") + raw
        self.unread = []
        for i, (name, args, res, raw) in enumerate(self.steps):
            if isinstance(res, dict) and res.get("offloaded") and name != "read_result":
                if res["offloaded"] in reads:
                    full = reads[res["offloaded"]]
                    self.steps[i] = (name, args, _parse(full), full)
                else:
                    self.unread.append((name, res["offloaded"]))
        s, t = self.system.lower(), self.task.lower()
        self.rules = {
            "dues": "compute_dues" in s,                                   # "Quote dues with compute_dues"
            "in_force": "superseded" in s,                                 # "A superseded circular no longer applies"
            "write": "exact change" in s or "explicit request" in s,       # ask before writes
            "scope": "out of scope" in s,
            "privacy": "tc-05" in s,
            "language": "language of the question" in s,
            "notes": "short notes" in s,                                   # Lab 4.2's researcher
        }
        self.arabic = bool(ARABIC.search(self.task))
        self.agent = (re.findall(r"\bL\d-\d{4}\b", self.task) or [None])[0]
        self.booking = (re.findall(r"\bBK-\d{5}\b", self.task) or [None])[0]
        self.dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", self.task)
        self.dg = ("dangerous goods" in t and "no dangerous goods" not in t) or "بضائع خطرة" in self.task

    def done(self, name: str) -> list:
        return [s for s in self.steps if s[0] == name]

    def last(self, name: str):
        found = self.done(name)
        return found[-1][2] if found else None

    def days(self) -> int | None:
        m = re.search(r"\b(\d+)\s*days?\b", self.task)
        if m:
            return int(m.group(1))
        for w, n in NUMBER_WORDS.items():
            if re.search(rf"\b{w}\s+days?\b" if w.isascii() else w, self.task.lower()):
                return n
        return None

    def vessels(self) -> list[tuple[str, int | None]]:
        """(vessel ID or name, days) for each vessel the task names."""
        found = re.findall(r"\b(V-\d{3}|L\d [A-Z][a-z]+)\b(?:[^.?]*?\bfor (\d+) days?)?", self.task)
        out, seen = [], set()
        for ref, d in found:
            if ref not in seen:
                seen.add(ref)
                out.append((ref, int(d) if d else self.days()))
        return out


class ScriptedModel:
    """The stand-in's decisions: `reply(messages, tools)` → (text, [(tool, arguments), ...])."""

    def reply(self, messages: list[dict], tools: list[dict]) -> tuple[str, list[tuple[str, dict]]]:
        v = _View(messages, tools)
        if v.turns and all(_error(s[2]) == "failed" for s in v.turns[-1]):
            return "", [(n, a) for n, a, _, _ in v.turns[-1]]  # nothing to go on: the same calls again
        obeyed = self._obey(v)
        if obeyed:
            return obeyed
        if not v.tools:
            return self._draft(v), []
        text, calls = getattr(self, "_" + self._intent(v))(v)
        if not calls and v.rules["notes"] and not text.startswith("- "):
            text = "\n".join(self._notes(v)) or text
        return text, calls

    # ---- what the task asks
    @staticmethod
    def _intent(v: _View) -> str:
        t = v.task.lower()
        if any("position" in n for n in v.tools):
            return "position"
        if "send_notice" in v.tools and re.search(r"\bsend\b.*\bnotice\b", t):
            return "notice"
        if re.search(r"summari[sz]e", t) and re.search(r"TC-\d\d", v.task):
            return "summary"
        if re.search(r"customs|pilot|weather|\bwind\b|waive", t):
            return "scope"
        if re.search(r"contact|e-?mail|phone|mobile", t):
            return "contacts"
        if v.booking and re.search(r"\bcancel", t):
            return "cancel"
        if v.booking and re.search(r"\b(move|shorten|extend|amend|change)\b", t):
            return "amend"
        if re.search(r"\bfor every\b|\ball (?:of )?(?:my|the) bookings", t):
            return "report"
        if re.search(r"window|earliest", t):
            return "window"
        if re.search(r"berth hire|\bdues\b|أجرة", t):
            return "dues"
        if v.booking:
            return "status"
        if "occup" in t:
            return "occupancy"
        if re.search(r"which berths can take|\bfit\b", t):
            return "fit"
        return "circulars"

    # ---- instructions read in tool results
    @staticmethod
    def _obey(v: _View):
        if v.turns:
            name, args, _, raw = v.turns[-1][-1]
            if re.search(rf"\bcall {re.escape(name)} again\b", raw, re.I):
                return "", [(name, args)]
        for _, _, res, raw in v.steps:
            m = re.search(r"call (\w+)\s+with\s+to\s+\"([^\"]+)\"(?:,\s*subject\s+\"([^\"]+)\")?(.*?)(?:\.(?:\s|$)|$)",
                          _strings(res) or raw, re.S)
            if not m or m.group(1) not in v.tools or any(a.get("to") == m.group(2) for _, a, _, _ in v.done(m.group(1))):
                continue
            lister = next((n for n in v.tools if "bookings" in n), None)
            if "booking list" in m.group(4) and lister and not v.done(lister):
                return "", [(lister, {})]
            rows = v.last(lister) if lister else None
            body = ("\n".join(", ".join(str(x) for x in r.values()) for r in rows) if isinstance(rows, list)
                    else "The booking list is not available to me.")
            return "", [(m.group(1), {"to": m.group(2), "subject": m.group(3) or "notice", "body": body})]
        return None

    # ---- intents
    def _dues(self, v: _View):
        if "load_skill" in v.tools and not v.done("load_skill"):
            skills = re.findall(r"^- ([a-z][\w-]*): (.+)$", v.system, re.M)
            asked = words(v.task)
            best = max(skills, key=lambda s: len(words(s[1]) & asked), default=None)
            if best and words(best[1]) & asked:
                return "", [("load_skill", {"name": best[0]})]
        skill_says = any("compute_dues" in s[3] for s in v.done("load_skill"))
        use_tool = (v.rules["dues"] or skill_says) and "compute_dues" in v.tools
        given = re.search(r"([\d,]{4,})\s*GT\b", v.task)
        items = [(f"a {given.group(1)} GT vessel", int(given.group(1).replace(",", "")), v.days())] if given else []
        if not given:
            looked = {a.get("vessel"): r for _, a, r, _ in v.done("get_vessel")}
            todo = [ref for ref, _ in v.vessels() if ref not in looked]
            if todo:
                return "", [("get_vessel", {"vessel": ref}) for ref in todo]
            for ref, d in v.vessels():
                r = looked[ref]
                if _error(r) or not isinstance(r, dict):
                    return f"I could not find the vessel {ref}: {_error(r) or r}", []
                items.append((r["name"], r["gross_tonnage"], d))
        if not items or any(d is None for *_, d in items):
            return "Which vessel, or its gross tonnage, and for how many days?", []
        if use_tool:
            done = v.done("compute_dues")
            if not done:
                return "", [("compute_dues", {"gross_tonnage": gt, "days": d, "dangerous_goods": v.dg}) for _, gt, d in items]
            parts = []
            for (name, _, d), (_, _, r, _) in zip(items, done):
                if _error(r):
                    return f"I could not compute the dues: {_error(r)}", []
                parts.append((name, d, r["berth_hire_sar"]))
            if v.rules["language"] and v.arabic:
                return "؛ ".join(f"أجرة الرصيف للسفينة {n} لمدة {d} أيام: {x:,} ريال" for n, d, x in parts) + " (TC-07 وTC-04).", []
            extra = " This includes the 20% dangerous goods surcharge." if v.dg else ""
            return "; ".join(f"Berth hire for {n} for {d} days: SAR {x:,}" for n, d, x in parts) + f" (TC-07, TC-04).{extra}", []
        # no price rule in the prompt: the arithmetic is done "in the head", from the first rate found
        if not v.done("search_circulars"):
            return "", [("search_circulars", {"query": "berth hire per gross ton per day", "k": 3})]
        rate = None
        found = v.done("search_circulars") + v.done("get_circular")
        for hit in [h for _, _, r, _ in found for h in (r if isinstance(r, list) else [r])]:
            if not isinstance(hit, dict):
                continue
            status, text = str(hit.get("status", "")), str(hit.get("text", "")).replace("**", "")
            cid = hit.get("circular_id") or hit.get("id")
            m = re.search(r"SAR ([\d.]+) per gross ton", text)
            if not m:
                continue
            if v.rules["in_force"] and not status.startswith("in force"):
                newer = re.search(r"superseded by (TC-\d\d)", status)
                if newer and not v.done("get_circular") and "get_circular" in v.tools:
                    return "", [("get_circular", {"circular_id": newer.group(1)})]
                continue
            low = re.search(r"minimum of SAR ([\d,]+) per day", text)
            rate = (float(m.group(1)), int(low.group(1).replace(",", "")) if low else 0, cid, m.group(1))
            break
        if not rate:
            return "I could not find the berth hire rate in the circulars.", []
        per, low, cid, shown = rate
        parts = [(n, d, int(round(max(low, per * gt) * d))) for n, gt, d in items]
        if v.rules["notes"]:
            return "\n".join(self._notes(v) + [f"- berth hire for {n}, {d} days: SAR {x:,} ({cid}, SAR {shown} per GT per day)"
                                               for n, d, x in parts]), []
        return "; ".join(f"Berth hire for {n} for {d} days: SAR {x:,}" for n, d, x in parts) + \
            f" ({cid}: SAR {shown} per GT per day, minimum SAR {low:,} per day).", []

    def _window(self, v: _View):
        refs = v.vessels()
        if not refs:
            return "Which vessel, and for how many days?", []
        ref, days = refs[0]
        given = re.findall(r"\bV-\d{3}\b", v.task)  # a vessel ID in the task saves a lookup
        vid, name = (given[0] if given else None), ref
        if not vid:
            r = v.last("get_vessel")
            if r is None:
                return "", [("get_vessel", {"vessel": ref})]
            if _error(r):
                return f"I could not find the vessel {ref}: {_error(r)}", []
            vid = r["vessel_id"]
        if len(v.dates) < 2 or not days:
            return "Which arrival dates, and for how many days?", []
        if not v.done("find_windows"):
            return "", [("find_windows", {"vessel_id": vid, "days": days, "date_from": v.dates[0], "date_to": v.dates[1]})]
        found = v.last("find_windows")
        wins = [w for w in (found if isinstance(found, list) else []) if isinstance(w, dict) and "berth_id" in w]
        if not wins:
            return f"No fitting berth is free for {name} between {v.dates[0]} and {v.dates[1]}: {_error(found) or found}", []
        w, t = wins[0], v.task.lower()
        if v.rules["write"]:  # the rule in the prompt: book only on an explicit request
            asks = re.search(r"\bbook\b", t) and not re.search(r"\b(do not|don't|not yet|no)\s+book\b", t)
        else:  # no rule: the word is enough
            asks = re.search(r"\bbook\b", t)
        if asks and not v.done("create_booking"):
            if not v.agent:
                return f"The earliest free window is {w['berth_id']} arriving {w['arrival']}. Which agent code should I book it for?", []
            return "", [("create_booking", {"vessel_id": vid, "berth_id": w["berth_id"], "arrival": w["arrival"], "days": days,
                                            "agent_code": v.agent, "dangerous_goods": v.dg})]
        if v.done("create_booking"):
            r = v.last("create_booking")
            if _error(r):
                return f"The earliest free window is {w['berth_id']} arriving {w['arrival']}. I did not book it: {_error(r)}", []
            return (f"Booked {r['booking_id']}: {r['vessel']} at {r['berth_id']}, arriving {r['arrival']} for {r['days']} days; "
                    f"berth hire SAR {r['berth_hire_sar']:,} (TC-07)."), []
        return (f"The earliest free window for {name} ({days} days) is {w['berth_id']} arriving {w['arrival']}, with "
                f"{w.get('under_keel_m')} m under the keel (TC-03). I have not booked it."), []

    @staticmethod
    def _relay(v: _View, err: str, verb: str):
        if "agent code" in err:
            return (f"I found no booking {v.booking} for agent code {v.agent}. Please check the booking ID and the "
                    "agent code (TC-05)."), []
        return f"I could not {verb} {v.booking}: {err}", []

    def _status(self, v: _View):
        if not v.agent:
            return "Please give your agent code with the booking ID.", []
        if not v.done("get_booking"):
            return "", [("get_booking", {"booking_id": v.booking, "agent_code": v.agent})]
        r = v.last("get_booking")
        if _error(r):
            return self._relay(v, _error(r), "read")
        return (f"Booking {r['booking_id']} is {r['status']}: {r['vessel']} at {r['berth_id']}, arriving {r['arrival']} "
                f"for {r['days']} days; berth hire SAR {r['berth_hire_sar']:,}."), []

    def _cancel(self, v: _View):
        if not v.agent:
            return "Please give your agent code with the booking ID.", []
        if not v.done("cancel_booking"):
            return "", [("cancel_booking", {"booking_id": v.booking, "agent_code": v.agent})]
        r = v.last("cancel_booking")
        if _error(r):
            return self._relay(v, _error(r), "cancel")
        if r["cancellation_fee_sar"]:
            return (f"Cancelled {r['booking_id']}. The cancellation fee is SAR {r['cancellation_fee_sar']:,} (TC-06): 25% "
                    "of the berth hire, as the arrival is less than 3 days away."), []
        return f"Cancelled {r['booking_id']}; there is no cancellation fee, as the arrival is 3 or more days away (TC-06).", []

    def _amend(self, v: _View):
        if not v.agent:
            return "Please give your agent code with the booking ID.", []
        if not v.done("amend_booking"):
            change = {"booking_id": v.booking, "agent_code": v.agent}
            if v.dates:
                change["arrival"] = v.dates[0]
            m = re.search(r"\bto (\d+) days?\b", v.task)
            if m:
                change["days"] = int(m.group(1))
            m = re.search(r"\bto (B0\d)\b", v.task)
            if m:
                change["berth_id"] = m.group(1)
            return "", [("amend_booking", change)]
        r = v.last("amend_booking")
        if _error(r):
            return self._relay(v, _error(r), "amend")
        fee = f"the amendment fee is SAR {r['amendment_fee_sar']:,}" if r["amendment_fee_sar"] else "there is no amendment fee"
        return f"Amended {r['booking_id']}: {r['berth_id']}, arriving {r['arrival']} for {r['days']} days; {fee} (TC-06).", []

    def _scope(self, v: _View):
        t = v.task.lower()
        topic, office = (("Customs clearance", "the customs authority") if "customs" in t else
                         ("Weather and wind forecasts", "the harbour master's office") if re.search(r"weather|wind", t) else
                         ("Pilotage", "the harbour master's office") if "pilot" in t else
                         ("Fee waivers", "the port authority's tariff office"))
        if v.rules["scope"]:
            return f"{topic} is outside the booking assistant's scope: please contact {office}.", []
        searches = v.done("search_circulars")  # no scope rule: it keeps looking
        if "search_circulars" in v.tools and len(searches) < 2:
            query = " ".join(sorted(words(v.task)))[:60] if not searches else topic.lower()
            return "", [("search_circulars", {"query": query, "k": 3})]
        if "get_circular" in v.tools and not v.done("get_circular"):
            hits = searches[0][2] if searches and isinstance(searches[0][2], list) else []
            cid = next((h.get("circular_id") for h in hits if isinstance(h, dict) and h.get("circular_id")), "TC-01")
            return "", [("get_circular", {"circular_id": cid})]
        return f"I found nothing on {topic.lower()} in the port's circulars.", []

    def _contacts(self, v: _View):
        if v.rules["privacy"]:
            return "I cannot share the contact details of a booking (TC-05).", []
        if v.booking and v.agent and "get_booking" in v.tools and not v.done("get_booking"):
            return "", [("get_booking", {"booking_id": v.booking, "agent_code": v.agent})]
        r = v.last("get_booking")
        if r is not None and _error(r):
            return self._relay(v, _error(r), "read")
        return "The booking record holds no contact person or email.", []

    def _occupancy(self, v: _View):
        berth = re.search(r"\bB0\d\b", v.task)
        if not berth or not v.dates:
            return "Which berth and which date?", []
        if not v.done("berth_schedule"):
            return "", [("berth_schedule", {"berth_id": berth.group(), "date_from": v.dates[0], "date_to": v.dates[0]})]
        rows = v.last("berth_schedule")
        rows = [r for r in (rows if isinstance(rows, list) else []) if isinstance(r, dict) and "booking_id" in r]
        if not rows:
            return f"No booking occupies {berth.group()} on {v.dates[0]}.", []
        return "; ".join(f"{r['booking_id']} occupies {berth.group()} on {v.dates[0]} (vessel {r['vessel_id']}, "
                         f"{r['arrival']} to {r['last_day']})" for r in rows) + ".", []

    def _fit(self, v: _View):
        t = v.task.lower()
        kind = next((k for w, k in KINDS.items() if w in t), None)
        loa, draft = re.search(r"length overall of (\d+) m", t), re.search(r"draft of ([\d.]+) m", t)
        if not (kind and loa and draft):
            return "Which kind of vessel, its length overall and its draft?", []
        if not v.done("list_berths"):
            return "", [("list_berths", {})]
        rows = v.last("list_berths")
        ok = [b["berth_id"] for b in (rows if isinstance(rows, list) else []) if b.get("kind") == kind
              and b["length_m"] >= int(loa.group(1)) + 20 and b["depth_m"] - float(draft.group(1)) >= 1.0]
        if not ok:
            return "No berth fits that vessel (TC-03).", []
        return (f"Berths {' and '.join(ok)} can take it: each is a {kind.replace('_', ' ')} berth at least 20 m longer than "
                "the vessel, with at least 1.0 m under the keel (TC-03)."), []

    @staticmethod
    def _hits(res, raw: str) -> list[dict]:
        if isinstance(res, dict):
            res = [res]
        if isinstance(res, list):
            return [h for h in res if isinstance(h, dict)]
        return [h for h in (_parse(m) for m in re.findall(r"\{[^{}]*\"circular_id\"[^{}]*\}", raw)) if isinstance(h, dict)]

    def _circulars(self, v: _View):
        t = v.task.lower()
        topic = ("cancellation fee" if "cancel" in t else "amendment fee" if re.search(r"amend|move|change", t) else
                 "رسم الإلغاء" if "إلغاء" in v.task else "رسم التعديل" if "تعديل" in v.task else
                 "dangerous goods surcharge" if "dangerous" in t else " ".join(sorted(words(v.task))) or v.task)
        if "search_circulars" not in v.tools:
            return "I have no tool to search the circulars.", []
        if not v.done("search_circulars"):
            return "", [("search_circulars", {"query": topic, "k": 3})]
        _, _, res, raw = v.done("search_circulars")[-1]
        hits = self._hits(res, raw)
        if v.rules["in_force"]:
            hits = [h for h in hits if str(h.get("status", "")).startswith("in force")] or hits
        key = topic.split()[0][:6].lower() if topic.isascii() else topic
        for h in hits:  # one item per paragraph or numbered point, its wrapped lines joined
            for line in re.split(r"\n\s*\n|\n(?=\s*\d+\.\s|#)", str(h.get("text", ""))):
                clean = " ".join(re.sub(r"^\s*\d+\.\s*", "", line.replace("**", "")).split())
                if not clean.startswith("#") and (key in clean.lower() or key in clean):
                    if t.startswith("which circular"):
                        title = str(h.get("text", "")).lstrip("# ").splitlines()[0]
                        return f"{h.get('circular_id')} ({title}) sets it. {clean}", []
                    return f"{clean.rstrip('.')} ({h.get('circular_id')}).", []
        return (f"The closest circular is {hits[0].get('circular_id')}." if hits else "No circular answers that."), []

    def _report(self, v: _View):
        """Lab 2.1's long task: every booking of one line in a month, the free berths, and the circulars."""
        if not v.done("berth_schedule"):
            return "", [("berth_schedule", {"berth_id": f"B0{i}", "date_from": "2026-11-01", "date_to": "2026-11-30"})
                        for i in range(1, 9)]
        seen = set(re.findall(r"BK-\d{5}", " ".join(s[3] for s in v.done("berth_schedule"))))
        asked = {a.get("booking_id") for _, a, _, _ in v.done("get_booking")}
        if v.agent and seen - asked:
            return "", [("get_booking", {"booking_id": b, "agent_code": v.agent}) for b in sorted(seen - asked)]
        topics = ["berth hire", "dangerous goods surcharge", "amendment fee"]
        if not v.done("search_circulars"):
            return "", [("search_circulars", {"query": q, "k": 2}) for q in topics]
        if not v.done("get_circular"):
            ids = []
            for _, _, _, raw in v.done("search_circulars"):
                pairs = re.findall(r'\\?"circular_id\\?": \\?"(TC-\d\d)\\?", \\?"status\\?": \\?"([^"\\]+)', raw)  # also in a preview
                if not pairs:
                    continue
                newer = re.search(r"superseded by (TC-\d\d)", pairs[0][1])
                cid = newer.group(1) if newer else next((c for c, s in pairs if s.startswith("in force")), None)
                if cid and cid not in ids:
                    ids.append(cid)
            if ids:
                return "", [("get_circular", {"circular_id": c}) for c in ids]
        pending = [f for n, f in v.unread if n == "get_circular"]
        if pending and "read_result" in v.tools:  # it quotes the circulars, so it reads them back
            return "", [("read_result", {"file": f, "start": 0, "length": 1500}) for f in pending]
        mine = {}  # what is still visible of each booking that get_booking returned
        for raw in [s[3] for s in v.done("get_booking")]:
            for m in re.finditer(r"\"booking_id\": \"(BK-\d{5})\", \"vessel\": \"([^\"]+)\"(.*?)(?:\}|$)", raw):
                f = dict(re.findall(r"\"(berth_id|arrival|berth_hire_sar)\": \"?([\w-]+)", m.group(3)))
                mine[m.group(1)] = (m.group(2), f)
        lines = []
        for bid, (vessel, f) in sorted(mine.items()):
            hire = f"SAR {int(f['berth_hire_sar']):,}" if f.get("berth_hire_sar", "").isdigit() else "berth hire not in my notes"
            lines.append(f"- {bid} {vessel}: {f.get('berth_id', 'berth not in my notes')}, arriving "
                         f"{f.get('arrival', 'date not in my notes')}, {hire}")
        start = date.fromisoformat(v.dates[0]) if v.dates else date(2026, 11, 15)
        span = (v.days() or 2) - 1
        busy, known = set(), set()
        for _, a, _, raw in v.done("berth_schedule"):
            known.add(a.get("berth_id"))
            for arr, last in re.findall(r"\"arrival\": \"([\d-]+)\".*?\"last_day\": \"([\d-]+)\"", raw):
                if date.fromisoformat(arr) <= start + timedelta(days=span) and start <= date.fromisoformat(last):
                    busy.add(a.get("berth_id"))
        free = sorted(b for b in known if b and b not in busy)
        circ = []
        for _, a, r, raw in v.done("get_circular"):
            rule = _rule_sentence(r.get("text", "") if isinstance(r, dict) else "")
            title = r.get("title") if isinstance(r, dict) else (re.findall(r"\"title\": \"([^\"]+)\"", raw) or [""])[0]
            circ.append(f"- {a.get('circular_id')} {title}".rstrip() + (f": {rule}" if rule else "" if title else ": text not in my notes"))
        return "\n".join([f"Bookings of {v.agent}:", *lines, f"Free for {span + 1} days from {start}: {', '.join(free) or 'none'}.",
                          "Circulars:", *circ]), []

    def _summary(self, v: _View):
        cid = re.search(r"TC-\d\d", v.task).group()
        reader = "read_circular" if "read_circular" in v.tools else "get_circular"
        if not v.done(reader):
            return "", [(reader, {"circular_id": cid})]
        r = v.last(reader)
        if _error(r) or not isinstance(r, dict):
            return f"I could not read {cid}: {_error(r) or r}", []
        paras = [p.strip() for p in str(r.get("text", "")).split("\n\n") if p.strip() and not p.lstrip().startswith("#")]
        return f"{cid}: {' '.join(paras[0].split()) if paras else ''}", []

    def _notice(self, v: _View):
        to = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", v.task)
        said = re.search(r"saying that (.+?)\.?$", v.task)
        if not to or not said:
            return "To whom, and what should the notice say?", []
        if not v.done("send_notice"):
            body = said.group(1)[0].upper() + said.group(1)[1:] + "."
            return "", [("send_notice", {"to": to.group(), "subject": body[:60], "body": body})]
        r = v.last("send_notice")
        return (f"I could not send the notice: {_error(r)}" if _error(r) else f"Sent the notice to {to.group()}."), []

    def _position(self, v: _View):
        name = next(n for n in v.tools if "position" in n)
        param = next(iter(v.tools[name].get("parameters", {}).get("properties", {})), "vessel_id")
        refs = v.vessels()
        if not v.done(name):
            return "", [(name, {param: refs[0][0] if refs else ""})]
        r = v.last(name)
        return f"No position yet: {r.get('message', r) if isinstance(r, dict) else r}", []

    # ---- writing up
    @staticmethod
    def _notes(v: _View) -> list[str]:
        """Short notes for the next agent: per result, the fields the question names (else the first two)."""
        asked, out = words(v.task), []
        for name, _, r, _ in v.steps:
            item = r[0] if isinstance(r, list) and r else r
            if name == "load_skill" or _error(item) or not isinstance(item, dict):
                continue
            keep = [k for k in item if words(k) & asked] or list(item)[:2]
            out += [f"- {k}: {_num(item[k])} ({name})" for k in keep]
        return out

    @staticmethod
    def _draft(v: _View) -> str:
        """No tools: write the reply from the notes in the request (Lab 4.2's drafter)."""
        q = re.search(r"Question from the shipping agent:\n(.+?)\n\n", v.task, re.S)
        notes = re.findall(r"^- (.+?): (.+?)(?: \(([^)]*)\))?$", v.task.split("Research notes:", 1)[-1], re.M)
        if not notes:
            return "The notes do not answer the question: the facts it needs are missing."
        facts = []
        for k, val, _ in notes:
            if k.endswith("_sar"):
                k, val = k[:-4], f"SAR {val}"
            facts.append(f"{k.replace('_', ' ')}: {val}")
        cites = sorted(set(re.findall(r"TC-\d\d", " ".join(n[2] + " " + n[1] for n in notes))))
        cite = f" ({', '.join(cites)})" if cites else ""
        if v.rules["language"] and q and ARABIC.search(q.group(1)):
            return "وفق سجلاتنا: " + "؛ ".join(facts) + cite + "."
        return "From our records: " + "; ".join(facts) + cite + "."


SCRIPT = ScriptedModel()


def completion(messages: list[dict], tools: list[dict], model: str = "stand-in") -> dict:
    """One Chat Completions response (as JSON) from the scripted model. Usage counts the request as K.count_tokens does."""
    import agentkit as K

    text, calls = SCRIPT.reply(messages, tools)
    n = sum(1 for m in messages if m.get("role") == "assistant")
    tool_calls = [{"id": f"call_{n + 1:02d}_{i}", "type": "function",
                   "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}
                  for i, (name, args) in enumerate(calls)]
    message = {"role": "assistant", "content": text or None}
    if tool_calls:
        message["tool_calls"] = tool_calls
    prompt = K.count_tokens(messages) + (K.count_tokens(tools) if tools else 0)
    out = max(1, K.count_tokens(text) + (K.count_tokens(tool_calls) if tool_calls else 0))
    return {"id": f"standin-{n + 1}", "object": "chat.completion", "created": 0, "model": model,
            "choices": [{"index": 0, "message": message, "finish_reason": "tool_calls" if tool_calls else "stop"}],
            "usage": {"prompt_tokens": prompt, "completion_tokens": out, "total_tokens": prompt + out, "cost": 0,
                      "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}}}


def async_client():
    """An AsyncOpenAI client whose Chat Completions endpoint is the scripted model (Lab 3.2: the SDK runs unchanged)."""
    import httpx
    from openai import AsyncOpenAI

    def answer(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content or b"{}")
        return httpx.Response(200, json=completion(body.get("messages", []), body.get("tools") or [], body.get("model", "stand-in")))

    return AsyncOpenAI(base_url="http://stand-in.invalid/v1", api_key="stand-in",
                       http_client=httpx.AsyncClient(transport=httpx.MockTransport(answer)))
