# Roadmap

Mastaba is being built in small, testable milestones. The roadmap covers the
CLI, generated applications, and agent skills.

## Completed

- **Phase 0 — Documentation foundation:** established the project goals and
  generated-app architecture.
- **Phase 1 — Agent skills:** added `add-tool`, `add-rag-source`, and
  `write-eval` skills.
- **Phase 2 — CLI and CI:** added the installable `uvx mastaba init` CLI and
  Ubuntu, Windows, and macOS CI jobs.

## In validation

- **Phase 3 — Generated app foundation:** implementation includes a
  FastAPI/Pydantic app with
  PostgreSQL/pgvector configuration, Alembic, Compose, default API-key
  authentication, centralized errors, request-size limits, and generated-app
  tests. Local validation passes. Cross-platform CI evidence has not yet been
  independently confirmed, so Windows and macOS support is not claimed.

## In progress

### Phase 4 — AI components, integrations, skills, and evaluations (in progress)

**Purpose:** add provider-independent interfaces and useful AI building blocks
inside the generated app's existing architecture.

**Current milestone:** the generated app now has shared chat and embeddings
contracts, OpenAI and Ollama provider registrations, structured chat output,
versioned prompt definitions, bounded provider timeouts/retries, and
deterministic fake-backed tests. This milestone is validated locally; its
cross-platform CI evidence is pending.

**Remaining deliverables:** a LangGraph agent and registered tool; a RAG
retriever foundation with embedding model and dimension metadata; deterministic
tests and a small evaluation example; the existing skills exposed by generated
projects.

**Acceptance:** providers are selected through the shared interfaces, secrets
come from environment-backed settings, embedding compatibility is explicit,
and ordinary tests use fakes without live API calls. Import boundaries remain
tested.

**Dependency:** Phase 3 generated-app structure and security boundaries.

### Phase 5 — Documentation and release preparation

**Purpose:** make installation, development, and release steps clear to
contributors and users.

**Deliverables:** platform-specific README instructions for PowerShell,
Linux/WSL, and macOS; Docker setup and troubleshooting; `CONTRIBUTING.md`; and
release and PyPI publishing instructions.

**Acceptance:** documented setup and test commands are verified, platform
claims match passing CI, and the package metadata and release process are
reviewed before publication.

**Dependency:** Phase 4 deliverables and cross-platform CI evidence.
