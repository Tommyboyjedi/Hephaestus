from dataclasses import dataclass


@dataclass(frozen=True)
class EngineeringLimits:
    authority_chars: int = 128_000
    diff_chars: int = 400_000
    review_chars: int = 400_000
    consultations: int = 2
    proposal_files: int = 40
    file_bytes: int = 512_000
    default_attempts: int = 3
    default_timeout: int = 900
    max_timeout: int = 7200
    max_attempts: int = 10
    class_lines: int = 100
    parameters: int = 2
    branches: int = 3
    recovery_rounds: int = 1
    behaviour_steps: int = 6
    behaviour_split_depth: int = 3
    behaviour_split_children: int = 6
    behaviour_nodes: int = 64
    report_corrections: int = 1
    test_artifact_corrections: int = 1
    role_invocations: int = 128
    repository_context_bytes: int = 128_000
    context_page_chars: int = 4_000
    context_initial_pages: int = 12
    context_search_results: int = 32
    context_search_pages: int = 3
    context_requests: int = 8
    refactor_rounds: int = 12
