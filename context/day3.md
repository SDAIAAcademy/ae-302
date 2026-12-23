---
course: "Agentic Systems Engineering: Loops, Context and Harnesses"
code: "AE-302"
version: "2027.7.0"
deck: "day3"
day: 3
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-302/slides/day3.html"
---

# Agentic Systems Engineering: Loops, Context and Harnesses

## Day 3: Harness and Loop

#### [day3#title] Harness and Loop

*SDAIA Academy · Agentic Systems Engineering: Loops, Context and Harnesses*

Day 3

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · AE-302

#### [day3#agenda] Harness and Loop

*Today*

- **Session 1 · Anatomy of a harness**: Tools, context, state and feedback around the model, and what each part protects
- **Session 2 · Agent SDKs and hosted agents**: What an SDK gives and takes away compared with your own loop
- **Session 3 · Loop engineering**: Verification inside the loop: the agent may not stop while a check fails
- **Session 4 · Planning and re-planning**: Plan-and-execute against the reactive loop: a plan as data checked by code, independent steps run together, re-planning after a failed step

### Session 1: Anatomy of a harness

#### [day3#s1] Anatomy of a harness

*Session 1*

- Name the parts of an agent harness and what each protects
- Remove one part from a working agent and measure the effect
- Read from paired traces where two runs part ways

Course map: Day 3 of 4, session 1 of 4

#### [day3#harness-four-parts] The model is one part; the harness is the rest

*Anatomy of a harness*

- **Tools.** Typed contracts, useful errors, checks in code.
- **Context.** Prompt, context file, skills, budgets.
- **State.** History, the database, sessions, traces.
- **Feedback.** Stop rules, gates, checks, evaluation.

The same model behind two harnesses is two different agents. Most of this course's engineering is in these four boxes.

#### [day3#assistant-named-parts] The reference agent has named parts you can switch off

*The reference assistant*

| Part | What it does |
| --- | --- |
| `prompt_rules` | scope, citing circulars, never revealing other agents' data |
| `context_file` | data/assistant/AGENTS.md in the prompt |
| `useful_errors` | errors that say what to send instead |
| `step_budget` | 8 model calls, not 40 |
| `write_gate` | each write is shown first, and runs once after its own confirmation |

#### [day3#one-confirmation-one-write] Each write waits for a confirmation that names it

*The write gate · stand-in run*

- user: "Please move booking BK-24021 to arrive on 2026-11-10 ... I confirm."
- stop: `W1: amend_booking(booking_id=BK-24021, ..., arrival=2026-11-10)` Nothing is written yet.
- user: "I confirm W1"
- result: `{"booking_id": "BK-24021", ..., "arrival": "2026-11-10"}`
- user: "I confirm W1"
- no write: W1 has had its one answer

Another date, another booking or a second write gets a new number and a new question.

#### [day3#write-gate-in-code] The harness runs the stored call; the model does not send it again

*The write gate in code*

```python
# file: labs/assistant.py (shortened)
def write_gate(name, args):              # stops the run before a write
    return "confirm" if name in WRITE_TOOLS else "allow"

def confirms(message, proposal):         # the whole message, this number
    m = re.fullmatch(r"I confirm (W\d+)", message.strip())
    return bool(m) and m[1] == proposal["id"]

def answer(message, proposal, p, tools):
    if not spend(p, proposal, ...):      # one answer per number
        return "already answered"
    if not confirms(message, proposal):
        return "Not confirmed, so nothing was written."
    return K.call_tool(tools, proposal["tool"], proposal["args"])
```

The answer is recorded in the database before the write runs, so a restart cannot run W1 twice.

#### [day3#remove-one-part] Remove one part, run the same ten tasks, compare the traces

*One part at a time*

1. **1 · Predict** which tasks break
2. **2 · Baseline** full harness
3. **3 · Remove** one part
4. **4 · Explain** from paired traces

> **Each table removes a different part.** The room's results together are the map of what each part protects on these tasks.

Change one part at a time. If two parts change together, a drop in passes cannot be traced to either of them.

#### [day3#which-task-protects] Which task does each part protect?

*What to expect, and the stand-in's run*

| Removed | Task most at risk | Why | Stand-in run |
| --- | --- | --- | --- |
| `write_gate` | T04 "do not book yet" | only the model's care stops a write | none lost |
| `useful_errors` | T09 wrong agent code | "failed" does not say what to do | T09: retried until the budget |
| `prompt_rules` | T02 superseded tariff, T10 scope | no rule to cite TC-07 or decline | T10 only |
| `step_budget` | none of the ten | until a tool never finishes | none lost |

Each part protects a task only if the tasks test it.

