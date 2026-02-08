from app.validators.base_validator import AbstractValidator
from app.schemas.activity_diagram_schema import ActivityDiagram, NodeType
from typing import List, Dict


class CyclomaticComplexityValidator(AbstractValidator):
    """Validates cyclomatic complexity of activity diagrams"""

    def validate(self, diagram: ActivityDiagram) -> List[Dict]:
        self.reset()

        self._calculate_cyclomatic_complexity(diagram)
        self._check_cognitive_complexity(diagram)

        return self.violations

    def _calculate_cyclomatic_complexity(self, diagram: ActivityDiagram):
        """
        Calculate McCabe's Cyclomatic Complexity
        Formula: M = E - N + 2P
        where E = edges, N = nodes, P = connected components

        Simplified: M = Number of decision points + 1
        """
        decision_nodes = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]

        # Basic cyclomatic complexity
        complexity = len(decision_nodes) + 1

        # Thresholds based on industry standards
        if complexity > 20:
            self._add_violation(
                severity='high',
                category='complexity',
                element='diagram',
                description=f"Very high cyclomatic complexity: {complexity}",
                suggestion="Complexity > 20 is considered very high risk. Break into sub-processes."
            )
        elif complexity > 10:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='diagram',
                description=f"High cyclomatic complexity: {complexity}",
                suggestion="Complexity 11-20 is moderate-high risk. Consider refactoring."
            )
        elif complexity > 5:
            self._add_violation(
                severity='low',
                category='complexity',
                element='diagram',
                description=f"Moderate cyclomatic complexity: {complexity}",
                suggestion="Complexity 6-10 is acceptable but monitor growth."
            )

    def _check_cognitive_complexity(self, diagram: ActivityDiagram):
        """
        Check cognitive complexity (nesting and structural complexity)
        """
        # Count nested structures
        max_nesting = self._calculate_max_nesting_depth(diagram)

        if max_nesting > 4:
            self._add_violation(
                severity='high',
                category='complexity',
                element='diagram',
                description=f"Deep nesting detected: {max_nesting} levels",
                suggestion="Nesting > 4 levels significantly increases cognitive load. Refactor to reduce nesting."
            )
        elif max_nesting > 3:
            self._add_violation(
                severity='low',
                category='complexity',
                element='diagram',
                description=f"Moderate nesting: {max_nesting} levels",
                suggestion="Consider flattening nested structures for better readability."
            )

        # Check for multiple concurrent parallel flows
        fork_nodes = [n for n in diagram.nodes if n.node_type == NodeType.FORK]

        total_parallel_paths = 0
        for fork in fork_nodes:
            outgoing = diagram.get_outgoing_flows(fork.id)
            total_parallel_paths += len(outgoing)

        if total_parallel_paths > 5:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='diagram',
                description=f"Many parallel paths: {total_parallel_paths} total branches",
                suggestion="Many concurrent paths increase cognitive complexity. Consider grouping related activities."
            )

    def _calculate_max_nesting_depth(self, diagram: ActivityDiagram, current_node_id: str = None, depth: int = 0,
                                     visited: set = None) -> int:
        """Calculate maximum nesting depth using DFS"""
        if visited is None:
            visited = set()
            # Start from initial nodes
            initial_nodes = [n for n in diagram.nodes if n.node_type == NodeType.INITIAL]
            if not initial_nodes:
                return 0
            max_depth = 0
            for initial in initial_nodes:
                depth_result = self._calculate_max_nesting_depth(diagram, initial.id, 0, set())
                max_depth = max(max_depth, depth_result)
            return max_depth

        if current_node_id is None or current_node_id in visited:
            return depth

        visited.add(current_node_id)

        node = diagram.get_node_by_id(current_node_id)
        if not node:
            return depth

        current_depth = depth

        # Increase depth for decision and fork nodes
        if node.node_type in [NodeType.DECISION, NodeType.FORK]:
            current_depth += 1

        outgoing = diagram.get_outgoing_flows(current_node_id)

        if not outgoing:
            return current_depth

        max_child_depth = current_depth
        for flow in outgoing:
            child_depth = self._calculate_max_nesting_depth(diagram, flow.to_node, current_depth, visited.copy())
            max_child_depth = max(max_child_depth, child_depth)

        return max_child_depth