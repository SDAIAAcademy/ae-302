<!-- academy:title -->
# Agentic Systems Engineering: Loops, Context and Harnesses

AI Engineering Track · SDAIA Academy · AE-302 · Level 300

Build an agent as a model in a loop calling typed tools, with most of the engineering in the harness

Participants build an agent as a model in a loop calling typed tools, with most of the engineering in the harness. For a fictional port authority they design a tool set and its error handling, measure how steps compound, write the loop from scratch, budget the context, add a memory across sessions, a context file, a skill and a Model Context Protocol (MCP) server, compare an agent SDK with their own harness, plan and re-plan, gate bookings in a checkpointed state graph, and ship a traced and contained agent behind an API.

**Format:** Intensive: 4 teaching days of four sessions and a capstone day, with a short revision list before Day 1 and a tracked follow-up task

**Course page:** https://sdaiaacademy.github.io/ae-302/
<!-- /academy:title -->

The whole course follows one case study: **a port authority on a fictional coast** (هيئة موانئ على ساحل خيالي, the case
organisation), and **its booking assistant** (مساعد حجز الأرصفة), which participants build. The port has three services: a
berth schedule, bilingual tariff circulars and a booking service with write actions. All data is synthetic: `labs/port_data.py` generates
the database with a fixed seed, and the circulars and tasks are written by hand. One circular, TC-09, carries a planted instruction for the
security lab.

