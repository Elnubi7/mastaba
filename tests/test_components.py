"""Component closure, generated integration, and safe component updates."""

import json
import os
import subprocess
import sys
import tomllib
from dataclasses import replace
from pathlib import Path

import pytest
from typer.testing import CliRunner

from mastaba.cli import app
from mastaba.components import (
    COMPONENTS,
    Component,
    ComponentError,
    component_dependencies,
    component_files,
    component_skills,
    resolve_components,
    skill_content,
)
from mastaba.project import (
    ComponentConflictError,
    initialize_project,
    install_component,
)
from mastaba.templates.foundation import project_files


def generated_files(*components: str) -> dict[str, str]:
    return project_files("sample-app", "sample_app", components or None)


def read_manifest(project: Path) -> dict:
    return json.loads(
        (project / ".mastaba" / "components.json").read_text(encoding="utf-8")
    )


def dependency_names(project: Path) -> list[str]:
    metadata = tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))
    return [
        item.split("[", 1)[0].split(">", 1)[0].lower()
        for item in metadata["project"]["dependencies"]
    ]


def run_generated_tests(project: Path) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(project / "src")
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=project,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=90,
        check=False,
    )


def assert_generated_ruff(project: Path) -> None:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(project / "src")
    for arguments in (("check", "."), ("format", "--check", ".")):
        result = subprocess.run(
            [sys.executable, "-m", "ruff", *arguments],
            cwd=project,
            env=environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr


def test_registry_maps_real_files_dependencies_and_skills() -> None:
    expected_skills = {
        "core": {
            "api-engineering",
            "backend-engineering",
            "testing-quality-engineering",
        },
        "llm": {
            "llm-engineering",
            "backend-engineering",
            "testing-quality-engineering",
        },
        "evaluation": {"write-eval", "testing-quality-engineering"},
        "rag": {
            "add-rag-source",
            "llm-engineering",
            "database-engineering",
            "testing-quality-engineering",
        },
        "agent": {
            "agent-engineering",
            "llm-engineering",
            "testing-quality-engineering",
        },
        "tool-registry": {
            "agent-engineering",
            "add-tool",
            "testing-quality-engineering",
        },
    }
    for component_name, skills in expected_skills.items():
        component = COMPONENTS[component_name]
        rendered = generated_files(component_name)
        expected_components = resolve_components((component_name,))
        expected_paths = {
            path.replace("@PACKAGE@", "sample_app")
            for path in component_files(expected_components)
        }
        assert expected_paths <= set(rendered)
        assert set(component_skills(expected_components)) >= skills
        assert set(component.dependencies) <= set(
            component_dependencies(expected_components)
        )
        assert component.python == ">=3.11"
        assert "pyproject.toml" in component.configuration_files
        for skill_name in skills:
            assert f".agents/skills/{skill_name}/SKILL.md" in rendered
            assert "Use this skill" in rendered[f".agents/skills/{skill_name}/SKILL.md"]


def test_core_generation_exposes_only_core_files_dependencies_and_skills(
    tmp_path: Path,
) -> None:
    project = initialize_project("core-app", tmp_path / "core-app", ("core",))
    manifest = read_manifest(project)
    names = dependency_names(project)
    skill_paths = sorted(
        path.parent.name for path in (project / ".agents" / "skills").glob("*/SKILL.md")
    )

    assert manifest["components"] == ["core"]
    assert skill_paths == [
        "api-engineering",
        "backend-engineering",
        "testing-quality-engineering",
    ]
    assert "langchain-core" not in names
    assert "langgraph" not in names
    assert not (project / "src/core_app/rag").exists()
    assert not (project / "src/core_app/agents").exists()
    assert not (project / "src/core_app/evaluation").exists()
    assert not (project / "evals").exists()
    assert "write-eval" not in skill_paths
    assert "MAX_REQUEST_BYTES=" in (project / ".env.example").read_text(
        encoding="utf-8"
    )
    result = run_generated_tests(project)
    assert result.returncode == 0, result.stdout + result.stderr
    assert_generated_ruff(project)


def test_init_defaults_to_core_only(tmp_path: Path) -> None:
    project = tmp_path / "default-core-app"
    result = CliRunner().invoke(
        app,
        ["init", "default-core-app", "--destination", str(project)],
    )

    assert result.exit_code == 0, result.output
    assert read_manifest(project)["components"] == ["core"]
    assert not (project / "src/default_core_app/rag").exists()
    assert not (project / "src/default_core_app/agents").exists()
    assert not (project / "src/default_core_app/llm").exists()
    assert not (project / "src/default_core_app/prompts").exists()
    assert not (project / "src/default_core_app/tools").exists()
    assert not (project / "src/default_core_app/evaluation").exists()
    assert not (project / "evals").exists()
    assert "langchain-core" not in dependency_names(project)


def test_evaluation_installs_without_llm_rag_or_agent(tmp_path: Path) -> None:
    project = tmp_path / "evaluation-app"
    initialized = CliRunner().invoke(
        app,
        ["init", "evaluation-app", "--destination", str(project)],
    )
    assert initialized.exit_code == 0, initialized.output

    added = CliRunner().invoke(app, ["add", "evaluation", "--project", str(project)])
    assert added.exit_code == 0, added.output

    manifest = read_manifest(project)
    names = dependency_names(project)
    skills = [
        path.parent.name for path in (project / ".agents/skills").glob("*/SKILL.md")
    ]
    assert manifest["components"] == ["core", "evaluation"]
    assert "write-eval" in skills
    assert skills.count("testing-quality-engineering") == 1
    assert names.count("pydantic") == 1
    assert "langchain-core" not in names
    assert "langgraph" not in names
    assert not (project / "src/evaluation_app/llm").exists()
    assert not (project / "src/evaluation_app/rag").exists()
    assert not (project / "src/evaluation_app/agents").exists()
    assert (project / "evals/datasets/smoke.json").is_file()
    assert (project / "evals/experiments/smoke.json").is_file()
    assert run_generated_tests(project).returncode == 0
    assert_generated_ruff(project)

    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(project / "src")
    example = subprocess.run(
        [sys.executable, "evals/run_example.py"],
        cwd=project,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )
    assert example.returncode == 0, example.stdout + example.stderr
    assert json.loads(example.stdout)["summaries"][0]["mean"] == 1.0

    evaluation_import = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import evaluation_app.evaluation; "
            "assert not any(name.startswith(('langchain', 'langgraph')) "
            "for name in sys.modules)",
        ],
        cwd=project,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )
    assert evaluation_import.returncode == 0, (
        evaluation_import.stdout + evaluation_import.stderr
    )

    repeated = CliRunner().invoke(app, ["add", "evaluation", "--project", str(project)])
    assert repeated.exit_code == 0, repeated.output
    assert "already installed" in repeated.output

    assert install_component("llm", project)
    skill_names = [
        path.parent.name for path in (project / ".agents/skills").glob("*/SKILL.md")
    ]
    assert skill_names.count("testing-quality-engineering") == 1
    assert skill_names.count("write-eval") == 1
    assert "llm-engineering" in skill_names


