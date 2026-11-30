"""Summarize local engineering evidence without exporting source or prompts."""

import argparse
import json
from pathlib import Path

from hephaestus.enums.role import Role


class SummarizeRun:
    @staticmethod
    def summarize(root: Path) -> str:
        if not root.is_dir():
            raise ValueError("Run directory does not exist")
        patterns = ("role-start", "role-finish", "role-valid", "role-failure", "role-veto")
        events = {kind: [json.loads(p.read_text()) for p in root.glob(f"*-{kind}.json")]
                  for kind in patterns}
        calls = [json.loads(p.read_text()) for p in root.glob("*.call-*.metrics.json")]
        roles = {}
        for role in Role:
            current = {kind: [e for e in records if e["role"] == role.value]
                       for kind, records in events.items()}
            processes = [e for e in calls if e["role"] == role.value]
            roles[role.value] = {
                "role_attempts": len(current["role-start"]),
                "role_finishes": len(current["role-finish"]),
                "valid_reports": len(current["role-valid"]),
                "validated_after_correction": sum(e["corrections"] > 0 for e in current["role-valid"]),
                "recorded_failures": len(current["role-failure"]),
                "valid_vetoes": len(current["role-veto"]),
                "elapsed_seconds": sum(e["elapsed_seconds"] for e in current["role-finish"]),
                "pi_calls": len(processes),
                "pi_elapsed_seconds": sum(e.get("elapsed_seconds", 0) for e in processes),
                "pi_nonzero_exits": sum(e.get("exit_code") not in (0, None) for e in processes),
                "pi_incomplete_calls": sum(e["status"] != "process_returned" for e in processes),
                "token_usage": None,
            }
        status_path = root / "status.json"
        status = json.loads(status_path.read_text())["status"] if status_path.is_file() else "incomplete"
        return json.dumps({"status": status, "roles": roles,
                           "actual_model": None, "token_usage": None}, indent=2)

    @staticmethod
    def main() -> None:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("run_directory", type=Path)
        print(SummarizeRun.summarize(parser.parse_args().run_directory))


if __name__ == "__main__":
    SummarizeRun.main()
