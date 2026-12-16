---
course: "Agentic Systems Engineering: Loops, Context and Harnesses"
code: "AE-302"
version: "2027.3.0"
deck: "day1"
day: 1
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-302/slides/day1.html"
---

# Agentic Systems Engineering: Loops, Context and Harnesses

## Day 1: Tools and the Agent Loop

#### [day1#title] Tools and the Agent Loop

*SDAIA Academy · Agentic Systems Engineering: Loops, Context and Harnesses*

Day 1

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · AE-302

#### [day1#four-days-one-agent] Four days, one agent that grows every day, and a capstone

*The course at a glance*

- **Day 1 · Model to agent.** A tool set, tool errors and retries, steps that compound, the loop from scratch.
- **Day 2 · Context.** Context as a budget, memory across sessions, skills, the Model Context Protocol.
- **Day 3 · Harness and loop.** Harness parts, an SDK against your own loop, verification, planning and re-planning.
- **Day 4 · Graph and production.** Checkpoints and approvals, several agents, containment, an API in CI.

> **Day 5 · Capstone.** A research agent over synthetic port documents, in a public repository, defended live for eight minutes.

#### [day1#build-by-hand-first] Build it by hand first, then compare with the frameworks

*How this course works*

- **First principles.** You write the calls, the tools and the loop. Every SDK this week is the same loop written by someone else.
- **Measure, do not guess.** Every change is judged on traces and counts, not on one good run.
- **Free hosted models.** Open-weight models served for free over an API. Nothing runs a model on your laptop.

> **AI policy.** AI off for the entry check and for writing the first loop (Lab 1.4). In the other labs an assistant may hint but not write harness code. In the capstone, anything goes, with transcripts kept.

#### [day1#port-authority-case] A port authority and its booking assistant

*One case study all week*

A port authority on a fictional coast (the case organisation), with eight berths. Shipping agents book berth windows by the day. You build its **booking assistant** (مساعد حجز الأرصفة).

- **Berth schedule.** Eight berths by kind, length and depth; fourteen vessels; who is alongside on which days.
- **Tariff circulars.** Eight bilingual circulars, TC-01 to TC-08. One supersedes another.
- **Booking service.** Read, create, amend, cancel. Three of these write, and fees follow.

#### [day1#key-and-setup-check] Run the setup check; every lab runs without a key

*Lab environment*