def test_evaluation_can_be_selected_during_initialization(tmp_path: Path) -> None:
    project = tmp_path / "selected-evaluation"
    result = CliRunner().invoke(
        app,
        [
            "init",
            "selected-evaluation",
            "--destination",
            str(project),
            "--component",
            "evaluation",
        ],
    )

    assert result.exit_code == 0, result.output
    assert read_manifest(project)["components"] == ["core", "evaluation"]
    assert (project / "src/selected_evaluation/evaluation/runner.py").is_file()
    assert (project / ".agents/skills/write-eval/SKILL.md").is_file()
    package_init = project / "src/selected_evaluation/evaluation/__init__.py"
    package_source = package_init.read_text(encoding="utf-8")
    assert "from selected_evaluation.evaluation.experiments import" in package_source
    assert '"load_experiment"' in package_source


def test_evaluation_templates_lint_with_long_package_names(tmp_path: Path) -> None:
    project = initialize_project(
        "installed-wheel-evaluation",
        tmp_path / "installed-wheel-evaluation",
        ("evaluation",),
    )

    assert_generated_ruff(project)


def test_evaluation_predictor_adapts_existing_llm_rag_and_agent_contracts(
    tmp_path: Path,
) -> None:
    project = initialize_project(
        "integration-app",
        tmp_path / "integration-app",
        ("evaluation", "llm", "rag", "agent"),
    )
    integration_test = project / "tests/test_evaluation_integrations.py"
    integration_test.write_text(
        """import pytest
from pydantic import BaseModel

from integration_app.agents.contracts import AgentRequest, AgentResponse
from integration_app.evaluation.contracts import (
    EvaluationDataset,
    EvaluationExample,
    MetricResult,
)
from integration_app.evaluation.errors import EvaluationRunError
from integration_app.evaluation.evaluators import ExactMatchEvaluator
from integration_app.evaluation.experiments import ExperimentConfig
from integration_app.evaluation.runner import EvaluationRunner
from integration_app.llm.contracts import ChatMessage, ChatRequest, ChatResponse
from integration_app.schemas.rag import DocumentMetadata, RetrievedDocument
from integration_app.tools.registry import ToolRegistry


DATASET = EvaluationDataset(
    name="integration",
    version="1",
    examples=(
        EvaluationExample(
            id="one",
            input={"prompt": "return mastaba"},
            expected="mastaba",
        ),
    ),
)
EXPERIMENT = ExperimentConfig(
    name="integration", version="1", evaluators=("exact_match",)
)


class FakeChat:
    def complete(self, request):
        assert request.messages[-1].content == "return mastaba"
        return ChatResponse(content="mastaba", model="fake", provider="fake")

    def complete_structured(self, request, schema):
        assert request.messages[-1].content == "return mastaba"
        return schema.model_validate({"answer": "mastaba"})


class FakeRetriever:
    def retrieve(self, query, limit=5, metadata_filter=None):
        assert query == "return mastaba"
        return [
            RetrievedDocument(
                id="00000000-0000-0000-0000-000000000001",
                text="mastaba",
                metadata=DocumentMetadata(source="fake"),
                embedding_model="fake",
                embedding_dimension=2,
                score=1.0,
            )
        ]


class RankedRetriever(FakeRetriever):
    def retrieve(self, query, limit=5, metadata_filter=None):
        return [
            RetrievedDocument(
                id="00000000-0000-0000-0000-000000000002",
                text="unrelated",
                metadata=DocumentMetadata(source="other"),
                embedding_model="fake",
                embedding_dimension=2,
                score=0.9,
            ),
            *super().retrieve(query, limit, metadata_filter),
        ]


class FakeAgent:
    def invoke(self, request):
        assert request.messages[-1].content == "return mastaba"
        return AgentResponse(
            response="mastaba",
            messages=(
                ChatMessage(
                    role="tool",
                    content="tool output",
                    name="text_stats",
                    tool_call_id="call-1",
                ),
                ChatMessage(role="assistant", content="mastaba"),
            ),
            tool_call_count=1,
        )


class StructuredAnswer(BaseModel):
    answer: str


class EchoInput(BaseModel):
    text: str


def score(predictor):
    run = EvaluationRunner((ExactMatchEvaluator(),)).run(
        DATASET, EXPERIMENT, predictor
    )
    return run.summaries[0].mean


def user_request(example):
    message = ChatMessage(role="user", content=example.input["prompt"])
    return ChatRequest(messages=(message,))


def test_existing_component_contracts_can_be_wrapped_without_evaluation_coupling():
    chat = FakeChat()
    retriever = FakeRetriever()
    agent = FakeAgent()

    def llm_predictor(example):
        return chat.complete(user_request(example)).content

    def structured_llm_predictor(example):
        result = chat.complete_structured(user_request(example), StructuredAnswer)
        return result.answer

    def rag_predictor(example):
        return retriever.retrieve(example.input["prompt"])[0].text

    def agent_predictor(example):
        message = ChatMessage(role="user", content=example.input["prompt"])
        return agent.invoke(AgentRequest(messages=(message,))).response

    assert score(llm_predictor) == 1.0
    assert score(structured_llm_predictor) == 1.0
    assert score(rag_predictor) == 1.0
    assert score(agent_predictor) == 1.0

    class BrokenChat:
        def complete(self, request):
            raise RuntimeError("provider failed")

    with pytest.raises(EvaluationRunError, match="prediction failed"):
        EvaluationRunner((ExactMatchEvaluator(),)).run(
            DATASET,
            EXPERIMENT,
            lambda example: BrokenChat().complete(user_request(example)).content,
        )


def test_tool_registry_output_can_be_evaluated_through_its_existing_contract():
    tools = ToolRegistry()
    tools.register(
        "echo_text", "Return the supplied text", EchoInput, lambda values: values.text
    )
    dataset = EvaluationDataset(
        name="tool", version="1", examples=DATASET.examples
    )
    experiment = ExperimentConfig(
        name="tool", version="1", evaluators=("exact_match",)
    )
    run = EvaluationRunner((ExactMatchEvaluator(),)).run(
        dataset,
        experiment,
        lambda example: tools.execute("echo_text", {"text": example.expected}),
    )
    assert run.summaries[0].mean == 1.0


def test_retrieval_results_can_be_scored_by_identity_and_rank():
    retriever = RankedRetriever()
    dataset = EvaluationDataset(
        name="retrieval",
        version="1",
        examples=(
            EvaluationExample(
                id="query",
                input={"query": "return mastaba"},
                expected={
                    "document_ids": [
                        "00000000-0000-0000-0000-000000000001"
                    ]
                },
            ),
        ),
    )

    class ReciprocalRank:
        name = "reciprocal_rank"

        def evaluate(self, example, output):
            expected_ids = set(example.expected["document_ids"])
            ranked_ids = [str(document.id) for document in output[:3]]
            matched = expected_ids.intersection(ranked_ids)
            return (
                MetricResult(
                    name=self.name,
                    score=(
                        1.0 / (ranked_ids.index(next(iter(matched))) + 1)
                        if matched
                        else 0.0
                    ),
                    details={
                        "ranked_ids": ranked_ids,
                        "matched_ids": sorted(matched),
                        "sources": [document.metadata.source for document in output],
                    },
                ),
            )

    experiment = ExperimentConfig(
        name="retrieval", version="1", evaluators=("reciprocal_rank",)
    )
    runner = EvaluationRunner((ReciprocalRank(),))
    run = runner.run(
        dataset,
        experiment,
        lambda example: retriever.retrieve(example.input["query"]),
    )
    assert run.summaries[0].mean == 0.5
    assert run.cases[0].metrics[0].details["sources"] == ["other", "fake"]

    empty_run = runner.run(dataset, experiment, lambda _example: [])
    assert empty_run.summaries[0].mean == 0.0


def test_agent_result_metadata_and_failures_cross_the_predictor_boundary():
    agent = FakeAgent()

    class AgentExecutionEvaluator:
        name = "agent_execution"

        def evaluate(self, example, output):
            succeeded = (
                output.response == example.expected and output.tool_call_count == 1
            )
            return (
                MetricResult(
                    name=self.name,
                    score=1.0 if succeeded else 0.0,
                    details={"tool_call_count": output.tool_call_count},
                ),
            )

    dataset = EvaluationDataset(name="agent", version="1", examples=DATASET.examples)
    experiment = ExperimentConfig(
        name="agent", version="1", evaluators=("agent_execution",)
    )
    run = EvaluationRunner((AgentExecutionEvaluator(),)).run(
        dataset,
        experiment,
        lambda example: agent.invoke(
            AgentRequest(
                messages=(
                    ChatMessage(role="user", content=example.input["prompt"]),
                )
            )
        ),
    )
    assert run.summaries[0].mean == 1.0
    assert run.cases[0].metrics[0].details["tool_call_count"] == 1

    class BrokenAgent:
        def invoke(self, request):
            raise RuntimeError("agent failed")

    with pytest.raises(EvaluationRunError, match="prediction failed") as error:
        EvaluationRunner((ExactMatchEvaluator(),)).run(
            DATASET,
            EXPERIMENT,
            lambda example: BrokenAgent().invoke(
                AgentRequest(
                    messages=(
                        ChatMessage(role="user", content=example.input["prompt"]),
                    )
                )
            ),
        )
    assert isinstance(error.value.__cause__, RuntimeError)
""",
        encoding="utf-8",
        newline="\n",
    )
    result = run_generated_tests(project)
    assert result.returncode == 0, result.stdout + result.stderr


