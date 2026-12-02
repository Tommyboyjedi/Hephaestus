from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.verification.v2_verification_view_request import (
    V2VerificationViewRequest,
)
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.verification_view import VerificationView


class TestVerificationView:
    def _request(self, root: Path) -> V2VerificationViewRequest:
        source, journal = root / "candidate", root / "journal"
        source.mkdir()
        journal.mkdir()
        (source / "source.py").write_text("value = 1\n")
        return V2VerificationViewRequest(source, journal, FileInventory().scan(source), "verification")

    @pytest.mark.parametrize("isolated", [False, True])
    def test_exact_fresh_copy_and_cleanup(self, tmp_path: Path, isolated: bool) -> None:
        request = self._request(tmp_path)
        jobs = tmp_path / "jobs"
        jobs.mkdir()
        inventory = FileInventory()
        allocator = VerificationView(inventory, jobs if isolated else None)
        with allocator.open(request) as first:
            assert first.name == ("verification-view" if isolated else "candidate")
            assert first.parent.parent == (jobs if isolated else request.journal)
            assert inventory.scan(first) == request.expected
            (first / "report.xml").write_text("writable")
        assert not first.parent.exists()
        with allocator.open(request) as second:
            assert first != second and inventory.scan(second) == request.expected
            assert not (second / "report.xml").exists()
        assert not second.parent.exists() and inventory.scan(request.source) == request.expected

    def test_exception_cleans_only_allocated_directory(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        jobs = tmp_path / "jobs"
        jobs.mkdir()
        existing = jobs / "existing-job"
        existing.mkdir()
        with pytest.raises(RuntimeError, match="probe"), VerificationView(FileInventory(), jobs).open(request):
            raise RuntimeError("probe")
        assert list(jobs.iterdir()) == [existing]

    @pytest.mark.parametrize("defect", ["relative", "wrong_name", "absent", "nested", "symlink", "stale"])
    def test_invalid_authority_is_rejected(self, tmp_path: Path, defect: str) -> None:
        request = self._request(tmp_path)
        jobs = tmp_path / "jobs"
        jobs.mkdir()
        if defect == "relative":
            jobs = Path("jobs")
        if defect == "wrong_name":
            jobs = tmp_path / "journal"
        if defect == "absent":
            jobs.rmdir()
        if defect == "nested":
            jobs = request.source / "jobs"
            jobs.mkdir()
        if defect == "symlink":
            jobs.rmdir()
            jobs.symlink_to(request.journal, target_is_directory=True)
        if defect == "stale":
            (request.source / "source.py").write_text("value = 2\n")
        with pytest.raises(EngineeringError), VerificationView(FileInventory(), jobs).open(request):
            pytest.fail("invalid allocation became executable")

    def test_canonical_mutation_is_detected_even_on_exception(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        jobs = tmp_path / "jobs"
        jobs.mkdir()
        with (pytest.raises(EngineeringError, match="changed canonical candidate"),
              VerificationView(FileInventory(), jobs).open(request)):
            (request.source / "source.py").write_text("changed")
            raise RuntimeError("probe")
        assert not list(jobs.iterdir())

    @pytest.mark.parametrize("stage", ["v2-refactor-probe", "v2-normalize-probe", "untrusted-evidence"])
    @pytest.mark.parametrize("isolated", [False, True])
    def test_pinned_staging_sources(self, tmp_path: Path, stage: str, isolated: bool) -> None:
        request = self._request(tmp_path)
        source = request.journal / stage / "candidate"
        source.parent.mkdir()
        request.source.rename(source)
        request = replace(request, source=source)
        jobs = tmp_path / "jobs"
        jobs.mkdir()
        allocator = VerificationView(FileInventory(), jobs if isolated else None)
        if stage == "untrusted-evidence":
            with pytest.raises(EngineeringError), allocator.open(request):
                pytest.fail("journal evidence became executable")
        else:
            with allocator.open(request) as view:
                assert view != source and FileInventory().scan(view) == request.expected
            assert not view.parent.exists()
        assert FileInventory().scan(source) == request.expected
