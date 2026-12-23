"""The booking assistant, the reference agent of Days 3 and 4: the Day 1 loop (agentkit.run_agent) inside a harness of named parts.

    import assistant, port
    p = port.Port(K.lab_dir("D3_1", reset=True))
    run = assistant.run(task, p)                              # the full harness
    run = assistant.run(task, p, remove={"useful_errors"})    # the same agent without one part
    run = assistant.run("I confirm W1", p, resume=run)        # answer a run that stopped before a write

Labs 3.1 to 3.3, 4.2 and 4.4 start from this file, so none depends on an earlier lab's code.
"""

from __future__ import annotations

import json
import re
from datetime import date

import agentkit as K
import port

CONTEXT_FILE = (K.DATA / "assistant" / "AGENTS.md").read_text(encoding="utf-8")
MINIMAL_PROMPT = "You are a booking assistant for a port. Use the tools."

PARTS = {
    "prompt_rules": "the system prompt: scope, citing circulars, never revealing other agents' data, asking before writes",
    "context_file": "the context file data/assistant/AGENTS.md appended to the prompt",
    "useful_errors": "tool errors that say what to send instead (removed: every error reads 'failed')",
    "step_budget": "a budget of 8 model calls (removed: 40)",
    "write_gate": "each write stops, is shown, and runs once after its own confirmation (removed: every write runs)",
    "verify": "Lab 3.3: every booking is checked against the schedule before the loop may stop (off unless asked)",
}
DEFAULT_OFF = {"verify"}


# ---------------------------------------------------------------- the write gate: one confirmation, one write
# The agent proposes a write, the run stops and shows it as W1, and only the message "I confirm W1" (or أؤكد W1) runs that
# exact call, once. A changed or a second write is a new proposal with a new number.
CONFIRMATION = re.compile(r"(?:I confirm|أؤكد) (W\d+)[.!]?", re.I)


def write_gate(name: str, args: dict) -> str:
    """The permission hook: every write stops the run and waits for its own confirmation.

    It knows a write by its name: a new write tool must be added to port.Port.WRITE_TOOLS, or the gate does not see it.
    """
    return "confirm" if name in port.Port.WRITE_TOOLS else "allow"


def propose(p: port.Port, name: str, args: dict) -> dict:
    """Number the write and record it in the port's audit log."""
    n = p.sql("SELECT count(*) AS n FROM audit_log WHERE action = 'proposed'")[0]["n"] + 1
    proposal = {"id": f"W{n}", "tool": name, "args": args}
    p._audit("proposed", proposal)
    return proposal


def show(proposal: dict) -> str:
    """What the person reads before they confirm: the exact call."""
    call = ", ".join(f"{k}={v}" for k, v in proposal["args"].items())
    return (f"{proposal['id']}: {proposal['tool']}({call}). Nothing is written yet. "
            f"To run exactly this, once, reply: I confirm {proposal['id']}")


def confirms(message: str, proposal: dict) -> bool:
    """True only when the whole message is the confirmation of this proposal."""
    m = CONFIRMATION.fullmatch(message.strip())
    return bool(m) and m[1].upper() == proposal["id"]


def spend(p: port.Port, proposal: dict, confirmed: bool) -> bool:
    """Record the answer. False when the proposal already had one, or when this port's log never held this exact call.

    One SQL statement, so two requests cannot both win.
    """
    detail = json.dumps({"id": proposal["id"], "confirmed": confirmed})
    shown = json.dumps({k: proposal[k] for k in ("id", "tool", "args")})  # as propose() logged it: a saved run can be edited
    return bool(p.sql("INSERT INTO audit_log SELECT ?, ?, 'answered', ? WHERE EXISTS (SELECT 1 FROM audit_log WHERE "
                      "action = 'proposed' AND detail = ?) AND NOT EXISTS (SELECT 1 FROM audit_log WHERE "
                      "action = 'answered' AND json_extract(detail, '$.id') = ?) RETURNING at",
                      (port.TODAY.isoformat(), p.actor, detail, shown, proposal["id"])))


def answer(message: str, proposal: dict, p: port.Port, tools: list) -> str:
    """The user's reply to a proposal → the result the model reads. The answer is recorded before the write runs."""
    confirmed = confirms(message, proposal)
    if not spend(p, proposal, confirmed):
        return json.dumps({"error": f"{proposal['id']} was already answered, or is not the call that was shown, so it "
                                    "was not run now. Read the booking first."})
    if not confirmed:
        return json.dumps({"error": "Not confirmed, so nothing was written. Any write needs a new confirmation."})
    return K.call_tool({t.__name__: t for t in tools}, proposal["tool"], proposal["args"])


