"""Validator for structural issues in class diagrams - FIXED to use consistent violation format"""
from app.validators.base_validator import AbstractValidator
from app.schemas.class_diagram_schema import Diagram, RelationshipType
import networkx as nx


class StructuralValidator(AbstractValidator):
    """Validates structural properties of class diagrams"""

    def validate(self, diagram: Diagram):
        """Run all structural validations"""
        self.reset()

        self._detect_circular_dependencies(diagram)
        self._check_inheritance_depth(diagram)
        self._detect_orphaned_elements(diagram)
        self._check_duplicate_members(diagram)

        return self.violations

    def _detect_circular_dependencies(self, diagram: Diagram):
        """Detect circular dependencies in relationships"""
        graph = nx.DiGraph()

        # Build dependency graph (all relationship types can cause circular deps)
        for rel in diagram.relationships:
            graph.add_edge(rel.source, rel.target)

        # Find cycles
        try:
            cycles = list(nx.simple_cycles(graph))

            for cycle in cycles:
                cycle_path = ' → '.join(cycle + [cycle[0]])
                # ✅ FIXED: Use _add_violation for consistency
                self._add_violation(
                    severity='high',
                    category='structure',
                    element=cycle_path,
                    description=f'Circular dependency detected: {cycle_path}',
                    suggestion='Break the cycle using dependency inversion or remove unnecessary relationships'
                )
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
            try:
                descendants = nx.descendants(inh_graph, node)
                for desc in descendants:
                    paths = list(nx.all_simple_paths(inh_graph, node, desc))
                    for path in paths:
                        depth = len(path) - 1
                        max_depth = max(max_depth, depth)

                        if depth > 5:
                            # ✅ FIXED: Use _add_violation for consistency
                            self._add_violation(
                                severity='medium',
                                category='structure',
                                element=' → '.join(path),
                                description=f'Inheritance depth of {depth} exceeds recommended maximum of 5',
                                suggestion='Consider flattening hierarchy or using composition over inheritance'
                            )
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

                # ✅ FIXED: Use _add_violation for consistency
                self._add_violation(
                    severity='medium',
                    category='completeness',
                    element=cls.name,
                    description=f'Class "{cls.name}" has no relationships with other classes',
                    suggestion='Consider if this class should be connected or if it belongs in this diagram'
                )

    def _check_duplicate_members(self, diagram: Diagram):
        """Check for duplicate attributes or methods within the same class"""
        for cls in diagram.classes:
            # Check duplicate attributes
            attr_names = [attr.name for attr in cls.attributes]
            attr_counts = {}
            for attr_name in attr_names:
                attr_counts[attr_name] = attr_counts.get(attr_name, 0) + 1

            for attr_name, count in attr_counts.items():
                if count > 1:
                    # ✅ FIXED: Use _add_violation for consistency
                    self._add_violation(
                        severity='high',
                        category='integrity',
                        element=f'{cls.name}.{attr_name}',
                        description=f'Attribute "{attr_name}" is defined {count} times in class "{cls.name}"',
                        suggestion='Remove duplicate attribute definitions'
                    )

            # Check duplicate methods
            method_names = [method.name for method in cls.methods]
            method_counts = {}
            for method_name in method_names:
                method_counts[method_name] = method_counts.get(method_name, 0) + 1

            for method_name, count in method_counts.items():
                if count > 1:
                    # ✅ FIXED: Use _add_violation for consistency
                    self._add_violation(
                        severity='high',
                        category='integrity',
                        element=f'{cls.name}.{method_name}()',
                        description=f'Method "{method_name}()" is defined {count} times in class "{cls.name}"',
                        suggestion='Remove duplicate method definitions or use method overloading properly'
                    )