"""One capability, five ways to give it to an agent (Lab 4.2): tool, skill, MCP server, subagent, code.

The capability is "quote berth hire". Every way has the same two port functions (get_vessel, compute_dues) and the same
written instructions (the body of the tariff-quote skill); only the place where they live changes.

What is real and what is not:
- MEASURED: the size in characters of every request and reply, the number of model calls, and the time the tools, the
  MCP server and the script's process take on this machine.
- ESTIMATED: tokens, from those sizes.
- FIXED: the model's moves (`FixedMoves`). They show what each way costs when it goes right, not how often a model
  gets it right. Each way asks for all vessels in one turn.
- ASSUMED: the seconds one model call takes. You set them (`seconds_per_call`).

Tokens are counted in one way here, on every machine: characters / 3.5. They count what is sent and what comes back,
added over all model calls. A provider's prompt caching would lower the price of repeated input; it is not counted.
"""

from __future__ import annotations

import inspect
import json
import os
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable

import agentkit as K
import port

WAYS = ("tool", "skill", "MCP server", "subagent", "code")
BASE = "You are the booking assistant of a port authority. Answer from the tools only."
_, _head, _body = (K.DATA / "assistant" / "skills" / "tariff-quote" / "SKILL.md").read_text(encoding="utf-8").split("---", 2)
SKILL_LINE = "- tariff-quote: " + _head.split("description: ", 1)[1].strip()
INSTRUCTIONS = _body.strip()  # the same text in every way


@dataclass(frozen=True)
class Task:
    question: str
    vessels: tuple[str, ...]
    days: int
    dangerous_goods: bool
    total_sar: int  # checked by hand from TC-07 and TC-04


ONE = Task("What is the berth hire for L2 Tide for 3 days? It carries fuel, dangerous goods.", ("L2 Tide",), 3, True, 12_960)
SIX = Task("What is the berth hire for 3 days for each of L1 Sky, L1 Horizon, L1 Dune, L1 Pearl, L1 Coral and "
           "L1 Falcon, and in total? They carry only furniture.",
           ("L1 Sky", "L1 Horizon", "L1 Dune", "L1 Pearl", "L1 Coral", "L1 Falcon"), 3, False, 78_150)


def tokens(obj: Any) -> int:
    """Characters / 3.5 of a string, or of an object as it would be sent."""
    return round(len(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)) / 3.5)


@dataclass
class Meter:
    calls: int = 0
    tokens: int = 0  # input and output, all model calls
    main_context: int = 0  # the largest conversation the main agent sent
    tool_ms: float = 0.0

    def timed(self, fn: Callable) -> Callable:
        """The same tool, with its running time added to tool_ms."""

        def run(**kw):
            t = time.perf_counter()
            try:
                return fn(**kw)
            finally:
                self.tool_ms += 1000 * (time.perf_counter() - t)

        run.__name__, run.__tool_schema__ = fn.__name__, K.tool_schema(fn)["function"]
        return run


