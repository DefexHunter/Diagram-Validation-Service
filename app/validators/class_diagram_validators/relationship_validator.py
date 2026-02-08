import networkx as nx
from app.schemas.class_diagram_schema import Diagram, Relationship, RelationshipType
from typing import List, Dict, Set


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
        self.reset()

        self._validate_inheritance_rules(diagram)
        self._validate_composition_rules(diagram)
        self._validate_bidirectional_relationships(diagram)
        self._check_relationship_cycles(diagram)
        self._analyze_coupling_patterns(diagram)

        return self.violations

    def _next_id(self):
        self.violation_id += 1
        return self.violation_id

    def _validate_inheritance_rules(self, diagram: Diagram):
        """Validate inheritance relationships"""
        # Track multiple inheritance
        inheritance_count = {}

        for rel in diagram.relationships:
            if rel.type == RelationshipType.INHERITANCE:
                # Check if source and target exist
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
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'inheritance_violation',
                        'severity': 'high',
                        'element': f'{rel.source} → {rel.target}',
                        'message': f'Interface "{rel.source}" cannot inherit from concrete class "{rel.target}"',
                        'recommendation': 'Interfaces should only extend other interfaces',
                        'line_number': None
                    })

        # ✅ Check for multiple inheritance (classes inheriting from multiple parents)
        for child, parents in inheritance_count.items():
            if len(parents) > 1:
                child_cls = next((c for c in diagram.classes if c.name == child), None)

                # Multiple inheritance is problematic for classes (but okay for interfaces)
                if child_cls and not child_cls.is_interface:
                    parents_str = ', '.join(parents)
                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'multiple_inheritance',
                        'severity': 'medium',
                        'element': child,
                        'message': f'Class "{child}" inherits from multiple parents: {parents_str}',
                        'recommendation': 'Consider using composition or interfaces instead of multiple inheritance',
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
        """Check for potentially problematic bidirectional relationships using NetworkX"""
        # Build undirected graph for bidirectional detection
        graph = nx.Graph()

        # Track directed edges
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
                # Bidirectional relationship found
                class1, class2 = edge_key

                self.violations.append({
                    'id': self._next_id(),
                    'type': 'bidirectional_association',
                    'severity': 'low',
                    'element': f'{class1} ↔ {class2}',
                    'message': f'Bidirectional association between "{class1}" and "{class2}"',
                    'recommendation': 'Consider if both directions are necessary - unidirectional is often clearer',
                    'line_number': None
                })

    def _check_relationship_cycles(self, diagram: Diagram):
        """Detect cycles in dependency/association relationships"""
        # Build directed graph excluding inheritance (which can have valid hierarchies)
        graph = nx.DiGraph()

        for rel in diagram.relationships:
            if rel.type in [RelationshipType.DEPENDENCY, RelationshipType.ASSOCIATION]:
                graph.add_edge(rel.source, rel.target, rel_type=rel.type.value)

        # Find cycles
        try:
            cycles = list(nx.simple_cycles(graph))

            for cycle in cycles:
                if len(cycle) > 1:  # Ignore self-references
                    cycle_path = ' → '.join(cycle) + ' → ' + cycle[0]

                    # Determine severity based on cycle length
                    if len(cycle) == 2:
                        severity = 'low'
                        message = f'Bidirectional dependency cycle: {cycle_path}'
                    elif len(cycle) <= 4:
                        severity = 'medium'
                        message = f'Dependency cycle detected: {cycle_path}'
                    else:
                        severity = 'high'
                        message = f'Complex dependency cycle detected: {cycle_path}'

                    self.violations.append({
                        'id': self._next_id(),
                        'type': 'dependency_cycle',
                        'severity': severity,
                        'element': cycle_path,
                        'message': message,
                        'recommendation': 'Break the cycle using interfaces or dependency inversion',
                        'line_number': None
                    })
        except:
            pass

    def _analyze_coupling_patterns(self, diagram: Diagram):
        """Analyze coupling patterns using graph metrics"""
        # Build complete relationship graph
        graph = nx.DiGraph()

        for rel in diagram.relationships:
            graph.add_edge(rel.source, rel.target, rel_type=rel.type.value)

        # Calculate metrics for each class
        for cls in diagram.classes:
            if cls.name not in graph:
                continue

            # Calculate fan-in (afferent coupling)
            try:
                fan_in = graph.in_degree(cls.name)
            except:
                fan_in = 0

            # Calculate fan-out (efferent coupling)
            try:
                fan_out = graph.out_degree(cls.name)
            except:
                fan_out = 0

            # Check for hub classes (high fan-in)
            if fan_in > 10:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'high_coupling',
                    'severity': 'medium',
                    'element': cls.name,
                    'message': f'Class "{cls.name}" has high fan-in ({fan_in} incoming dependencies)',
                    'recommendation': 'This class is heavily depended upon - ensure it is stable and well-tested',
                    'line_number': None
                })

            # Check for classes with too many dependencies (high fan-out)
            if fan_out > 10:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'high_coupling',
                    'severity': 'high',
                    'element': cls.name,
                    'message': f'Class "{cls.name}" has high fan-out ({fan_out} outgoing dependencies)',
                    'recommendation': 'Too many dependencies - consider breaking into smaller classes',
                    'line_number': None
                })


