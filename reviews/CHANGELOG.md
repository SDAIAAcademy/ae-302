# Changes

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

## 2027.2.0 (2026-11-24)

- Added: `overlapping-tool-descriptions` and `measure-tool-routing` (day 1, session 3): telling overlapping tool descriptions apart and counting tool-routing errors on labelled requests.
- Added: `answer-ignores-middle` and `position-ablation` (day 2, session 2): an answer that ignores evidence in the middle of a long context while retrieval is healthy, diagnosed with a position ablation.
- Added: `labs/_tools/make_diagnostics.py` and the two synthetic logs it writes in `labs/data/reference/`.
- Added: two practice questions in `assessments/bank.json`.
- Tightened: `typed-arguments` (day 1) and the notes of `vector-search` (day 2).
- Sources: Liu et al., Lost in the Middle.