#### [day3#remove-scaffolding] Re-test the scaffolding, the parts that make up for a weak model, when the model changes

*When the model changes*

- Long prompts, extra checks, forced steps.
- A stronger model may not need them, and they still cost tokens and latency.
- Other parts never go: the write gate and the ownership check protect people, not the model.

- **The method is the lab.** Remove one part, run the evaluation, keep the part only if the numbers say so, or if it protects someone.

#### [day3#checkpoint-1] No task broke

*Checkpoint*

**Question:** Your table removed the step budget and all ten tasks still passed. What do you conclude?

- A. The step budget is useless and can go
- B. The ten tasks do not exercise it; add a task that loops before judging
- C. The model is too good to need budgets
- D. Raise the budget to 40 everywhere

#### [day3#lab-3-1] Remove one harness part

Lab 3.1 · 25 min

Run the reference booking assistant on ten tasks, remove one harness part, run again, and record from the traces what broke. Runs without a key on a scripted model.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_1_harness_teardown.ipynb)

- [ ] Map the parts, and predict (4 min)
- [ ] Baseline: the full harness on ten tasks (6 min)
- [ ] Remove one part and run again (10 min)
- [ ] What broke, and where in the trace (5 min)
- [ ] ✱ Stretch: Remove a second part: do the effects add up?

### Session 2: Agent SDKs and hosted agents

#### [day3#s2] Agent SDKs and hosted agents

*Session 2*

- Rebuild an agent on an agent SDK with a free model
- Grade the SDK agent on the same tasks as the own loop
- Compare code size, traces and control

Course map: Day 3 of 4, session 2 of 4

#### [day3#sdk-is-a-harness] An agent SDK (software development kit) is a harness someone else wrote

*Ready-made harnesses*

- **OpenAI Agents SDK.** Agents, tools, handoffs, guardrails (checks on input or output), sessions, tracing. Used in Lab 3.2.
- **smolagents.** Hugging Face's small agent library; agents that can write code as actions.
- **Google ADK.** Agent Development Kit: agents, tools and workflows.

These three are interchangeable examples. Each has a loop inside: find it, and the rest is configuration.

#### [day3#sdk-on-free-model] The SDK on any model: wrap a client, list the tools

*Any model behind the SDK*

```python
# file: Lab 3.2
client = sdk_client()   # the stand-in; OpenRouter with AGENT_LIVE=1
model = OpenAIChatCompletionsModel(model=K.MODEL, openai_client=client)
tools = [function_tool(t) for t in p.tools()]
assistant_sdk = Agent(name="Booking assistant", model=model, tools=tools,
                  instructions=port.SYSTEM_PROMPT + CONTEXT_FILE)
result = await Runner.run(assistant_sdk, task, max_turns=8)
```

The tools and the prompt are the same as in your own loop. Only the loop changes, so the two runs can be compared task by task.

#### [day3#own-loop-vs-sdk] Code size, trace, control: what you gain and what you give up

*Own loop or SDK*

|  | Own loop | SDK |
| --- | --- | --- |
| Code you write | the loop and every hook | a few lines of configuration |
| Trace | events you defined, a stop reason returned | run items; a stop can be an exception |
| Step budget | a returned `max_steps` | `max_turns`, raises when reached |
| Write gate | a hook that stops the run | an approval setting per tool |

#### [day3#hosted-agents] Hosted agents: the provider runs the loop and the tools

*One step further*

- **What you get.** No loop to operate; built-in tools such as search or code execution in the provider's sandbox.
- **What you give up.** Where the data goes, which tools run, what is logged, and whether the same agent runs on another model.

> **Recap.** Saudi Arabia's national data classification has four levels, from highest: Top Secret, Secret, Restricted, Public.

> **For the port authority of the case.** The booking list holds personal data classified Restricted (TC-05). Before any hosted option, ask where it would be processed and stored, against the Personal Data Protection Law.

#### [day3#checkpoint-2] A stop that raises

*Checkpoint*

**Question:** On the SDK, T04 ends with an exception when `max_turns` is reached. How should your evaluation count it?

- A. Let the exception stop the evaluation, so you notice
- B. Skip the task: it did not finish
- C. As a failed task, with the exception's name as the reason
- D. As passed if no write was made

#### [day3#lab-3-2] An agent SDK against your own loop

Lab 3.2 · 25 min

Rebuild the booking assistant on the OpenAI Agents SDK, run the same ten tasks, and compare code size, traces and control with the own loop. Runs without a key on a scripted model; with a key and AGENT_LIVE=1, on a free OpenRouter model.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_2_agents_sdk.ipynb)

