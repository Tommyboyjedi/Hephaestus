import json
import os
import sys
from pathlib import Path


class V2VerifyWrapperStub:
    @staticmethod
    def main() -> int:
        root, log = Path(sys.argv[1]), Path(sys.argv[2])
        cwd = Path.cwd()
        if (cwd.name != "verification-view" or cwd.parent.parent != root
                or cwd.resolve() != cwd or (cwd / ".git").exists()):
            print("Refusing to run outside a disposable job view", file=sys.stderr)
            return 64
        purpose = cwd.parent.name.split("-")[1]
        with log.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"directory": str(cwd), "purpose": purpose}) + "\n")
        os.execvp(sys.argv[3], sys.argv[3:])
        return 64


if __name__ == "__main__":
    raise SystemExit(V2VerifyWrapperStub.main())
