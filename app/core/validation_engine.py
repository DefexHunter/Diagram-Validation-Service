from app.parsers.parser_factory import ParserFactory
from app.validators.validator_factory import ValidatorFactory
from app.schemas.base_schema import BaseDiagram
from typing import List, Dict


class ValidationEngine:
    """Generic validation engine for all diagram types"""

    def __init__(self):
        self.parser_factory = ParserFactory()
        self.validator_factory = ValidatorFactory()

    def validate(self, content: str, diagram_type: str, format: str = 'plantuml') -> Dict:
        """Parse and validate diagram"""

        # Step 1: Parse diagram with specified format
        parser = self.parser_factory.create_parser(diagram_type, format)
        diagram = parser.parse(content)

        # Step 2: Get appropriate validators (format-independent!)
        validators = self.validator_factory.create_validators(diagram_type)

        # Step 3: Run all validators
        all_violations = []
        for validator in validators:
            violations = validator.validate(diagram)
            all_violations.extend(violations)

        # Step 4: Re-number violations
        for idx, violation in enumerate(all_violations, 1):
            violation['id'] = idx

        return {
            'diagram': diagram,
            'violations': all_violations
        }