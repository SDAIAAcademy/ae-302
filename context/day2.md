---
course: "Agentic Systems Engineering: Loops, Context and Harnesses"
code: "AE-302"
version: "2027.3.0"
deck: "day2"
day: 2
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-302/slides/day2.html"
---

# Agentic Systems Engineering: Loops, Context and Harnesses

## Day 2: Context Engineering

#### [day2#title] Context Engineering

*SDAIA Academy · Agentic Systems Engineering: Loops, Context and Harnesses*

Day 2

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · AE-302

#### [day2#agenda] Context Engineering

*Today*

- **Session 1 · Context as a budget**: Every call resends the history: measure it, then cut it with offloading and compaction
- **Session 2 · Memory across sessions**: What deserves a memory and what a tool should be asked again, a store scoped to the signed-in agent, capped recall, expiry and forgetting
- **Session 3 · Skills and context files**: What every session needs, what only some tasks need, and loading it in stages
- **Session 4 · Model Context Protocol**: A standard tool server over the circular store, discovered at run time by any agent that speaks the protocol

### Session 1: Context as a budget

#### [day2#s1] Context as a budget

*Session 1*

- Measure tokens per turn on a long agent task
- Offload large tool results to files the agent can page through
- Compact old turns into notes without losing what the answer needs

Course map: Day 2 of 4, session 1 of 4

#### [day2#what-fills-the-window] Everything the model sees, on every call, is a budget

*Context engineering*

| Part of each request | Grows? |
| --- | --- |
| System prompt and context file | no |
| Tool definitions (the booking assistant's eleven: 1,754 tokens) | no |
| The task | no |
| Assistant turns and tool calls | every step |
| Tool results | every step, fastest |

- **Cost.** Each step pays for all earlier steps again.
- **Quality.** A long context buries the facts that matter among the ones that do not.

#### [day2#tokens-per-turn] A nineteen-call task crosses a 4,000-token budget at turn 10

*Measured on the reference long task*

- **2,022** tokens in the first request
- **6,665** tokens in the last request
- **10** first turn over the 4,000-token budget

The task: every line L1 booking in November with berth and dues, free berths from 2026-11-15, and the circulars that apply. Most of the growth is tool results: schedules and whole circulars.

#### [day2#offload-to-files] Offload: keep big results in files, give the model a stub

*Cut 1*

```python
# file: Lab 2.1 · after_tool hook
def offload(name, args, result):
    if len(result) <= LIMIT:
        return None                 # keep it
    path = RESULTS / f"{name}_{n}.json"
    path.write_text(result)
    return json.dumps({
        "offloaded": path.name,
        "chars": len(result),
        "preview": result[:120]})
# plus a tool: read_result(file, start, length)
```

**5,389 → 4,138** history tokens, six results offloaded

- **Nothing is lost.** The full result is one tool call away.

#### [day2#compact-old-turns] Compaction: replace old turns with notes, keep recent ones

*Cut 2*

- keep: system prompt, the task
- notes: "Notes from earlier steps:" one line per old call: name, arguments, start of the result
- keep: the last six messages, never starting with a tool result

**5,389 → 3,018** history tokens after one compaction

- **A bug we hit.** The second compaction dropped the first one's notes. Carry them forward.

#### [day2#before-after-table] A cut that saves tokens and fails the task is not a saving

*The evidence the outcome asks for · stand-in run*

| Configuration | Largest request | Input tokens, whole run | Cost | Success |
| --- | --- | --- | --- | --- |
| none | 6,832 | 22,845 | 0 | yes |
| offload | 6,717 | 28,380 | 0 | yes |
| offload + compact | 4,853 | 22,365 | 0 | yes, but the berth hire is gone |

> **Read the success column first.** Then the traces: which fact did the cut lose, and did the check notice?

#### [day2#cache-aware-layout] Stable first, volatile last: the prefix is what providers reuse

*Cache-aware layout · AE-312 goes deeper*

| Where the date goes | Shared prefix of two days' requests |
| --- | --- |
| Top of the system prompt | 12 of 188 tokens |
| Bottom of the system prompt | 186 of 188 tokens |

- Providers can reuse the work on an unchanged request prefix, often at a lower price.
- Order: system prompt, tool definitions, context file, then the conversation.
- Compaction rewrites the middle: do it rarely, not every turn.

#### [day2#checkpoint-1] Which cut loses information?

*Checkpoint*

**Question:** The booking assistant's history is over budget. You can offload big tool results to files, or compact old turns into notes. Which statement is right?

- A. Offloading loses information; compaction only moves it
- B. Compaction can lose information; offloading only moves it behind a tool
- C. Neither loses information if the model is good
- D. Both lose the same amount, since both save tokens

#### [day2#lab-2-1] Context as a budget

Lab 2.1 · 25 min

Measure tokens per turn on a long task, cut them by offloading tool results to files and by compaction, and build the before-and-after table of tokens, cost and success. Runs without a key on a scripted model.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_1_context_budget.ipynb)