def test_rag_add_installs_transitive_requirements_once(tmp_path: Path) -> None:
    project = initialize_project("rag-app", tmp_path / "rag-app", ("core",))

    assert install_component("rag", project)

    manifest = read_manifest(project)
    names = dependency_names(project)
    skill_paths = [
        path.parent.name for path in (project / ".agents/skills").glob("*/SKILL.md")
    ]
    assert manifest["components"] == ["core", "llm", "rag"]
    assert manifest["skills"].count("testing-quality-engineering") == 1
    assert len(skill_paths) == len(set(skill_paths))
    assert {"llm-engineering", "database-engineering", "add-rag-source"} <= set(
        skill_paths
    )
    assert names.count("langchain-core") == 1
    assert "langgraph" not in names
    assert (project / "src/rag_app/services/knowledge.py").is_file()
    assert (project / "tests/test_rag.py").is_file()
    assert (project / "alembic/versions/0002_document_chunks.py").is_file()
    env = (project / ".env.example").read_text(encoding="utf-8")
    assert "EMBEDDING_MODEL=" in env
    assert "EMBEDDING_DIMENSION=" in env
    assert "RAG Engineering" not in (project / "README.md").read_text(encoding="utf-8")
    result = run_generated_tests(project)
    assert result.returncode == 0, result.stdout + result.stderr
    assert_generated_ruff(project)


