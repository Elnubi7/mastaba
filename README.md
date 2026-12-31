# Mastaba

Mastaba is a Python CLI that generates a structured foundation for AI
engineering applications, with project architecture and agent skills.

## Install and initialize

Install [uv](https://docs.astral.sh/uv/), then create a project:

~~~text
uvx mastaba init my-project
~~~

To choose another destination:

~~~text
uvx mastaba init my-project --destination ./work/my-project
~~~

Mastaba validates portable project names and does not overwrite an existing
destination. The generated app setup and run instructions are in its README.

## Agent skills

The repository includes `add-tool`, `add-rag-source`, and `write-eval` skills
under `.agents/skills/`. They guide agents through the project's extension
boundaries and refer to the official
[LangChain skills](https://github.com/langchain-ai/langchain-skills) for
framework-specific guidance.

## Components and generated skills

`mastaba init` creates a Core-only project by default. Select additional
components explicitly or add them later:

~~~text
uvx mastaba init my-project
uvx mastaba init rag-project --component rag
uvx mastaba add rag --project ./my-project
uvx mastaba add evaluation --project ./my-project
~~~

The component registry records dependency requirements, source and test files,
environment keys, migrations, Python compatibility, and skill associations.
Adding a component resolves its declared requirements, updates the generated
`pyproject.toml`, `.env.example`, README, and component manifest, and exposes
only skills needed by the installed set. Run `uv sync` in the generated project
after adding a component.

| Component | Exposed engineering skills |
| --- | --- |
| Core | `api-engineering`, `backend-engineering`, `testing-quality-engineering` |
| LLM | `llm-engineering`, `backend-engineering`, `testing-quality-engineering` |
| Prompts | `llm-engineering`, `testing-quality-engineering` |
| RAG | `add-rag-source`, `llm-engineering`, `database-engineering`, `testing-quality-engineering` |
| Agent | `agent-engineering`, `llm-engineering`, `testing-quality-engineering` |
| Tool Registry | `add-tool`, `agent-engineering`, `testing-quality-engineering` |
| Evaluation | `write-eval`, `testing-quality-engineering` |

Skills are copied once into the generated project's shared `.agents/skills/`
directory. Mastaba does not edit coding-agent settings or claim support for
agents that do not recognize that directory; developers can point another
agent to the relevant `SKILL.md` when its workflow allows it. Existing custom
skill files are never replaced. Shared dependencies and skills are deduplicated
through the component registry.

Evaluation is independent of LLM, RAG, and Agent. Its generated `evals/`
directory contains a versioned JSON dataset, experiment configuration, usage
guide, and offline smoke runner. See the generated `evals/README.md` for
predictor examples using the existing chat, retriever, and agent interfaces.

To extend the registry, add a `Component` entry in `src/mastaba/components.py`
and list its actual template paths, tests, versioned dependencies, environment
keys, migrations, requirements, compatibility constraints, and existing skill
IDs. Add a skill under `.agents/skills/` only when an existing skill does not
cover the workflow. Hatchling includes the public skill library in both the
wheel and source distribution; generated projects copy only skills selected by
their component closure.

## Development

~~~text
uv sync --all-groups
uv run pytest
uv run ruff check .
uv run ruff format --check .
~~~

See the [public roadmap](ROADMAP.md) for completed work and planned milestones.

## License

Mastaba is distributed under the MIT License. Generated projects choose their
own license.