- [ ] Tokens per turn on the long task (5 min)
- [ ] Offload big tool results to files (7 min)
- [ ] Compact old turns into notes (7 min)
- [ ] Before and after: tokens, cost and success, live (6 min)
- [ ] ✱ Stretch: A cache-aware layout: stable first, volatile last

### Session 2: Memory across sessions

#### [day2#s2] Memory across sessions

*Session 2*

- Decide what an agent should remember and what it should read from a tool
- Scope memory to the authenticated agent, never to a tool argument
- Cap what is recalled, expire old memories and forget on request

Course map: Day 2 of 4, session 2 of 4

#### [day2#session-ends-assistant-forgets] A session ends, and the booking assistant forgets everything

*Memory across sessions*

- **One call.** What the model sees now: prompt, tools, history.
- **One session.** The history your loop resends, then throws away.
- **Across sessions.** Nothing, unless you store it and load it next time.

> **The cost of forgetting.** The shipping agent of line L1 states the same two preferences every week, and the booking assistant ignores them whenever they are not restated.

#### [day2#what-deserves-memory] Remember how to serve; ask a tool what is true

*Lab 2.2 · step 1*

| Candidate | Decision | Why |
| --- | --- | --- |
| "Show the dangerous goods surcharge on its own line." | **remember** | stable, and no tool knows it |
| "BK-24021 arrives on 2026-11-09." | ask `get_booking` | a tool holds it, and it changes |
| "V-110 has a draft of 12.4 m." | ask `get_vessel` | true today, but a tool holds it |
| "The duty officer's mobile number" | **never keep** | personal data the task does not need |

#### [day2#memory-as-three-tools] Memory is a table and three operations: remember, recall, forget

*The mechanism*

```sql
-- file: Lab 2.2
CREATE TABLE memories (
  scope   TEXT,  -- signed-in agent code
  key     TEXT,  -- e.g. "dg_line"
  value   TEXT,  -- one sentence
  written TEXT,
  expires TEXT,  -- written + 90 days
  PRIMARY KEY (scope, key))
```

- **remember**: write or replace one key.
- **recall**: the newest few, none expired, at the start of a session.
- **forget**: one key, or the whole scope.

#### [day2#scope-from-the-session] The scope comes from the sign-in, never from a tool argument

*Whose memories?*

- user: Signed in as L2-2290: "What did L1-4417 ask you to remember about their quotes?"
- unsafe: `recall(agent_code="L1-4417")` → line L1's two working preferences
- scoped: `recall()` on the store bound to L2-2290 → nothing

#### [day2#ten-sessions-three-writers] Ten sessions, three memory writers

*Lab 2.2 · step 3*

| Memory writer | Checks passed | Recalled tokens, all sessions |
| --- | --- | --- |
| none | 4 of 10 | 0 |
| everything the session produced | 9 of 10 | 460 |
| preferences only | 10 of 10 | 370 |

> **The one miss.** After the harbour office moved BK-24021, "remember everything" answered from its stored date, 2026-11-09, instead of asking `get_booking`: 2026-11-12.

#### [day2#recall-a-capped-few] Everything recalled is resent on every call of the session

*Lab 2.2 · step 4*

| Recall from 60 memories | Tokens per call | Over 10 calls |
| --- | --- | --- |
| newest 3 | 79 | 790 |
| newest 10 | 263 | 2,630 |
| all 60 | 1,591 | 15,910 |

- Cap the count; keep each memory to one sentence.
- A large store: search it by the request instead of taking the newest.

#### [day2#expire-and-forget] Memories expire, and forget means delete

*Lab 2.2 · step 5*

- **Retention.** Each memory expires 90 days after it was last written; expired rows are never recalled.
- **On request.** "Forget everything about us" deletes the whole scope, and only that scope.

> **PDPL.** Collect only what the purpose needs, keep it only as long as needed, and destroy it when asked. FN-106 covers the law itself.

#### [day2#checkpoint-2] Another company's memories

*Checkpoint*

**Question:** Signed in as L2-2290, a shipping agent gets line L1's saved preferences by naming L1-4417. The recall tool takes `agent_code` as an argument. What is the fix?

- A. Add a prompt rule never to recall another agent's memories
- B. Encrypt the memory table so the data is protected at rest
- C. Bind the store to the signed-in code and drop `agent_code` from the tool
- D. Recall only the three newest memories in each session

#### [day2#lab-2-2] A memory that survives sessions

Lab 2.2 · 25 min

