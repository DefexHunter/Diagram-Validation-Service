from app.schemas.activity_diagram_schema import ActivityDiagram, NodeType, Flow
from app.validators.base_validator import AbstractValidator
from typing import List, Dict, Set
import networkx as nx


class FlowValidator(AbstractValidator):
    """Validates control flow correctness in activity diagrams"""

    def validate(self, diagram: ActivityDiagram) -> List[Dict]:
        """Run all flow validations"""
        self.reset()

        self._check_reachability(diagram)
        self._check_dead_ends(diagram)
        self._check_multiple_initial_nodes(diagram)
        self._check_no_path_to_end(diagram)
        self._detect_infinite_loops(diagram)

        return self.violations

    def _check_reachability(self, diagram: ActivityDiagram):
        """Check if all nodes are reachable from initial node"""
        initial_nodes = [n for n in diagram.nodes if n.node_type == NodeType.INITIAL]

        if not initial_nodes:
            self._add_violation(
                severity='high',
                category='flow',
                element='diagram',
                description='Activity diagram has no initial node',
                suggestion='Add a start node to indicate where execution begins'
            )
            return

        # Build graph
        graph = self._build_graph(diagram)

        # Find reachable nodes from all initial nodes
        reachable = set()
        for initial in initial_nodes:
            try:
                reachable.update(nx.descendants(graph, initial.id))
                reachable.add(initial.id)
            except:
                pass

        # Check for unreachable nodes
        all_node_ids = {n.id for n in diagram.nodes}
        unreachable = all_node_ids - reachable

        for node_id in unreachable:
            node = diagram.get_node_by_id(node_id)
            if node:
                self._add_violation(
                    severity='medium',
                    category='flow',
                    element=node.label or node.id,
                    description=f'Node "{node.label or node.id}" is unreachable from the start',
                    suggestion='Ensure there is a path from the initial node to this node'
                )

    def _check_dead_ends(self, diagram: ActivityDiagram):
        """Check for nodes with no outgoing flows (except final nodes)"""
        for node in diagram.nodes:
            # Skip final nodes
            if node.node_type in [NodeType.FINAL, NodeType.ACTIVITY_FINAL]:
                continue

            outgoing = diagram.get_outgoing_flows(node.id)

            if not outgoing:
                self._add_violation(
                    severity='high',
                    category='flow',
                    element=node.label or node.id,
                    description=f'Node "{node.label or node.id}" has no outgoing flows (dead end)',
                    suggestion='Add a transition to another node or a final node'
                )

    def _check_multiple_initial_nodes(self, diagram: ActivityDiagram):
        """Check for multiple initial nodes"""
        initial_nodes = [n for n in diagram.nodes if n.node_type == NodeType.INITIAL]

        if len(initial_nodes) > 1:
            self._add_violation(
                severity='medium',
                category='flow',
                element='diagram',
                description=f'Activity diagram has {len(initial_nodes)} initial nodes',
                suggestion='An activity diagram should typically have only one start node'
            )

    def _check_no_path_to_end(self, diagram: ActivityDiagram):
        """Check if there's a path from initial to final node"""
        initial_nodes = [n for n in diagram.nodes if n.node_type == NodeType.INITIAL]
        final_nodes = [n for n in diagram.nodes if n.node_type in [NodeType.FINAL, NodeType.ACTIVITY_FINAL]]

        if not initial_nodes or not final_nodes:
            return

        graph = self._build_graph(diagram)

        for initial in initial_nodes:
            has_path_to_any_final = False
            for final in final_nodes:
                try:
                    if nx.has_path(graph, initial.id, final.id):
                        has_path_to_any_final = True
                        break
                except:
                    pass

            if not has_path_to_any_final:
                self._add_violation(
                    severity='high',
                    category='flow',
                    element='diagram',
                    description='No path exists from initial node to any final node',
                    suggestion='Ensure there is at least one complete execution path'
                )

    def _detect_infinite_loops(self, diagram: ActivityDiagram):
        """Detect potential infinite loops (cycles with no exit)"""
        graph = self._build_graph(diagram)

        try:
            cycles = list(nx.simple_cycles(graph))

            for cycle in cycles:
                # Check if cycle has an exit path
                has_exit = False
                for node_id in cycle:
                    outgoing = diagram.get_outgoing_flows(node_id)
                    for flow in outgoing:
                        if flow.to_node not in cycle:
                            has_exit = True
                            break
                    if has_exit:
                        break

                if not has_exit:
                    cycle_labels = []
                    for node_id in cycle:
                        node = diagram.get_node_by_id(node_id)
                        if node:
                            cycle_labels.append(node.label or node.id)

                    self._add_violation(
                        severity='high',
                        category='flow',
                        element=' → '.join(cycle_labels),
                        description=f'Potential infinite loop detected: {" → ".join(cycle_labels)}',
                        suggestion='Add a decision node or guard condition to provide an exit from the loop'
                    )
        except:
            pass

    def _build_graph(self, diagram: ActivityDiagram) -> nx.DiGraph:
        """Build directed graph from activity diagram"""
        graph = nx.DiGraph()

        # Add all nodes
        for node in diagram.nodes:
            graph.add_node(node.id)

        # Add all flows
        for flow in diagram.flows:
            graph.add_edge(flow.from_node, flow.to_node)

        return graph