from hephaestus.data_classes.engineering.v2_campaign_review import V2CampaignReview
from hephaestus.data_classes.engineering.v2_functional_intent import V2FunctionalIntent
from hephaestus.data_classes.engineering.v2_obligation_intent import V2ObligationIntent
from hephaestus.data_classes.engineering.v2_obligation_review import V2ObligationReview
from hephaestus.data_classes.engineering.v2_requirement_quote import V2RequirementQuote
from hephaestus.data_classes.engineering.v2_specification_decision import V2SpecificationDecision
from hephaestus.enums.v2_obligation_kind import V2ObligationKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_wire_reader_port import V2WireReaderPort


class V2RequirementCodec:
    def __init__(self, reader: V2WireReaderPort) -> None:
        self.reader = reader

    def specification(self, value: object) -> V2SpecificationDecision:
        behaviours, constraints, context = self.reader.fields(value, ("behaviours", "constraints", "context"))
        return V2SpecificationDecision(
            tuple(self._functional(item) for item in self.reader.array(behaviours)),
            tuple(self._obligation(item) for item in self.reader.array(constraints)),
            tuple(self.reader.text(item) for item in self.reader.array(context)))

    def campaign_review(self, value: object) -> V2CampaignReview:
        complete, constraints, integrated, reason, obligations = self.reader.fields(
            value, ("requirements_complete", "constraints_preserved", "integration_correct", "reason", "obligations"))
        return V2CampaignReview(self.reader.boolean(complete), self.reader.boolean(constraints),
                                self.reader.boolean(integrated), self.reader.text(reason),
                                tuple(self._review(item) for item in self.reader.array(obligations)))

    def _functional(self, value: object) -> V2FunctionalIntent:
        given, when, then, requirements = self.reader.fields(value, ("given", "when", "then", "requirements"))
        return V2FunctionalIntent(self.reader.text(given), self.reader.text(when), self.reader.text(then),
                                  tuple(self._quote(item) for item in self.reader.array(requirements)))

    def _quote(self, value: object) -> V2RequirementQuote:
        requirement, excerpt = self.reader.fields(value, ("requirement", "excerpt"))
        return V2RequirementQuote(self.reader.text(requirement), self.reader.text(excerpt))

    def _obligation(self, value: object) -> V2ObligationIntent:
        kind, requirement, excerpt = self.reader.fields(value, ("kind", "requirement", "excerpt"))
        try:
            owner = V2ObligationKind(self.reader.text(kind))
        except ValueError as error:
            raise EngineeringError("V2 obligation kind must be architecture, verification or preservation") from error
        return V2ObligationIntent(owner, V2RequirementQuote(self.reader.text(requirement), self.reader.text(excerpt)))

    def _review(self, value: object) -> V2ObligationReview:
        identifier, satisfied, evidence, reason = self.reader.fields(
            value, ("id", "satisfied", "evidence", "reason"))
        return V2ObligationReview(self.reader.text(identifier), self.reader.boolean(satisfied),
                                  tuple(self.reader.text(item) for item in self.reader.array(evidence)),
                                  self.reader.text(reason))
