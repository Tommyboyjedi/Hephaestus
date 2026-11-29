import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters import LocalVerifier, SubprocessRunner
from hephaestus.composition import Composition
from hephaestus.domain import Assignment, CommandResult, Role
from hephaestus.policy import Policy
from hephaestus.ports import Job
from hephaestus.reports import (
    Advice,
    ArchitectPlan,
    Escalation,
    EvidenceItem,
    FileChange,
    FileProposal,
    Review,
    ReviewCriteria,
    RoleResponse,
    SolidAssessment,
)
from hephaestus.reports import TestAssessment as FunctionalAssessment


class ScriptedAgent:
    def __init__(self, bad: bool = False) -> None:
        self.calls: list[Role] = []
        self.bad = bad
        self.review_prompt = ""

    def execute(self, assignment: Assignment) -> RoleResponse:
        self.calls.append(assignment.role)
        if assignment.role == Role.ARCHITECT:
            return ArchitectPlan("return 2", (), ("src/value.py",),
                                 ("old tests intact",), ("value is 2",))
        if assignment.role == Role.TESTER:
            if assignment.phase == "test_review":
                return FunctionalAssessment("pass", (), "test_value")
            return FileProposal("new behaviour", (FileChange("tests/test_new.py",
                "from pathlib import Path\n\nclass TestValue:\n"
                "    def test_value(self) -> None:\n"
                "        assert 'value: int = 2' in Path('src/value.py').read_text()\n"),),
                "rationale")
        if assignment.role == Role.DEVELOPER:
            return FileProposal("set value", (FileChange(
                "tests/test_old.py" if self.bad else "src/value.py",
                "from dataclasses import dataclass\n\n@dataclass(frozen=True)\n"
                "class Value:\n    value: int = 2\n"),), "summary")
        self.review_prompt = assignment.prompt
        return Review("approve", (), SolidAssessment(True, True, True, True, True),
                      True, True, True, tuple(EvidenceItem(name, "fixture evidence")
                                             for name in sorted(ReviewCriteria().names)))


class FakeVerifier:
    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        is_red = ((workspace / "tests/test_new.py").exists()
                  and "value: int = 2" not in (workspace / "src/value.py").read_text())
        return CommandResult(int(is_red), "controlled result")


class RejectingAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        result = super().execute(assignment)
        if assignment.role == Role.REVIEWER and assignment.phase == "final_review":
            assert isinstance(result, Review)
            result = replace(result, verdict="reject", findings=("architectural regression",))
        return result


class FailureAgent(ScriptedAgent):
    def __init__(self, fail_at: Role) -> None:
        super().__init__()
        self.fail_at = fail_at

    def execute(self, assignment: Assignment) -> RoleResponse:
        if assignment.role == self.fail_at:
            self.calls.append(assignment.role)
            return Escalation("operator", "unresolved requirement", True)
        return super().execute(assignment)


class FixedVerifier:
    def __init__(self, code: int) -> None:
        self.code = code

    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        return CommandResult(self.code, "fixed verification result")


class ConsultingAgent(ScriptedAgent):
    def __init__(self, scenario: str) -> None:
        super().__init__()
        self.scenario = scenario
        self.asked = False

    def execute(self, assignment: Assignment) -> RoleResponse:
        if assignment.phase == "consultation":
            self.calls.append(assignment.role)
            if self.scenario == "invalid_advice":
                return FileProposal("invalid advice", (), "summary")
            return Advice("reuse approved interface", self.scenario == "material_change")
        if assignment.role == Role.DEVELOPER and (
                not self.asked or self.scenario == "loop"):
            self.calls.append(assignment.role)
            self.asked = True
            return Escalation("architect", "which interface?")
        if assignment.role == Role.DEVELOPER:
            assert "reuse approved interface" in assignment.prompt
        return super().execute(assignment)


class PreflightRejectingAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        report = super().execute(assignment)
        if assignment.phase == "preflight":
            assert "red_evidence" in assignment.prompt
            assert isinstance(report, Review)
            report = replace(report, verdict="reject", findings=("incorrect red test",))
        return report


class MutatingVerifier:
    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        (workspace / "tests/test_old.py").write_text("assert False")
        return CommandResult(0, "claimed green")


class LongEvidenceVerifier:
    def __init__(self, excessive: bool) -> None:
        self.excessive = excessive

    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        result = FakeVerifier().execute(command, workspace)
        if result.code:
            return CommandResult(1, "actual failure at start\n" + "x" * (
                410_000 if self.excessive else 20_000))
        return result


class PolicyAwareAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        assert "project-specific invariant" in assignment.prompt
        assert "approved_project_policy" in assignment.prompt
        return super().execute(assignment)


class FunctionalVetoAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        report = super().execute(assignment)
        if assignment.phase == "test_review":
            assert "verification_logs" in assignment.prompt
            assert isinstance(report, FunctionalAssessment)
            report = replace(report, verdict="fail", findings=("unmet edge case",))
        if assignment.phase == "final_review":
            assert "unmet edge case" in assignment.prompt
        return report


class ScopeViolatingAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        report = super().execute(assignment)
        if assignment.role == Role.DEVELOPER:
            assert isinstance(report, FileProposal)
            report = replace(report, files=(FileChange("src/unapproved.py", "value = 2"),))
        return report


class EngineeringVetoAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        report = super().execute(assignment)
        if assignment.phase == "final_review":
            assert isinstance(report, Review)
            report = replace(report, engineering_compliant=False)
        return report


class WorkflowFixtures:
    @staticmethod
    def repository(tmp_path: Path) -> Path:
        root = tmp_path / "repo"
        root.mkdir()
        (root / "src").mkdir()
        (root / "tests").mkdir()
        (root / "src/value.py").write_text("from dataclasses import dataclass\n\n@dataclass(frozen=True)\nclass Value:\n    value: int = 1\n")
        (root / "tests/test_old.py").write_text("assert True")
        for command in (["init"], ["add", "."], ["-c", "user.name=Test", "-c",
            "user.email=test@example.invalid", "commit", "-m", "baseline"]):
            subprocess.run(["git", *command], cwd=root, check=True, capture_output=True)
        return root

    @staticmethod
    def job(repository: Path, output: Path) -> Job:
        return Job(repository, "HEAD", "new value", output,
                   Policy(("src/*",), ("tests/*",), (), (("verify",),), ("red",), (1,), ("src/value.py:Value",), 2, 10))


