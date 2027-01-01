# Generated application architecture

Mastaba is a CLI package. `src/mastaba/cli.py` defines `init` and `add`,
`src/mastaba/project.py` validates names and safely writes or updates projects,
and `src/mastaba/components.py` owns the component registry and dependency
closure. `src/mastaba/templates/foundation.py` contains generated text files.

The generated application uses `src/<package>/` for application code,
`tests/` for deterministic tests, and `alembic/` for database migrations.
Component metadata declares files, runtime dependencies, environment settings,
migrations, and skills. Component installation resolves that metadata and
updates only Mastaba-managed sections while preserving user content.

Generated applications use FastAPI and Pydantic at the core. Optional AI
components depend on shared provider interfaces and are selected explicitly.
PostgreSQL with pgvector is the generated local development database service;
Compose configuration is in the generated `compose.yaml`. Ordinary tests use
fakes and do not require that service.

When changing generated templates, preserve component boundaries and update
template and component tests. Validate generated projects with the commands in
[CONTRIBUTING.md](../CONTRIBUTING.md).