def test_agent_add_installs_tool_registry_dependencies_and_skills_once(
    tmp_path: Path,
) -> None:
    project = initialize_project("agent-app", tmp_path / "agent-app", ("core",))

    assert install_component("agent", project)

    manifest = read_manifest(project)
    names = dependency_names(project)
    skill_paths = [
        path.parent.name for path in (project / ".agents/skills").glob("*/SKILL.md")
    ]
    assert manifest["components"] == ["core", "llm", "tool-registry", "agent"]
    assert len(skill_paths) == len(set(skill_paths))
    assert skill_paths.count("testing-quality-engineering") == 1
    assert skill_paths.count("llm-engineering") == 1
    assert "agent-engineering" in skill_paths
    assert "add-tool" in skill_paths
    assert names.count("langchain-core") == 1
    assert names.count("langgraph") == 1
    assert (project / "src/agent_app/agents/runner.py").is_file()
    assert (project / "src/agent_app/tools/registry.py").is_file()
    assert (project / "tests/test_agent.py").is_file()
    assert (project / "tests/test_tools.py").is_file()
    assert "examples/run_agent.py" in (project / "README.md").read_text(
        encoding="utf-8"
    )
    result = run_generated_tests(project)
    assert result.returncode == 0, result.stdout + result.stderr
    assert_generated_ruff(project)


