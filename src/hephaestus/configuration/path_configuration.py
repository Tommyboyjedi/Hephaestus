from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PathConfiguration:
    protected_patterns: tuple[str, ...] = (".git", ".github", ".pi", ".gitignore", "AGENTS.md", "CLAUDE.md",
                 "architecture.json", "engineering_checklist.py", "staged_prompt.py", "incremental_refactor.py", "refactor_candidate.py", "artifact_recovery.py", "functional_preparation.py", "test_dispute_review.py", "campaign_factory.py", "candidate_checks.py", "functional_tests.py", "test_assertions.py", "prompt_text.py", "prompt_renderer.py", "check_architecture.py", "syntax_rules.py", "syntax_inspector.py", "package_inspector.py",
                 "package_dependency_inspector.py", "package_rules.py", "boundary_inspector.py", "duplication_inspector.py", "duplication_rules.py",
                 "architecture_audit.py", "binding_audit.py", "registry_reader.py",
                 "repository_compliance.py", "repository_context_builder.py", "repository_index.py", "invocation_prompt.py", "registry_update.py", "quality_plan.py", "verification_requirements.py", "check_quality.py", "normalization_prompt.py", "intake_prompt.py", "repository_intake.py", "role_invocation.py", "engineering_team.py", "review_facts.py", "review_audit_facts.py", "review_claim_prompt.py", "pytest_red_evidence.py", "verification_runner.py", "test_preparation.py", "specification_prompt.py", "behaviour_traceability.py", "behaviour_hierarchy.py", "focused_tests.py", "test_scaffold.py", "test_scaffold_port.py", "test_logic.py", "test_case.py", "oracle_decision.py", "oracle_facts.py", "oracle_review.py", "oracle_review_port.py", "role_submission.py", "behaviour_campaign.py", "assignment_campaign.py", "focused_preparation.py", "focused_delivery.py", "behaviour_verification.py", "trace_repair.py", "recovery_prompt.py", "recovery.py", "step_delivery.py", "ENGINEERING_STANDARDS.md",
                 "ARCHITECTURE.md", "DEPLOYMENT.md", "ruff.toml", ".ruff.toml", "mypy.ini",
                 ".coveragerc", "tsconfig*.json", ".gitleaks.toml", "sitecustomize.py",
                 "usercustomize.py", "Pipfile*", "requirements*", "pyrightconfig.json",
                 "pyproject.toml", "requirements*.txt", "uv.lock", "poetry.lock",
                 "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
                 "pytest.ini", "setup.cfg", "setup.py", "tox.ini", "conftest.py",
                 "Makefile", "Dockerfile", "Dockerfile.*", "compose*.yml",
                 "compose*.yaml", ".env*", ".gitattributes", ".gitmodules")