class TestWorkflow1:
    @pytest.fixture
    def repository(self, tmp_path: Path) -> Path:
        return WorkflowFixtures.repository(tmp_path)

    def test_complete_workflow(self, repository: Path, tmp_path: Path) -> None:
        agent = ScriptedAgent()
        output = tmp_path / "output"
        assert Composition().build_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "accepted"
        assert agent.calls == [Role.ARCHITECT, Role.TESTER, Role.REVIEWER,
                               Role.DEVELOPER, Role.TESTER, Role.REVIEWER]
        assert "-    value: int = 1" in agent.review_prompt
        assert "+    value: int = 2" in agent.review_prompt
        assert "value: int = 2" in (output / "candidate/src/value.py").read_text()
        assert "value: int = 1" in (repository / "src/value.py").read_text()

    def test_rejected_test_edits_are_bounded(self, repository: Path, tmp_path: Path) -> None:
        agent = ScriptedAgent(bad=True)
        output = tmp_path / "output"
        assert Composition().build_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert agent.calls.count(Role.DEVELOPER) == 2
        assert agent.calls.count(Role.REVIEWER) == 1
        assert (output / "candidate/tests/test_old.py").read_text() == "assert True"

    def test_real_pytest_red_to_green(self, repository: Path, tmp_path: Path) -> None:
        command = (sys.executable, "-m", "pytest", "-q")
        policy = Policy(("src/*",), ("tests/*",), (), (command,), command, (1,), ("src/value.py:Value",), 2, 60)
        # Give the baseline an actual collected test, not just a module-level assertion.
        old = repository / "tests/test_old.py"
        old.write_text("class TestExisting:\n    def test_existing(self) -> None:\n        assert True\n")
        subprocess.run(["git", "add", "."], cwd=repository, check=True)
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "commit", "-m", "baseline test"], cwd=repository, check=True)
        output = tmp_path / "real-run"
        outcome = Composition().build_workflow(ScriptedAgent(), LocalVerifier(((), 60), SubprocessRunner())).run(
            Job(repository, "HEAD", "new value", output, policy))
        assert outcome == "accepted"
        logs = [p.read_text() for p in sorted(output.glob("*-verification.json"))]
        assert any("1 failed" in log for log in logs)
        assert any("2 passed" in log for log in logs)

    def test_green_suite_cannot_override_reviewer(self, repository: Path, tmp_path: Path) -> None:
        agent = RejectingAgent()
        output = tmp_path / "rejected"
        assert Composition().build_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert agent.calls.count(Role.REVIEWER) == 3
        assert not list(output.glob("*-accepted-manifest.json"))

    @pytest.mark.parametrize(("code", "roles", "message"), [
        (1, [], "Baseline verification failed"),
        (0, [Role.ARCHITECT, Role.TESTER], "New tests did not produce expected red result"),
    ])
    def test_verification_gates_stop_before_development(self, 
            repository: Path, tmp_path: Path, code: int, roles: list[Role], message: str) -> None:
        agent = ScriptedAgent()
        output = tmp_path / "blocked"
        assert Composition().build_workflow(agent, FixedVerifier(code)).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert agent.calls == roles
        assert json.loads((output / "status.json").read_text()) == {"status": "blocked"}
        assert message in next(output.glob("*-failure.json")).read_text()
        assert not list(output.glob("*-accepted-manifest.json"))
        assert "value: int = 1" in (repository / "src/value.py").read_text()

    @pytest.mark.parametrize(("role", "message"), [
        (Role.ARCHITECT, "Architect did not produce design"),
        (Role.DEVELOPER, "Developer reported a blocker"),
    ])
    def test_blockers_are_durable(self, repository: Path, tmp_path: Path, role: Role, message: str) -> None:
        agent = FailureAgent(role)
        output = tmp_path / "blocked"
        assert Composition().build_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert agent.calls[-1] == role
        assert message in next(output.glob("*-failure.json")).read_text()
        assert not list(output.glob("*-accepted-manifest.json"))


