# Changes

## 2027.8.0 (2026-12-27)

No slide id, existing question, answer key or data file changed. Hours and session lengths are the same.

- Added (Day 4, Session 2): `subagent-as-a-call`, `code-calls-tools`, `five-ways-one-task`, `five-ways-measured` and `choose-the-way`. One capability, a berth hire quote, is given to an agent as a tool, a skill, an MCP server, a subagent and code, and compared by model calls, tokens and upkeep. The model's moves are scripted: the figures show what each way costs when it goes right.
- Changed (Lab 4.2, still 25 minutes): the drafter and the comparison of pair and single agent are given; new parts write a subagent and a script, compare the five ways, and choose one for three requests. New files: `labs/fiveways.py` and `labs/servers/quote_mcp.py`. The figures of the pair and the single agent are the same.
- Shortened to make room: `researcher-and-drafter`, `handover-contract`, `when-delegation-pays` and `delegation-as-task`.
- Changed: the title, summary and outcomes of the session, which now also serves LO7; one card of `hosted-agents` on Day 3, in plainer words.
- Added: practice questions `q-five-ways-cost-01` and `q-choose-way-01`, the term subagent, and eight sources.
- Stated on the slide and in Lab 4.2: which figures are counted, estimated or assumed, and that the script's process can read and change files, so it is not a sandbox.

## 2027.7.3 (2026-12-27)

No outcome, slide id, lab, data or question changed.

- The course page and the last Day 5 slide name the AI Engineering badge and its Associate level.

## 2027.7.2 (2026-12-24)

No outcome, slide id, lab, data or question changed.

- Capstone notes: the deadline of the follow-up task is the one on the slide. The notes no longer ask you to confirm it.

## 2027.7.1 (2026-12-23)

- Corrected (Lab 4.4): the lab and its slide said that a caller cannot choose another agent code, but only a prefix in the message said so. A caller with one agent's key could name another agent's code, and the tools would read or change that agent's bookings. `Port` now takes an optional `signed_in` code, and the endpoint sets it from the API key: `get_booking`, `create_booking`, `amend_booking` and `cancel_booking` refuse every other code with their usual error. Without `signed_in`, nothing changes in the other labs. The lab has one more check: line L1's key with line L2's code and booking.
- Corrected (`labs/assistant.py`): a write confirmed on the last allowed model call ran, but the answer came back empty. The answer is now the result of the write; the run still ends with `max_steps`. A confirmed write that fails there changes nothing and still ends with an empty answer.
- Added: five tests in `labs/test_write_gate.py`, one read and three writes with another agent's code, and the write on the last model call. The code, the notes and the labs' README say that a new write tool must be added to `WRITE_TOOLS`, or the gate does not see it; the capstone starter says the same of its own list.
- Changed (slides, Day 4): the code and notes of `key-decides-identity`, a line of `readme-limits` and the notes of Lab 4.4. Day 3: the notes of `write-gate-in-code`.
- Clarified (Lab 4.4, its slide and notes, `labs/README.md`, `labs/port.py`): the sign-in binds the booking tools only. The berth schedule takes no agent code, so every caller still sees which booking and vessel holds a berth, never the contacts.
- Figures: every pass rate is the same. In Lab 3.2 the own loop is 113 lines instead of 110.

## 2027.7.0 (2026-12-23)

- Changed (lab code): each write of the reference assistant needs its own confirmation. The run stops before a write and shows the exact call under a number (W1); the reply "I confirm W1" (or أؤكد W1) runs that stored call once. Any other message closes the proposal and writes nothing. A changed date, another booking, a repeated call or a second write is a new proposal. The answer is recorded in the port's audit log before the write, so an old confirmation or an old saved state cannot write twice; a saved state whose call was edited does not match the log and writes nothing. Before, one "I confirm" opened every write of the run. The code is in `labs/assistant.py`, with a small stop-and-resume addition to `run_agent` in `labs/agentkit.py`.
- Added: `labs/test_write_gate.py`, attacks on the gate; a field `confirm` on the six tasks that write, and `porttasks.shipping_agent`, a scripted person who confirms only the call the task asks for. Task prompts and checks are unchanged.
- Changed (labs): 3.1 shows a stopped run and its two answers before the prediction, and `run_all` passes the shipping agent; the stretch of 3.2 uses the SDK's approval per call; in 3.3 moving the booking is a second write, so it asks again; 3.4 names the gate in its answer; in 4.4 the endpoint keeps a waiting run for the session's next message, and replays a confirmation to show that nothing is written. The capstone starter shows the whole call before it asks, not its first 300 characters.
- Changed (slides): `one-confirmation-one-write` and `write-gate-in-code` are new on Day 3; `assistant-named-parts`, `own-loop-vs-sdk`, `stop-is-not-done`, `loop-may-not-stop` and, on Day 4, `key-decides-identity` follow the new gate.
- Figures: every pass rate is the same (Lab 3.1: 10 of 10, and 9 of 10 without useful errors; Lab 3.2: 10 of 10; smoke evaluation: 1.00 and 0.60). In Lab 3.2 the own loop is 110 lines instead of 82, because it can now stop and resume.
- Removed: "Runs a container and reads its logs" from the prerequisites, and the matching topic in "Before Day 1". No lab, stretch or workflow uses a container.

