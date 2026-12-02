import json
import sys
import time
from pathlib import Path

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind


class V2PiStub:
    @staticmethod
    def main() -> int:
        mode = sys.argv[1]
        args = sys.argv[2:]
        required = ("--print", "--no-session", "--no-extensions", "--no-mcp",
                    "--no-skills", "--no-prompt-templates", "--no-context-files", "--no-tools")
        assert all(flag in args for flag in required)
        assert args[args.index("--provider") + 1] == "rackai"
        assert args[args.index("--model") + 1] == "maxi-brain"
        assert "Response shape:" in args[args.index("--system-prompt") + 1]
        assert Path(args[args.index("--extension") + 1]).is_file()
        assert not (Path.cwd() / "architecture.json").exists()
        raw = json.load(sys.stdin)
        if mode == "timeout":
            time.sleep(10)
        if mode == "failure":
            return 7
        if mode == "empty":
            return 0
        if mode == "oversized":
            print("x" * 500_000)
            return 0
        if mode == "malformed":
            print("not JSON")
            return 0
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning
        from tests.controllers.v2_smoke_reasoning import V2SmokeReasoning

        behaviour = Behaviour(**raw["behaviour"]) if raw["behaviour"] else None
        commission = V2Commission(V2ReasoningKind(raw["kind"]), behaviour,
                                  tuple(tuple(pair) for pair in raw["facts"]), raw["correction"])
        if mode.startswith("smoke_"):
            if mode == "smoke_failure" and commission.kind == V2ReasoningKind.IMPLEMENTATION:
                return 7
            if mode == "smoke_malformed" and commission.kind == V2ReasoningKind.IMPLEMENTATION:
                print("not JSON")
                return 0
            if (mode == "smoke_corrected" and commission.kind == V2ReasoningKind.SPECIFICATION
                    and "Response contract rejection:" not in commission.correction):
                print("not JSON")
                return 0
            print(V2SmokeReasoning(mode).reply(commission))
        else:
            print(V2CampaignReasoning("success").reply(commission))
        return 0


if __name__ == "__main__":
    raise SystemExit(V2PiStub.main())