@dataclass
class FixedMoves:
    """An adapter for K.run_agent that plays a list of moves and counts what a model would have been sent.

    A move takes the results of the last turn and returns the tool calls to make, or the final text.
    """

    moves: list[Callable[[list], Any]]
    meter: Meter
    main: bool = True
    turn: int = 0
    name: str = field(default="fixed moves", init=False)

    def start(self, system: str, task: str, history: list | None = None) -> list:
        return [{"role": "system", "content": system}, *(history or []), {"role": "user", "content": task}]

    def add_results(self, state: list, results: list) -> None:
        state.extend({"role": "tool", "tool_call_id": c.id, "content": out} for c, out in results)

    def step(self, state: list, tools: list, model: str, use_cache: bool | None = None, **kw) -> K.Turn:
        last = []
        for m in reversed(state):
            if m["role"] != "tool":
                break
            last.insert(0, m["content"])
        move = self.moves[self.turn](last)
        self.turn += 1
        text, asked = (move, []) if isinstance(move, str) else ("", move)
        calls = [K.Call(f"call_{self.turn}_{i}", name, json.dumps(args)) for i, (name, args) in enumerate(asked)]
        reply: dict = {"role": "assistant", "content": text or None}
        if calls:
            reply["tool_calls"] = [{"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}}
                                   for c in calls]
        self.meter.calls += 1
        self.meter.tokens += tokens([K.tool_schema(t) for t in tools]) + tokens(state) + tokens(reply)
        if self.main:
            self.meter.main_context = max(self.meter.main_context, tokens(state))
        state.append(reply)
        return K.Turn(text, calls)


# ---------------------------------------------------------------- the moves
def answer(task: Task, hires: list[int]) -> str:
    each = "; ".join(f"{v} SAR {h:,}" for v, h in zip(task.vessels, hires))
    return f"Berth hire for {task.days} days: {each}. Total SAR {sum(hires):,} (TC-07, TC-04)."


def quote_moves(task: Task) -> list[Callable]:
    """Look up every vessel, compute every hire, answer: three model calls."""
    return [
        lambda _: [("get_vessel", {"vessel": v}) for v in task.vessels],
        lambda r: [("compute_dues", {"gross_tonnage": json.loads(x)["gross_tonnage"], "days": task.days,
                                     "dangerous_goods": task.dangerous_goods}) for x in r],
        lambda r: answer(task, [json.loads(x)["berth_hire_sar"] for x in r]),
    ]


# ---------------------------------------------------------------- the skill
def load_skill(name: str) -> str:
    """Load the instructions of one skill from the index.

    Args:
        name: the skill's name, e.g. "tariff-quote".
    """
    return INSTRUCTIONS


# ---------------------------------------------------------------- code
def signatures(fns: list[Callable]) -> str:
    """What the model must be told about the functions its script may call: signature and full description."""
    out = []
    for fn in fns:
        doc = "\n".join("    " + line if line else "" for line in inspect.getdoc(fn).splitlines())
        head = str(inspect.signature(fn)).replace("'", "")
        out.append(f"def {fn.__name__}{head}:\n{doc}")
    return "\n\n".join(out)


def script_for(task: Task, body: str) -> str:
    """The script the model would send: the values of the question, then your lines."""
    return (f"vessels = {list(task.vessels)!r}\ndays = {task.days}\ndangerous_goods = {task.dangerous_goods}\n"
            + body.strip())


def run_script(code: str) -> str:
    """Run a script in a separate process with no keys in its environment, a copy of the port data and 20 seconds.

    This is NOT a sandbox: the process can still read and change files (a .env file with a key included) and use the
    network. Run only scripts you have read. A script that a model wrote needs real isolation first (Session 3 names the
    reasons).
    """
    folder = K.lab_dir("D4_2/code")
    before = (f"import sys, json; sys.path.insert(0, {str(K.LABS)!r}); import port; p = port.Port({str(folder)!r})\n"
              "get_vessel, compute_dues = p.get_vessel, p.compute_dues\n")
    env = {k: v for k, v in os.environ.items() if k.upper() in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "HOME", "LANG")}
    try:
        done = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", before + code], capture_output=True, text=True,
                              encoding="utf-8", timeout=20, env=env)
    except subprocess.TimeoutExpired:
        return json.dumps({"error": "the script ran for more than 20 seconds"})
    return done.stdout.strip() if done.returncode == 0 else json.dumps({"error": done.stderr.strip()[-400:]})


