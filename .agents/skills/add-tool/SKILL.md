---
name: add-tool
description: Add a narrowly scoped capability for an agent and register it safely.
---

# Add a tool

Use this skill when adding or changing a capability that an agent can invoke.

1. Read the target application's architecture guide and relevant package modules, especially dependency direction and security.
2. Add the tool in its own module under `src/<package>/tools/`. Keep it narrow: validate arguments, perform one operation, and return a structured result.
3. Put the tool in the registry in `tools/`. Keep agent construction and general orchestration in `agents/`.
4. If the tool needs application behavior or database access, call an appropriate service or repository interface. Repositories own all database access. Ensure the chosen call path never invokes an agent, so it cannot form a dependency cycle.
5. Validate inputs and results. Apply least privilege, treat user and retrieved text as untrusted, and do not expose secrets or sensitive data in results or logs.
6. Use the app's central error handling. Translate expected failures into the established structured error form; do not hide unexpected failures or return raw provider/database errors.
7. Add tests for valid input, invalid input, expected failures, and permission boundaries. Use fakes for external systems; ordinary tests must not require live model calls or credentials.

For general LangChain or LangGraph tool APIs, use the official [langchain-ai/langchain-skills](https://github.com/langchain-ai/langchain-skills) guidance rather than duplicating framework instructions here.