## 2027.6.0 (2026-12-22)

- Changed (lab code): the write gate of the reference assistant (`labs/assistant.py`) now needs a plain confirmation in the message, such as "I confirm" or أؤكد. Before, any message with the word "confirm" passed, "Do not confirm yet" included. A question, a condition, a refusal or a quoted confirmation ("the letter says: I confirm") is now denied. The gate still reads words only: it does not compare the booking or the dates with the tool call, and the code and the notes say so. All labs were run before and after on the stand-in: no result changed, because every task that writes already says "I confirm".
- Changed: slide `assistant-named-parts` and its notes describe the stricter gate; the stretch of Lab 3.2 points to `assistant.confirms`.
- Changed: the course description no longer says that the tools run "inside a sandbox", and the tool list no longer names one, because no lab runs a sandbox.

## 2027.5.0 (2026-12-20)

The public text promises only what the course has. No lab, data, checkpoint or answer key changed.

- Removed: the supervised entry and exit checks, which had no paper in the course. Their 20% is shared between the other two parts: the capstone repository is now 75% of the result and the live defence 25%. Passing still needs 70% overall and at least 60% on the capstone rubric.
- Changed: the AI policy on Day 1 names Lab 1.4 only as AI-off. The opening notes of Day 3 keep the trace exercise as a warm-up.
- Changed: "guided pre-work" had no material behind it. The README now has a short section "Before Day 1" with the topics to revise, the setup check notebook and the practice questions as a self-check, and the format line says so.

## 2027.4.1 (2026-12-20)

Corrections after a check of every figure and claim against the labs. Slide ids, answer keys, outcomes, data and the way the labs compute are unchanged.

