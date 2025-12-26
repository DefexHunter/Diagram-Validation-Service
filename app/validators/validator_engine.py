from app.validators.naming_validator import NamingValidator
from app.validators.relationship_validator import RelationshipValidator
from app.validators.structural_validator import StructuralValidator
from app.validators.semantic_validator import SemanticValidator
from app.schemas.diagram_schema import Diagram
from typing import List, Dict


class ValidatorEngine:
    """Orchestrates all validators"""

    def __init__(self):
        self.naming_validator = NamingValidator()
        self.relationship_validator = RelationshipValidator()
        self.structural_validator = StructuralValidator()
        self.semantic_validator = SemanticValidator()

    def reset(self):
        """Reset all validators (clear accumulated state)"""
        self.naming_validator.reset()
        self.relationship_validator.reset()
        self.structural_validator.reset()
        self.semantic_validator.reset()

    def validate_all(self, diagram: Diagram) -> List[Dict]:
        """Run all validators and return combined violations"""
        all_violations = []

        # Run each validator
        all_violations.extend(self.naming_validator.validate(diagram))
        all_violations.extend(self.relationship_validator.validate(diagram))
        all_violations.extend(self.structural_validator.validate(diagram))
        all_violations.extend(self.semantic_validator.validate(diagram))

        # Re-number violations sequentially
        for idx, violation in enumerate(all_violations, 1):
            violation['id'] = idx

        return all_violations