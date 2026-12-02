import json
from pathlib import Path


class V2ObligationEvidenceReader:
    def verify(self, journal: Path, candidate: str) -> tuple[str, ...]:
        specification = json.loads(self._record(journal, "v2-frozen-specification"))
        evidence = json.loads(self._record(journal, "v2-obligation-evidence"))
        review = json.loads(self._record(journal, "v2-campaign-review"))
        if evidence["candidate"] != candidate or review["candidate"] != candidate:
            raise ValueError("V2 obligation candidate evidence does not close")
        decision = review["decision"]
        if not all(decision[key] is True for key in ("requirements_complete", "constraints_preserved", "integration_correct")):
            raise ValueError("V2 obligation review did not approve the candidate")
        expected = tuple(item["id"] for item in specification["constraints"])
        if len(set(expected)) != len(expected):
            raise ValueError("V2 obligation IDs are duplicated")
        supplied = {item["id"]: item for item in evidence["obligations"]}
        observed = {item["id"]: item for item in decision["obligations"]}
        if (len(supplied) != len(evidence["obligations"]) or len(observed) != len(decision["obligations"])
                or set(supplied) != set(expected) or set(observed) != set(expected)):
            raise ValueError("V2 obligation review coverage is incomplete")
        for item in specification["constraints"]:
            identifier = item["id"]
            original, verdict = supplied[identifier], observed[identifier]
            keys, references = original["available_evidence"], verdict["evidence"]
            if (original["kind"] != item["kind"] or original["ground"] != item["ground"]
                    or verdict["satisfied"] is not True or not verdict["reason"].strip()
                    or not keys or not references or keys[0] not in references
                    or len(set(references)) != len(references) or not set(references) <= set(keys)):
                raise ValueError("V2 obligation review evidence does not close: " + identifier)
        return expected

    def _record(self, journal: Path, name: str) -> str:
        paths = tuple(journal.glob("*-" + name + ".json"))
        if len(paths) != 1:
            raise ValueError("V2 obligation evidence is missing or ambiguous: " + name)
        return paths[0].read_text()