def test_repeated_add_is_idempotent(tmp_path: Path) -> None:
    project = initialize_project("repeat-app", tmp_path / "repeat-app", ("core",))
    assert install_component("rag", project)
    before = {
        path.relative_to(project).as_posix(): path.read_bytes()
        for path in project.rglob("*")
        if path.is_file()
    }

    assert not install_component("rag", project)
    after = {
        path.relative_to(project).as_posix(): path.read_bytes()
        for path in project.rglob("*")
        if path.is_file()
    }
    assert after == before


def test_component_conflict_preserves_user_file_and_project_configuration(
    tmp_path: Path,
) -> None:
    project = initialize_project("safe-app", tmp_path / "safe-app", ("core",))
    user_file = project / "src/safe_app/llm/contracts.py"
    user_file.parent.mkdir(parents=True)
    user_file.write_text("# user-owned\n", encoding="utf-8")
    before_manifest = (project / ".mastaba/components.json").read_text(encoding="utf-8")
    before_pyproject = (project / "pyproject.toml").read_text(encoding="utf-8")
    before_readme = (project / "README.md").read_text(encoding="utf-8")

    with pytest.raises(ComponentConflictError, match="already exists"):
        install_component("rag", project)

    assert user_file.read_text(encoding="utf-8") == "# user-owned\n"
    assert (project / ".mastaba/components.json").read_text(
        encoding="utf-8"
    ) == before_manifest
    assert (project / "pyproject.toml").read_text(encoding="utf-8") == before_pyproject
    assert (project / "README.md").read_text(encoding="utf-8") == before_readme


