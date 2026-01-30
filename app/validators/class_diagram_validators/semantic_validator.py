from app.schemas.class_diagram_schema import Diagram, Class, RelationshipType
from typing import List, Dict
from collections import defaultdict


class SemanticValidator:
    """Validates semantic correctness and design quality"""

    def __init__(self):
        self.violations = []
        self.violation_id = 0

    def reset(self):
        """Clear accumulated violations"""
        self.violations = []
        self.violation_id = 0

    def validate(self, diagram: Diagram) -> List[Dict]:
        """Run all semantic validations"""
        self.reset()  # Clear state at start of validation

        self._detect_god_classes(diagram)
        self._validate_interfaces(diagram)
        self._check_coupling(diagram)
        self._check_abstract_classes(diagram)
        self._check_class_completeness(diagram)

        return self.violations

    def _next_id(self):
        self.violation_id += 1
        return self.violation_id

    def _detect_god_classes(self, diagram: Diagram):
        """Detect classes with too many responsibilities"""
        for cls in diagram.classes:
            method_count = len(cls.methods)
            attribute_count = len(cls.attributes)

            # God class heuristic: >15 methods or >15 attributes
            if method_count > 15:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'god_class',
                    'severity': 'high',
                    'element': cls.name,
                    'message': f'Class "{cls.name}" has {method_count} methods, indicating a "God Class" anti-pattern',
                    'recommendation': 'Consider splitting into smaller, more focused classes following Single Responsibility Principle',
                    'line_number': None
                })

            if attribute_count > 15:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'data_class',
                    'severity': 'medium',
                    'element': cls.name,
                    'message': f'Class "{cls.name}" has {attribute_count} attributes, which may indicate poor encapsulation',
                    'recommendation': 'Consider grouping related attributes into separate classes',
                    'line_number': None
                })

    def _validate_interfaces(self, diagram: Diagram):
        """Validate interface design"""
        for cls in diagram.classes:
            if cls.is_interface:
                # Interface should not have attributes
                if cls.attributes:
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'interface_violation',
                        'severity': 'high',
                        'element': cls.name,
                        'message': f'Interface "{cls.name}" should not have attributes',
                        'recommendation': 'Interfaces should only declare method signatures',
                        'line_number': None
                    })

                # Interface with too many methods (Interface Segregation Principle)
                if len(cls.methods) > 10:
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'fat_interface',
                        'severity': 'medium',
                        'element': cls.name,
                        'message': f'Interface "{cls.name}" has {len(cls.methods)} methods, violating Interface Segregation Principle',
                        'recommendation': 'Consider splitting into smaller, more specific interfaces',
                        'line_number': None
                    })

    def _check_coupling(self, diagram: Diagram):
        """Check for high coupling between classes"""
        # Count incoming and outgoing relationships per class
        fan_in = defaultdict(int)
        fan_out = defaultdict(int)

        for rel in diagram.relationships:
            fan_out[rel.source] += 1
            fan_in[rel.target] += 1

        # Check for high fan-in (many dependencies on this class)
        for cls_name, count in fan_in.items():
            if count > 7:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'high_coupling',
                    'severity': 'medium',
                    'element': cls_name,
                    'message': f'Class "{cls_name}" has high fan-in ({count} dependencies), indicating tight coupling',
                    'recommendation': 'Consider introducing abstractions or facades to reduce coupling',
                    'line_number': None
                })

        # Check for high fan-out (this class depends on many others)
        for cls_name, count in fan_out.items():
            if count > 7:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'high_coupling',
                    'severity': 'medium',
                    'element': cls_name,
                    'message': f'Class "{cls_name}" has high fan-out ({count} dependencies), indicating tight coupling',
                    'recommendation': 'Consider dependency injection or reducing direct dependencies',
                    'line_number': None
                })

    def _check_abstract_classes(self, diagram: Diagram):
        """Validate that abstract classes have at least one abstract method"""
        for cls in diagram.classes:
            if cls.is_abstract and not cls.is_interface:
                # Check if it has at least one abstract method
                has_abstract_method = any(method.is_abstract for method in cls.methods)

                if not has_abstract_method and len(cls.methods) > 0:
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'abstract_class_violation',
                        'severity': 'medium',
                        'element': cls.name,
                        'message': f'Abstract class "{cls.name}" has no abstract methods',
                        'recommendation': 'Abstract classes should have at least one abstract method, or remove abstract modifier',
                        'line_number': None
                    })

    def _check_class_completeness(self, diagram: Diagram):
        """Check that classes have at least one attribute or operation"""
        for cls in diagram.classes:
            # Skip interfaces (they're allowed to be empty or method-only)
            if cls.is_interface:
                continue

            has_members = len(cls.attributes) > 0 or len(cls.methods) > 0

            if not has_members:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'empty_class',
                    'severity': 'medium',
                    'element': cls.name,
                    'message': f'Class "{cls.name}" has no attributes or methods',
                    'recommendation': 'Add attributes or methods to define the class behavior and state',
                    'line_number': None
                })