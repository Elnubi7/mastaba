---
name: agent-engineering
description: Build bounded stateful agents that use explicit, least-privilege tools.
---

# Agent engineering

Use this skill when adding or changing an agent workflow, state contract, tool-routing behavior, or agent-facing tool boundary.

1. Read the application's agent, model, and tool contracts. Define the allowed state and message flow before building graph nodes.
2. Keep graph construction outside HTTP routes. Bind tools through the shared model interface and use an explicit registry rather than dynamic discovery.
3. Set a bounded step or recursion budget, validate incoming state, and define useful errors for model, tool, timeout, and limit failures.
4. Grant each tool only the inputs and operations it needs. Treat user and retrieved text as untrusted, and keep secrets out of prompts and tool results.
5. Keep tool handlers out of agent orchestration. If a handler needs application behavior or persistence, call a service or repository path that cannot call an agent.
6. Test routing, state preservation, invalid calls, failures, and step limits with deterministic fake models and tools.

For general LangGraph APIs, use the official [langchain-ai/langchain-skills](https://github.com/langchain-ai/langchain-skills) guidance.
