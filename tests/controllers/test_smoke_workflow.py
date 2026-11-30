import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.job import Job
from hephaestus.factories.composition import Composition
from tests.controllers.smoke_agent import SmokeAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent


class TestSmokeWorkflow:
    @pytest.mark.parametrize("semantic_fault", [False, True], ids=["positive", "semantic-negative"])
    def test_labelled_polymorphic_delivery(self, tmp_path: Path, semantic_fault: bool) -> None:
        examples = Path(__file__).resolve().parents[2] / "examples/smoke"
        root = tmp_path / "smoke"
        shutil.copytree(examples / "project", root)
        for command in (["init"], ["add", "."], ["-c", "user.name=Test", "-c",
                         "user.email=test@example.invalid", "commit", "-m", "baseline"]):
            subprocess.run(["git", *command], cwd=root, check=True, capture_output=True)
        output = tmp_path / "run"
        job = Job(root, "HEAD", (examples / "task.md").read_text(), output,
                  Policy.load(examples / "policy.toml"))
        result = Composition().build_regression_workflow(TracedFixtureAgent(SmokeAgent(semantic_fault)),
            LocalVerifier(((), 60), SubprocessRunner())).run(job)
        logs = "\n".join(path.read_text() for path in sorted(output.glob("*-verification.json")))
        assert result == "accepted", logs
        assert "1 failed" in logs
        assert "Required test coverage of 90% reached" in logs
        assert Composition().compliance().inspect(output / "candidate") == ()
        registry = json.loads((output / "candidate/architecture.json").read_text())
        assert any(item["implementation"] == "services.lower_formatter.LowerFormatter"
                   for item in registry["bindings"])
        assert not (root / "src/demo/services/lower_formatter.py").exists()
        assert list(output.glob("*-accepted-manifest.json"))
        binding = json.loads(next(output.glob("*-scope-bound.json")).read_text())
        assert binding["source_paths"] == ["src/demo/services/lower_formatter.py"]
        # The independent oracle is not supplied to the scripted engineering roles.
        # A negative control passing the ordinary gates is a measured blind spot, not a pass.
        oracle = subprocess.run([sys.executable, "-c",
            ("from src.demo.services.lower_formatter import LowerFormatter; "
             "assert LowerFormatter().format('ẞ') == 'ß'")],
            cwd=output / "candidate", capture_output=True, text=True, check=False)
        assert oracle.returncode == int(semantic_fault), oracle.stderr
        if semantic_fault:
            assert "AssertionError" in oracle.stderr

        summary = subprocess.run([sys.executable, str(examples.parents[1] / "scripts/summarize_run.py"),
                                  str(output)], capture_output=True, text=True, check=True)
        measured = json.loads(summary.stdout)
        assert measured["status"] == result
        assert measured["roles"]["reviewer"]["role_attempts"] == 3
        assert measured["roles"]["specificator"]["role_attempts"] == 1
        specification = json.loads(next(output.glob("*-behaviour-specification.json")).read_text())
        assert len(specification["behaviours"]) == 5
        indexed = json.loads(next(output.glob("*-request-index.json")).read_text())
        spans = {item["id"]: item["text"] for item in indexed["spans"]}
        assert indexed["task"] == job.task
        assert all(text in job.task for text in spans.values())
        constraints = "".join(spans[ref] for ref in specification["constraint_refs"])
        assert "existing test modifications, verification changes or separate abstraction." in constraints
        assert "typed test\nmethods." in constraints
        covered = set(specification["constraint_refs"]) | {
            ref for item in specification["behaviours"] for ref in item["request_refs"]}
        assert set(spans) - covered == {"REQ-001"}
        assert indexed["spans"][0] == {
            "id": "REQ-001", "text": "# Add lowercase formatting\n", "coverage_required": False}
        assert {item["id"] for item in indexed["spans"] if item["coverage_required"]} == covered
        preflight = next(json.loads(p.read_text()) for p in output.glob("*-reviewer-input.json")
                         if json.loads(p.read_text())["phase"] == "preflight")
        gate = preflight["red_gate"]
        assert gate["expected_codes"] == [1] and gate["accepted"] is True
        assert gate["assessment"]["code"] == 1 and gate["assessment"]["structured"] is True
        assert gate["assessment"]["defects"] == []
        assert any(outcome == "failure" for _, outcome in gate["assessment"]["outcomes"])
        assert measured["roles"]["developer"]["role_attempts"] == 1
        assert measured["roles"]["developer"]["pi_calls"] == 0
        assert measured["token_usage"] is None
