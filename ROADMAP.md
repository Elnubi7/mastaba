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
- **Phase 3 — Generated app foundation:** added a FastAPI/Pydantic application
  foundation with PostgreSQL/pgvector configuration, Alembic, Compose, default
  API-key authentication, centralized errors, request-size limits, and
  generated-app tests. The generated-project test suite passed the Ubuntu,
  Windows, and macOS CI matrix in run [52797875284](https://github.com/Elnubi7/mastaba/actions/runs/52797875284).

## In progress

### Phase 4 — AI components, integrations, skills, and evaluations (in progress)

**Purpose:** add provider-independent interfaces and useful AI building blocks
inside the generated app's existing architecture.

**Completed milestone:** the generated app has shared chat and embeddings
contracts, OpenAI and Ollama provider registrations, structured chat output,
versioned prompt definitions, bounded provider timeouts/retries, and
deterministic fake-backed tests.

**Completed milestone:** added document and metadata contracts, provider-backed
embedding ingestion, a registered PostgreSQL/pgvector retriever, and
deterministic tests without live model calls. The generated-project suite passed
on Ubuntu, Windows, and macOS in [CI run 52807310705](https://github.com/Elnubi7/mastaba/actions/runs/52807310705).

**Completed milestone:** a bounded LangGraph agent uses the shared chat
contract and an explicit, schema-validated tool registry. Its example and
deterministic tests are included in generated projects.

**Engineering Skills Exposure (implemented locally; cross-platform CI pending):**
the component registry associates generated files, tests, dependencies,
environment keys, migrations, and skills. Component selection and in-place
addition expose a deduplicated skill set and preserve conflicting user files.

**Evaluation milestone (implemented locally; validation and CI pending):** an
optional, provider-independent evaluation component adds typed dataset,
evaluator, metric, experiment, and run contracts; bounded JSON dataset loading;
an in-memory runner; a deterministic offline example; and the existing
`write-eval` skill. It does not require LLM, RAG, Agent, a database, or another
runtime dependency. Cross-platform support for this milestone will be claimed
only after the Ubuntu, Windows, and macOS CI jobs pass.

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
