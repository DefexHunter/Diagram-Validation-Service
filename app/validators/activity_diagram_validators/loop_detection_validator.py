import networkx as nx
from app.validators.base_validator import AbstractValidator
from app.schemas.activity_diagram_schema import ActivityDiagram, NodeType
from typing import List, Dict, Set, Tuple


class LoopDetectionValidator(AbstractValidator):
    """Validates loops and cyclic flows in activity diagrams"""

    def validate(self, diagram: ActivityDiagram) -> List[Dict]:
        self.reset()

        # Build graph and find cycles
        graph = self._build_graph(diagram)

        if graph.number_of_nodes() == 0:
            return self.violations

        # Get cycles
        cycles = []
        try:
            cycles = list(nx.simple_cycles(graph))
        except:
            cycles = self._find_cycles_manually(diagram)

        if len(cycles) == 0:
            return self.violations

        # Analyze cycles
        self._detect_infinite_loops_from_cycles(diagram, cycles)
        self._check_nested_loops_from_cycles(diagram, cycles)
        self._analyze_loop_complexity(diagram, cycles)

        # ✅ FALLBACK: If we found cycles but generated no violations, report them
        if len(cycles) > 0 and len(self.violations) == 0:
            self._add_violation(
                severity='low',
                category='loop',
                element='diagram',
                description=f"Diagram contains {len(cycles)} loop(s) with proper exit conditions",
                suggestion="Loops detected. Verify each has proper exit conditions and clear purpose."
            )

        return self.violations

    def _find_cycles_manually(self, diagram: ActivityDiagram) -> List[List[str]]:
        """Manually detect cycles using DFS"""
        cycles = []
        visited = set()
        rec_stack = []

        def dfs(node_id: str):
            if node_id in rec_stack:
                # Found a cycle
                cycle_start = rec_stack.index(node_id)
                cycle = rec_stack[cycle_start:]
                if cycle not in cycles and list(reversed(cycle)) not in cycles:
                    cycles.append(cycle[:])
                return

            if node_id in visited:
                return

            visited.add(node_id)
            rec_stack.append(node_id)

            outgoing = diagram.get_outgoing_flows(node_id)
            for flow in outgoing:
                dfs(flow.to_node)

            rec_stack.pop()

        for node in diagram.nodes:
            if node.id not in visited:
                dfs(node.id)

        return cycles

    def _detect_infinite_loops_from_cycles(self, diagram: ActivityDiagram, cycles: List[List[str]]):
        """Detect loops without proper exit conditions"""
        for cycle in cycles:
            cycle_set = set(cycle)
            has_decision = False
            has_exit = False

            for node_id in cycle:
                node = diagram.get_node_by_id(node_id)
                if not node:
                    continue

                if node.node_type == NodeType.DECISION:
                    has_decision = True
                    outgoing = diagram.get_outgoing_flows(node_id)
                    for flow in outgoing:
                        if flow.to_node not in cycle_set:
                            has_exit = True
                            break

                if has_exit:
                    break

            # Report loops WITHOUT decision nodes
            if not has_decision:
                cycle_nodes = [diagram.get_node_by_id(nid) for nid in cycle[:3] if diagram.get_node_by_id(nid)]
                cycle_labels = [n.label or n.id for n in cycle_nodes if n]

                self._add_violation(
                    severity='high',
                    category='loop',
                    element=' → '.join(cycle_labels),
                    description="Potential infinite loop without decision node",  # ✅ Fixed
                    suggestion="Add a decision node with exit condition to prevent infinite execution"
                )
            # Report loops WITH decision but NO exit
            elif has_decision and not has_exit:
                cycle_nodes = [diagram.get_node_by_id(nid) for nid in cycle[:3] if diagram.get_node_by_id(nid)]
                cycle_labels = [n.label or n.id for n in cycle_nodes if n]

                self._add_violation(
                    severity='critical',
                    category='loop',
                    element=' → '.join(cycle_labels),
                    description="Infinite loop detected - no exit path from decision node",
                    suggestion="Add an exit path from the decision node to allow loop termination"
                )

    def _check_nested_loops_from_cycles(self, diagram: ActivityDiagram, cycles: List[List[str]]):
        """Check for deeply nested loops"""
        if len(cycles) <= 1:
            return

        # Sort cycles by length (longer cycles are outer loops)
        sorted_cycles = sorted(enumerate(cycles), key=lambda x: len(x[1]), reverse=True)

        # Build nesting relationships using graph reachability
        nesting_relationships = []  # List of (outer_idx, inner_idx, depth)

        for i, (outer_idx, outer_cycle) in enumerate(sorted_cycles):
            for inner_idx, inner_cycle in sorted_cycles[i + 1:]:
                # Check if inner cycle is reachable only through outer cycle
                if self._is_nested(diagram, outer_cycle, inner_cycle):
                    depth = self._calculate_depth(outer_idx, inner_idx, nesting_relationships) + 1
                    nesting_relationships.append((outer_idx, inner_idx, depth))

        # Find maximum nesting depth
        max_depth = max([depth for _, _, depth in nesting_relationships], default=0) + 1

        if max_depth >= 3:
            self._add_violation(
                severity='high',
                category='complexity',
                element='nested loops',
                description=f"Detected {max_depth} levels of nested loops",
                suggestion="Consider refactoring deeply nested loops for better maintainability"
            )
        elif max_depth == 2:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='nested loops',
                description=f"Detected {max_depth} levels of nested loops",
                suggestion="Consider refactoring nested loops for better readability"
            )

    def _is_nested(self, diagram: ActivityDiagram, outer_cycle: List[str], inner_cycle: List[str]) -> bool:
        """Check if inner cycle is nested within outer cycle"""
        outer_set = set(outer_cycle)
        inner_set = set(inner_cycle)

        # Check if cycles share any nodes
        shared = outer_set & inner_set

        if not shared:
            return False

        # Check if all inner cycle nodes are reachable through outer cycle
        # Simple heuristic: if they share nodes and inner is smaller, likely nested
        return len(inner_cycle) < len(outer_cycle)

    def _calculate_depth(self, outer_idx: int, inner_idx: int, relationships: List[Tuple[int, int, int]]) -> int:
        """Calculate nesting depth for a cycle"""
        # Find if this inner cycle is itself an outer cycle for another
        depth = 0
        for outer, inner, d in relationships:
            if inner == outer_idx:
                depth = max(depth, d)
        return depth

    def _analyze_loop_complexity(self, diagram: ActivityDiagram, cycles: List[List[str]]):
        """Analyze overall loop complexity"""
        total_cycles = len(cycles)

        if total_cycles > 10:
            self._add_violation(
                severity='high',
                category='complexity',
                element='diagram',
                description=f"Diagram contains {total_cycles} loops - very high complexity",
                suggestion="Too many loops make the diagram hard to understand. Refactor into sub-processes."
            )
        elif total_cycles > 5:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='diagram',
                description=f"Diagram contains {total_cycles} loops",
                suggestion="High number of loops increases complexity. Consider simplifying the flow."
            )

    def _build_graph(self, diagram: ActivityDiagram) -> nx.DiGraph:
        """Build directed graph from activity diagram"""
        graph = nx.DiGraph()

        for node in diagram.nodes:
            graph.add_node(node.id)

        for flow in diagram.flows:
            if flow.from_node and flow.to_node:
                graph.add_edge(flow.from_node, flow.to_node)

        return graph