import json
from pathlib import Path

import pytest

from tests.entrypoints.v2_smoke_report_fixture import V2SmokeReportFixture


class TestSummarizeV2Smoke:
    @pytest.fixture(scope="class")
    def campaigns(self, tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, ...]:
        return V2SmokeReportFixture().campaigns(tmp_path_factory.mktemp("v2-report"))

    def test_three_actual_offline_campaigns_cannot_qualify_without_telemetry(self, campaigns: tuple[Path, ...]) -> None:
        result = V2SmokeReportFixture().report(campaigns)
        assert result.returncode == 1, result.stdout + result.stderr
        report = json.loads(result.stdout)
        assert report["accepted"] == report["reached_developer"] == 3
        assert report["total_calls"] == 42
        assert report["total_tokens"] is None
        assert report["telemetry_complete"] is False
        assert report["v2_release_qualified"] is False

    def test_unique_synthetic_observations_measure_all_three_campaigns(self, tmp_path: Path,
                                                                 campaigns: tuple[Path, ...]) -> None:
        fixture = V2SmokeReportFixture()
        runs = fixture.simulate(tmp_path, campaigns)
        result = fixture.report(runs, tmp_path / "telemetry.json")
        assert result.returncode == 0, result.stdout + result.stderr
        report = json.loads(result.stdout)
        assert report["status"] == "original_benchmark_evidence_pass"
        assert report["accepted"] == 3 and report["telemetry_complete"] is True
        assert report["total_calls"] == 42 and report["total_tokens"] == 5460
        assert report["prompt_tokens"] == 4200 and report["completion_tokens"] == 1260
        assert report["elapsed_seconds"] == 600
        assert report["v2_release_qualified"] is False
        assert report["source_authenticity_verified"] is False and report["operator_review_required"] is True
        assert report["runs"][0]["calls"][0]["role"] == "specificator"
        assert report["runs"][0]["calls"][0]["generation_tokens_per_second"] == 15

    @pytest.mark.parametrize("defect", ["wrong_model", "tools", "missing_tokens", "duplicate",
                                      "missing", "extra", "ambiguous", "digest", "incomplete"])
    def test_bad_telemetry_never_qualifies(self, tmp_path: Path, campaigns: tuple[Path, ...], defect: str) -> None:
        fixture = V2SmokeReportFixture()
        runs = fixture.simulate(tmp_path, campaigns)
        path = tmp_path / "telemetry.json"
        export = json.loads(path.read_text())
        rows = export["observations"]
        if defect == "wrong_model":
            rows[0]["model"] = "another-model"
        if defect == "tools":
            rows[0]["offered_tools"] = 1
        if defect == "missing_tokens":
            rows[0]["completion_tokens"] = None
        if defect == "duplicate":
            rows.append(rows[0])
        if defect == "missing":
            rows.pop()
        if defect == "extra":
            rows.append({**rows[0], "invocation_id": "extra",
                         "started_at_utc": "2026-01-02T00:00:00+00:00",
                         "finished_at_utc": "2026-01-02T00:00:01+00:00"})
        if defect == "ambiguous":
            rows.append({**rows[0], "invocation_id": "ambiguous"})
        if defect == "digest":
            export["raw_sha256"] = "0" * 64
        if defect == "incomplete":
            export["complete_scope"] = False
        path.write_text(json.dumps(export))
        result = fixture.report(runs, path)
        assert result.returncode == 1, result.stdout + result.stderr
        report = json.loads(result.stdout)
        assert report["accepted"] == 3 and report["telemetry_complete"] is False
        assert report["v2_release_qualified"] is False and report["total_tokens"] is None

    @pytest.mark.parametrize("defect", ["reused_run", "candidate", "commission", "quality", "revision", "obligation"])
    def test_inconsistent_local_evidence_is_rejected(self, tmp_path: Path, campaigns: tuple[Path, ...], defect: str) -> None:
        fixture = V2SmokeReportFixture()
        runs = fixture.simulate(tmp_path, campaigns)
        if defect == "reused_run":
            runs = (runs[0], runs[0], runs[2])
        if defect == "candidate":
            (runs[0] / "fixture/project/foreign.txt").write_text("unexpected")
        if defect == "commission":
            path = next((runs[0] / "journal").glob("*-v2-pi-invocation.json"))
            record = json.loads(path.read_text())
            record["commission"] = "changed"
            path.write_text(json.dumps(record))
        if defect == "quality":
            path = next((runs[0] / "journal").glob("*-v2-accepted-manifest.json"))
            record = json.loads(path.read_text())
            (runs[0] / "journal" / record["quality_evidence"][0]).unlink()
        if defect == "obligation":
            path = next((runs[0] / "journal").glob("*-v2-campaign-review.json"))
            record = json.loads(path.read_text())
            record["decision"]["obligations"].pop()
            path.write_text(json.dumps(record))
        if defect == "revision":
            for run in runs:
                path = run / "run.json"
                record = json.loads(path.read_text())
                record["revision"] = "0" * 40
                path.write_text(json.dumps(record))
        result = fixture.report(runs, tmp_path / "telemetry.json")
        assert result.returncode == 2, result.stdout + result.stderr
        assert json.loads(result.stderr)["status"] == "invalid_evidence"
