from collections import defaultdict
from app.validators.base_validator import AbstractValidator
from app.schemas.class_diagram_schema import Diagram


class SemanticValidator(AbstractValidator):
    """Validates semantic design issues"""

    def validate(self, diagram: Diagram):
        """Run all semantic validations"""
        self.reset()

        self._check_god_classes(diagram)
        self._validate_interfaces(diagram)
        self._check_coupling(diagram)
        self._check_abstract_classes(diagram)

        return self.violations

    def _check_god_classes(self, diagram: Diagram):
        """Check for classes with too many responsibilities (God Classes)"""
        for cls in diagram.classes:
            method_count = len(cls.methods)
            attribute_count = len(cls.attributes)

            # God class detection
            if method_count > 20:
                self._add_violation(
                    severity='high',
                    category='design',
                    element=cls.name,
                    description=f'Class "{cls.name}" has {method_count} methods, indicating it may be a God Class',
                    suggestion='Consider splitting responsibilities into multiple classes (Single Responsibility Principle)'
                )

            # Data class detection
            if attribute_count > 15:
                self._add_violation(
                    severity='medium',
                    category='design',
                    element=cls.name,
                    description=f'Class "{cls.name}" has {attribute_count} attributes, which may indicate poor encapsulation',
                    suggestion='Consider grouping related attributes into separate classes'
                )

    def _validate_interfaces(self, diagram: Diagram):
        """Validate interface design"""
        for cls in diagram.classes:
            if cls.is_interface:
                # Interface should not have attributes
                if cls.attributes:
                    self._add_violation(
                        severity='high',
                        category='design',
                        element=cls.name,
                        description=f'Interface "{cls.name}" should not have attributes',
                        suggestion='Interfaces should only declare method signatures'
                    )

                # Interface with too many methods
                if len(cls.methods) > 10:
                    self._add_violation(
                        severity='medium',
                        category='design',
                        element=cls.name,
                        description=f'Interface "{cls.name}" has {len(cls.methods)} methods, violating Interface Segregation Principle',
                        suggestion='Consider splitting into smaller, more specific interfaces'
                    )

    def _check_coupling(self, diagram: Diagram):
        """Check for high coupling between classes"""
        fan_in = defaultdict(int)
        fan_out = defaultdict(int)

        for rel in diagram.relationships:
            fan_out[rel.source] += 1
            fan_in[rel.target] += 1

        # Check for high fan-in
        for cls_name, count in fan_in.items():
            if count > 7:
                self._add_violation(
                    severity='medium',
                    category='coupling',
                    element=cls_name,
                    description=f'Class "{cls_name}" has high fan-in ({count} dependencies), indicating tight coupling',
                    suggestion='Consider introducing abstractions or facades to reduce coupling'
                )

        # Check for high fan-out
        for cls_name, count in fan_out.items():
            if count > 7:
                self._add_violation(
                    severity='medium',
                    category='coupling',
                    element=cls_name,
                    description=f'Class "{cls_name}" has high fan-out ({count} dependencies), indicating tight coupling',
                    suggestion='Consider dependency injection or reducing direct dependencies'
                )

    def _check_abstract_classes(self, diagram: Diagram):
        """Validate abstract classes"""
        for cls in diagram.classes:
            if cls.is_abstract and not cls.is_interface:
                # Check if it has at least one abstract method
                has_abstract_method = any(method.is_abstract for method in cls.methods)

                if not has_abstract_method and len(cls.methods) > 0:
                    self._add_violation(
                        severity='medium',
                        category='design',
                        element=cls.name,
                        description=f'Abstract class "{cls.name}" has no abstract methods',
                        suggestion='Add at least one abstract method or make the class concrete'
                    )