- Corrected (notes, Day 1): going from 6 steps to 12 roughly triples the input of a run, not quadruples (`cost-of-an-agent-run`; Lab 1.3 step 4 now says the input grows faster than the run's length). `assistant-draft-tool-set` says that 2 of the 21 wrong requests called no tool.
- Corrected: the write gate looks for the word "confirm" in the message, not for "I confirm" (`assistant-named-parts`, `labs/assistant.py`); a plan saves nothing when it fails validation (`count-model-calls`); `assistant.run` is seventeen lines; Labs 3.1 to 3.3, 4.2 and 4.4 start from `assistant.py`, the others from a fresh port (notes of `tomorrow-harness`, `assistant-named-parts` and `tomorrow-graph`).
- Labs (wording only, same text in `_src`, the notebook and `solutions`): the Lab 1.1 stretch says what reversing the order can change; Lab 2.1's history holds nineteen tool calls (was fourteen); Lab 3.2 no longer says the capstone asks for its table; Lab 4.3 step 1 no longer asks which tool gives two legs, since each gives one.
- Reworded so that only the key is right, keys unchanged: option A of `checkpoint-2` (Day 1) and option C of `q-retried-write-01`.
- READMEs: the labs run without a key by default; `port_data.py` generates the database, and the circulars and tasks are written by hand; TC-09 is also used in the capstone; the capstone template links to this course's repository; `AGENTS.md` gives the course's present title and code.

## 2027.4.0 (2026-12-16)

- Changed (pacing): every deck now reveals lists, cards, flows, trace events and result cells one press at a time, in speaking order; the speaker notes say what each press shows and what to ask before it.
- Added: `course-map` (the engine course map) after the Day 1 agenda. `recall-tool-call` is now the opening refresher "What this course assumes you know" (token, tool calling, schema, stateless), with "More depth: AE-203" in small text. Removed the four day cards from `four-days-one-agent` (the course map shows the days).
- Changed: each term is defined with `<dfn>` where the room first meets it, and course.json lists the terms the build checks. The Day 1 refresher also defines the system prompt; guardrails are defined on Day 3. Recap callouts for context window and personal data (Day 2), the national data classification levels (Day 3), indirect prompt injection, continuous integration and regression (Day 4). The PDPL, SDK, MCP, A2A, CI and OWASP are spelled out. "Agent" is defined after the Session 4 poll; earlier uses of "shipping agent" mean the person.
- Changed: headings of slides that ask the room to predict are neutral and the result is the last press (`overlapping-tool-descriptions`, `merge-near-twins`, `retried-write-charged-twice`, `steps-multiply`, `tokens-per-turn`, `before-after-table`, `cache-aware-layout`, `which-task-protects`, `count-model-calls`, `smoke-gate`); kickers name the idea, and lab step numbers moved to the notes.
- Changed: Day 1 trimmed to the pace band (3,032 to 2,597 words on the slides): duplicated cards and table rows moved to the notes, and `harness-around-loop` points to the course map for Days 2 to 4.
- Labs (wording only, same text in `_src`, the notebook and `solutions`): Labs 1.1 and 1.2 say "model" or "assistant" where the term agent is not yet defined, and Lab 1.2 no longer uses step budget or memory before their slides; the setup check names the Day 2 and Day 4 programs without their later terms; Labs 1.3 and 3.3 no longer presume another course.
- Labs README: the Arabic course title is now «هندسة الأنظمة التوكيلية: الحلقات والسياق وبيئات التشغيل» (was «هندسة الأنظمة الوكيلية: الحلقات والسياق وأطر التشغيل»), following the glossary. The English title is unchanged.
- Practice bank: `q-step-success-01` says "ten-step runs" (was "ten-step agent runs"); `q-retried-write-01`'s note on option C says "the shipping agent"; keys unchanged.

## 2027.3.0 (2026-12-14)

- Day 1 is now "Tools and the Agent Loop". Its first three sessions teach what only an agent needs, and the opening no longer re-teaches what a language model is (AE-203 owns single calls, structured output and typed tools).
  - Replaced: "One model, three API shapes", "Structured outputs" and "Typed tools with useful errors" with "Designing a tool set" (overlapping tools, routing measured on labelled requests, merging near-twins), "Tool errors and recovery" (useful errors, retrying only transient errors, idempotent writes with a request key, an error budget per run) and "Steps compound: success and cost of a run" (per-step success multiplies, per-step rates from traces, a better step or a shorter chain, what a run costs; one recall slide of AE-203's token prices, AE-312 goes deeper).
  - Labs 1.1 to 1.3 replaced: `D1_1_tool_set`, `D1_2_tool_errors`, `D1_3_compounding`.
- Day 2, session 2: "Retrieval for agents" (owned by AE-304) replaced with "Memory across sessions": what deserves memory, memory as three tools, scope from the session, a capped recall, expiry and forgetting under the PDPL. Lab 2.2 replaced: `D2_2_memory`. Session 3 renamed "Skills and context files".
- Day 2, session 4: new slide `one-server-many-agents`: a standard tool interface lets many agents share one server.
- Day 3, session 4: "Evaluating agents" (owned by AE-303) replaced with "Planning and re-planning": plan as data, validation before running, execution in waves, re-planning after a failure, counting model calls. Lab 3.4 replaced: `D3_4_planning`. The capstone's results over repeated trials now come from the starter's `eval` command, with one recap slide on Day 5; AE-303 teaches the method and is not a prerequisite.
- Outcomes: new LO7 (tool set, error handling, compounding and cost) and LO8 (plan-and-execute against a reactive loop). LO2 adds scoped memory; LO5 reports results over repeated runs with the provided evaluation script.
- Labs: `labs/standin.py` (deterministic stand-ins; Labs 1.1 to 1.3, 2.2 and 3.4 run without a key and print which mode ran), `labs/data/tool_requests.jsonl`, `labs/data/reference/booking_runs.jsonl` (written by `make_diagnostics.py`). Removed: `berth_requests.jsonl`, `position_ablation.jsonl`, `recorded_runs.jsonl`, `tasks/retrieval_eval.jsonl`.
- Capstone: requirement 2 asks for a tool set without overlaps and safe retries; requirement 3 and the rubric row are now "Results over repeated trials".
- Practice bank: 20 items. `q-tool-routing-01` moved to Day 1 session 1 (LO7); `q-position-ablation-01` removed with its slide; 19 items added.
- Sources: Yao et al. (ReAct), Wang et al. (Plan-and-Solve), Kim et al. (LLM Compiler), Packer et al. (MemGPT), the IETF Idempotency-Key draft. Removed: Liu et al., Lost in the Middle (its slide left with the retrieval session).
- Case names: the case organisation is described ("a port authority on a fictional coast", then "the port authority") instead of named, and no real sea is named; its assistant is "the booking assistant" (مساعد حجز الأرصفة), no longer named. The three shipping lines are coded L1 to L3: agent codes `L1-4417`, `L2-2290` and `L3-8805`, vessels such as `L1 Falcon` and `L2 Tide`, contact emails at `l1-shipping.example` to `l3-shipping.example`; the mail domains are `port-authority.example` and, in the planted circular, `port-authority-audit.example.net`. Files named after the case are renamed: the reference agent is `labs/assistant.py` (`import assistant`), its context file and skills are in `labs/data/assistant/`, the MCP server is `labs/servers/port_mcp.py` (server `port-circulars`); six slide ids are renamed too (`port-authority-case`, `assistant-three-services`, `assistant-draft-tool-set`, `session-ends-assistant-forgets`, `assistant-context-file`, `assistant-named-parts`). `data/port.sqlite` and `data/reference/long_task_history.json` were regenerated with the same seed and call order. The changed strings move some token figures. Day 1, Lab 1.1 table (chars / 3.5 estimate): 1,172, 1,454 and 968 (were 1,173, 1,455 and 969). Day 2, Lab 2.1 (open tokenizer): tool definitions 1,754 (was 1,755), first and last request 2,022 and 6,665 (were 2,030 and 6,691), first turn over the 4,000-token budget 10 (was 9), history 5,389 to 4,138 after offloading and to 3,018 after compaction (were 5,414, 4,150 and 3,027).
- Review fixes: Lab 3.3 runs without a key on a scripted booking assistant (`standin.BookingStandIn`: it books what the message asks for and, after a failed verification, moves the booking to the first window from `find_windows`); the port, the tools and the check stay real. Labs 1.1 to 1.3, 2.2, 3.3 and 3.4 now run without a key. The local setup now clones into `ae-302/labs` (was `agentic-ai/labs`), and `labs/.env.example`, which the setup steps copy, is added. Token figures now say how they were counted: Lab 1.1's table and Lab 2.2's recall figures are the characters ÷ 3.5 estimate a local uv install prints (the notes give the open tokenizer's counts too), and Lab 2.1 and 2.3 figures are open tokenizer counts (the notes give the estimate); the cache-layout figures are re-measured (12 of 188 and 186 of 188 shared tokens, were 12 and 193 of 195). Days 3 and 4 explain more on their slides, and Day 4 adds `handover-contract` (hand over the question and the required facts) and `delegation-as-task` (a task with a status between services, A2A). Slides that touch a neighbour's topic now name it: `cache-aware-layout` (AE-312), `three-legs` (AE-308), `smoke-gate` (AE-303). The notes of the request-key slide say what a key derived from the arguments cannot tell apart, and what the IETF draft recommends.
- Review fixes (stand-ins): every lab now runs end to end without a key, and that is the default. `standin.ScriptedModel` answers `agentkit.chat` (and, through `standin.async_client()`, the Agents SDK in Lab 3.2): it follows a rule only when the rule is in its prompt, obeys instructions it reads in tool results, repeats a call whose error says only "failed", reads back offloaded results it must quote, and keeps short notes of the fields a question names, so Labs 1.4, 2.1, 2.3, 2.4, 3.1, 3.2, 4.2, 4.3 and 4.4 still show their point; the port, the tools, the guards and the graders stay real. A model is now an explicit option: `AGENT_LIVE=1` with a key (`AGENT_STANDIN=1` still forces the stand-ins); the setup check, `.env.example`, the labs README, the CI template and the lab summaries say so. Slides that show lab figures say which come from the stand-in, and the figures that moved are updated: the T05 trace and the vessel_position stop (Day 1), Lab 2.1's before-and-after table, now filled in, and the skill and discovery traces (Day 2), a stand-in column for `which-task-protects` and `sdk_client()` in Lab 3.2 (Day 3), Lab 4.2's pair against single (2 of 6 against 6 of 6), Lab 4.3, and the smoke gate's failing tasks, now T10 and T11 (Day 4). `MCPBridge` sends a stdio server's log to the process's stderr, or nowhere, when the notebook's stderr has no file descriptor (Lab 2.4 failed under some Windows kernels). Day 1's two cost slides (`context-resent-every-step`, `cost-of-an-agent-run`) are folded into one recall slide, `cost-of-an-agent-run`, that cites AE-203 and AE-312.

## 2027.2.0 (2026-11-24)

- Added: `overlapping-tool-descriptions` and `measure-tool-routing` (day 1, session 3): telling overlapping tool descriptions apart and counting tool-routing errors on labelled requests.
- Added: `answer-ignores-middle` and `position-ablation` (day 2, session 2): an answer that ignores evidence in the middle of a long context while retrieval is healthy, diagnosed with a position ablation.
- Added: `labs/_tools/make_diagnostics.py` and the two synthetic logs it writes in `labs/data/reference/`.
- Added: two practice questions in `assessments/bank.json`.
- Tightened: `typed-arguments` (day 1) and the notes of `vector-search` (day 2).
- Sources: Liu et al., Lost in the Middle.
