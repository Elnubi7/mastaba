"""Installed component metadata and dependency resolution."""

from __future__ import annotations

from dataclasses import dataclass
from importlib.resources import files as resource_files
from pathlib import Path
from typing import Iterable


class ComponentError(ValueError):
    """Raised when a component request conflicts with the supported registry."""


@dataclass(frozen=True)
class Component:
    """Files and operating requirements owned by one generated component."""

    name: str
    description: str
    requires: tuple[str, ...]
    dependencies: tuple[str, ...]
    source_files: tuple[str, ...]
    test_files: tuple[str, ...]
    configuration_files: tuple[str, ...]
    environment: tuple[str, ...]
    migrations: tuple[str, ...]
    skills: tuple[str, ...]
    conflicts: tuple[str, ...] = ()
    python: str = ">=3.11"
    documentation: tuple[str, ...] = ()
    configuration_docs: tuple[str, ...] = ()

    @property
    def files(self) -> tuple[str, ...]:
        return (
            *self.source_files,
            *self.test_files,
            *self.configuration_files,
            *self.migrations,
        )


COMMON_FILES = (
    ".gitattributes",
    ".env.example",
    ".gitignore",
    "README.md",
    "alembic.ini",
    "alembic/env.py",
    "alembic/script.py.mako",
    "compose.yaml",
    "pyproject.toml",
    "src/@PACKAGE@/__init__.py",
    "src/@PACKAGE@/api/__init__.py",
    "src/@PACKAGE@/core/__init__.py",
    "src/@PACKAGE@/repositories/__init__.py",
    "src/@PACKAGE@/schemas/__init__.py",
    "src/@PACKAGE@/services/__init__.py",
    "tests/conftest.py",
    "tests/test_architecture.py",
)


