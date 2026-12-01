from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_composition_decision import V2CompositionDecision
from hephaestus.data_classes.engineering.v2_campaign_review import V2CampaignReview
from hephaestus.data_classes.engineering.v2_final_decision import V2FinalDecision
from hephaestus.data_classes.engineering.v2_implementation_decision import V2ImplementationDecision
from hephaestus.data_classes.engineering.v2_oracle_decision import V2OracleDecision
from hephaestus.data_classes.engineering.v2_specification_decision import V2SpecificationDecision
from hephaestus.data_classes.engineering.v2_specification_review import V2SpecificationReview
from hephaestus.data_classes.engineering.v2_subdivision_decision import V2SubdivisionDecision
from hephaestus.data_classes.engineering.v2_test_decision import V2TestDecision

type V2ReasoningDecision = (V2BindingChoice | V2TestDecision | V2ImplementationDecision | V2OracleDecision | V2FinalDecision
                            | V2SpecificationDecision | V2SpecificationReview | V2CampaignReview | V2SubdivisionDecision | V2CompositionDecision)