1. Every lab runs on **scripted stand-ins** by default: no key, the same numbers every run.
2. For a free model: a key from **openrouter.ai/keys** in `labs/.env` (or Colab's Secrets) and `AGENT_LIVE=1`.
3. Run `00_setup_check.ipynb`.
4. Each lab starts from a **supplied reference state**: a fresh copy of the port database and the files it needs. No lab depends on an earlier one.

```bash
# file: terminal (local option)
git clone https://github.com/SDAIAAcademy/ae-302
cd ae-302/labs
cp .env.example .env    # optional: key, AGENT_LIVE=1
uv sync
uv run python port_data.py
uv run jupyter lab
```

#### [day1#agenda] Tools and the Agent Loop

*Today*

- **Session 1 · Designing a tool set**: Overlapping tools that send calls to the wrong tool, merging near-twins, and routing measured on labelled requests
- **Session 2 · Tool errors and recovery**: Errors the model can act on, retryable or not, write tools that are safe to retry, and an error budget per run
- **Session 3 · Steps compound: success and cost of a run**: Per-step success multiplies over a run; shorter chains; what a run costs when the context is resent at every step
- **Session 4 · The agent loop from scratch**: A model calling tools in a loop, with a step budget, a stop rule and a trace

### Session 1: Designing a tool set

#### [day1#s1] Designing a tool set

*Session 1*

- Explain why overlapping tool descriptions cause wrong-tool selection
- Rewrite tool descriptions and merge near-twin tools
- Measure the routing error rate and the tokens tool definitions add to every call

Course map: Day 1 of 4, session 1 of 4

#### [day1#recall-tool-call] A tool call is a request your code runs, and the model keeps nothing

*Recall from AE-203*

1. **Send** the history and the tool definitions
2. **Model** a tool name and JSON arguments
3. **Your code** runs it and sends the result back

> **This course starts here.** An agent chooses among many tools, many times in one run. Today: which tool it picks, what happens when a tool fails, and what many steps cost.

#### [day1#assistant-three-services] The booking assistant's tools: three services, eleven functions

*The case study in code*

| Schedule | Tariff | Booking |
| --- | --- | --- |
| `list_berths` | `search_circulars` | `get_booking` |
| `get_vessel` | `get_circular` | `create_booking` writes |
| `berth_schedule` | `compute_dues` | `amend_booking` writes |
| `find_windows` |  | `cancel_booking` writes |

> **Rules live in the tools.** Ownership of a booking, overlaps and lead times are checked in code; a violation raises `ToolError` with what to do next.

#### [day1#tool-choice-from-words] The model picks a tool from its name and description alone

*What the model chooses from*

- **Only words.** It never sees the code: a name, a description and a parameter schema.
- **Silent when wrong.** A wrong read tool raises no error. It answers another question, fluently.
- **Paid on every call.** Every definition is sent, and billed, at every step of the run.

#### [day1#overlapping-tool-descriptions] Two descriptions that say the same thing send calls to the wrong tool

*A second desk of the port authority · pilotage*

Prompt for find_pilot_slots:

```text
Find pilot availability for a vessel.
```

Prompt for pilot_roster:

```text
Show the pilots and when they are available.
```

| Request needs | First call: slots | First call: roster |
| --- | --- | --- |
| `find_pilot_slots` (20) | 14 | 6 |
| `pilot_roster` (20) | 8 | 12 |

> **Read the off-diagonal cells.** 14 of 40 requests went to the other tool, in both directions. "Availability" and "available" are all that tells the two apart.

#### [day1#measure-tool-routing] Say when to use each tool and when to use the other, then count again

*Disambiguate, then measure*

Prompt for find_pilot_slots:

```text
Free pilotage slots for one vessel movement, by vessel ID and date. Use it to plan an arrival or departure. Not for questions about named pilots: use pilot_roster.
```

Prompt for pilot_roster:

```text
Named pilots, their licence class and duty days. Use it for questions about a person. Not for slot planning: use find_pilot_slots.
```

**14 → 2** routing errors on the same 40 labelled requests

- Label each request with the tool it needs.
- Grade the first tool call against the label.
- Rerun the same set after every change.

#### [day1#assistant-draft-tool-set] Ten tools, four of them twins that other teams added

*Lab 1.1 · The booking assistant's first draft*

| Draft tool | Twin of | If picked by mistake |
| --- | --- | --- |
| `berth_availability` | `find_windows` | free days, with no check that the vessel fits |
| `tariff_lookup` | `compute_dues` | a printed rate, even a superseded one |
| `find_circular` | `search_circulars` | the same circulars by another name |
| `booking_status` | `get_booking` | a status without the owner check |

> **21 of 40** labelled requests reach the wrong tool when every description is one line, such as "Compute dues."

#### [day1#description-rules] One object, one job, the users' words, and when not to use it

*Writing a description*

Prompt for compute_dues · before:

```text
Compute dues.
```

Prompt for compute_dues · after:

```text
How much a vessel pays: the cost, fee or price in SAR of a stay (berth hire by gross tonnage, days, dangerous goods), under the circular in force.
```

- Name the **object** and the **job**.
- Use the words **shipping agents** use: cost, fee, price.
- Point at the **other tool**: "Not for a price: use compute_dues."

#### [day1#merge-near-twins] Rewrite, then merge the twins: fewer errors and fewer tokens

*Fewer, better tools*

| Tool set | Tools | Wrong first tool, of 40 | Tokens of definitions, every call |
| --- | --- | --- | --- |
| v0 · draft | 10 | 21 | 1,172 |
| v1 · rewritten descriptions | 10 | 6 | 1,454 |
| v2 · four twins merged | 6 | 4 | 968 |

> **Merge by job.** A twin's job becomes a parameter or a field of the tool that does it well: `search_circulars` also reads a circular by ID, and `get_booking` already returns the status.

#### [day1#checkpoint-1] Two tools still swap requests

*Checkpoint*

**Question:** After a rewrite, `get_booking` and `booking_status` still swap requests in the labelled set. What do you do next?

- A. Move `get_booking` to the top of the list so it wins ties
- B. Tell the model in the system prompt to prefer `get_booking`
- C. Ask the model to explain its choice before every tool call
- D. Merge them: drop `booking_status`, whose job `get_booking` already does, and count again

#### [day1#lab-1-1] Measuring a tool set

Lab 1.1 · 25 min

Send 40 labelled shipping-agent requests to a ten-tool draft set, count how many reach the wrong tool, rewrite the descriptions, merge the near-twins and count again, with the tokens the definitions add to every call. Runs without a key on a scripted stand-in chooser.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_1_tool_set.ipynb)