COMPONENTS: dict[str, Component] = {
    "core": Component(
        name="core",
        description="FastAPI, settings, security, SQLAlchemy, and health endpoint.",
        requires=(),
        dependencies=(
            "alembic>=1.14,<2",
            "fastapi>=0.115,<1",
            "pgvector>=0.4,<1",
            "psycopg[binary]>=3.2,<4",
            "pydantic>=2.10,<3",
            "pydantic-settings>=2.7,<3",
            "python-dotenv>=1.0,<2",
            "sqlalchemy>=2.0,<3",
            "uvicorn>=0.34,<1",
        ),
        source_files=(
            "src/@PACKAGE@/api/errors.py",
            "src/@PACKAGE@/api/routes/__init__.py",
            "src/@PACKAGE@/api/routes/health.py",
            "src/@PACKAGE@/api/main.py",
            "src/@PACKAGE@/core/config.py",
            "src/@PACKAGE@/core/database.py",
            "src/@PACKAGE@/core/logging.py",
            "src/@PACKAGE@/core/observability.py",
            "src/@PACKAGE@/core/security.py",
            "src/@PACKAGE@/schemas/health.py",
            "src/@PACKAGE@/services/health.py",
        ),
        test_files=(
            "tests/test_api.py",
            "tests/test_config.py",
            "tests/test_database.py",
            "tests/test_observability.py",
        ),
        configuration_files=(
            "pyproject.toml",
            ".env.example",
            "compose.yaml",
            "alembic.ini",
            "README.md",
        ),
        environment=(
            "API_KEY",
            "DATABASE_URL",
            "MAX_REQUEST_BYTES",
            "LOG_LEVEL",
            "POSTGRES_DB",
            "POSTGRES_USER",
            "POSTGRES_PASSWORD",
        ),
        migrations=("alembic/versions/0001_enable_pgvector.py",),
        skills=(
            "api-engineering",
            "backend-engineering",
            "testing-quality-engineering",
        ),
        documentation=(
            "The health route requires the configured API key and uses central "
            "error handling and request-size protection.",
        ),
    ),
    "llm": Component(
        name="llm",
        description="Provider-independent chat and embeddings with OpenAI/Ollama.",
        requires=("core",),
        dependencies=(
            "langchain-core>=1,<2",
            "langchain-ollama>=1,<2",
            "langchain-openai>=1,<2",
        ),
        source_files=(
            "src/@PACKAGE@/llm/__init__.py",
            "src/@PACKAGE@/llm/contracts.py",
            "src/@PACKAGE@/llm/embeddings.py",
            "src/@PACKAGE@/llm/registry.py",
            "src/@PACKAGE@/llm/registry_errors.py",
            "src/@PACKAGE@/llm/providers/__init__.py",
            "src/@PACKAGE@/llm/providers/openai.py",
            "src/@PACKAGE@/llm/providers/ollama.py",
        ),
        test_files=("tests/test_llm.py",),
        configuration_files=("pyproject.toml", ".env.example", "README.md"),
        environment=(
            "LLM_PROVIDER",
            "LLM_MODEL",
            "LLM_TIMEOUT_SECONDS",
            "LLM_MAX_RETRIES",
            "OLLAMA_BASE_URL",
            "OPENAI_API_KEY",
        ),
        migrations=(),
        skills=(
            "llm-engineering",
            "backend-engineering",
            "testing-quality-engineering",
        ),
        configuration_docs=(
            "The LLM interface defaults to Ollama. Set `LLM_PROVIDER=openai` and "
            "`OPENAI_API_KEY` to use OpenAI. Set `LLM_MODEL` to a model available "
            "from the selected provider.",
        ),
    ),
    "prompts": Component(
        name="prompts",
        description="Versioned prompt definitions and rendering validation.",
        requires=("core",),
        dependencies=(),
        source_files=(
            "src/@PACKAGE@/prompts/__init__.py",
            "src/@PACKAGE@/prompts/definitions.py",
        ),
        test_files=("tests/test_prompts.py",),
        configuration_files=("pyproject.toml", "README.md"),
        environment=(),
        migrations=(),
        skills=("llm-engineering", "testing-quality-engineering"),
        documentation=(
            "Prompt definitions are versioned and validate required template values.",
        ),
    ),
    "evaluation": Component(
        name="evaluation",
        description=(
            "Deterministic, provider-independent evaluation datasets, metrics, "
            "experiments, and runs."
        ),
        requires=("core",),
        dependencies=(),
        source_files=(
            "src/@PACKAGE@/evaluation/__init__.py",
            "src/@PACKAGE@/evaluation/contracts.py",
            "src/@PACKAGE@/evaluation/datasets.py",
            "src/@PACKAGE@/evaluation/errors.py",
            "src/@PACKAGE@/evaluation/evaluators.py",
            "src/@PACKAGE@/evaluation/experiments.py",
            "src/@PACKAGE@/evaluation/metrics.py",
            "src/@PACKAGE@/evaluation/runner.py",
            "evals/run_example.py",
        ),
        test_files=("tests/test_evaluation.py",),
        configuration_files=(
            "pyproject.toml",
            "README.md",
            "evals/README.md",
            "evals/datasets/smoke.json",
            "evals/experiments/smoke.json",
        ),
        environment=(),
        migrations=(),
        skills=("write-eval", "testing-quality-engineering"),
        documentation=(
            "Run the deterministic starter experiment with "
            "`uv run python evals/run_example.py`. No model or database is required.",
        ),
        configuration_docs=(
            "Evaluation experiments record dataset fingerprints, evaluator names, "
            "seeds, and caller-supplied model or component parameters. Custom "
            "predictor callables can wrap installed LLM, RAG, or Agent contracts.",
        ),
    ),
    "rag": Component(
        name="rag",
        description=(
            "Embedding-backed document ingestion and PostgreSQL/pgvector retrieval."
        ),
        requires=("core", "llm"),
        dependencies=(),
        source_files=(
            "src/@PACKAGE@/api/dependencies.py",
            "src/@PACKAGE@/rag/__init__.py",
            "src/@PACKAGE@/rag/contracts.py",
            "src/@PACKAGE@/rag/postgres.py",
            "src/@PACKAGE@/rag/registry.py",
            "src/@PACKAGE@/repositories/documents.py",
            "src/@PACKAGE@/schemas/rag.py",
            "src/@PACKAGE@/services/knowledge.py",
        ),
        test_files=("tests/test_rag.py",),
        configuration_files=(
            "pyproject.toml",
            ".env.example",
            "alembic.ini",
            "README.md",
        ),
        environment=("EMBEDDING_MODEL", "EMBEDDING_DIMENSION"),
        migrations=("alembic/versions/0002_document_chunks.py",),
        skills=(
            "add-rag-source",
            "llm-engineering",
            "database-engineering",
            "testing-quality-engineering",
        ),
        documentation=(
            "The knowledge service coordinates ingestion, embeddings, and retrieval. "
            "Database access stays in repositories.",
        ),
        configuration_docs=(
            "Set `EMBEDDING_MODEL` to a model available from the selected provider. "
            "Keep the embedding model and dimension stable for an existing index; "
            "changing either requires a migration and re-indexing.",
        ),
    ),
    "tool-registry": Component(
        name="tool-registry",
        description="Explicit, validated LangChain tool registration and execution.",
        requires=("core", "llm"),
        dependencies=(),
        source_files=(
            "src/@PACKAGE@/tools/__init__.py",
            "src/@PACKAGE@/tools/builtins.py",
            "src/@PACKAGE@/tools/errors.py",
            "src/@PACKAGE@/tools/registry.py",
            "src/@PACKAGE@/tools/text_stats.py",
        ),
        test_files=("tests/test_tools.py",),
        configuration_files=("pyproject.toml", "README.md"),
        environment=(),
        migrations=(),
        skills=("add-tool", "agent-engineering", "testing-quality-engineering"),
        documentation=(
            "Add tools with validated Pydantic inputs and explicit registration "
            "in `tools/`; handlers use the service or repository layer as needed.",
        ),
    ),
    "agent": Component(
        name="agent",
        description=(
            "Bounded LangGraph workflow using shared chat and tool contracts."
        ),
        requires=("core", "llm", "tool-registry"),
        dependencies=("langgraph>=1,<2",),
        source_files=(
            "src/@PACKAGE@/agents/__init__.py",
            "src/@PACKAGE@/agents/config.py",
            "src/@PACKAGE@/agents/contracts.py",
            "src/@PACKAGE@/agents/errors.py",
            "src/@PACKAGE@/agents/example.py",
            "src/@PACKAGE@/agents/runner.py",
            "examples/run_agent.py",
        ),
        test_files=("tests/test_agent.py",),
        configuration_files=("pyproject.toml", "README.md"),
        environment=(),
        migrations=(),
        skills=("agent-engineering", "llm-engineering", "testing-quality-engineering"),
        documentation=(
            "Run the example after configuring an LLM provider: "
            "`uv run python examples/run_agent.py`.",
        ),
    ),
}