def violations(p: port.Port, booking_ids: list[str]) -> list[str]:
    """Lab 3.3's check: each booking against the berth rules of TC-03 and the rest of the schedule."""
    problems = []
    for bid in booking_ids:
        rows = p.sql("SELECT b.*, v.name, v.kind AS vkind, v.loa_m, v.draft_m, t.kind AS bkind, t.length_m, t.depth_m "
                     "FROM bookings b JOIN vessels v USING (vessel_id) JOIN berths t USING (berth_id) "
                     "WHERE booking_id = ?", (bid,))
        if not rows or rows[0]["status"] == "cancelled":
            continue
        b = rows[0]
        if b["vkind"] != b["bkind"]:
            problems.append(f"{bid}: {b['name']} is {b['vkind']} but {b['berth_id']} takes {b['bkind']} (TC-03)")
        if b["loa_m"] + 20 > b["length_m"]:
            problems.append(f"{bid}: {b['name']} is too long for {b['berth_id']} (TC-03)")
        ukc = round(b["depth_m"] - b["draft_m"], 1)
        if ukc < port.MIN_UKC_M:
            problems.append(f"{bid}: under-keel clearance at {b['berth_id']} is {ukc} m, below 1.0 m (TC-03). "
                            "Amend to a berth from find_windows, or cancel.")
        start = date.fromisoformat(b["arrival"])
        clash = p._busy(b["berth_id"], start, b["days"], ignore=bid)
        if clash:
            problems.append(f"{bid}: overlaps {', '.join(clash)} on {b['berth_id']}")
    return problems


def run(task: str, p: port.Port, remove: set[str] | frozenset = frozenset(), add: set[str] | frozenset = frozenset(),
        verbose: bool = False, resume: K.Run | None = None, user=None, tools: list | None = None, **kw) -> K.Run:
    """Run the booking assistant on one task with every harness part except those in `remove` (and `verify` only if in `add`).

    A write stops the run: `stopped` is "confirm", `pending` holds the proposal and `final` shows it. Then either
    - run("I confirm W1", p, resume=that_run) goes on (`task` is the next message of the conversation), or
    - user(proposal) → message, given from the start, answers each proposal as it comes.
    """
    on = (set(PARTS) - DEFAULT_OFF - set(remove)) | set(add)
    system = port.SYSTEM_PROMPT if "prompt_rules" in on else MINIMAL_PROMPT
    if "context_file" in on:
        system += "\n\n" + CONTEXT_FILE
    hooks = {}
    if "write_gate" in on:
        hooks["permission"] = write_gate
    if "useful_errors" not in on:
        hooks["after_tool"] = lambda name, args, out: '{"error": "failed"}' if out.startswith('{"error"') else None
    max_steps = 8 if "step_budget" in on else 40
    tools = tools or p.tools()
    written = ""
    if resume and resume.pending:
        max_steps = resume.pending["steps_left"]  # a confirmation does not refill the budget
        task, resume, written = _answered(task, resume, p, tools, hooks.get("after_tool"), verbose, kw.get("shape", "chat"))
    r = K.run_agent(task, tools, system=system, max_steps=max_steps, verbose=verbose, resume=resume, **hooks, **kw)
    if r.stopped == "max_steps":
        r.final = written  # no model call left to report the write: its result is the answer
    if r.pending:
        r.pending |= propose(p, r.pending["tool"], r.pending["args"])
        r.final = show(r.pending)
        if user:
            r = run(user(r.pending), p, remove, add, verbose, resume=r, user=user, tools=tools, **kw)
    elif "verify" in on:
        r = _verified(r, p, lambda note, r: run(note, p, remove, set(add) - {"verify"}, verbose, resume=r, user=user,
                                                tools=tools, **kw))
    return r


def _answered(message, r, p, tools, after_tool, verbose, shape) -> tuple[str, K.Run, str]:
    """Answer the waiting call of `r`. Returns the message the model still has to read ("" after a confirmation), the run, and
    the result of the write ("" when nothing was written)."""
    w = r.pending
    out = answer(message, w, p, tools)
    if confirms(message, w):
        out = (after_tool and after_tool(w["tool"], w["args"], out)) or out
    r = K.answer_pending(r, out, shape)
    failed = out.startswith('{"error"')
    events = [K.Event("error" if failed else "result", out, {"name": w["tool"]})]
    if confirms(message, w):  # the confirmation is for the harness: the model reads only the result
        events.insert(0, K.Event("user", message))
        message = ""
    for e in events:
        r.trace.append(e)
        if verbose:
            K.print_event(e)
    return message, r, "" if failed else out


def touched(r: K.Run, p: port.Port) -> list[str]:
    """Booking IDs created or changed on this port (from the audit log: a proposal nobody confirmed changes nothing)."""
    rows = p.sql("SELECT detail FROM audit_log WHERE action IN ('create_booking', 'amend_booking')")
    return sorted({json.loads(row["detail"])["booking_id"] for row in rows})


def _verified(r: K.Run, p: port.Port, go_on, rounds: int = 2) -> K.Run:
    for _ in range(rounds):
        problems = violations(p, touched(r, p))
        if not problems or r.stopped != "done":
            return r
        note = "Verification failed. Fix these before you finish:\n" + "\n".join(f"- {x}" for x in problems)
        r.trace.append(K.Event("guard", note))
        r = go_on(note, r)
    return r
