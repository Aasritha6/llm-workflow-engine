# Multi-agent LLM systems

A multi-agent system splits a task across several LLM calls with different instructions, for example a researcher, a writer and a reviewer. Each agent has a narrow system prompt, which tends to produce better output than one long prompt asking for everything at once.

The main design question is how agents are coordinated. In a fixed pipeline the order is decided in code: research, then write, then review. In a dynamic setup a planner or router agent decides at run time which agent goes next. Fixed pipelines are easier to test and debug; dynamic routing handles open-ended tasks but is harder to make reliable.

Pipelines can be described as a directed acyclic graph where each step lists the steps it depends on. Steps with no dependency between them can run concurrently. Because LLM calls spend most of their time waiting on the network, running independent branches in parallel cuts wall-clock time almost linearly with the number of branches.

Each step should receive only the output of the steps it depends on, not the whole history. Passing everything makes prompts long and expensive and lets errors from unrelated steps leak in.

A reviewer agent acts as a quality gate. If it finds problems, the reviewed step is re-run with the review attached. The number of revision rounds should be capped, otherwise two agents can loop indefinitely.

LLM APIs fail intermittently with rate limits and timeouts. Retrying with exponential backoff, for example waiting 1, 2 and then 4 seconds, handles most transient failures. When a step still fails, the steps that depend on it should be skipped rather than run with missing input.

Frameworks such as CrewAI, AutoGen and LangGraph provide these patterns, but a small custom engine is often enough and makes the control flow explicit.
