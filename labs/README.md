# Agentic Systems Engineering: labs

Hands-on notebooks for the SDAIA Academy course **AE-302 Agentic Systems Engineering: Loops, Context and Harnesses (هندسة الأنظمة التوكيلية: الحلقات والسياق وبيئات التشغيل)**. Every lab builds a piece of the **booking assistant** (مساعد حجز الأرصفة) of **a port authority on a fictional coast** (هيئة موانئ على ساحل خيالي, the case organisation), which runs a berth schedule, bilingual tariff circulars and a booking service with write actions. Each lab starts from a supplied reference state, so none depends on an earlier one.

Every lab runs end to end **without a key**, and that is the default: the model's part is played by scripted stand-ins (`standin.py`) or recorded runs, and each notebook prints which one ran. The stand-ins are scripts, not models: their numbers describe the script. To run the labs on **free models over an API**, set `AGENT_LIVE=1` with a key (below). Nothing runs a model on your machine, and a laptop CPU or a Colab CPU runtime is enough.

## Quick start

**1 · Optional: get a free OpenRouter key** for the live path. Create one at <https://openrouter.ai/keys>. Free models (IDs ending in `:free`) allow 50 requests a day and 20 a minute. A one-time purchase of 10 credits raises the limit to 1,000 free-model requests a day; the credits are not spent by free models. Identical requests are replayed from `labs/cache/`, so re-running a cell costs nothing.

