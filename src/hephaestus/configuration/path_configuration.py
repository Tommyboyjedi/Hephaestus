from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PathConfiguration:
    protected_patterns: tuple[str, ...] = (".git", ".github", ".pi", ".gitignore", "AGENTS.md", "CLAUDE.md",
                 "architecture.json", "v2_call_scenario.py", "v2_gate_event.py", "v2_gate_outcome.py", "v2_leaf_phase.py", "v2_leaf_recovery.py", "v2_leaf_recovery_port.py", "v2_leaf_replay.py", "v2_leaf_replay_port.py", "v2_leaf_replay_request.py", "v2_leaf_state.py", "v2_leaf_transition.py", "v2_leaf_transition_port.py", "v2_literal.py", "v2_logic_scenario.py", "v2_recovery_policy.py", "v2_rendered_tests.py", "v2_symbol.py", "v2_symbol_catalog.py", "v2_symbol_catalog_port.py", "v2_symbol_declaration.py", "v2_symbol_request.py", "v2_test_body.py", "v2_test_body_port.py", "v2_test_body_request.py", "v2_test_compiler.py", "v2_test_compiler_port.py", "v2_test_render_request.py", "v2_test_scenario.py", "v2_binding_choice.py", "v2_design_request.py", "v2_design_artifacts.py", "v2_protocol_shape.py", "v2_protocol_shape_port.py", "v2_design_compiler_port.py", "v2_protocol_shape_reader.py", "v2_design_compiler.py", "v2_method_logic.py", "v2_implementation_request.py", "v2_implementation_compiler_port.py", "v2_implementation_compiler.py", "v2_test_case_evidence.py", "v2_test_run.py", "v2_test_expectation.py", "v2_test_verdict.py", "v2_pytest_report_port.py", "v2_test_judgment_port.py", "v2_pytest_report.py", "v2_test_judgment.py", "v2_verification_request.py", "v2_verification_services.py", "v2_verification_port.py", "v2_verification.py", "v2_reasoning_kind.py", "v2_wire_reply.py", "v2_wire_object.py", "v2_test_decision.py", "v2_implementation_decision.py", "v2_oracle_decision.py", "v2_reasoning_decision.py", "v2_wire_reader_port.py", "v2_reasoning_codec_port.py", "v2_wire_reader.py", "v2_reasoning_codec.py", "v2_commission.py", "v2_reasoning_settings.py", "v2_final_decision.py", "v2_reasoning_port.py", "v2_reasoning_gateway.py", "v2_artifact_kind.py", "v2_leaf_request.py", "v2_artifact_request.py", "v2_artifact_writer_port.py", "v2_artifact_writer.py", "v2_leaf_context.py", "v2_leaf_step.py", "v2_leaf_artifact_stages_port.py", "v2_leaf_artifact_services.py", "v2_leaf_artifact_stages.py", "v2_leaf_gate_stages_port.py", "v2_leaf_gate_services.py", "v2_leaf_gate_stages.py", "V2_REBUILD_CHARTER.md", "check_architecture.py", "syntax_rules.py", "syntax_inspector.py", "package_inspector.py",
                 "package_dependency_inspector.py", "package_rules.py", "boundary_inspector.py", "duplication_inspector.py", "duplication_rules.py",
                 "architecture_audit.py", "binding_audit.py", "registry_reader.py",
                 "repository_compliance.py", "repository_context_builder.py", "repository_index.py", "invocation_prompt.py", "registry_update.py", "quality_plan.py", "verification_requirements.py", "check_quality.py", "normalization_prompt.py", "intake_prompt.py", "repository_intake.py", "role_invocation.py", "engineering_team.py", "review_facts.py", "review_claim_prompt.py", "specification_prompt.py", "behaviour_traceability.py", "recovery_prompt.py", "recovery.py", "step_delivery.py", "ENGINEERING_STANDARDS.md",
                 "ARCHITECTURE.md", "DEPLOYMENT.md", "ruff.toml", ".ruff.toml", "mypy.ini",
                 ".coveragerc", "tsconfig*.json", ".gitleaks.toml", "sitecustomize.py",
                 "usercustomize.py", "Pipfile*", "requirements*", "pyrightconfig.json",
                 "pyproject.toml", "requirements*.txt", "uv.lock", "poetry.lock",
                 "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
                 "pytest.ini", "setup.cfg", "setup.py", "tox.ini", "conftest.py",
                 "Makefile", "Dockerfile", "Dockerfile.*", "compose*.yml",
                 "compose*.yaml", ".env*", ".gitattributes", ".gitmodules")
