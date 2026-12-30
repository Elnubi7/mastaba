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