# ---------------------------------------------------------------- one run of one way
def quote(way: str, task: Task, *, desk: Callable | None = None, script: str = "", mcp: Any = None) -> tuple[str, Meter]:
    """Answer the task in one way. Returns the answer and what it cost."""
    m, p = Meter(), port.Port(K.lab_dir("D4_2/ways"))
    two = [m.timed(p.get_vessel), m.timed(p.compute_dues)]
    known = BASE + "\n\n" + INSTRUCTIONS
    if way == "tool":
        tools, system, moves = two, known, quote_moves(task)
    elif way == "skill":
        tools, system = [m.timed(load_skill), *two], BASE + "\n\nSkills you can load with load_skill:\n" + SKILL_LINE
        moves = [lambda _: [("load_skill", {"name": "tariff-quote"})], *quote_moves(task)]
    elif way == "MCP server":
        tools, system, moves = [m.timed(t) for t in mcp.agent_tools()], known, quote_moves(task)
    elif way == "subagent":
        def quote_desk(request: str) -> str:
            return desk(request, shape=FixedMoves(quote_moves(task), m, main=False))

        quote_desk.__doc__ = desk.__doc__
        tools, system = [m.timed(quote_desk)], BASE
        moves = [lambda _: [("quote_desk", {"request": task.question})], lambda r: r[0]]
    elif way == "code":
        def run_code(code: str) -> str:
            return run_script(code)

        run_code.__doc__ = ("Run a Python script and return what it prints. json is imported. The script may call:\n\n"
                            + signatures([p.get_vessel, p.compute_dues]))
        tools, system = [m.timed(run_code)], known
        moves = [lambda _: [("run_code", {"code": script_for(task, script)})],
                 lambda r: answer(task, json.loads(r[0]))]
    elif way == "one list tool":
        def quote_vessels(vessels: list[str], days: int, dangerous_goods: bool = False) -> list[int]:
            """Berth hire in SAR for each vessel of a list, in order, under the tariff in force (TC-07 with TC-04).

            Args:
                vessels: vessel IDs or exact names.
                days: days at berth, 1 to 14.
                dangerous_goods: true when the booking declares dangerous goods (20% surcharge).
            """
            return [p.compute_dues(p.get_vessel(v)["gross_tonnage"], days, dangerous_goods)["berth_hire_sar"] for v in vessels]

        tools, system = [m.timed(quote_vessels)], known
        moves = [lambda _: [("quote_vessels", {"vessels": list(task.vessels), "days": task.days,
                                               "dangerous_goods": task.dangerous_goods})],
                 lambda r: answer(task, json.loads(r[0]))]
    else:
        raise ValueError(f"unknown way {way!r}")
    r = K.run_agent(task.question, tools, system=system, shape=FixedMoves(moves, m), max_steps=6, verbose=False)
    return r.final, m


def compare(desk: Callable, script: str, *, seconds_per_call: float, ways: tuple[str, ...] = WAYS, repeats: int = 3) -> list[dict]:
    """Both tasks in every way: one row per way. Prints how long the MCP server took to start."""
    from mcp.client.stdio import StdioServerParameters

    server = StdioServerParameters(command=sys.executable, args=[str(K.LABS / "servers" / "quote_mcp.py")])
    mcp, start_s = K.timed(K.MCPBridge(server).open)
    rows = []
    try:
        for way in ways:
            one = [quote(way, ONE, desk=desk, script=script, mcp=mcp) for _ in range(repeats)]
            six = [quote(way, SIX, desk=desk, script=script, mcp=mcp) for _ in range(repeats)]
            m1, m6 = one[0][1], six[0][1]
            rows.append({"way": way, "right": f"{ONE.total_sar:,}" in one[0][0] and f"Total SAR {SIX.total_sar:,}" in six[0][0],
                         "model_calls": m6.calls, "tokens_1": m1.tokens, "tokens_6": m6.tokens,
                         "main_context_6": m6.main_context, "tool_ms_6": round(statistics.median(m.tool_ms for _, m in six), 1),
                         "model_wait_s": m6.calls * seconds_per_call})
    finally:
        mcp.close()
    print(f"MCP server start, once per session: {start_s:.1f} s")
    return rows


# Counted by reading the files, not timed: what someone must keep in order, and what a second agent has to do to use it.
UPKEEP = [
    {"way": "tool", "to_maintain": "two functions in the agent's code", "keeps_running": "nothing", "second_agent": "copies the code"},
    {"way": "skill", "to_maintain": "the same, and one text file", "keeps_running": "nothing", "second_agent": "copies the folder and has the tools"},
    {"way": "MCP server", "to_maintain": "the functions, behind one server file", "keeps_running": "the server", "second_agent": "connects"},
    {"way": "subagent", "to_maintain": "the functions, one more prompt and tool list", "keeps_running": "nothing", "second_agent": "calls it, in the same program"},
    {"way": "code", "to_maintain": "the functions, and the place where scripts run", "keeps_running": "an isolated place for scripts", "second_agent": "copies the functions, and needs such a place"},
]
