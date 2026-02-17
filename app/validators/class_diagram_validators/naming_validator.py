import re
from app.validators.base_validator import AbstractValidator
from app.schemas.class_diagram_schema import Diagram, Class, Attribute, Method


class NamingValidator(AbstractValidator):
    """Validates naming conventions for classes, attributes, and methods"""

    def validate(self, diagram: Diagram):
        """Run all naming validations"""
        self.reset()

        for cls in diagram.classes:
            self._validate_class_name(cls)
            for attr in cls.attributes:
                self._validate_attribute_name(cls, attr)
            for method in cls.methods:
                self._validate_method_name(cls, method)

        return self.violations

    def _validate_class_name(self, cls: Class):
        """Validate class naming conventions"""
        name = cls.name

        # Check PascalCase
        if not name[0].isupper():
            self._add_violation(
                severity='medium',
                category='naming',
                element=name,
                description=f'Class name "{name}" should follow PascalCase (e.g., UserManager)',
                suggestion='Rename class to start with uppercase and use PascalCase'
            )

        # Check for underscores (should use PascalCase, not snake_case)
        if '_' in name:
            self._add_violation(
                severity='medium',
                category='naming',
                element=name,
                description=f'Class name "{name}" should not contain underscores',
                suggestion='Use PascalCase instead of snake_case (e.g., UserManager not User_Manager)'
            )

        # Check for too short names (single letter, unless generic like T, E)
        if len(name) == 1 and name not in ['T', 'E', 'K', 'V']:
            self._add_violation(
                severity='low',
                category='naming',
                element=name,
                description=f'Class name "{name}" is too short',
                suggestion='Use descriptive names for classes'
            )

    def _validate_attribute_name(self, cls: Class, attr: Attribute):
        """Validate attribute naming conventions"""
        name = attr.name

        # Check if it's a constant (all uppercase)
        if name.isupper() and len(name) > 1:
            # Constants should be UPPER_SNAKE_CASE
            if not re.match(r'^[A-Z][A-Z0-9_]*$', name):
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=f'{cls.name}.{name}',
                    description=f'Constant "{name}" should follow UPPER_SNAKE_CASE',
                    suggestion='Use UPPER_SNAKE_CASE for constants (e.g., MAX_SIZE)'
                )
            # Check specifically for missing underscores in multi-word constants
            elif len(name) > 4 and '_' not in name:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=f'{cls.name}.{name}',
                    description=f'Constant "{name}" appears to be multi-word but lacks underscores',
                    suggestion='Use UPPER_SNAKE_CASE for constants (e.g., MAX_SIZE not MAXSIZE)'
                )
            return

        # Check camelCase for attributes
        if name[0].isupper():
            self._add_violation(
                severity='low',
                category='naming',
                element=f'{cls.name}.{name}',
                description=f'Attribute "{name}" should follow camelCase',
                suggestion='Use camelCase for attributes (e.g., firstName not FirstName)'
            )

    def _validate_method_name(self, cls: Class, method: Method):
        """Validate method naming conventions"""
        name = method.name

        # Skip constructors
        if name == cls.name:
            return

        # Methods should be camelCase
        if name[0].isupper():
            self._add_violation(
                severity='low',
                category='naming',
                element=f'{cls.name}.{method.name}()',
                description=f'Method "{name}" should follow camelCase',
                suggestion='Use camelCase for methods (e.g., calculateTotal not CalculateTotal)'
            )