def test_component_add_never_overwrites_a_user_skill(tmp_path: Path) -> None:
    project = initialize_project(
        "custom-skill-app", tmp_path / "custom-skill-app", ("core",)
    )
    custom_skill = project / ".agents/skills/llm-engineering/SKILL.md"
    custom_skill.parent.mkdir(parents=True)
    custom_skill.write_text("# Existing developer skill\n", encoding="utf-8")

    with pytest.raises(ComponentConflictError, match="already exists"):
        install_component("rag", project)

    assert custom_skill.read_text(encoding="utf-8") == "# Existing developer skill\n"
    assert read_manifest(project)["components"] == ["core"]


@pytest.mark.parametrize(
    "failure", [OSError("simulated replacement failure"), KeyboardInterrupt()]
)
def test_failed_component_update_rolls_back_created_and_managed_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure: BaseException,
) -> None:
    project = initialize_project("rollback-app", tmp_path / "rollback-app", ("core",))
    managed = (
        project / "pyproject.toml",
        project / "README.md",
        project / ".env.example",
        project / ".mastaba/components.json",
    )
    original = {path: path.read_bytes() for path in managed}
    original_replace = Path.replace
    failed = False

    def fail_environment_replace(source: Path, target: Path) -> Path:
        nonlocal failed
        if Path(target).name == ".env.example" and not failed:
            failed = True
            raise failure
        return original_replace(source, target)

    monkeypatch.setattr(Path, "replace", fail_environment_replace)
    with pytest.raises(type(failure)):
        install_component("rag", project)

    assert {path: path.read_bytes() for path in managed} == original
    assert not (project / "src/rollback_app/llm").exists()
    assert not (project / "src/rollback_app/rag").exists()
    assert not (project / ".agents/skills/llm-engineering").exists()
    assert not tuple(project.rglob("*.mastaba-*"))


def test_repeated_component_install_reports_a_missing_installed_file(
    tmp_path: Path,
) -> None:
    project = initialize_project("missing-app", tmp_path / "missing-app", ("core",))
    assert install_component("rag", project)
    (project / "src/missing_app/services/knowledge.py").unlink()

    with pytest.raises(
        ComponentConflictError, match="installed requirement is missing"
    ):
        install_component("rag", project)


def test_add_reports_missing_requirements_unknown_components_and_bad_manifest(
    tmp_path: Path,
) -> None:
    project = initialize_project("broken-app", tmp_path / "broken-app", ("core",))
    (project / "src/broken_app/core/config.py").unlink()
    with pytest.raises(
        ComponentConflictError, match="installed requirement is missing"
    ):
        install_component("rag", project)

    manifest_path = project / ".mastaba/components.json"
    manifest_path.write_text('{"schema_version": 88}', encoding="utf-8")
    with pytest.raises(ComponentError, match="unsupported"):
        install_component("rag", project)


def test_skill_content_is_available_for_component_registry() -> None:
    for skill_name in component_skills(COMPONENTS):
        content = skill_content(skill_name)
        assert content.startswith("---\n")
        assert "Use this skill" in content


