import hashlib
import sys
from pathlib import Path

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.v2_pi_settings import V2PiSettings
from hephaestus.interfaces.repository.journal_port import JournalPort


class V2PiFixture:
    def settings(self, journal: JournalPort, mode: str = "success") -> V2PiSettings:
        root = journal.root.parent
        working = root / "pi-working"
        agent = root / "pi-agent"
        working.mkdir()
        agent.mkdir()
        extension = root / "provider-extension.ts"
        extension.write_text("// offline process fixture; never loaded by the Python stub\n")
        digest = hashlib.sha256(extension.read_bytes()).hexdigest()
        stub = Path(__file__).with_name("v2_pi_stub.py").resolve()
        config = PiConfig("pi", "rackai", "maxi-brain", 1 if mode == "timeout" else 60, agent,
                          (sys.executable, str(stub), mode), provider_extension=str(extension),
                          provider_extension_sha256=digest)
        return V2PiSettings(config, journal, working, True, EngineeringLimits())