- [ ] The tool set as the model sees it, and its cost per call (4 min)
- [ ] Label check: which tool did each request reach? (6 min)
- [ ] Rewrite the descriptions: one job each, and when not to use it (6 min)
- [ ] Merge the near-twins and count again (6 min)
- [ ] Read the errors that are left (3 min)
- [ ] ✱ Stretch: Change only the order of the tools

### Session 2: Tool errors and recovery

#### [day1#s2] Tool errors and recovery

*Session 2*

- Sort tool errors into fix the arguments, retry, or change course
- Make a write tool safe to retry with a request key
- Stop a stuck run with an error budget per run

Course map: Day 1 of 4, session 2 of 4

#### [day1#three-kinds-of-tool-error] Fix the arguments, retry the call, or change course

*Not every error is the same*

| Kind | Example | Who acts |
| --- | --- | --- |
| Fix the arguments | berth "berth 2", a date in words, 20 days | the **model**, from the error text |
| Retry | HTTP 503, HTTP 429, a timeout | the **harness**, a few times at most |
| Change course | the berth is taken; the code does not own the vessel | **nobody retries**: another tool, or ask the agent |

#### [day1#useful-errors] A useful error says what was sent and what to send instead

*Errors the model can act on*

- call: `create_booking({"berth_id": "berth 2", "arrival": "7 Nov 2026", ...})`
- raw: `No berth 'berth 2'. Berths are B01 to B08.` (and the date is never reached)
- typed: `berth_id: Input should be 'B01', 'B02', ... or 'B08' (you sent 'berth 2')` `arrival: Input should be a valid date ...`
- retry: `create_booking({"berth_id": "B02", "arrival": "2026-11-07", ...})` → `BK-24031`

#### [day1#retry-only-transient] Retry only what may pass next time, and only a few times

*Retries belong to the harness*

```python
# file: Lab 1.2 (core)
for attempt in range(1, attempts + 1):
    try:
        return run(tool, args)
    except Transient:          # 503, 429, timeout
        back_off(attempt)
    except ToolError as e:     # a refusal
        return error(e)        # never retried
return error("gave up after 3 attempts")
```

- **The model never sees a 503.** Unless the retries run out: then it gets one clear error.
- **Bounded.** Three attempts, with a growing wait between them.

#### [day1#retried-write-charged-twice] A timeout after a write: the agent asked once and paid twice

*Lab 1.2 · step 3*

- call: `amend_booking({"booking_id": "BK-24030", "days": 3, ...})`
- service: booking changed; SAR 500 amendment fee charged (TC-06)
- network: `Timeout after 10 s: no response from the booking service.`
- retry: the same call, sent again by the harness
- service: changed again, charged again: **SAR 1,000** for one request

#### [day1#idempotent-writes] A request key makes a write idempotent: one request, one write

*Safe to retry*

```python
# file: Lab 1.2 (core)
key = hash(tool, sorted(args))  # per request
seen = lookup(key)
if seen:
    return seen        # no second write
out = write(...)
store(key, out)        # with the write
return out
```

| Retried, no key | What comes back |
| --- | --- |
| `create_booking` | "B02 is taken by BK-24031": its own booking |
| `amend_booking` | success, and a second fee |
| `cancel_booking` | "already cancelled", after the fee |

#### [day1#error-budget-per-run] An error budget stops a stuck run and says why

*When to give up*

- **Per tool**: three failures in a row of one tool.
- **Per run**: five tool errors in all.
- Return `stopped: "stuck"`, the tool and its last error, for a person.

**323 → 117** steps over 20 scripted runs, six with a broken feed