class TestWorkflow2:
    @pytest.fixture
    def repository(self, tmp_path: Path) -> Path:
        return WorkflowFixtures.repository(tmp_path)

    @pytest.mark.parametrize(("scenario", "status", "reason"), [
        ("clarify", "accepted", ""),
        ("material_change", "blocked", "reuse approved interface"),
        ("loop", "blocked", "Consultation budget exhausted"),
        ("invalid_advice", "blocked", "Invalid consultation response"),
    ])
    def test_controlled_consultation(self, repository: Path, tmp_path: Path,
                                     scenario: str, status: str, reason: str) -> None:
        agent = ConsultingAgent(scenario)
        output = tmp_path / "consult"
        assert Composition().build_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == status
        assert agent.calls.count(Role.ARCHITECT) >= 2
        assert (output / "candidate/tests/test_old.py").read_text() == "assert True"
        if status == "blocked":
            assert reason in (output / "escalation.json").read_text()
            assert not list(output.glob("*-accepted-manifest.json"))
        else:
            assert not (output / "escalation.json").exists()

    def test_preflight_has_veto(self, repository: Path, tmp_path: Path) -> None:
        agent = PreflightRejectingAgent()
        output = tmp_path / "preflight"
        assert Composition().build_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert Role.DEVELOPER not in agent.calls
        report = json.loads((output / "escalation.json").read_text())
        assert report["source"] == "reviewer"
        assert report["target"] == "operator"
        assert "incorrect red test" in str(report)

    def test_verification_cannot_mutate_tracked_inputs(self, repository: Path, tmp_path: Path) -> None:
        agent = ScriptedAgent()
        output = tmp_path / "mutation"
        result = Composition().build_workflow(agent, MutatingVerifier()).run(WorkflowFixtures.job(repository, output))
        assert result == "blocked"
        assert not agent.calls
        assert "Verifier modified tracked inputs" in (output / "escalation.json").read_text()
        assert (repository / "tests/test_old.py").read_text() == "assert True"

    @pytest.mark.parametrize("excessive", [False, True])
    def test_review_evidence_is_not_silently_truncated(self, 
            repository: Path, tmp_path: Path, excessive: bool) -> None:
        agent = ScriptedAgent()
        output = tmp_path / "evidence"
        status = Composition().build_workflow(agent, LongEvidenceVerifier(excessive)).run(WorkflowFixtures.job(repository, output))
        if excessive:
            assert status == "blocked"
            assert Role.DEVELOPER not in agent.calls
            assert "exceeds review budget" in (output / "escalation.json").read_text()
        else:
            assert status == "accepted"
            assert "actual failure at start" in agent.review_prompt

    @pytest.mark.parametrize("exists", [False, True])
    def test_operator_policy_reaches_every_role(self, repository: Path, tmp_path: Path, exists: bool) -> None:
        if exists:
            (repository / "src/policy.md").write_text("project-specific invariant")
            subprocess.run(["git", "add", "."], cwd=repository, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                            "commit", "-m", "authority"], cwd=repository, check=True)
        output = tmp_path / "authority"
        assignment = WorkflowFixtures.job(repository, output)
        assignment = replace(assignment, policy=replace(assignment.policy, authority=("src/policy.md",)))
        agent = PolicyAwareAgent()
        assert Composition().build_workflow(agent, FakeVerifier()).run(assignment) == (
            "accepted" if exists else "blocked")
        if exists:
            assert len(agent.calls) == 6
        else:
            assert not agent.calls
            assert "Missing approved authority document" in (output / "escalation.json").read_text()

    def test_tester_can_veto_green_verification_and_reviewer(self, 
            repository: Path, tmp_path: Path) -> None:
        agent = FunctionalVetoAgent()
        output = tmp_path / "test-veto"
        assert Composition().build_workflow(agent, FakeVerifier()).run(WorkflowFixtures.job(repository, output)) == "blocked"
        assert agent.calls.count(Role.TESTER) == 3
        assert "unmet edge case" in (output / "escalation.json").read_text()
        assert not list(output.glob("*-accepted-manifest.json"))


class TestWorkflow3:
    @pytest.fixture
    def repository(self, tmp_path: Path) -> Path:
        return WorkflowFixtures.repository(tmp_path)

    def test_developer_cannot_expand_architectural_scope(self, repository: Path, tmp_path: Path) -> None:
        output = tmp_path / "scope"
        assert Composition().build_workflow(ScopeViolatingAgent(), FakeVerifier()).run(
            WorkflowFixtures.job(repository, output)) == "blocked"
        assert not (output / "candidate/src/unapproved.py").exists()
        assert "outside approved architectural scope" in (output / "escalation.json").read_text()

    def test_engineering_rules_cannot_be_overridden_by_green_suite(self, 
            repository: Path, tmp_path: Path) -> None:
        output = tmp_path / "engineering-veto"
        assert Composition().build_workflow(EngineeringVetoAgent(), FakeVerifier()).run(
            WorkflowFixtures.job(repository, output)) == "blocked"
        assert not list(output.glob("*-accepted-manifest.json"))
