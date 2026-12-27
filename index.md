---
course: "Agentic Systems Engineering: Loops, Context and Harnesses"
code: "AE-302"
version: "2027.8.0"
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/ae-302/index.html"
---

# Agentic Systems Engineering: Loops, Context and Harnesses

AI Engineering Track · 4 teaching days + capstone day · 26 hours · Level 300

Build an agent as a model in a loop calling typed tools, with most of the engineering in the harness

Participants build an agent as a model in a loop calling typed tools, with most of the engineering in the harness. For a fictional port authority they design a tool set and its error handling, measure how steps compound, write the loop from scratch, budget the context, add a memory across sessions, a context file, a skill and a Model Context Protocol (MCP) server, compare an agent SDK with their own harness, plan and re-plan, gate bookings in a checkpointed state graph, and ship a traced and contained agent behind an API.

**Who it is for:** Practitioners: developers and engineers who already build applications on language models and now need agents that are measured, contained and shipped.

**Format:** Intensive: 4 teaching days of four sessions and a capstone day, with a short revision list before Day 1 and a tracked follow-up task

## The case study

**A port authority.** The case organisation is a fictional port authority with three services: a berth schedule, bilingual tariff circulars and a booking service with write actions. Participants build its booking assistant as a model in a loop calling typed tools: a tool set safe to retry, the loop from scratch, a context budget, a memory across sessions, a context file, a tariff skill and an MCP server over the circulars, an SDK comparison, a check of every booking against the schedule, a plan that is checked before it runs, a booking graph that pauses for the duty harbour master at a risk threshold, an injection attack and its containment, and an API service gated in CI. All data is synthetic; the database is generated with a fixed seed.

## The course

### Day 1: Tools and the Agent Loop

Slides: https://sdaiaacademy.github.io/ae-302/slides/day1.md

- **Session 1: Designing a tool set**
  - Explain why overlapping tool descriptions cause wrong-tool selection
  - Rewrite tool descriptions and merge near-twin tools
  - Measure the routing error rate and the tokens tool definitions add to every call
  - [Lab 1.1: Measuring a tool set](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_1_tool_set.ipynb)
- **Session 2: Tool errors and recovery**
  - Sort tool errors into fix the arguments, retry, or change course
  - Make a write tool safe to retry with a request key
  - Stop a stuck run with an error budget per run
  - [Lab 1.2: Tool errors, retries and request keys](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_2_tool_errors.ipynb)
- **Session 3: Steps compound: success and cost of a run**
  - Compute run success from per-step success measured in traces
  - Compare fixing a weak step with shortening the chain
  - Estimate the token cost of a run as its context grows step by step
  - [Lab 1.3: Success and cost from 400 recorded runs](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_3_compounding.ipynb)
- **Session 4: The agent loop from scratch**
  - Write an agent loop without a framework or AI assistance
  - Bound it with a step budget and explicit stop rules
  - Grade it on ten tasks from their traces
  - [Lab 1.4: The agent loop from scratch](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D1_4_agent_loop.ipynb)

### Day 2: Context Engineering

Slides: https://sdaiaacademy.github.io/ae-302/slides/day2.md

- **Session 1: Context as a budget**
  - Measure tokens per turn on a long agent task
  - Offload large tool results to files the agent can page through
  - Compact old turns into notes without losing what the answer needs
  - [Lab 2.1: Context as a budget](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_1_context_budget.ipynb)
- **Session 2: Memory across sessions**
  - Decide what an agent should remember and what it should read from a tool
  - Scope memory to the authenticated agent, never to a tool argument
  - Cap what is recalled, expire old memories and forget on request
  - [Lab 2.2: A memory that survives sessions](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_2_memory.ipynb)
- **Session 3: Skills and context files**
  - Write a short context file for an agent
  - Package a procedure as a skill with an index line
  - Show staged loading of a skill in a trace
  - [Lab 2.3: A context file and a tariff skill](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_3_context_skills.ipynb)
- **Session 4: Model Context Protocol**
  - Explain why a standard tool interface lets many agents share one server
  - Build an MCP server with tools and resources and pass a provided test client
  - Connect an agent through capability discovery, with a trace
  - [Lab 2.4: An MCP server over the circular store](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D2_4_mcp.ipynb)

### Day 3: Harness and Loop

Slides: https://sdaiaacademy.github.io/ae-302/slides/day3.md

- **Session 1: Anatomy of a harness**
  - Name the parts of an agent harness and what each protects
  - Remove one part from a working agent and measure the effect
  - Read from paired traces where two runs part ways
  - [Lab 3.1: Remove one harness part](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_1_harness_teardown.ipynb)
- **Session 2: Agent SDKs and hosted agents**
  - Rebuild an agent on an agent SDK with a free model
  - Grade the SDK agent on the same tasks as the own loop
  - Compare code size, traces and control
  - [Lab 3.2: An agent SDK against your own loop](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_2_agents_sdk.ipynb)
- **Session 3: Loop engineering**
  - Write a check of agent actions against the rules
  - Keep the loop running while the check fails, within a budget
  - Compare outcomes with and without verification
  - [Lab 3.3: Verification inside the loop](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_3_loop_engineering.ipynb)
- **Session 4: Planning and re-planning**
  - Validate a plan with code before any step runs
  - Execute independent steps together and re-plan after a failed step
  - Compare model calls and tokens with the reactive loop
  - [Lab 3.4: Plan, validate, execute, re-plan](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D3_4_planning.ipynb)

### Day 4: Graph and Production

Slides: https://sdaiaacademy.github.io/ae-302/slides/day4.md