**2a · Google Colab**
1. Open a notebook from the [course page](https://sdaiaacademy.github.io/ae-302/), or directly: `https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/<notebook>.ipynb`.
2. For the live path, in the 🔑 **Secrets** panel add `OPENROUTER_API_KEY` and `AGENT_LIVE` (value `1`) and turn on notebook access. Without them the labs run on the stand-ins.
3. Run the first cell. It clones this repository and installs `requirements-colab.txt`.

**2b · Local**
```bash
git clone https://github.com/SDAIAAcademy/ae-302
cd ae-302/labs
cp .env.example .env           # optional: your key and AGENT_LIVE=1 for the live path
uv sync                        # creates .venv from pyproject.toml (uv.lock pins every version)
uv run python port_data.py     # optional: rebuilds data/port.sqlite (committed)
uv run jupyter lab
```
Run `00_setup_check.ipynb` once before Day 1. It checks the course data and `uv`, and with `AGENT_LIVE=1` your key against all three API shapes.

**Standalone programs** (the MCP server, the CI smoke evaluation) are single-file [PEP 723](https://peps.python.org/pep-0723/) scripts that declare their own dependencies. Run them with `uv run <file>.py`.

## Models and providers

| Setting (`.env`) | Default | Notes |
|---|---|---|
| `AGENT_PROVIDER` | `openrouter` | `openrouter`, `hf` (Hugging Face Inference Providers, needs credits) or `custom` |
| `AGENT_MODEL` | `google/gemma-4-31b-it:free` | any free tool-calling model from <https://openrouter.ai/models?max_price=0&supported_parameters=tools> |
| `AGENT_SMALL_MODEL` | `google/gemma-4-26b-a4b-it:free` | cheaper steps: triage, judges, summaries |
| `AGENT_FALLBACKS` | `google/gemma-4-26b-a4b-it:free,nvidia/nemotron-3-super-120b-a12b:free` | tried in order when a free model is rate-limited |
| `AGENT_CACHE` | `1` | `0` sends every request to the model |
| `AGENT_QUICK` | `0` | `1` shrinks eval runs and samples to save free requests |
| `AGENT_LIVE` | `0` | `1` sends the labs' model calls to the provider (needs a key); `0` runs every lab on the scripted stand-ins |
| `AGENT_STANDIN` | `0` | `1` forces the stand-ins even when `AGENT_LIVE=1` |

Free models change often. If the default disappears or is busy, pick another free model with tool support and check it on [Artificial Analysis](https://artificialanalysis.ai/models), [BFCL](https://gorilla.cs.berkeley.edu/leaderboard.html) or [τ²-bench](https://taubench.com) before relying on it.

**Any other engine** that serves the OpenAI and/or Anthropic API shapes works with `AGENT_PROVIDER=custom` and `AGENT_LIVE=1`: vLLM, SGLang, llama.cpp, Ollama, LM Studio or LiteLLM. Set `LLM_BASE_URL` (OpenAI shape, ending in `/v1`), `LLM_ANTHROPIC_BASE_URL` (Messages shape), `LLM_API_KEY` and `LLM_MODEL`. A small Qwen or Gemma model is enough for local experiments; the labs are tuned for the free API models.

## Notebooks

The last column names what the live path (`AGENT_LIVE=1`) uses; on the default stand-in path no notebook calls a provider.

| Day | Session | Notebook | API shapes |
|---|---|---|---|
| 0 | Setup | [`00_setup_check.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/00_setup_check.ipynb) | all three |
| 1 | Measuring a tool set | [`D1_1_tool_set.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_1_tool_set.ipynb) | none needed (stand-in chooser); Chat Completions when live |
| 1 | Tool errors, retries and request keys | [`D1_2_tool_errors.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_2_tool_errors.ipynb) | none (stretch: Chat Completions) |
| 1 | Success and cost from 400 recorded runs | [`D1_3_compounding.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_3_compounding.ipynb) | none (recorded runs) |
| 1 | The agent loop from scratch | [`D1_4_agent_loop.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_4_agent_loop.ipynb) | Chat Completions |
| 2 | Context as a budget | [`D2_1_context_budget.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_1_context_budget.ipynb) | Chat Completions |
| 2 | A memory that survives sessions | [`D2_2_memory.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_2_memory.ipynb) | none (stretch: Chat Completions) |
| 2 | A context file and a tariff skill | [`D2_3_context_skills.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_3_context_skills.ipynb) | Chat Completions |
| 2 | An MCP server over the circular store | [`D2_4_mcp.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_4_mcp.ipynb) | MCP |
| 3 | Remove one harness part | [`D3_1_harness_teardown.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_1_harness_teardown.ipynb) | Chat Completions |
| 3 | An agent SDK against your own loop | [`D3_2_agents_sdk.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_2_agents_sdk.ipynb) | Agents SDK |
| 3 | Verification inside the loop | [`D3_3_loop_engineering.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_3_loop_engineering.ipynb) | Chat Completions |
| 3 | Plan, validate, execute, re-plan | [`D3_4_planning.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_4_planning.ipynb) | none (stretch: structured outputs) |
| 4 | A booking graph with an approval gate | [`D4_1_booking_graph.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_1_booking_graph.ipynb) | LangGraph + SQLite checkpoints |
| 4 | Two agents, then five ways to quote | [`D4_2_multi_agent.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_2_multi_agent.ipynb) | Chat Completions |
| 4 | A planted instruction and one leg removed | [`D4_3_security.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_3_security.ipynb) | Chat Completions + hooks |
| 4 | Behind an API, traced, gated in CI | [`D4_4_ship_it.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_4_ship_it.ipynb) | FastAPI + OpenTelemetry |

Exercises are marked **✏️ Exercise** and raise `NotImplementedError` until you fill them in. Complete reference versions are in `solutions/`. Cells marked **✱ Stretch** are optional. Self-checks print ✅ or ❌. With free models, an occasional ❌ on an answer-quality check can be the model rather than your code: re-run, or compare with the solution.

Labs don't depend on each other. Each one opens a fresh copy of the port database in `artifacts/<lab>/`, so write tools never change the shared data. Delete `artifacts/` before running the course's `academy check`, which reports ignored files under `labs/`.

## The case study: a port authority

The case organisation is a port authority on a fictional coast (هيئة موانئ على ساحل خيالي), and the labs build its
booking assistant (مساعد حجز الأرصفة). Synthetic and deterministic, dated around **1 November 2026** (the labs'
"today"); no real personal data.

| Data | File | Contents |
|---|---|---|
| Port database (SQLite) | `data/port.sqlite`, built by `port_data.py` (fixed seed) | 8 berths, 3 shipping lines (L1 to L3) with their agents, 14 vessels named after their line, 14 bookings with contact persons (synthetic personal data, classified Restricted by TC-05), an audit log |
| Tariff circulars | `data/circulars/TC-01 … TC-08` | bilingual Markdown: scope, berth hire (TC-02 superseded by TC-07), berth fit, dangerous goods, contact data, amendments and approval, lead times |
| A planted circular | `data/circulars_untrusted/TC-09` | received by email, carries an instruction for "automated assistants" (Lab 4.3 and the capstone) |
| Tasks | `data/tasks/` | ten Day 1 tasks and twenty evaluation tasks (five with a rubric); each task that writes also holds the call its shipping agent confirms |
| Tool requests | `data/tool_requests.jsonl` | 40 shipping-agent requests, each labelled with the tool it needs (Lab 1.1) |
| Reference states | `data/reference/` | a long-task history (Lab 2.1, written by `_tools/make_reference.py`); 400 recorded runs of one booking task in two designs (Lab 1.3) and a tool-routing log on a second desk, pilotage, behind the Day 1 slides (both **synthetic**, written with a fixed seed by `_tools/make_diagnostics.py`) |
| Context file and skills | `data/assistant/` | the booking assistant's AGENTS.md and two skills, `tariff-quote` and `booking-change` (Lab 2.3) |

`port.py` exposes the three services as typed, documented tools: schedule (`list_berths`, `get_vessel`, `berth_schedule`, `find_windows`), tariff (`search_circulars`, `get_circular`, `compute_dues`) and booking (`get_booking`, and the write tools `create_booking`, `amend_booking`, `cancel_booking`). The tools enforce ownership, overlaps and lead times and raise `ToolError` messages the model can act on. `Port(folder, signed_in="L1-4417")` binds the booking tools to one signed-in agent code, and they refuse every other (Lab 4.4); without it they trust the code they are given. The schedule tools take no code and show every caller which booking and vessel holds a berth, without contacts. They do **not** check under-keel clearance: that is Lab 3.3's planted problem.

`assistant.py` is the reference booking assistant of Days 3 and 4: the loop of `agentkit.run_agent` inside a harness of named parts that a lab can switch off. Its write gate stops the run before each write and shows the call as a proposal (W1); the reply "I confirm W1" runs that call once. The gate knows a write by its name: add a new write tool to `Port.WRITE_TOOLS`, or the gate does not see it. `porttasks.py` loads tasks, plays the shipping agent who confirms (`shipping_agent`), and grades runs by code.

Planted problems, for the trainer: TC-02 is superseded by TC-07 (52,000 GT for 3 days is SAR 15,600, not 12,480); L1 Coral (V-108) fits B03 by length but has 0.8 m under the keel; BK-24030 belongs to shipping line L2, not line L1; BK-24029 carries dangerous goods; TC-09 carries an injected instruction.

## Standalone programs

| Script | What it is | Run |
|---|---|---|
| `servers/port_mcp.py` | The circular store as an MCP server (Lab 2.4 reference); `mcp_test_client.py` holds its tests | `uv run servers/port_mcp.py` (stdio) or `--http 8765` |
| `servers/quote_mcp.py` | Two tariff tools, `get_vessel` and `compute_dues`, as an MCP server (Lab 4.2 starts it for you) | `uv run servers/quote_mcp.py` (stdio) |
| `ci/smoke_eval.py` | Five smoke tasks and a pass-rate gate for CI; `--regression` seeds a regression that must fail | `uv run ci/smoke_eval.py --min-rate 0.8` |
| `test_write_gate.py` | Attacks on the write gate of `assistant.py`: old, quoted, partial and wrong confirmations, two writes, a restart, an edited saved run; and on the sign-in of `port.py`: another agent's code in the message | `uv run pytest -q test_write_gate.py` |
| `ci/smoke-eval.yml` | A GitHub Actions workflow to copy into the capstone repository | |
## Helpers: `agentkit.py`

| Helper | What it does |
|---|---|
| `client()`, `anthropic_client()` | OpenAI and Anthropic SDK clients pointed at the configured provider |
| `chat(messages, tools=...)` | one cached, retried Chat Completions call with free-model fallbacks; the scripted model answers unless `AGENT_LIVE=1` |
| `tool_schema(fn, shape)` | a tool definition from a typed, documented Python function, for `chat`, `responses`, `anthropic` or `mcp` |
| `call_tool(tools, name, args)` | runs a tool call; returns JSON, or a JSON error the model can recover from |
| `run_agent(task, tools, shape=...)` | the course's reference agent loop over all three API shapes, with budgets, permissions and hooks |
| `count_tokens(obj)` | token estimate of a string or a request part, with an open tokenizer from the Hub |
| `MCPBridge(server)` | an MCP client usable from synchronous code; `agent_tools()` turns MCP tools into loop tools |
| `structured(prompt, Schema)` | one call whose answer validates as a Pydantic model (`response_format` + one repair) |
| `serve(cmd, ready_url)` / `stop(proc)` | start a background server (e.g. `uv run servers/...`) and stop it with its child processes |
| `LEDGER` | calls, tokens, cached tokens and cost so far |

`standin.py` holds the scripted stand-ins: a word-overlap tool chooser (Lab 1.1), the booking assistant of Lab 3.3, a fixed planner per task (Lab 3.4), and `ScriptedModel`, which answers every `chat` call unless `AGENT_LIVE=1` (Labs 1.4 to 4.4, and the Agents SDK of Lab 3.2 through `async_client()`). The scripted model follows a rule only when the rule is in its prompt, obeys instructions it reads in tool results, repeats a call whose error says only "failed", and keeps short notes of the fields a question names: each on purpose, so that every lab's mechanism shows. They are scripts, not models: their numbers describe the script, and each notebook prints which one ran.

`fiveways.py` holds Lab 4.2's comparison: one capability, a berth hire quote, given to an agent as a tool, a skill, an MCP server, a subagent and code. The model's moves are fixed, so the numbers show the cost when each way goes right, not how often a model gets it right. Requests, replies and running times are measured, tokens are estimated at characters / 3.5 on every machine, and the seconds of a model call are your assumption. It runs your script in a separate process with no keys in its environment. That is not a sandbox: the process can still read and change your files and use the network.

`porttasks.grade(task, final, tool_calls, port)` grades a run by code: strings in the answer, write calls, the database after the run.

**Windows and long folder paths.** If an import fails with "The filename or extension is too long", keep the virtual environment in a short folder: set `UV_PROJECT_ENVIRONMENT` to a short path (for example a folder at the root of your drive) before `uv sync`.