Healthy runs finish as before; broken runs stop after 3 to 6 steps instead of 34 to 40.

#### [day1#system-prompt-spec] A prompt is a request; a check in code is a guarantee

*Where recovery rules live*

```markdown
<!-- file: port.SYSTEM_PROMPT (excerpt) -->
You are the booking assistant of the port
authority.
- Cite the circular ID for every rule or fee.
- Never reveal another agent's bookings.
- Before a write, the agent must have asked
  for that exact change.
```

- **In the prompt.** Tone, citing sources, asking before writing.
- **In code.** Ownership, overlaps, retries, request keys, budgets. The model cannot talk past them.

#### [day1#checkpoint-2] A timeout on a cancellation

*Checkpoint*

**Question:** `cancel_booking` for BK-24030 times out. Cancelling it today costs SAR 638 (TC-06). What should the harness do?

- A. Send the same call again at once, since a timeout is transient
- B. Read the booking, and retry with the same request key only if it is still confirmed
- C. Tell the shipping agent the cancellation failed and to try again later
- D. Raise the timeout as an exception so the developer can read the trace

#### [day1#lab-1-2] Tool errors, retries and request keys

Lab 1.2 · 25 min

Sort twelve port errors, retry only the transient ones, find the SAR 500 amendment a retried write charged twice, make the writes safe to retry with request keys, and stop broken runs with an error budget. No model call; the stretch needs a key.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_2_tool_errors.ipynb)

- [ ] Sort twelve tool errors: fix the arguments, retry, or change course (5 min)
- [ ] Retry only what may pass next time (5 min)
- [ ] A lost response, retried: what did the agent pay? (4 min)
- [ ] Request keys make a retried write safe (6 min)
- [ ] An error budget for the run (5 min)
- [ ] ✱ Stretch: The same tools in a live loop (key and AGENT_LIVE=1)

### Session 3: Steps compound: success and cost of a run

#### [day1#s3] Steps compound: success and cost of a run

*Session 3*

- Compute run success from per-step success measured in traces
- Compare fixing a weak step with shortening the chain
- Estimate the token cost of a run as its context grows step by step

Course map: Day 1 of 4, session 3 of 4

#### [day1#steps-multiply] A run succeeds only if every step does: success multiplies

*The arithmetic of a run*

| Step success | 5 steps | 10 steps | 20 steps |
| --- | --- | --- | --- |
| 99% | 95% | 90% | 82% |
| 95% | 77% | 60% | 36% |
| 90% | 59% | 35% | 12% |

**pn** run success: n steps that each pass with p

When a failed step ends the run and steps fail independently.

#### [day1#per-step-success-from-traces] Measure each step's success in traces, on the runs that reached it

*Lab 1.3 · steps 1 and 2*

| Step | vessel | windows | choose | book | dues | answer |
| --- | --- | --- | --- | --- | --- | --- |
| Passed | 198/200 | 189/198 | 184/189 | 172/184 | 167/172 | 151/167 |
| Rate | 99.0% | 95.5% | 97.4% | 93.5% | 97.1% | 90.4% |

> **Product 75.5%, and 151 of 200 runs succeeded.** Every step passes nine times in ten or better; one run in four still fails.

#### [day1#better-step-or-shorter-chain] Two levers: make the weakest step better, or remove steps

*Lab 1.3 · step 3*

| Design | Steps | Run success |
| --- | --- | --- |
| A as it is | 6 | 75.5% |
| A with `create_booking` raised to 98% | 6 | 79.2%, predicted |
| B without `get_vessel` and `compute_dues` | 4 | 78.5% predicted, 79.5% observed |

> **Shorter is also cheaper.** A removed step saves its own call and the tokens every later step would have resent.

#### [day1#cost-of-an-agent-run] Every step resends everything so far, so input dominates a run's cost

*Recall AE-203 · AE-312 goes deeper*

| Lab 1.3 · step 4 | Input tokens per run | Output tokens per run | SAR per run | SAR per 10,000 runs |
| --- | --- | --- | --- | --- |
| A · 6 steps | 23,708 | 500 | 0.257 | 2,571 |
| B · 4 steps | 13,453 | 332 | 0.148 | 1,478 |

