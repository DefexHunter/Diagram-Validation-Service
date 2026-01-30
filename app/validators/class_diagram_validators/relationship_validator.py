from app.schemas.class_diagram_schema import Diagram, Relationship, RelationshipType
from typing import List, Dict


class RelationshipValidator:
    """Validates relationship correctness and best practices"""

    def __init__(self):
        self.violations = []
        self.violation_id = 0

    def reset(self):
        """Clear accumulated violations"""
        self.violations = []
        self.violation_id = 0

    def validate(self, diagram: Diagram) -> List[Dict]:
        """Run all relationship validations"""
        self.reset()  # Clear state at start of validation

        self._validate_inheritance_rules(diagram)
        self._validate_composition_rules(diagram)
        self._validate_bidirectional_relationships(diagram)

        return self.violations

    def _next_id(self):
        self.violation_id += 1
        return self.violation_id

    def _validate_inheritance_rules(self, diagram: Diagram):
        """Validate inheritance relationships"""
        # Track inheritance parents for each class
        inheritance_parents = {}  # child -> list of parents

        for rel in diagram.relationships:
            if rel.type == RelationshipType.INHERITANCE:
                if rel.source not in inheritance_parents:
                    inheritance_parents[rel.source] = []
                inheritance_parents[rel.source].append(rel.target)

        # Check for multiple inheritance
        for child, parents in inheritance_parents.items():
            if len(parents) > 1:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'multiple_inheritance',
                    'severity': 'medium',
                    'element': f'{child} → {", ".join(parents)}',
                    'message': f'Class "{child}" inherits from multiple parents: {", ".join(parents)}',
                    'recommendation': 'Multiple inheritance can lead to complexity. Consider using interfaces or composition.',
                    'line_number': None
                })

        # Check existing validations
        for rel in diagram.relationships:
            if rel.type == RelationshipType.INHERITANCE:
                # Check if source and target exist
                source_cls = next((c for c in diagram.classes if c.name == rel.source), None)
                target_cls = next((c for c in diagram.classes if c.name == rel.target), None)

                if not source_cls or not target_cls:
                    continue

                # Interface should not inherit from concrete class
                if source_cls.is_interface and not target_cls.is_interface and not target_cls.is_abstract:
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'inheritance_violation',
                        'severity': 'high',
                        'element': f'{rel.source} → {rel.target}',
                        'message': f'Interface "{rel.source}" cannot inherit from concrete class "{rel.target}"',
                        'recommendation': 'Interfaces should only extend other interfaces',
                        'line_number': None
                    })


    def _validate_composition_rules(self, diagram: Diagram):
        """Validate composition relationships"""
        # Track composition relationships
        composed_classes = {}

        for rel in diagram.relationships:
            if rel.type == RelationshipType.COMPOSITION:
                if rel.target in composed_classes:
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'composition_violation',
                        'severity': 'medium',
                        'element': f'{rel.target}',
                        'message': f'Class "{rel.target}" is composed by multiple classes: {composed_classes[rel.target]} and {rel.source}',
                        'recommendation': 'A composed object should belong to only one composite (consider using aggregation instead)',
                        'line_number': None
                    })
                else:
                    composed_classes[rel.target] = rel.source

    def _validate_bidirectional_relationships(self, diagram: Diagram):
        """Check for potentially problematic bidirectional relationships"""
        relationships_map = {}

        for rel in diagram.relationships:
            key = f'{rel.source}->{rel.target}'
            reverse_key = f'{rel.target}->{rel.source}'

            if reverse_key in relationships_map:
                # Bidirectional relationship found
                if rel.type == RelationshipType.ASSOCIATION:
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'bidirectional_association',
                        'severity': 'low',
                        'element': f'{rel.source} ↔ {rel.target}',
                        'message': f'Bidirectional association between "{rel.source}" and "{rel.target}"',
                        'recommendation': 'Consider if bidirectional navigation is necessary; unidirectional is often clearer',
                        'line_number': None
                    })
            else:
                relationships_map[key] = rel