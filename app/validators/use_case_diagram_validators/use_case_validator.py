from app.validators.base_validator import AbstractValidator
from app.schemas.use_case_diagram_schema import UseCaseDiagram
from typing import List, Dict


class UseCaseValidator(AbstractValidator):
    """Validates use case definitions"""

    def validate(self, diagram: UseCaseDiagram) -> List[Dict]:
        self.reset()

        self._check_use_case_naming(diagram)
        self._check_duplicate_use_cases(diagram)
        self._validate_use_case_complexity(diagram)
        self._check_isolated_use_cases(diagram)

        return self.violations

    def _check_use_case_naming(self, diagram: UseCaseDiagram):
        """Validate use case naming conventions"""
        for uc in diagram.use_cases:
            # Empty name
            if not uc.name or len(uc.name.strip()) == 0:
                self._add_violation(
                    severity='high',
                    category='naming',
                    element='<empty>',
                    description='Use case has no name',
                    suggestion='Provide a meaningful name starting with a verb (e.g., "Place Order", "Validate Payment")'
                )
                continue

            # Too short
            if len(uc.name) < 5:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=uc.name,
                    description=f'Use case name "{uc.name}" is too short',
                    suggestion='Use descriptive names that clearly indicate the goal (e.g., "Search Products")'
                )

            # Should start with a verb
            verbs = ['add', 'create', 'update', 'delete', 'view', 'search', 'validate',
                     'process', 'manage', 'generate', 'send', 'receive', 'login', 'logout',
                     'register', 'submit', 'approve', 'reject', 'export', 'import', 'browse',
                     'place', 'make', 'pay', 'apply', 'borrow', 'return', 'reserve']

            first_word = uc.name.split()[0].lower() if uc.name.split() else ''
            if first_word not in verbs and len(uc.name.split()) > 0:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=uc.name,
                    description=f'Use case "{uc.name}" should start with a verb',
                    suggestion='Use verb-noun format (e.g., "View Order History", "Update Profile")'
                )

            # Check for vague names
            if any(vague in uc.name.lower() for vague in ['do something', 'handle', 'manage data']):
                self._add_violation(
                    severity='medium',
                    category='naming',
                    element=uc.name,
                    description=f'Use case name "{uc.name}" is too vague',
                    suggestion='Be specific about what the use case accomplishes'
                )

    def _check_duplicate_use_cases(self, diagram: UseCaseDiagram):
        """Check for duplicate use case names"""
        seen = set()
        for uc in diagram.use_cases:
            if uc.name in seen:
                self._add_violation(
                    severity='high',
                    category='integrity',
                    element=uc.name,
                    description=f'Use case "{uc.name}" is defined multiple times',
                    suggestion='Remove duplicate use case definitions or use <<include>>/<<extend>>'
                )
            seen.add(uc.name)

    def _validate_use_case_complexity(self, diagram: UseCaseDiagram):
        """Check diagram complexity"""
        uc_count = len(diagram.use_cases)

        if uc_count == 0:
            self._add_violation(
                severity='high',
                category='completeness',
                element='diagram',
                description='Use case diagram has no use cases',
                suggestion='Add use cases that represent system functionalities'
            )

        if uc_count > 20:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='diagram',
                description=f'Use case diagram has {uc_count} use cases',
                suggestion='Consider breaking into multiple diagrams by functional area or actor'
            )

    def _check_isolated_use_cases(self, diagram: UseCaseDiagram):
        """Find use cases with no connections"""
        uc_names = {uc.name for uc in diagram.use_cases}
        connected_ucs = set()

        for rel in diagram.relationships:
            if diagram.get_usecase_by_name(rel.source):
                connected_ucs.add(rel.source)
            if diagram.get_usecase_by_name(rel.target):
                connected_ucs.add(rel.target)

        isolated = uc_names - connected_ucs

        for uc_name in isolated:
            self._add_violation(
                severity='high',
                category='completeness',
                element=uc_name,
                description=f'Use case "{uc_name}" has no connections to actors or other use cases',
                suggestion='Connect use case to at least one actor, or use <<include>>/<<extend>> relationships'
            )