Every lab runs without a key on scripted stand-ins, the default, or with a key on a free hosted model (OpenRouter by
default), on a laptop CPU with [uv](https://docs.astral.sh/uv/) or
on Google Colab. Nothing downloads a model. See [labs/README.md](labs/README.md).

<!-- academy:units -->
## Units

| Unit | Title | Sessions | Slides |
|---|---|---|---|
| Day 1 | Tools and the Agent Loop | Designing a tool set; Tool errors and recovery; Steps compound: success and cost of a run; The agent loop from scratch | [`slides/day1.html`](slides/day1.html) |
| Day 2 | Context Engineering | Context as a budget; Memory across sessions; Skills and context files; Model Context Protocol | [`slides/day2.html`](slides/day2.html) |
| Day 3 | Harness and Loop | Anatomy of a harness; Agent SDKs and hosted agents; Loop engineering; Planning and re-planning | [`slides/day3.html`](slides/day3.html) |
| Day 4 | Graph and Production | State graphs with checkpoints; Several agents, code, and ways to add a capability; Securing agents; Production | [`slides/day4.html`](slides/day4.html) |
| Capstone | Capstone: a research agent and its defence |  | [`slides/day5.html`](slides/day5.html) |
<!-- /academy:units -->

<!-- academy:labs -->
## Labs

Every lab is a notebook in `labs/`. Open it in Google Colab from the course page, or run it locally with `uv`. Exercises raise `NotImplementedError` until they are done; the reference versions are in `labs/solutions/`.

| | Session | Lab | File |
|---|---|---|---|
| 1.1 | Day 1 · Session 1 | Measuring a tool set | [`D1_1_tool_set.ipynb`](labs/D1_1_tool_set.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_1_tool_set.ipynb) |
| 1.2 | Day 1 · Session 2 | Tool errors, retries and request keys | [`D1_2_tool_errors.ipynb`](labs/D1_2_tool_errors.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_2_tool_errors.ipynb) |
| 1.3 | Day 1 · Session 3 | Success and cost from 400 recorded runs | [`D1_3_compounding.ipynb`](labs/D1_3_compounding.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_3_compounding.ipynb) |
| 1.4 | Day 1 · Session 4 | The agent loop from scratch | [`D1_4_agent_loop.ipynb`](labs/D1_4_agent_loop.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_4_agent_loop.ipynb) |
| 2.1 | Day 2 · Session 1 | Context as a budget | [`D2_1_context_budget.ipynb`](labs/D2_1_context_budget.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_1_context_budget.ipynb) |
| 2.2 | Day 2 · Session 2 | A memory that survives sessions | [`D2_2_memory.ipynb`](labs/D2_2_memory.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_2_memory.ipynb) |
| 2.3 | Day 2 · Session 3 | A context file and a tariff skill | [`D2_3_context_skills.ipynb`](labs/D2_3_context_skills.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_3_context_skills.ipynb) |
| 2.4 | Day 2 · Session 4 | An MCP server over the circular store | [`D2_4_mcp.ipynb`](labs/D2_4_mcp.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_4_mcp.ipynb) |
| 3.1 | Day 3 · Session 1 | Remove one harness part | [`D3_1_harness_teardown.ipynb`](labs/D3_1_harness_teardown.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_1_harness_teardown.ipynb) |
| 3.2 | Day 3 · Session 2 | An agent SDK against your own loop | [`D3_2_agents_sdk.ipynb`](labs/D3_2_agents_sdk.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_2_agents_sdk.ipynb) |
| 3.3 | Day 3 · Session 3 | Verification inside the loop | [`D3_3_loop_engineering.ipynb`](labs/D3_3_loop_engineering.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_3_loop_engineering.ipynb) |
| 3.4 | Day 3 · Session 4 | Plan, validate, execute, re-plan | [`D3_4_planning.ipynb`](labs/D3_4_planning.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_4_planning.ipynb) |
| 4.1 | Day 4 · Session 1 | A booking graph with an approval gate | [`D4_1_booking_graph.ipynb`](labs/D4_1_booking_graph.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_1_booking_graph.ipynb) |
| 4.2 | Day 4 · Session 2 | Two agents, then five ways to quote | [`D4_2_multi_agent.ipynb`](labs/D4_2_multi_agent.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_2_multi_agent.ipynb) |
| 4.3 | Day 4 · Session 3 | A planted instruction, one leg removed | [`D4_3_security.ipynb`](labs/D4_3_security.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_3_security.ipynb) |
| 4.4 | Day 4 · Session 4 | Behind an API, traced, gated in CI | [`D4_4_ship_it.ipynb`](labs/D4_4_ship_it.ipynb) · [Open in Colab](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_4_ship_it.ipynb) |
<!-- /academy:labs -->

## Before Day 1

Revise two topics the course assumes: building an application on a language model (AE-203), and typed Python that calls a
web API and reads JSON. Run
[`labs/00_setup_check.ipynb`](labs/00_setup_check.ipynb) once. Then try some questions on the [practice page](https://sdaiaacademy.github.io/ae-302/practice.html) as a self-check: no marks.

## Capstone

A research agent over the port's synthetic documents, built on the starter in [labs/capstone/](labs/capstone/) or on
your own harness. You publish it in a public repository whose README reports:

- success over repeated trials;
- cost per completed task;
- the containment design.

Then you defend it for eight minutes: you run the agent on a task the assessor supplies and explain one failure from its
trace.

## Repository

```
course.json   the course manifest: outcomes, days, sessions, labs, capstone, tools, sources
slides/       one deck per day; the engine builds them into the course site
labs/         notebooks and their solutions, the port (port.py, data/), the reference agent (assistant.py),
              the helper module (agentkit.py), the MCP server (servers/), the CI smoke evaluation (ci/), the capstone kit
```

Build and check with the Academy engine: `node academy.mjs check`, `node academy.mjs build`.

<!-- academy:tools -->
## Tools

Each line is a capability; the examples are interchangeable.

- **Language model access:** a locally served open-weight model, a free hosted open-weight model, any commercial API
- **Agent framework with state graphs and checkpoints:** LangGraph, Pydantic AI with its graph library
- **Agent SDK for the comparison:** smolagents, OpenAI Agents SDK, Google Agent Development Kit
- **Protocol server SDK:** official Model Context Protocol Python SDK, FastMCP
- **Tracing and evaluation:** OpenTelemetry with Langfuse, Arize Phoenix, Inspect
- **API service and continuous integration:** FastAPI, GitLab CI, GitHub Actions
<!-- /academy:tools -->

<!-- academy:sources -->
## Sources

### Agents, tools and context

- [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)
- [Anthropic: Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents)
- [Anthropic: Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- [AGENTS.md, the context-file convention](https://agents.md/)
- [Yao et al.: ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629)
- [Wang et al.: Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models](https://arxiv.org/abs/2305.04091)
- [Kim et al.: An LLM Compiler for Parallel Function Calling](https://arxiv.org/abs/2312.04511)
- [Packer et al.: MemGPT: Towards LLMs as Operating Systems](https://arxiv.org/abs/2310.08560)
- [IETF HTTPAPI working group: The Idempotency-Key HTTP Header Field (Internet-Draft)](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)
- [Agent Skills specification](https://agentskills.io/specification)
- [Anthropic: Programmatic tool calling](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling)
- [Anthropic: Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp)

### Harnesses, SDKs and evaluation

- [Birgitta Böckeler: Harness engineering](https://martinfowler.com/articles/harness-engineering.html)
- [OpenAI Agents SDK documentation](https://openai.github.io/openai-agents-python/)
- [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- [OpenAI Agents SDK: tools, with agents as tools](https://openai.github.io/openai-agents-python/tools/)
- [Claude Code: subagents](https://code.claude.com/docs/en/sub-agents)

### Protocols and several agents

- [Model Context Protocol: versioning](https://modelcontextprotocol.io/specification/versioning)
- [MCP Python SDK v2: migration guide](https://py.sdk.modelcontextprotocol.io/v2/migration/)
- [Agent2Agent (A2A) protocol](https://a2a-protocol.org/)
- [Anthropic: How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- [Cognition: Don't build multi-agents](https://cognition.ai/blog/dont-build-multi-agents)
- [Model Context Protocol: client best practices](https://modelcontextprotocol.io/docs/2026-07-28/develop/clients/client-best-practices)
- [Universal Tool Calling Protocol (UTCP)](https://www.utcp.io/)

### Security and governance

- [OWASP GenAI Security Project: Top 10 for Agentic Applications for 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)
- [Simon Willison: The lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)
- [Simon Willison: The dual LLM pattern](https://simonwillison.net/2023/Apr/25/dual-llm-pattern/)
- [Debenedetti et al.: Defeating prompt injections by design (CaMeL)](https://arxiv.org/abs/2503.18813)
- [SDAIA: national data and AI regulations, including the PDPL](https://sdaia.gov.sa/)
- [smolagents: Secure code execution](https://huggingface.co/docs/smolagents/tutorials/secure_code_execution)
<!-- /academy:sources -->
