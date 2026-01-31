import networkx as nx
from app.validators.base_validator import AbstractValidator
from app.schemas.activity_diagram_schema import ActivityDiagram, NodeType
from typing import List, Dict, Set


class LoopDetectionValidator(AbstractValidator):
    """Validates loops and cyclic flows in activity diagrams"""

    def validate(self, diagram: ActivityDiagram) -> List[Dict]:
        self.reset()

        self._detect_infinite_loops(diagram)
        self._check_loop_exit_conditions(diagram)
        self._check_nested_loops(diagram)

        return self.violations

    def _detect_infinite_loops(self, diagram: ActivityDiagram):
        """Detect potential infinite loops without exit conditions"""
        graph = self._build_graph(diagram)

        # Find all cycles
        try:
            cycles = list(nx.simple_cycles(graph))
        except:
            return

        for cycle in cycles:
            # Check if cycle has a decision node with exit path
            has_exit = False

            for node_id in cycle:
                node = diagram.get_node_by_id(node_id)
                if not node:
                    continue

                if node.node_type == NodeType.DECISION:
                    # Check if decision has outgoing edge leaving the cycle
                    outgoing = diagram.get_outgoing_flows(node_id)
                    for flow in outgoing:
                        if flow.to_node not in cycle:
                            has_exit = True
                            break

                if has_exit:
                    break

            if not has_exit:
                cycle_nodes = [diagram.get_node_by_id(nid) for nid in cycle if diagram.get_node_by_id(nid)]
                cycle_labels = [n.label or n.id for n in cycle_nodes if n]

                self._add_violation(
                    severity='high',
                    category='loop',
                    element=' → '.join(cycle_labels[:3]) + ('...' if len(cycle_labels) > 3 else ''),
                    description=f"Potential infinite loop detected with no exit condition",
                    suggestion="Add a decision node with an exit path to prevent infinite execution"
                )

    def _check_loop_exit_conditions(self, diagram: ActivityDiagram):
        """Check that loops have proper exit conditions"""
        graph = self._build_graph(diagram)

        try:
            cycles = list(nx.simple_cycles(graph))
        except:
            return

        for cycle in cycles:
            decision_nodes = []

            for node_id in cycle:
                node = diagram.get_node_by_id(node_id)
                if node and node.node_type == NodeType.DECISION:
                    decision_nodes.append(node)

            if not decision_nodes:
                cycle_nodes = [diagram.get_node_by_id(nid) for nid in cycle[:3] if diagram.get_node_by_id(nid)]
                cycle_labels = [n.label or n.id for n in cycle_nodes if n]

                self._add_violation(
                    severity='medium',
                    category='loop',
                    element=' → '.join(cycle_labels),
                    description="Loop without decision node - unclear exit condition",
                    suggestion="Add a decision node to clearly define loop exit condition"
                )

    def _check_nested_loops(self, diagram: ActivityDiagram):
        """Check for deeply nested loops (complexity issue)"""
        graph = self._build_graph(diagram)

        try:
            cycles = list(nx.simple_cycles(graph))
        except:
            return

        # Check for nested cycles
        for i, cycle1 in enumerate(cycles):
            cycle1_set = set(cycle1)
            nesting_depth = 1

            for cycle2 in cycles[i + 1:]:
                cycle2_set = set(cycle2)

                # If cycle2 is subset of cycle1, it's nested
                if cycle2_set.issubset(cycle1_set):
                    nesting_depth += 1

            if nesting_depth > 2:
                self._add_violation(
                    severity='medium',
                    category='complexity',
                    element='loops',
                    description=f"Detected {nesting_depth} levels of nested loops",
                    suggestion="Consider refactoring deeply nested loops for better maintainability"
                )

    def _build_graph(self, diagram: ActivityDiagram) -> nx.DiGraph:
        """Build directed graph from activity diagram"""
        graph = nx.DiGraph()

        for node in diagram.nodes:
            graph.add_node(node.id)

        for flow in diagram.flows:
            graph.add_edge(flow.from_node, flow.to_node)

        return graph