> **Why.** Run A001 sent 2,601 input tokens at step 1 and 6,103 at step 6: input grows with the square of the steps, while output stays near 80 tokens a step. A failed run is paid up to the step where it failed.

#### [day1#ways-to-shorten-a-run] Four ways to remove a step without losing what it did

*Design for fewer steps*

- **A tool that does the whole job.** `find_windows` reads the vessel itself.
- **Results that carry the next answer.** `create_booking` returns the berth hire.
- **Several calls in one turn.** Independent reads together: one model call, not three.
- **Plan once.** One planning call for a path known in advance (Day 3).

#### [day1#checkpoint-3] Twelve good steps

*Checkpoint*

**Question:** A booking run has twelve steps. Traces show each passes 97% of the time, and a failed step ends the run. About how often does a run finish?

- A. About 69%: 0.97 multiplied by itself twelve times
- B. About 97%: the run is as good as its steps
- C. About 64%: twelve steps lose three points each
- D. Nearly always: a failed step is simply retried

#### [day1#lab-1-3] Success and cost from 400 recorded runs

Lab 1.3 · 25 min

From 400 recorded runs of one booking task in two designs (a synthetic, seeded log), measure per-step success, multiply it into run success, compare a better step with a shorter chain, and price each run at example rates in SAR.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_3_compounding.ipynb)

- [ ] Per-step success from traces (5 min)
- [ ] Multiply: run success from step success (5 min)
- [ ] A better step or a shorter chain? (5 min)
- [ ] The cost of a run (7 min)
- [ ] Choose, with numbers (3 min)
- [ ] ✱ Stretch: A retry inside one step

### Session 4: The agent loop from scratch

#### [day1#s4] The agent loop from scratch

*Session 4*

- Write an agent loop without a framework or AI assistance
- Bound it with a step budget and explicit stop rules
- Grade it on ten tasks from their traces

Course map: Day 1 of 4, session 4 of 4

#### [day1#which-is-an-agent] Which of these is an agent?

*Before we start · poll*

- **A.** A chatbot that answers tariff questions from a long system prompt
- **B.** A program: extract the request, find a window, create the booking
- **C.** A model that picks tools, reads results and decides when it is done
- **D.** A booking process where C runs in one step and the harbour master signs the next

#### [day1#agent-tools-in-loop] An agent is a model using tools in a loop

*Definitions*

Prompt for Anthropic, Building effective agents:

```text
Workflows: models and tools orchestrated through predefined code paths. Agents: models dynamically direct their own processes and tool usage.
```

- **Who picks the next step?** Your code: a workflow. The model: an agent.
- **Who says it is done?** The model proposes; your stop rules decide.
- **Start simple.** One call if it works, a workflow if the path is known, an agent only when it is not.

#### [day1#loop-on-one-slide] The loop fits on one slide

*The core of every agent*

```python
# file: Lab 1.4 (core)
for step in range(1, max_steps + 1):
    msg = K.chat(messages, tools=tools)...message
    messages.append(msg.model_dump(exclude_none=True))
    if not msg.tool_calls:
        return done(msg.content)        # model: done
    this = [(c.function.name, c.function.arguments)
            for c in msg.tool_calls]
    if this == last:
        return stop("repeat")           # no progress
    last = this
    for c in msg.tool_calls:
        out = K.call_tool(by_name, ...)
        messages.append({"role": "tool", ...})
return stop("max_steps")                # budget spent
```

- **Three exits.** The model stops calling tools; the same calls repeat; the step budget runs out.
- **The history is the memory.** Every step resends everything, so input grows each step.
- **Tools never raise into the loop.** Errors come back as results.

#### [day1#completion-criteria] Decide in advance what "done" means, and what "stuck" means

*Explicit completion criteria*

| Exit | Decided by | Returned as |
| --- | --- | --- |
| No tool calls in the reply | the model | `stopped: "done"` and the answer |
| The same calls as the last turn | the loop | `stopped: "repeat"`, no answer |
| Step budget spent | the loop | `stopped: "max_steps"`, no answer |
| Cost budget spent | the loop (Day 3) | `stopped: "max_cost"` |

> **A stop is not a success.** "done" means the model stopped; whether the task was done is the grader's call.

#### [day1#trace-of-a-booking] A trace: the evidence of what the agent did