def test_component_registry_rejects_missing_and_incompatible_requirements(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    missing = Component(
        name="missing-requirement",
        description="Test registry validation.",
        requires=("not-registered",),
        dependencies=(),
        source_files=(),
        test_files=(),
        configuration_files=(),
        environment=(),
        migrations=(),
        skills=(),
    )
    conflict = replace(
        missing,
        name="conflict-example",
        requires=("core",),
        conflicts=("rag",),
    )
    monkeypatch.setitem(COMPONENTS, missing.name, missing)
    monkeypatch.setitem(COMPONENTS, conflict.name, conflict)

    with pytest.raises(ComponentError, match="unknown component 'not-registered'"):
        resolve_components((missing.name,))
    with pytest.raises(ComponentError, match="incompatible"):
        resolve_components(("rag", conflict.name))


def test_cli_init_component_selection_and_cli_add(tmp_path: Path) -> None:
    project = tmp_path / "cli-app"
    runner = CliRunner()
    initialized = runner.invoke(
        app,
        [
            "init",
            "cli-app",
            "--destination",
            str(project),
            "--component",
            "core",
        ],
    )
    assert initialized.exit_code == 0, initialized.output
    added = runner.invoke(app, ["add", "rag", "--project", str(project)])
    assert added.exit_code == 0, added.output
    assert read_manifest(project)["components"] == ["core", "llm", "rag"]


def test_add_preserves_user_managed_configuration_outside_owned_sections(
    tmp_path: Path,
) -> None:
    project = initialize_project("preserve-app", tmp_path / "preserve-app", ("core",))
    pyproject = project / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace(
            "# mastaba:dependencies:end",
            '    "custom-lib>=2",\n# mastaba:dependencies:end',
        ),
        encoding="utf-8",
    )
    environment = project / ".env.example"
    environment.write_text(
        environment.read_text(encoding="utf-8").replace(
            "API_KEY=replace-this-with-a-private-random-value-of-at-least-32-chars",
            "API_KEY=developer-example-value-that-is-32-characters-long",
        ),
        encoding="utf-8",
    )
    readme = project / "README.md"
    with readme.open("a", encoding="utf-8", newline="\n") as output:
        output.write("\n## Local notes\nKeep this text.\n")

    assert install_component("rag", project)

    metadata = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    assert "custom-lib>=2" in metadata["project"]["dependencies"]
    assert (
        "developer-example-value-that-is-32-characters-long"
        in environment.read_text(encoding="utf-8")
    )
    assert "## Local notes\nKeep this text." in readme.read_text(encoding="utf-8")


def test_add_detects_dependency_and_environment_conflicts(tmp_path: Path) -> None:
    project = initialize_project(
        "config-conflict-app", tmp_path / "config-conflict-app", ("core",)
    )
    pyproject = project / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace(
            "# mastaba:dependencies:end",
            '    "langchain-core>=0,<1",\n# mastaba:dependencies:end',
        ),
        encoding="utf-8",
    )
    with pytest.raises(ComponentConflictError, match="dependency conflict"):
        install_component("rag", project)

    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace(
            '    "langchain-core>=0,<1",\n', ""
        ),
        encoding="utf-8",
    )
    env = project / ".env.example"
    env.write_text(
        env.read_text(encoding="utf-8").replace("API_KEY=", "CUSTOM_KEY="),
        encoding="utf-8",
    )
    with pytest.raises(ComponentConflictError, match="environment keys"):
        install_component("rag", project)


def test_add_merges_dependencies_outside_managed_block_safely(tmp_path: Path) -> None:
    project = initialize_project(
        "external-dependency-app", tmp_path / "external-dependency-app", ("core",)
    )
    pyproject = project / "pyproject.toml"
    content = pyproject.read_text(encoding="utf-8")
    pyproject.write_text(
        content.replace(
            "# mastaba:dependencies:end\n]",
            '# mastaba:dependencies:end\n    "langchain-core>=1,<2",\n]',
        ),
        encoding="utf-8",
    )

    assert install_component("rag", project)
    assert dependency_names(project).count("langchain-core") == 1

    conflicting = initialize_project(
        "dependency-conflict-app", tmp_path / "dependency-conflict-app", ("core",)
    )
    pyproject = conflicting / "pyproject.toml"
    content = pyproject.read_text(encoding="utf-8")
    pyproject.write_text(
        content.replace(
            "# mastaba:dependencies:end\n]",
            '# mastaba:dependencies:end\n    "langchain-core<1",\n]',
        ),
        encoding="utf-8",
    )
    with pytest.raises(ComponentConflictError, match="dependency conflict"):
        install_component("rag", conflicting)