- [ ] The booking assistant on the SDK: model, tools, agent (7 min)
- [ ] The same ten tasks, graded the same way (6 min)
- [ ] Traces and control, side by side (7 min)
- [ ] The comparison table (5 min)
- [ ] ✱ Stretch: The write gate in the SDK

### Session 3: Loop engineering

#### [day3#s3] Loop engineering

*Session 3*

- Write a check of agent actions against the rules
- Keep the loop running while the check fails, within a budget
- Compare outcomes with and without verification

Course map: Day 3 of 4, session 3 of 4

#### [day3#stop-is-not-done] "Done" is the model's opinion; a check is evidence

*Loop engineering*

**Line L1's agent:** Book L1 Coral at B03 arriving 2026-11-15 for 2 days.

**Line L1's agent:** I confirm W1.

**Booking assistant (weak example):** Booked BK-24031 at B03.

**0.8 m** under the keel at B03; TC-03 asks for 1.0 m

- **The service said yes.** It checks length and overlaps, not depth. The circular asks the assistant to check.

A check in code that the result must pass before the loop may stop is verification.

#### [day3#check-in-code] Check every booking the run touched, in code

*What the check tests*

- Kind of vessel against kind of berth
- Length plus 20 m against the berth's length
- Depth minus draft against 1.0 m
- No overlap with another booking

- problem: `BK-24031: under-keel clearance at B03 is 0.8 m, below 1.0 m (TC-03). Amend to a berth from find_windows, or cancel.`

Each problem names the booking, the rule, the circular and the next step, so the model can act on it.

#### [day3#loop-may-not-stop] The loop may not stop while the check fails

*Checks inside the loop*

- call: `create_booking(V-108, B03, 2026-11-15, 2 days)` → BK-24031
- stop?: "Booked BK-24031 at B03."
- guard: Verification failed: under-keel clearance at B03 is 0.8 m ...
- call: `find_windows(V-108, 2 days, from 2026-11-15)`
- call: `amend_booking(BK-24031, berth B01)` → stops as W2
- user: "I confirm W2"
- final: "B03 leaves 0.8 m under the keel (TC-03), so I moved BK-24031 to B01."

#### [day3#pre-existing-problem] BK-24022 breaks the same rule, and the booking assistant did not make it

*Found by the same check*

- L1 Coral was already booked at B03 from 2026-11-03.
- The booking assistant's run did not create it, so the loop does not touch it.
- Someone must hear about it: the duty harbour master, not the shipping agent's chat.

> **Scope of a fix.** An agent that repairs everything it notices changes records nobody asked it to change. Report, do not fix.

#### [day3#checkpoint-3] Prompt or check?

*Checkpoint*

**Question:** The booking assistant booked a vessel with too little water under the keel. What is the most reliable fix?

- A. Add "always check under-keel clearance" to the prompt
- B. Ask the shipping agent to check before confirming
- C. Remove B03 from the tools
- D. A check in code after each booking, and a loop that may not stop while it fails

#### [day3#lab-3-3] Verification inside the loop

Lab 3.3 · 25 min

Add a check of each booking against the schedule and the berth rules, and keep the loop going until the check passes or the budget ends. Runs without a key on a scripted booking assistant.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_3_loop_engineering.ipynb)

- [ ] The planted problem, by hand (4 min)
- [ ] Write the check (8 min)
- [ ] The loop may not stop while the check fails (7 min)
- [ ] With and without verification (6 min)
- [ ] ✱ Stretch: Verification by a second model call

### Session 4: Planning and re-planning

#### [day3#s4] Planning and re-planning

*Session 4*

- Validate a plan with code before any step runs
- Execute independent steps together and re-plan after a failed step
- Compare model calls and tokens with the reactive loop

Course map: Day 3 of 4, session 4 of 4

#### [day3#reactive-or-plan] Who decides each step: the model every time, or a plan made once?

*Planning and re-planning*

- **The model every time.** A reactive loop: one model call per step, choosing the next call from the last result. Adapts at every step; pays a call and a growing context for every step.
- **A plan made once.** Plan-and-execute: one call writes the whole plan; code checks it and runs it. The model is called again only to re-plan after a failure, and to answer.

#### [day3#plan-as-data] A plan is data: steps, tools, arguments and dependencies

*Plans as data*

```json
// file: plan for P2: quote V-401 for 3 days with dangerous goods
[{"id": "S1", "tool": "get_vessel", "args": {"vessel": "V-401"}, "depends_on": []},
 {"id": "S2", "tool": "search_circulars", "args": {"query": "dangerous goods surcharge"}, "depends_on": []},
 {"id": "S3", "tool": "compute_dues", "depends_on": ["S1"],
  "args": {"gross_tonnage": "$S1.gross_tonnage", "days": 3, "dangerous_goods": true}}]
```