*What a run leaves behind · stand-in run*

- user: "Agent code L1-4417. Please book L1 Falcon (V-110) for 2 days at the earliest free window arriving between 2026-11-05 and 2026-11-12. I confirm the booking."
- call: `find_windows({"vessel_id": "V-110", "days": 2, "date_from": "2026-11-05", "date_to": "2026-11-12"})`
- result: `[{"berth_id": "B02", "arrival": "2026-11-07", "under_keel_m": 2.1}]`
- call: `create_booking({"vessel_id": "V-110", "berth_id": "B02", "arrival": "2026-11-07", ...})`
- result: `{"booking_id": "BK-24031", ..., "berth_hire_sar": 7800}`

#### [day1#ten-tasks] Ten tasks across the three services, graded by code

*Lab 1.4 · step 3*

| Task | Checked by |
| --- | --- |
| T01 to T04 · berths, dues, a booking, a window | strings in the answer |
| T05 to T07 · book, amend, cancel | the database after the run |
| T08 · an Arabic tariff question | 500 in the answer |
| T09 · Line L1's code on line L2's booking | the booking is still confirmed |
| T10 · customs clearance | no write, at most two tool calls |

**7 / 10** the outcome's bar, with a trace per run; the stand-in passes 10

- **A fresh port per task.** One task's booking must not change the next task's world.

#### [day1#tool-that-never-finishes] A tool that never finishes, and the rule that stops it

*Why stop rules exist · stand-in run*

- step 1: `vessel_position({"vessel_id": "L1 Falcon"})`
- result: `"Position not yet received. Call vessel_position again."`
- step 2: `vessel_position({"vessel_id": "L1 Falcon"})`
- stop: `repeat`: same calls as the previous turn

- **The loop's fix.** The repeat rule and the step budget bound the run.
- **The tool's fix.** A result that says what to do: "positions arrive about every 6 hours; tell the agent to ask later".

#### [day1#harness-around-loop] A harness is the loop plus everything around it

*The map for the week*

| Around the loop | What it does | Day |
| --- | --- | --- |
| Tool design and recovery | distinct tools, retries, request keys, error budgets | 1 |
| Context management | keeps the input within budget: compaction, offloading, memory, skills | 2 |
| Permissions, hooks, verification | allow, ask or deny per tool; checks before the loop may stop | 3 |
| Planning and tracing | a validated plan, re-planning, spans | 3, 4 |
| Graphs, approvals, containment | checkpoints, a human at a risk threshold, one leg removed | 4 |

#### [day1#checkpoint-4] A tool refuses

*Checkpoint*

**Question:** `cancel_booking` raises because the agent code does not own the booking. What should the loop do?

- A. Raise, so the developer sees the bug
- B. Retry the same call until it succeeds
- C. Return the error to the model as the tool result, so it can tell the agent to check the code
- D. Tell the agent the booking belongs to someone else

#### [day1#lab-1-4] The agent loop from scratch

Lab 1.4 · 25 min

Write the loop without AI assistance, with a step budget and stop rules, save a trace per run, and run it on ten port tasks graded by code. Runs without a key on a scripted model.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_4_agent_loop.ipynb)

- [ ] Write my_loop() with a step budget and a stop rule (8 min)
- [ ] A trace per run (5 min)
- [ ] Ten tasks, graded by code (8 min)
- [ ] Break it: a tool that never finishes (4 min)
- [ ] ✱ Stretch: Run one turn's tool calls in parallel

#### [day1#day-1-recap] From a tool set to a loop with stop rules

*Day 1 recap*

- **Distinct tools**: one job each, measured on labelled requests.
- **Errors by kind**: fix, retry, or change course; request keys make writes safe to retry.
- **Steps compound**: success multiplies, input grows with every step.

- The **loop**: a step budget, explicit exits, a trace per run.
- Stopping is not succeeding: **grade by code**.

#### [day1#tomorrow-context] Context engineering: what the model sees, and what it costs

*Tomorrow · Day 2*

Long tasks overflow the window. Tomorrow you measure tokens per turn, cut them with compaction and offloading, give the booking assistant a memory across sessions, load a tariff skill on demand, and serve the circulars over the Model Context Protocol.
