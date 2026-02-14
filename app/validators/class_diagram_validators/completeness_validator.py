from app.validators.base_validator import AbstractValidator
from app.schemas.class_diagram_schema import Diagram


class CompletenessValidator(AbstractValidator):
    """Validates completeness of class diagram elements"""

    def validate(self, diagram: Diagram):
        """Run all completeness validations"""
        self.reset()

        self._check_diagram_has_classes(diagram)
        self._check_relationship_endpoints_exist(diagram)
        self._check_attribute_types(diagram)
        self._check_method_return_types(diagram)
        self._check_constructor_naming(diagram)

        return self.violations

    def _check_diagram_has_classes(self, diagram: Diagram):
        """Check that diagram has at least one class"""
        if len(diagram.classes) == 0:
            self._add_violation(
                severity='high',
                category='completeness',
                element='diagram',
                description='Class diagram contains no classes',
                suggestion='Add at least one class to the diagram'
            )

    def _check_relationship_endpoints_exist(self, diagram: Diagram):
        """Check that all relationship endpoints reference existing classes"""
        class_names = {cls.name for cls in diagram.classes}

        for rel in diagram.relationships:
            if rel.source not in class_names:
                self._add_violation(
                    severity='high',
                    category='integrity',
                    element=f'{rel.source} → {rel.target}',
                    description=f'Relationship source "{rel.source}" does not exist',
                    suggestion=f'Define class "{rel.source}" or remove the relationship'
                )

            if rel.target not in class_names:
                self._add_violation(
                    severity='high',
                    category='integrity',
                    element=f'{rel.source} → {rel.target}',
                    description=f'Relationship target "{rel.target}" does not exist',
                    suggestion=f'Define class "{rel.target}" or remove the relationship'
                )

    def _check_attribute_types(self, diagram: Diagram):
        """Check that attributes have valid types"""
        for cls in diagram.classes:
            for attr in cls.attributes:
                if not attr.type or attr.type.strip() == '':
                    self._add_violation(
                        severity='medium',
                        category='completeness',
                        element=f'{cls.name}.{attr.name}',
                        description=f'Attribute "{attr.name}" in class "{cls.name}" has no type specified',
                        suggestion='Specify the data type (e.g., String, int, boolean)'
                    )

    def _check_method_return_types(self, diagram: Diagram):
        """Check that methods have return types"""
        for cls in diagram.classes:
            for method in cls.methods:
                # Skip constructors (same name as class)
                if method.name == cls.name:
                    continue

                if not method.return_type or method.return_type.strip() == '':
                    self._add_violation(
                        severity='medium',
                        category='completeness',
                        element=f'{cls.name}.{method.name}()',
                        description=f'Method "{method.name}" in class "{cls.name}" has no return type',
                        suggestion='Specify return type or use "void" if method returns nothing'
                    )

    def _check_constructor_naming(self, diagram: Diagram):
        """Check constructor naming conventions"""
        for cls in diagram.classes:
            for method in cls.methods:
                # Constructor should have same name as class
                if method.name == cls.name:
                    # Constructor should not have return type
                    if method.return_type and method.return_type.strip() != '':
                        self._add_violation(
                            severity='low',
                            category='naming',
                            element=f'{cls.name}.{method.name}()',
                            description=f'Constructor "{method.name}" should not have a return type',
                            suggestion='Remove return type from constructor'
                        )