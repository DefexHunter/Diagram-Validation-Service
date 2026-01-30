"""Completeness validator for class diagrams"""
from app.schemas.class_diagram_schema import Diagram, Class, RelationshipType
from typing import List, Dict


class CompletenessValidator:
    """Validates completeness and consistency of class diagrams"""

    def __init__(self):
        self.violations = []
        self.violation_id = 0

    def reset(self):
        """Clear accumulated violations"""
        self.violations = []
        self.violation_id = 0

    def validate(self, diagram: Diagram) -> List[Dict]:
        """Run all completeness validations"""
        self.reset()

        self._check_diagram_not_empty(diagram)
        self._check_relationship_endpoints_exist(diagram)
        self._check_attribute_types(diagram)
        self._check_method_return_types(diagram)
        self._check_constructor_naming(diagram)
        self._check_getter_setter_pairs(diagram)
        self._check_inheritance_realization_mix(diagram)
        self._check_composition_aggregation_semantics(diagram)

        return self.violations

    def _next_id(self):
        self.violation_id += 1
        return self.violation_id

    def _check_diagram_not_empty(self, diagram: Diagram):
        """Check that diagram has at least one class"""
        if len(diagram.classes) == 0:
            self.violations.append({
                'id': self._next_id(),
                'type': 'empty_diagram',
                'severity': 'high',
                'element': 'diagram',
                'message': 'Class diagram contains no classes',
                'recommendation': 'Add at least one class to the diagram',
                'line_number': None
            })

    def _check_relationship_endpoints_exist(self, diagram: Diagram):
        """Check that all relationship endpoints reference existing classes"""
        class_names = {cls.name for cls in diagram.classes}

        for rel in diagram.relationships:
            if rel.source not in class_names:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'dangling_relationship',
                    'severity': 'high',
                    'element': f'{rel.source} → {rel.target}',
                    'message': f'Relationship source "{rel.source}" does not exist',
                    'recommendation': f'Define class "{rel.source}" or remove the relationship',
                    'line_number': None
                })

            if rel.target not in class_names:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'dangling_relationship',
                    'severity': 'high',
                    'element': f'{rel.source} → {rel.target}',
                    'message': f'Relationship target "{rel.target}" does not exist',
                    'recommendation': f'Define class "{rel.target}" or remove the relationship',
                    'line_number': None
                })

    def _check_attribute_types(self, diagram: Diagram):
        """Check that attributes have valid types"""
        for cls in diagram.classes:
            for attr in cls.attributes:
                if not attr.type or attr.type.strip() == '':
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'missing_attribute_type',
                        'severity': 'medium',
                        'element': f'{cls.name}.{attr.name}',
                        'message': f'Attribute "{attr.name}" in class "{cls.name}" has no type specified',
                        'recommendation': 'Specify the data type (e.g., String, int, boolean)',
                        'line_number': None
                    })

    def _check_method_return_types(self, diagram: Diagram):
        """Check that methods have return types"""
        for cls in diagram.classes:
            for method in cls.methods:
                # Skip constructors (same name as class)
                if method.name == cls.name:
                    continue

                if not method.return_type or method.return_type.strip() == '':
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'missing_return_type',
                        'severity': 'medium',
                        'element': f'{cls.name}.{method.name}()',
                        'message': f'Method "{method.name}" in class "{cls.name}" has no return type',
                        'recommendation': 'Specify return type or use "void" if method returns nothing',
                        'line_number': None
                    })

    def _check_constructor_naming(self, diagram: Diagram):
        """Check constructor naming conventions"""
        for cls in diagram.classes:
            for method in cls.methods:
                # Constructor should have same name as class
                if method.name == cls.name:
                    # Constructor should not have return type
                    if method.return_type and method.return_type.strip() != '':
                        self.violations.append({
                            'id': self._next_id(),
                            'type': 'constructor_return_type',
                            'severity': 'low',
                            'element': f'{cls.name}.{method.name}()',
                            'message': f'Constructor "{method.name}" should not have a return type',
                            'recommendation': 'Remove return type from constructor',
                            'line_number': None
                        })

    def _check_getter_setter_pairs(self, diagram: Diagram):
        """Check for getter/setter consistency"""
        for cls in diagram.classes:
            # Find getters
            getters = {}
            setters = {}

            for method in cls.methods:
                method_name_lower = method.name.lower()

                # Getter pattern: getXxx() or isXxx()
                if method_name_lower.startswith('get') and len(method.name) > 3:
                    property_name = method.name[3:]
                    getters[property_name] = method
                elif method_name_lower.startswith('is') and len(method.name) > 2:
                    property_name = method.name[2:]
                    getters[property_name] = method

                # Setter pattern: setXxx()
                if method_name_lower.startswith('set') and len(method.name) > 3:
                    property_name = method.name[3:]
                    setters[property_name] = method

            # Check for setters without getters
            for prop_name in setters:
                if prop_name not in getters:
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'incomplete_accessor',
                        'severity': 'low',
                        'element': f'{cls.name}.set{prop_name}()',
                        'message': f'Setter "set{prop_name}" has no corresponding getter in class "{cls.name}"',
                        'recommendation': f'Add getter "get{prop_name}()" or "is{prop_name}()" for consistency',
                        'line_number': None
                    })

    def _check_inheritance_realization_mix(self, diagram: Diagram):
        """Check that class doesn't both extend class and realize interface to same target"""
        for cls in diagram.classes:
            # Get all relationships from this class
            inheritances = [r for r in diagram.relationships
                           if r.source == cls.name and r.type == RelationshipType.INHERITANCE]
            realizations = [r for r in diagram.relationships
                           if r.source == cls.name and r.type == RelationshipType.REALIZATION]

            # Check for same target
            inheritance_targets = {r.target for r in inheritances}
            realization_targets = {r.target for r in realizations}

            overlap = inheritance_targets & realization_targets
            for target in overlap:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'relationship_conflict',
                    'severity': 'high',
                    'element': f'{cls.name} → {target}',
                    'message': f'Class "{cls.name}" both extends and realizes "{target}"',
                    'recommendation': 'Use either inheritance or realization, not both',
                    'line_number': None
                })

    def _check_composition_aggregation_semantics(self, diagram: Diagram):
        """Check composition and aggregation semantics"""
        # Check that composition targets are not shared
        composition_targets = {}

        for rel in diagram.relationships:
            if rel.type == RelationshipType.COMPOSITION:
                if rel.target in composition_targets:
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'composition_sharing',
                        'severity': 'medium',
                        'element': f'{rel.target}',
                        'message': f'Class "{rel.target}" is composed by multiple classes: {composition_targets[rel.target]} and {rel.source}',
                        'recommendation': 'Composition implies exclusive ownership. Consider using aggregation instead.',
                        'line_number': None
                    })
                composition_targets[rel.target] = rel.source