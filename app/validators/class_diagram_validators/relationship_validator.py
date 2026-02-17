import networkx as nx
from app.validators.base_validator import AbstractValidator
from app.schemas.class_diagram_schema import Diagram, RelationshipType


class RelationshipValidator(AbstractValidator):
    """Validates relationships between classes"""

    def validate(self, diagram: Diagram):
        """Run all relationship validations"""
        self.reset()

        self._validate_inheritance_rules(diagram)
        self._validate_composition_rules(diagram)
        self._validate_bidirectional_relationships(diagram)

        return self.violations

    def _validate_inheritance_rules(self, diagram: Diagram):
        """Validate inheritance relationships"""
        # Track multiple inheritance
        inheritance_count = {}

        for rel in diagram.relationships:
            if rel.type == RelationshipType.INHERITANCE:
                source_cls = next((c for c in diagram.classes if c.name == rel.source), None)
                target_cls = next((c for c in diagram.classes if c.name == rel.target), None)

                if not source_cls or not target_cls:
                    continue

                # Track inheritance count
                if rel.source not in inheritance_count:
                    inheritance_count[rel.source] = []
                inheritance_count[rel.source].append(rel.target)

                # Interface should not inherit from concrete class
                if source_cls.is_interface and not target_cls.is_interface and not target_cls.is_abstract:
                    self._add_violation(
                        severity='high',
                        category='inheritance',
                        element=f'{rel.source} → {rel.target}',
                        description=f'Interface "{rel.source}" cannot inherit from concrete class "{rel.target}"',
                        suggestion='Interfaces should only extend other interfaces'
                    )

        # Check for multiple inheritance
        for child, parents in inheritance_count.items():
            if len(parents) > 1:
                child_cls = next((c for c in diagram.classes if c.name == child), None)

                if child_cls and not child_cls.is_interface:
                    parents_str = ', '.join(parents)
                    self._add_violation(
                        severity='medium',
                        category='inheritance',
                        element=child,
                        description=f'Class "{child}" inherits from multiple parents: {parents_str}',
                        suggestion='Consider using composition or interfaces instead of multiple inheritance'
                    )

    def _validate_composition_rules(self, diagram: Diagram):
        """Validate composition relationships"""
        composed_classes = {}

        for rel in diagram.relationships:
            if rel.type == RelationshipType.COMPOSITION:
                if rel.target in composed_classes:
                    self._add_violation(
                        severity='medium',
                        category='composition',
                        element=f'{rel.target}',
                        description=f'Class "{rel.target}" is composed by multiple classes: {composed_classes[rel.target]} and {rel.source}',
                        suggestion='A composed object should belong to only one composite (consider using aggregation instead)'
                    )
                else:
                    composed_classes[rel.target] = rel.source

    def _validate_bidirectional_relationships(self, diagram: Diagram):
        """Check for potentially problematic bidirectional relationships"""
        directed_edges = {}

        for rel in diagram.relationships:
            if rel.type == RelationshipType.ASSOCIATION:
                edge_key = tuple(sorted([rel.source, rel.target]))

                if edge_key not in directed_edges:
                    directed_edges[edge_key] = []
                directed_edges[edge_key].append((rel.source, rel.target))

        # Check for bidirectional associations
        for edge_key, directions in directed_edges.items():
            if len(directions) >= 2:
                class1, class2 = edge_key

                self._add_violation(
                    severity='low',
                    category='design',
                    element=f'{class1} ↔ {class2}',
                    description=f'Bidirectional association between "{class1}" and "{class2}"',
                    suggestion='Consider if both directions are necessary - unidirectional is often clearer'
                )