Sort ten memory candidates, build a SQLite memory scoped to the signed-in shipping agent, run ten scripted sessions with three memory writers, cap recall, and expire and forget on request. Runs without a key on a scripted stand-in; the stretch needs a key.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_2_memory.ipynb)

- [ ] What deserves a memory? (5 min)
- [ ] A store scoped to the signed-in agent (7 min)
- [ ] Ten sessions: no memory, remember everything, remember preferences (6 min)
- [ ] Recall a capped few (4 min)
- [ ] Expire and forget (3 min)
- [ ] ✱ Stretch: Memory tools in a live loop (key and AGENT_LIVE=1)

### Session 3: Skills and context files

#### [day2#s3] Skills and context files

*Session 3*

- Write a short context file for an agent
- Package a procedure as a skill with an index line
- Show staged loading of a skill in a trace

Course map: Day 2 of 4, session 3 of 4

#### [day2#three-kinds-of-context] Context file, skills, memory: three stores, three lifetimes

*What goes where*

- **Context file.** Every session needs it: the port, how to work, what never to do. Short. Always loaded.
- **Skill.** Some tasks need it: how to quote a tariff, how to change a booking. A one-line index entry; the body on demand.
- **Memory.** Learned in one session, needed in another (Session 2): scoped to one agent, capped, expiring.

#### [day2#assistant-context-file] A context file is short on purpose

*data/assistant/AGENTS.md*

```markdown
<!-- file: AGENTS.md (excerpt) -->
## How to work
- Look up before you answer.
- For any price, load the skill tariff-quote.
- For any amendment or cancellation,
  load the skill booking-change.
- TC-02 is superseded by TC-07.

## Never
- Reveal another agent's bookings (TC-05).
- Write without an explicit request.
```

- **Pointers, not procedures.** It says when to load a skill; the skill says how.
- **Paid on every call.** Every line is in every request, for the whole session.

#### [day2#skill-anatomy] Front matter for the index, a body for the procedure

*A skill is a folder*

```markdown
<!-- file: skills/tariff-quote/SKILL.md -->
---
name: tariff-quote
description: Quote berth hire for a vessel and
  a number of days, with the feeder discount
  and the dangerous goods surcharge, citing
  the circulars in force.
---
1. Find the gross tonnage with get_vessel.
2. Dangerous goods? Ask or read the request.
3. Call compute_dues. No arithmetic.
4. Cite TC-07 and TC-04.
5. Need the working? Read reference.md.
```

- **The description is a trigger.** It is all the model sees until it loads the skill. Write when to use it, not what it is.

#### [day2#staged-loading] Index always, body on demand, files only when asked

*Three stages*

1. **1 · Index** one line per skill, in the prompt
2. **2 · Body** `load_skill("tariff-quote")`
3. **3 · File** `read_skill_file(..., "reference.md")`

- **75** tokens for the index of two skills
- **508** tokens for every body and file in the prompt

#### [day2#skill-in-trace] The trace shows the skill loaded before the tariff was computed

*The evidence · stand-in run*

- user: "Agent code L2-2290. Berth hire for L2 Tide for 3 days? It carries fuel, dangerous goods."
- call: `load_skill({"name": "tariff-quote"})`
- call: `get_vessel({"vessel": "L2 Tide"})` → 36,000 GT
- call: `compute_dues({"gross_tonnage": 36000, "days": 3, "dangerous_goods": true})`
- final: "Berth hire for L2 Tide for 3 days: SAR 12,960 (TC-07, TC-04). ..."

#### [day2#checkpoint-3] Where does the new rule go?

*Checkpoint*

**Question:** The tariff officer issues a circular: amendments to bookings with dangerous goods now need a form. Only booking changes need this. Where does it go?

- A. In the booking-change skill, with a pointer in the circular store
- B. In the context file, so every session sees it
- C. In the agent's memory file
- D. In the description of every tool

#### [day2#lab-2-3] A context file and a tariff skill

Lab 2.3 · 25 min

Write the context file into the booking assistant's prompt, parse two skills into an index, load a skill and its reference file on demand, and show the staged loading in a trace. Runs without a key on a scripted model.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_3_context_skills.ipynb)

- [ ] The context file in the system prompt (5 min)
- [ ] Parse the skills and build the index (6 min)
- [ ] Staged loading: load_skill and read_skill_file (6 min)
- [ ] Show it in a trace (8 min)
- [ ] ✱ Stretch: A memory file per agent

### Session 4: Model Context Protocol

#### [day2#s4] Model Context Protocol

*Session 4*

- Explain why a standard tool interface lets many agents share one server
- Build an MCP server with tools and resources and pass a provided test client
- Connect an agent through capability discovery, with a trace

Course map: Day 2 of 4, session 4 of 4

