import json
import re
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.v2_gate_event import V2GateEvent
from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_result import V2LeafResult
from hephaestus.data_classes.engineering.v2_leaf_run_services import V2LeafRunServices
from hephaestus.data_classes.engineering.v2_leaf_state import V2LeafState
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.engineering.v2_subdivision_seed import V2SubdivisionSeed
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.exceptions.engineering_error import EngineeringError


class V2LeafRunner:
    def __init__(self, services: V2LeafRunServices) -> None:
        self.services = services

    def run(self, request: V2LeafRequest) -> V2LeafResult:
        self._validate(request)
        checkpoint = self.services.checkpoints.capture(request.root, request.journal.root / "baseline")
        if checkpoint.manifest != request.baseline:
            raise EngineeringError("V2 baseline checkpoint differs from pinned manifest")
        try:
            baseline = self.services.dispatch.baseline(request)
            state = V2LeafState(request.behaviour.id, request.baseline.fingerprint, request.baseline.fingerprint)
            return self._loop(V2LeafContext(request, state, baseline), checkpoint)
        except Exception as error:
            self.services.checkpoints.restore(request.root, checkpoint)
            if self.services.inventory.scan(request.root) != request.baseline:
                raise EngineeringError("V2 abort failed to restore pinned baseline") from error
            request.journal.record("v2-leaf-aborted", json.dumps({"reason": str(error)}))
            raise

    def _validate(self, request: V2LeafRequest) -> None:
        root, journal = request.root, request.journal.root
        if (not root.is_dir() or not journal.is_dir() or any(journal.iterdir())
                or root.resolve().is_relative_to(journal.resolve()) or journal.resolve().is_relative_to(root.resolve())
                or any(path.is_symlink() for path in (root, journal, *root.parents, *journal.parents))
                or (root / ".git").exists() or self.services.inventory.scan(root) != request.baseline):
            raise EngineeringError("V2 requires a pinned disposable candidate and fresh external journal")
        behaviours = (request.behaviour, *request.related_behaviours)
        if (len(behaviours) > request.policy.limits.behaviour_steps
                or len({item.id for item in behaviours}) != len(behaviours)
                or any(not re.fullmatch(r"BH-[0-9]+(?:\.[0-9]+)*", item.id)
                       or not all((item.given.strip(), item.when.strip(), item.then.strip(), item.request_excerpt.strip()))
                       for item in behaviours)
                or len({*request.source_paths, request.test_path}) != len(request.source_paths) + 1
                or (request.existing is not None and request.composition is not None)
                or any((root / request.policy.safe_path(path)).exists() !=
                       (request.existing is not None and path == request.source_path)
                       for path in (*request.source_paths, request.test_path))):
            raise EngineeringError("V2 requires a grounded leaf and absent distinct target paths")

    def _loop(self, context: V2LeafContext, baseline: Checkpoint) -> V2LeafResult:
        request = context.request
        checkpoints = {baseline.manifest.fingerprint: baseline}
        events: list[V2GateEvent] = []
        terminal = (V2LeafPhase.VERIFIED, V2LeafPhase.BLOCKED, V2LeafPhase.SUBDIVISION_REQUIRED)
        while context.state.phase not in terminal:
            state = context.state
            if len(events) >= self.services.recovery.events or self.services.inventory.scan(request.root).fingerprint != state.candidate:
                raise EngineeringError("V2 event budget exhausted or candidate identity changed")
            if state.phase in (V2LeafPhase.TEST_RENDER, V2LeafPhase.IMPLEMENTATION) and state.candidate not in checkpoints:
                checkpoints[state.candidate] = self.services.checkpoints.capture(
                    request.root, request.journal.root / ("checkpoint-" + str(state.sequence)))
            if state.phase == V2LeafPhase.ROLLBACK:
                self.services.checkpoints.restore(request.root, checkpoints[state.rollback_target])
                step = V2LeafStep(context, V2GateOutcome.PASS, evidence="Restored exact checkpoint")
            else:
                step = self.services.dispatch.execute(context)
            event = self._observe(context, step)
            revised = self.services.transition.advance(state, event)
            request.journal.record("v2-event", json.dumps(asdict(event)))
            events.append(event)
            failed = context.failed_sources
            if state.phase == V2LeafPhase.GREEN and step.outcome == V2GateOutcome.REJECT:
                digest = self.services.inventory.scan(request.root).get(request.implementation_path)
                if digest is None:
                    raise EngineeringError("V2 rejected implementation lacks source evidence")
                failed = (*failed, digest)
            context = replace(step.context, state=revised, failed_sources=failed)
        request.journal.record("v2-leaf-result", json.dumps(asdict(context.state)))
        verified = tuple(group.behaviour.id for group in context.behaviour_tests) if (
            context.state.phase == V2LeafPhase.VERIFIED) else ()
        request.journal.record("v2-package-verification", json.dumps({
            "verified_behaviours": verified, "candidate": context.state.candidate}))
        seed = self._seed(context, tuple(events)) if context.state.phase == V2LeafPhase.SUBDIVISION_REQUIRED else None
        return V2LeafResult(context.state, tuple(events), verified, seed)

    def _seed(self, context: V2LeafContext, events: tuple[V2GateEvent, ...]) -> V2SubdivisionSeed:
        if context.design is None or context.tests is None or context.latest_run is None:
            raise EngineeringError("V2 subdivision lacks verified parent evidence")
        failures = tuple(event for event in events
                         if event.phase == V2LeafPhase.GREEN and event.outcome == V2GateOutcome.REJECT)
        if len(failures) != 2 or len(set(context.failed_sources)) != 2:
            raise EngineeringError("V2 subdivision requires two distinct rejected source artifacts")
        return V2SubdivisionSeed(context.design, context.tests, context.behaviour_tests,
                                 failures[-1].test_manifest, context.failed_sources, context.latest_run)

    def _observe(self, context: V2LeafContext, step: V2LeafStep) -> V2GateEvent:
        request, state = context.request, context.state
        after = self.services.inventory.scan(request.root)
        frozen = Manifest(tuple(item for item in after.entries if item.path != request.implementation_path))
        observation = request.journal.record("v2-observation", json.dumps({
            "phase": state.phase, "outcome": step.outcome, "detail": step.evidence,
            "diagnostic": step.diagnostic, "candidate": after.fingerprint}))
        return V2GateEvent(state.sequence + 1, state.phase, step.outcome, state.candidate,
                           after.fingerprint, observation.name, frozen.fingerprint, step.diagnostic)
