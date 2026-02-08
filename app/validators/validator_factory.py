from typing import List
from app.validators.base_validator import AbstractValidator


class ValidatorFactory:
    """Factory to create validators for diagram types"""

    _validator_sets = {
        'class': [
            #'app.validators.class_diagram_validators.naming_validator.NamingValidator',
            'app.validators.class_diagram_validators.structural_validator.StructuralValidator',
            'app.validators.class_diagram_validators.relationship_validator.RelationshipValidator',
            'app.validators.class_diagram_validators.semantic_validator.SemanticValidator',
            'app.validators.class_diagram_validators.completeness_validator.CompletenessValidator',
            'app.validators.class_diagram_validators.cohesion_coupling_validator.CohesionCouplingValidator',
        ],
        'sequence': [
            'app.validators.sequence_diagram_validators.message_validator.MessageValidator',
            'app.validators.sequence_diagram_validators.lifeline_validator.LifelineValidator',
            'app.validators.sequence_diagram_validators.timing_validator.TimingValidator',
            'app.validators.sequence_diagram_validators.completeness_validator.CompletenessValidator',
            'app.validators.sequence_diagram_validators.fragment_validator.FragmentValidator',
            'app.validators.sequence_diagram_validators.sequence_flow_validator.SequenceFlowValidator',
            'app.validators.sequence_diagram_validators.activation_validator.ActivationValidator',
        ],
        'activity': [
            'app.validators.activity_diagram_validators.flow_validator.FlowValidator',
            'app.validators.activity_diagram_validators.node_validator.NodeValidator',
            'app.validators.activity_diagram_validators.synchronization_validator.SynchronizationValidator',
            'app.validators.activity_diagram_validators.completeness_validator.CompletenessValidator',
            'app.validators.activity_diagram_validators.performance_validator.PerformanceValidator',
            'app.validators.activity_diagram_validators.loop_detection_validator.LoopDetectionValidator',
            'app.validators.activity_diagram_validators.guard_completeness_validator.GuardCompletenessValidator',
            'app.validators.activity_diagram_validators.exception_flow_validator.ExceptionFlowValidator',
            'app.validators.activity_diagram_validators.cyclomatic_complexity_validator.CyclomaticComplexityValidator',
        ],
        'usecase': [
            'app.validators.use_case_diagram_validators.actor_validator.ActorValidator',
            'app.validators.use_case_diagram_validators.use_case_validator.UseCaseValidator',
            'app.validators.use_case_diagram_validators.relationship_validator.RelationshipValidator',
            'app.validators.use_case_diagram_validators.completeness_validator.CompletenessValidator',
        ],
    }

    @classmethod
    def create_validators(cls, diagram_type: str) -> List[AbstractValidator]:
        validator_paths = cls._validator_sets.get(diagram_type.lower(), [])
        validators = []

        for path in validator_paths:
            module_path, class_name = path.rsplit('.', 1)
            module = __import__(module_path, fromlist=[class_name])
            validator_class = getattr(module, class_name)
            validators.append(validator_class())

        return validators