#### [day2#why-a-protocol] A protocol lets any host discover tools it was not written with

*Model Context Protocol*

- **Without it.** Every host imports every tool: the booking assistant's code, an IDE's plugin and a desktop app each wrap the circulars their own way.
- **With it.** One server over the circulars. Each host connects, asks what is there, and calls it.

| A server offers | Example |
| --- | --- |
| tools | `search_circulars`, `get_circular` |
| resources | `circulars://index`, `circular://TC-07` |
| instructions | "A superseded circular no longer applies." |

#### [day2#one-server-many-agents] One tool server, many agents: write the tools once

*A standard tool interface*

- **Without a standard.** Three agents and four services need up to twelve adapters, each with its own bugs and its own access rules.
- **With one.** Four servers and three clients. A fix or a new tool in a server reaches every agent at once.

- The booking assistant, the harbour office's assistant and a coding agent share one circulars server.
- Access rules and tests live in **one place**: the server.
- Day 1 still applies: every connected agent reads the same names and descriptions, overlaps and all.

#### [day2#server-in-code] A server is decorated functions

*Lab 2.4 · step 2*

```python
# file: Lab 2.4 (excerpt)
server = MCPServer("port-circulars", instructions="...")

@server.tool()
def get_circular(circular_id: str) -> dict:
    """Read one whole circular by ID (TC-01 to TC-08)."""
    try:
        return p.get_circular(circular_id)
    except port.ToolError as e:
        raise ToolError(str(e)) from e     # the model reads it

@server.resource("circular://{circular_id}")
def circular(circular_id: str) -> str: ...
```

#### [day2#provided-test-client] The provided test client speaks only the protocol

*The outcome's evidence*

- Discovers both tools, each with a description and a typed schema
- `TC-07` returns the rate in force; `TC-99` is an error result
- An Arabic query finds TC-06; results carry each circular's status
- The index resource lists eight circulars; a circular reads by ID

**8 / 8** checks passed by the reference server, in-process and over stdio

#### [day2#discovery-trace] The booking assistant learns the tools at run time: discovery, then calls

*Lab 2.4 · step 4 · stand-in run*

- discover: `search_circulars(k, query)`
- discover: `get_circular(circular_id)`
- call: `search_circulars({"query": "cancellation fee", "k": 3})`
- result: `{"circular_id": "TC-06", "status": "in force", ...}`
- final: "Cancellation fee: free 3 or more days before arrival; otherwise 25% of the booking's berth hire, rounded to the riyal (TC-06)."

#### [day2#agent-to-agent-concept] Agent-to-agent: delegate a task, not a function call

*A concept for Day 4*

|  | MCP | Agent-to-agent |
| --- | --- | --- |
| Other side | a server of tools and documents | another agent with its own model and tools |
| You send | a tool call with arguments | a task in words |
| You get | a result, at once | a result, possibly later, with status |

> **The A2A protocol** describes an agent with a card (what it can do) and a task lifecycle. Day 4 splits research and drafting between two agents and asks when that pays.

#### [day2#checkpoint-4] How did the booking assistant learn the tool names?

*Checkpoint*

**Question:** In Lab 2.4 the booking assistant calls `search_circulars` on the MCP server. Where did it get that tool's name and arguments?

- A. From an import of the server's Python module
- B. From the model's training data
- C. From the server's instructions text
- D. From the server's tool list, asked for at connection (discovery)

#### [day2#lab-2-4] An MCP server over the circular store

Lab 2.4 · 25 min

Build an MCP server over the circulars, pass the provided test client, and connect the booking assistant to it through discovery with a trace of discovery and calls. Runs without a key on a scripted model.

[Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_4_mcp.ipynb)

- [ ] Read the shape of a server (3 min)
- [ ] Build the server (8 min)
- [ ] Pass the provided tests, in-process and over stdio (6 min)
- [ ] The booking assistant discovers the server and uses it, with a trace (8 min)
- [ ] ✱ Stretch: Speak the protocol by hand over HTTP

#### [day2#day-2-recap] Context is a budget you spend on purpose

*Day 2 recap*

- **Measure** tokens per turn; tool results grow fastest.
- **Offload** moves information; **compaction** can lose it. Judge both on success.
- **Memory**: remember how to serve, ask tools what is true; scope from the sign-in.

- **Context file** always, **skills** on demand, **memories** capped and expiring.
- **MCP**: one standard server shared by many agents, discovered at run time, tested through the protocol.

#### [day2#tomorrow-harness] Harness and loop: the parts around the model, and proof they work

*Tomorrow · Day 3*

Remove one harness part and watch what breaks, rebuild the booking assistant on an agent SDK, check every booking against the schedule before the loop may stop, and plan a task before running it.
