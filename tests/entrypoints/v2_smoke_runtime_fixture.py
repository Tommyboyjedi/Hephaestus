import hashlib
import json
import sys
from pathlib import Path


class V2SmokeRuntimeFixture:
    def create(self, root: Path, mode: str) -> tuple[Path, Path]:
        working, agent = root / "working", root / "agent"
        working.mkdir()
        agent.mkdir()
        extension = root / "extension.ts"
        extension.write_text("// offline process fixture only\n")
        digest = hashlib.sha256(extension.read_bytes()).hexdigest()
        stub = Path(__file__).resolve().parents[1] / "adapters/v2_pi_stub.py"
        prefix = [sys.executable, str(stub), mode]
        verifier = [sys.executable, "-c", "import os,sys; os.execvp(sys.argv[1], sys.argv[1:])"]
        config = root / "runtime.toml"
        values = {"provider": "rackai", "model": "maxi-brain", "pi": "pi",
                  "agent_dir": str(agent), "provider_extension": str(extension),
                  "provider_extension_sha256": "0" * 64 if mode == "smoke_bad_digest" else digest,
                  "pi_prefix": prefix, "verify_prefix": verifier, "confirmed_shared_bridge": True}
        if mode == "smoke_isolated":
            jobs = root / "jobs"
            jobs.mkdir()
            wrapper = Path(__file__).with_name("v2_verify_wrapper_stub.py")
            values["verification_jobs_root"] = str(jobs)
            values["verify_prefix"] = [sys.executable, str(wrapper), str(jobs), str(root / "wrapper.jsonl")]
        config.write_text("\n".join(f"{key} = {json.dumps(value)}" for key, value in values.items()))
        return config, working