DEFAULT_COMPONENTS = ("core",)

_SKILL_DIRECTORY = Path(__file__).resolve().parents[2] / ".agents" / "skills"


def resolve_components(requested: Iterable[str] | None = None) -> tuple[str, ...]:
    """Return requested components plus their requirements in stable order."""
    names = tuple(requested) if requested is not None else DEFAULT_COMPONENTS
    if not names:
        raise ComponentError("at least one component must be selected")

    resolved: list[str] = []
    visiting: set[str] = set()

    def add(name: str) -> None:
        if name not in COMPONENTS:
            choices = ", ".join(COMPONENTS)
            raise ComponentError(f"unknown component {name!r}; choose from: {choices}")
        if name in resolved:
            return
        if name in visiting:
            raise ComponentError(f"cyclic component requirement involving {name!r}")
        visiting.add(name)
        component = COMPONENTS[name]
        for requirement in component.requires:
            add(requirement)
        visiting.remove(name)
        resolved.append(name)

    for requested_name in names:
        add(requested_name)

    for name in resolved:
        for conflict in COMPONENTS[name].conflicts:
            if conflict in resolved:
                raise ComponentError(
                    f"component {name!r} is incompatible with {conflict!r}"
                )

    if "core" not in resolved:
        raise ComponentError("all generated projects require the 'core' component")
    return tuple(resolved)


def component_files(component_names: Iterable[str]) -> set[str]:
    """Return all files owned by a resolved set, including shared scaffold files."""
    resolved = resolve_components(component_names)
    return {
        *COMMON_FILES,
        *(path for name in resolved for path in COMPONENTS[name].files),
    }


def component_dependencies(component_names: Iterable[str]) -> tuple[str, ...]:
    """Return deduplicated dependencies in component and declaration order."""
    dependencies: list[str] = []
    for name in resolve_components(component_names):
        for requirement in COMPONENTS[name].dependencies:
            if requirement not in dependencies:
                dependencies.append(requirement)
    return tuple(dependencies)


def component_skills(component_names: Iterable[str]) -> tuple[str, ...]:
    """Return deduplicated skills relevant to the resolved component set."""
    skills: list[str] = []
    for name in resolve_components(component_names):
        for skill in COMPONENTS[name].skills:
            if skill not in skills:
                skills.append(skill)
    return tuple(skills)


