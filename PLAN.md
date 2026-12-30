# Project plan

## Phase 0: Documentation — complete

Define the generated app architecture, repository working rules, and phased plan.

## Phase 1: Agent skills — complete

Create `add-tool`, `add-rag-source`, and `write-eval` skills for extending the architecture. Refer to official LangChain/LangGraph skills for general framework guidance.

## Phase 2: CLI and cross-platform CI — pending

Package the Mastaba CLI for installation and use through `uv`/`uvx`. Implement `uvx mastaba init <name>` with project-name and destination validation, clear errors, and initialization tests. Add GitHub Actions coverage on Ubuntu, Windows, and macOS. CLI and every generated project must support Windows/PowerShell, Linux/WSL, and macOS; claim platform support only after its CI passes.

## Phase 3: Generated app foundation — pending

Generate the FastAPI/Pydantic app layers from `docs/ARCHITECTURE.md`, including routes, schemas, services, and repositories. Add PostgreSQL with pgvector, Alembic migrations, and Docker Compose for local database setup. Include secure environment configuration, default API-key authentication, central error handling, and tests for boundaries and import rules.

## Phase 4: AI components, skills, and evaluations — pending

Add the shared LLM and embeddings interfaces and registries, with OpenAI and Ollama providers. Add RAG with a retriever registry, embedding model/dimension tracking, and a LangGraph agent with a tool registry. Include deterministic tests and a small evaluation dataset/example. Expose the three Phase 1 skills in generated projects at `.agents/skills/<skill-name>/SKILL.md` and verify their references and instructions against the generated structure. Ordinary tests must not require live API calls.

## Phase 5: Documentation and release — pending

Write a complete README with separate install, configuration, and execution instructions for Windows/PowerShell, Linux/WSL, and macOS. Cover Docker setup and troubleshooting. Add `CONTRIBUTING.md` for changes to skills and templates, plus release and package-publishing instructions. Verify the documented workflows and platform claims against CI before release.