- **Session 1: State graphs with checkpoints**
  - Model a booking flow as a state graph with checkpoints
  - Pause at an approval interrupt and resume after approval or rejection
  - Survive a restart without repeating work
  - [Lab 4.1: A booking graph with an approval gate](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_1_booking_graph.ipynb)
- **Session 2: Several agents, code, and ways to add a capability**
  - Delegate to a second agent and check what the handover loses
  - Let one script call the tools, and say what must contain it
  - Choose between five ways to add a capability by tokens, latency and upkeep
  - [Lab 4.2: Two agents, then five ways to quote](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_2_multi_agent.ipynb)
- **Session 3: Securing agents**
  - Map the three legs of an injection risk for every tool
  - Reproduce a seeded prompt injection that leaks Restricted data
  - Contain it by removing one leg, and log the failed attempt
  - [Lab 4.3: A planted instruction, one leg removed](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_3_security.ipynb)
- **Session 4: Production**
  - Serve an agent behind an API with keys and budgets
  - Trace requests and tool calls with spans
  - Gate a release with a smoke evaluation that fails on a seeded regression
  - [Lab 4.4: Behind an API, traced, gated in CI](https://colab.research.google.com/github/SDAIAAcademy/ae-302/blob/main/labs/D4_4_ship_it.ipynb)

### Capstone: Capstone: a research agent and its defence

Slides: https://sdaiaacademy.github.io/ae-302/slides/day5.md

## Capstone

An individual research agent over the synthetic documents of the port authority of the case study, built on the course starter (labs/capstone/) or an own harness: at least three tools with one over MCP, a context rule, step and cost budgets, and a human approval on every write. It is run on at least 15 tasks over five trials on two configurations with the starter's evaluation script, and contained by removing one leg of private data, untrusted content and exit path, with a logged injection run in which exfiltration fails.

**What you submit:** A public repository whose README reports the evaluation script's results over repeated trials (pass^5, pass@5 and cost per completed task), the tool set, the context and planning design, and the containment design, with the per-run results, the injection log and timestamped agent transcripts committed. Then an eight-minute live defence: the participant runs the agent on a task the assessor supplies and explains one failure from its trace.

**Rubric:**

- Working agent: 25%
- Context and harness design: 20%
- Results over repeated trials: 20%
- Containment: 20%
- Reproducibility: 15%

## Outcomes

- **LO1** Implement a tool-calling agent loop without a framework, with typed tool schemas, a step budget and explicit completion criteria, given three synthetic port services and ten tasks (Applied) Evidence: a loop that completes at least seven tasks, with a trace per run
- **LO2** Apply compaction, offloading of tool results, staged loading of skills and a scoped memory across sessions, and measure the effect on tokens and success, given long tasks that overflow a fixed context budget and repeated sessions of one shipping agent (Applied) Evidence: a before-and-after table of tokens, cost and success, and a memory that passes a leak test across agent codes
- **LO3** Implement a protocol server over a document store and connect the agent to it through capability discovery, given the port's circulars and a provided test client (Applied) Evidence: a server that passes the provided tests, with a trace of discovery and calls
- **LO4** Design a checkpointed state-graph agent with a human approval gate at a defined risk threshold, given booking changes, some of which affect safety or fees (Performance) Evidence: a graph that pauses, resumes after approval and survives a restart, with a test per path
- **LO5** Contain the agent against a seeded prompt injection and report its success over repeated runs with the provided evaluation script, given 20 tasks and a circular carrying planted instructions (Performance) Evidence: a logged injection run in which exfiltration fails, and the script's report of success in every and in any of five trials
- **LO6** Deliver the agent as a traced API service gated by a smoke evaluation in continuous integration, given a repository with a pipeline and a trace collector (Performance) Evidence: a run that passes on the baseline and fails on a seeded regression, and a README stating tools, permissions and operating limits
- **LO7** Design an agent's tool set and its error handling, and estimate how per-step success and a growing context set the success and cost of a run, given overlapping port tools, a flaky booking service and recorded runs (Applied) Evidence: a routing error rate before and after a redesign, a write charged once under retries, and a table of per-step success and cost per run
- **LO8** Design a plan-and-execute agent that validates its plan before running it, runs independent steps together and re-plans after a failed step, and compare it with the reactive loop on model calls and tokens, given five booking tasks (Performance) Evidence: a validator that rejects a bad plan, a trace of waves and one re-plan, and a comparison table

## Tools

- **Language model access:** a locally served open-weight model, a free hosted open-weight model, any commercial API
- **Agent framework with state graphs and checkpoints:** LangGraph, Pydantic AI with its graph library
- **Agent SDK for the comparison:** smolagents, OpenAI Agents SDK, Google Agent Development Kit
- **Protocol server SDK:** official Model Context Protocol Python SDK, FastMCP
- **Tracing and evaluation:** OpenTelemetry with Langfuse, Arize Phoenix, Inspect
- **API service and continuous integration:** FastAPI, GitLab CI, GitHub Actions

## Prerequisites

- AE-203 Building Applications on Language Models
- Writes typed Python and calls a web API that returns JSON
- Setup: a laptop CPU with uv, or Google Colab. Every lab runs without a key on scripted stand-ins, the default; with AGENT_LIVE=1 and a key for a free hosted model (OpenRouter by default) the labs run on a model. Nothing downloads a model. Run 00_setup_check before Day 1; see labs/README.md.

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

---

SDAIA Academy · AI Engineering Track · Agentic Systems Engineering: Loops, Context and Harnesses

Course version 2027.8.0 · engine 1.1.3 · built 2026-12-27 · commit 77a1d33