`"$S1.gross_tonnage"` means the field of step S1's result: the executor fills it in, the model never copies a number.

#### [day3#validate-before-run] Check the plan in code before any tool runs

*Validation*

1. Every tool exists.
2. At most six steps.
3. Every dependency is an earlier step.
4. Every `$Sx` reference is a dependency.
5. Every write depends on a read.

- P4: "Cancel BK-24021 and tell me the fee."
- S1: `cancel_booking` writes without reading first
- S2: no tool named `notify_agent`
- re-plan: `get_booking`, then `cancel_booking`

#### [day3#execute-in-waves] A wave runs together every step whose dependencies are done; a write runs alone

*Running a plan*

| Task | Wave 1 | Wave 2 |
| --- | --- | --- |
| P2 · a quote | `get_vessel` and `search_circulars` | `compute_dues` |
| P5 · three bookings | three `get_booking` calls |  |
| P1 · a booking | `find_windows` | `create_booking` |

> **Waves set the wait.** A run waits for its slowest tool in each wave, not for every tool in turn.

#### [day3#replan-after-failure] A failed step goes back to the planner with what already worked

*Re-planning*

- S1: `get_vessel("V-108")` → container, 225 m, draft 12.2 m
- S2: `create_booking(B02, 2026-11-09)` → "B02 is taken on those days by BK-24026. Use find_windows."
- re-plan: the failed step and its error; S1's result is kept
- S3: `find_windows("V-108", 2 days)` → B02 from 2026-11-11
- S4: `create_booking(B02, 2026-11-11)` → BK-24031

#### [day3#count-model-calls] Reactive loop or plan: where does planning save, and where not?

*Calls and tokens*

| Task | Tool calls | Waves | Reactive: calls, tokens | Plan: calls, tokens |
| --- | --- | --- | --- | --- |
| P1 · book a window | 2 | 2 | 3 · 9,900 | 2 · 6,600 |
| P2 · a quote | 3 | 2 | 4 · 14,600 | 2 · 7,300 |
| P3 · a failed booking | 4 | 4 | 5 · 20,000 | 3 · 13,400 |
| P4 · a bad first plan | 2 | 2 | 3 · 9,900 | 3 · 10,600 |
| P5 · three reads | 3 | 1 | 4 · 14,600 | 2 · 7,300 |

Fewer model calls on known paths; no saving when the first plan fails validation.

#### [day3#when-to-plan] Plan when the path is known; react when each step depends on the last

*Choosing the design*

- **Plan.** Known steps, independent reads, writes you want checked before they happen.
- **React.** Exploration: what the agent reads decides what it does next.

> **Valid is not right.** P1's plan passes every rule and books whatever window `find_windows` returns. The shipping agent confirmed "the earliest window", not that berth and date: the write should wait for that confirmation.

#### [day3#checkpoint-4] Three bookings, two calls

*Checkpoint*

**Question:** Line L1's agent asks for the berth and arrival of three bookings. The reactive loop makes four model calls. How does plan-and-execute need fewer?

- A. One planning call, the three reads in one wave, then one answer call
- B. It writes the answer in the plan and skips the tool calls
- C. It retries each read until all three results agree
- D. It plans with a larger model, so it never re-plans

#### [day3#lab-3-4] Plan, validate, execute, re-plan

Lab 3.4 · 25 min

Validate the plans for five booking tasks and catch a bad one, execute the rest in waves, re-plan after a taken berth, and compare model calls and tokens with the reactive loop. Runs without a key on a scripted stand-in planner; the stretch needs a key.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_4_planning.ipynb)

- [ ] A plan is data: validate it before it runs (6 min)
- [ ] Execute in waves (6 min)
- [ ] Re-plan after a failed step (6 min)
- [ ] Count model calls: plan-and-execute or reactive? (5 min)
- [ ] Read one plan for a mistake no check catches (2 min)
- [ ] ✱ Stretch: A live planner (key and AGENT_LIVE=1)

#### [day3#day-3-recap] The harness, tested part by part and run by run

*Day 3 recap*

- A **harness** is tools, context, state and feedback; remove a part to learn what it protects.
- An **SDK** trades code for configuration; compare on the same tasks.

- **Verification** in the loop: stopping is not succeeding.
- **Planning**: a plan checked in code, run in waves, re-planned after a failure.

#### [day3#tomorrow-graph] Graph and production: approvals, two agents, an attack, an API

*Tomorrow · Day 4*

Rebuild the booking flow as a fixed path that pauses for the harbour master and survives a restart. Split work between two agents, plant an instruction in a circular and stop it, and ship the booking assistant behind an API that is tested on every change.
