from app.schemas.class_diagram_schema import Diagram, RelationshipType
from typing import List, Dict
import networkx as nx


class StructuralValidator:
    """Validates structural integrity and design patterns"""

    def __init__(self):
        self.violations = []
        self.violation_id = 0

    def reset(self):
        """Clear accumulated violations"""
        self.violations = []
        self.violation_id = 0

    def validate(self, diagram: Diagram) -> List[Dict]:
        """Run all structural validations"""
        self.reset()  # Clear state at start of validation

        self._detect_circular_dependencies(diagram)
        self._check_inheritance_depth(diagram)
        self._detect_orphaned_elements(diagram)

        return self.violations

    def _next_id(self):
        self.violation_id += 1
        return self.violation_id

    def _detect_circular_dependencies(self, diagram: Diagram):
        """Detect circular dependencies using graph analysis"""
        # Build directed graph
        dep_graph = nx.DiGraph()

        for rel in diagram.relationships:
            # Check all directed relationships for cycles
            if rel.type in [RelationshipType.INHERITANCE, RelationshipType.DEPENDENCY,
                            RelationshipType.ASSOCIATION]:
                dep_graph.add_edge(rel.source, rel.target)

        # Find all cycles
        try:
            cycles = list(nx.simple_cycles(dep_graph))

            for cycle in cycles:
                # Sort cycle to start from alphabetically first node for consistency
                if cycle:
                    min_idx = cycle.index(min(cycle))
                    sorted_cycle = cycle[min_idx:] + cycle[:min_idx]
                    cycle_path = ' → '.join(sorted_cycle) + ' → ' + sorted_cycle[0]
                else:
                    cycle_path = ' → '.join(cycle) + ' → ' + cycle[0]

                self.violations.append({
                    'id': self._next_id(),
                    'type': 'circular_dependency',
                    'severity': 'high',
                    'element': cycle_path,
                    'message': f'Circular dependency detected:  {cycle_path}',
                    'recommendation': 'Break the cycle by introducing an interface or removing bidirectional dependency',
                    'line_number': None
                })
        except:
            pass

    def _check_inheritance_depth(self, diagram: Diagram):
        """Check inheritance hierarchy depth"""
        # Build inheritance graph
        inh_graph = nx.DiGraph()

        for rel in diagram.relationships:
            if rel.type == RelationshipType.INHERITANCE:
                inh_graph.add_edge(rel.target, rel.source)  # Parent -> Child

        # Find maximum depth
        max_depth = 0

        for node in inh_graph.nodes():
            # Find all paths from this node
            try:
                descendants = nx.descendants(inh_graph, node)
                for desc in descendants:
                    paths = list(nx.all_simple_paths(inh_graph, node, desc))
                    for path in paths:
                        depth = len(path) - 1
                        max_depth = max(max_depth, depth)

                        if depth > 5:
                            self.violations.append({
                                'id': self._next_id(),
                                'type': 'deep_inheritance',
                                'severity': 'medium',
                                'element': ' → '.join(path),
                                'message': f'Inheritance depth of {depth} exceeds recommended maximum of 5',
                                'recommendation': 'Consider flattening hierarchy or using composition over inheritance',
                                'line_number': None
                            })
            except:
                pass

    def _detect_orphaned_elements(self, diagram: Diagram):
        """Find classes with no relationships"""
        connected = set()

        for rel in diagram.relationships:
            connected.add(rel.source)
            connected.add(rel.target)

        for cls in diagram.classes:
            if cls.name not in connected:
                # Check if it's a utility class (has methods and most are static)
                if len(cls.methods) > 0:
                    static_method_count = sum(1 for m in cls.methods if m.is_static)
                    # Skip if more than 50% of methods are static (utility class pattern)
                    if static_method_count >= len(cls.methods) * 0.5:
                        continue

                # Flag as orphaned
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'orphaned_element',
                    'severity': 'medium',
                    'element': cls.name,
                    'message': f'Class "{cls.name}" has no relationships with other classes',
                    'recommendation': 'Consider if this class should be connected or if it belongs in this diagram',
                    'line_number': None
                })