def skill_content(skill_name: str) -> str:
    """Read canonical skill text from the source tree or installed wheel."""
    skill_path = _SKILL_DIRECTORY / skill_name / "SKILL.md"
    if skill_path.is_file():
        return skill_path.read_text(encoding="utf-8")
    packaged_path = resource_files("mastaba").joinpath(
        "_skills", skill_name, "SKILL.md"
    )
    try:
        return packaged_path.read_text(encoding="utf-8")
    except (FileNotFoundError, IsADirectoryError) as error:
        raise ComponentError(
            f"registered skill {skill_name!r} is unavailable"
        ) from error


_ENVIRONMENT_VALUES = {
    "API_KEY": "replace-this-with-a-private-random-value-of-at-least-32-chars",
    "DATABASE_URL": "postgresql+psycopg://mastaba:local-dev-password@localhost:5432/mastaba",
    "MAX_REQUEST_BYTES": "1048576",
    "LOG_LEVEL": "INFO",
    "POSTGRES_DB": "mastaba",
    "POSTGRES_USER": "mastaba",
    "POSTGRES_PASSWORD": "local-dev-password",
    "LLM_PROVIDER": "ollama",
    "LLM_MODEL": "llama3.2",
    "LLM_TIMEOUT_SECONDS": "30",
    "LLM_MAX_RETRIES": "2",
    "OLLAMA_BASE_URL": "http://localhost:11434",
    "OPENAI_API_KEY": "",
    "EMBEDDING_MODEL": "nomic-embed-text",
    "EMBEDDING_DIMENSION": "768",
}


def environment_example(component_names: Iterable[str]) -> str:
    """Render only configuration keys used by the selected component closure."""
    keys: list[str] = []
    for name in resolve_components(component_names):
        for key in COMPONENTS[name].environment:
            if key not in keys:
                keys.append(key)
    rows = ["# Set API_KEY to a private random value of at least 32 characters."]
    for key in keys:
        if key == "OPENAI_API_KEY":
            rows.extend(
                ("# Required only when LLM_PROVIDER=openai.", "OPENAI_API_KEY=")
            )
        else:
            rows.append(f"{key}={_ENVIRONMENT_VALUES[key]}")
    return "\n".join(rows)


def component_documentation(component_names: Iterable[str]) -> str:
    """Return concise docs for only the installed component set."""
    selected = resolve_components(component_names)
    rows: list[str] = []
    for name in selected:
        component = COMPONENTS[name]
        rows.append(f"- **{name}** — {component.description}")
        rows.extend(f"  {line}" for line in component.documentation)
    if len(selected) < len(COMPONENTS):
        rows.extend(
            (
                "Install a later component from this project directory with "
                "`uvx mastaba add <name> --project .`, then run `uv sync`.",
            )
        )
    rows.extend(
        (
            "Exposed skills: "
            + ", ".join(f"`{name}`" for name in component_skills(selected))
            + ".",
            "Engineering skills are exposed once under `.agents/skills/` for the "
            "installed components.",
            "Use an agent that supports this shared skill directory, or point your "
            "agent to the relevant `SKILL.md`; Mastaba does not edit agent settings.",
        )
    )
    return "\n".join(rows)


def configuration_documentation(component_names: Iterable[str]) -> str:
    """Describe selected settings from their component records."""
    selected = resolve_components(component_names)
    rows = [line for name in selected for line in COMPONENTS[name].configuration_docs]
    return "\n\n".join(rows)


def component_manifest(
    project_name: str, package_name: str, names: Iterable[str]
) -> str:
    """Serialize the installed component and skill records for a generated app."""
    import json

    resolved = resolve_components(names)
    skills = component_skills(resolved)
    return (
        json.dumps(
            {
                "schema_version": 1,
                "project_name": project_name,
                "package_name": package_name,
                "components": list(resolved),
                "skills": list(skills),
                "requirements": {
                    name: {
                        "requires": list(COMPONENTS[name].requires),
                        "conflicts": list(COMPONENTS[name].conflicts),
                        "dependencies": list(COMPONENTS[name].dependencies),
                        "source_files": list(COMPONENTS[name].source_files),
                        "test_files": list(COMPONENTS[name].test_files),
                        "configuration_files": list(
                            COMPONENTS[name].configuration_files
                        ),
                        "environment": list(COMPONENTS[name].environment),
                        "migrations": list(COMPONENTS[name].migrations),
                        "skills": list(COMPONENTS[name].skills),
                        "python": COMPONENTS[name].python,
                        "documentation": list(COMPONENTS[name].documentation),
                        "configuration_docs": list(COMPONENTS[name].configuration_docs),
                    }
                    for name in resolved
                },
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
