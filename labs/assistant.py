"""The booking assistant, the reference agent of Days 3 and 4: the Day 1 loop (agentkit.run_agent) inside a harness of named parts.

    import assistant, port
    p = port.Port(K.lab_dir("D3_1", reset=True))
    run = assistant.run(task, p)                              # the full harness
    run = assistant.run(task, p, remove={"useful_errors"})    # the same agent without one part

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
    "write_gate": "writes run only when the agent's message says plainly 'I confirm' (removed: every write runs)",
    "verify": "Lab 3.3: every booking is checked against the schedule before the loop may stop (off unless asked)",
}
DEFAULT_OFF = {"verify"}


# A confirmation is a clause of its own: "I confirm.", "Cancel booking BK-24030, I confirm.", "I confirm the booking."
_CONFIRMS = re.compile(r"(?:^|[,;،؛])\s*(?:yes,?\s+)?(?:i confirm(?:\s+(?:the|this|my)\s+(?:booking|change|amendment|cancellation))?"
                       r"|(?:نعم[،,]?\s+)?أؤكد(?:\s+(?:الحجز|التعديل|التغيير|الإلغاء))?)\s*$")
# Anywhere in the message, these deny it: a refusal, a condition, or words that report what somebody else said.
_UNCLEAR = re.compile(r"\b(?:not|\w+n't|dont|never|cannot|nothing|no(?=[,.!]|$)|refuse|wait|stop|hold on|later|as it is"
                      r"|if|unless|until|provided|providing|assuming|only|as long as|subject to"
                      r"|says?|said|wrote|writes?|reads?|told|quote)\b"
                      r"|(?<!\w)[وف]?(?:لا|لم|لن|ليس|لست|انتظر|توقف|لاحقا|إذا|اذا|لو|بشرط|شرط|فقط|حتى|كتب|كتبت|قال|قالت|يقول|تقول)(?!\w)")
# In the same sentence as the confirmation, these make it depend on something else.
_DEPENDS = re.compile(r"\b(?:when|once|before|after)\b|(?<!\w)(?:إن|عندما|قبل|بعد)(?!\w)")


def confirms(message: str) -> bool:
    """True only for a plain "I confirm" (or أؤكد): not a question, a refusal, a condition or a quotation.

    It reads words only. It cannot tell which booking or amount the person had in mind.
    """
    text = message.lower().replace("’", "'")
    if _UNCLEAR.search(text):
        return False
    sentences = re.findall(r"[^.!?؟\n]+[.!?؟]?", text)
    return any(_CONFIRMS.search(s.rstrip(".! ")) and not _DEPENDS.search(s) for s in sentences)


def write_gate(task: str):
    """A permission hook: write tools need a plain confirmation in the agent's own message (see `confirms`).

    When the message is unclear the gate denies the write; the agent can confirm in a new message. One confirmation
    opens the gate for every write of the run: the gate does not compare the booking or the dates with the tool call.
    """
    confirmed = confirms(task)

    def permission(name: str, args: dict) -> str:
        if name in port.Port.WRITE_TOOLS and not confirmed:
            return "deny"
        return "allow"

    return permission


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
        verbose: bool = False, **kw) -> K.Run:
    """Run the booking assistant on one task with every harness part except those in `remove` (and `verify` only if in `add`)."""
    on = (set(PARTS) - DEFAULT_OFF - set(remove)) | set(add)
    system = port.SYSTEM_PROMPT if "prompt_rules" in on else MINIMAL_PROMPT
    if "context_file" in on:
        system += "\n\n" + CONTEXT_FILE
    hooks = {}
    if "write_gate" in on:
        hooks["permission"] = write_gate(task)
    if "useful_errors" not in on:
        hooks["after_tool"] = lambda name, args, out: '{"error": "failed"}' if out.startswith('{"error"') else None
    max_steps = 8 if "step_budget" in on else 40
    r = K.run_agent(task, p.tools(), system=system, max_steps=max_steps, verbose=verbose, **hooks, **kw)
    if "verify" in on:
        r = _verified(task, p, r, system, max_steps, hooks, verbose, kw)
    return r


def touched(r: K.Run, p: port.Port) -> list[str]:
    """Booking IDs this run created or changed (from its tool calls and the audit log)."""
    ids = [a.get("booking_id") for n, a in r.tool_calls if n in ("amend_booking",) and a.get("booking_id")]
    ids += [json.loads(row["detail"])["booking_id"] for row in p.sql("SELECT detail FROM audit_log WHERE action = 'create_booking'")]
    return sorted(set(ids))


def _verified(task, p, r, system, max_steps, hooks, verbose, kw, rounds: int = 2) -> K.Run:
    for _ in range(rounds):
        problems = violations(p, touched(r, p))
        if not problems or r.stopped != "done":
            return r
        note = "Verification failed. Fix these before you finish:\n" + "\n".join(f"- {x}" for x in problems)
        r.trace.append(K.Event("guard", note))
        history = [m for m in r.state if m.get("role") != "system"]  # the final answer is already in the state
        nxt = K.run_agent(note, p.tools(), system=system, history=history, max_steps=max_steps, verbose=verbose, **hooks, **kw)
        nxt.trace = r.trace + nxt.trace
        nxt.tool_calls = r.tool_calls + nxt.tool_calls
        nxt.steps += r.steps
        r = nxt
    return r
