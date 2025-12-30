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
            except nx.NetworkXError:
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
                except nx.NetworkXError:
                    continue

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

                # Get cycle node information
                cycle_nodes = []
                has_while_loop = False
                suspicious_condition = None

                for node_id in cycle:
                    node = diagram.get_node_by_id(node_id)
                    if node:
                        cycle_nodes.append(node)

                        # Check for while loop with suspicious conditions
                        if node.node_type == NodeType.DECISION and node.label:
                            label_lower = node.label.lower()

                            # Patterns that indicate while loops
                            if 'while' in label_lower or node_id.startswith('while_decision'):
                                has_while_loop = True

                                # Check for suspicious always-true conditions
                                suspicious_patterns = [
                                    'true', 'always', '1 ==  1', '1==1',
                                    'infinite', 'forever', 'always true',
                                    'never false', 'constant'
                                ]

                                for pattern in suspicious_patterns:
                                    if pattern in label_lower:
                                        suspicious_condition = node.label
                                        break

                # Build cycle description
                cycle_labels = []
                for node in cycle_nodes:
                    cycle_labels.append(node.label or node.id)

                cycle_description = ' → '.join(cycle_labels)
                if len(cycle_description) > 100:  # Truncate long cycles
                    cycle_description = cycle_description[:97] + '...'

                # Report violations based on findings
                if not has_exit:
                    # Cycle with no exit - HIGH severity
                    self._add_violation(
                        severity='high',
                        category='flow',
                        element=cycle_description,
                        description=f'Potential infinite loop detected: {cycle_description}',
                        suggestion='Add a decision node or guard condition to provide an exit from the loop'
                    )
                elif has_while_loop and suspicious_condition:
                    # While loop with always-true condition - HIGH severity
                    self._add_violation(
                        severity='high',
                        category='flow',
                        element=suspicious_condition,
                        description=f'While loop with always-true condition: {suspicious_condition}.  This creates an infinite loop.',
                        suggestion='Ensure the loop condition can eventually become false, or add a break condition'
                    )
                elif has_while_loop and not has_exit:
                    # While loop without clear exit - MEDIUM severity
                    self._add_violation(
                        severity='medium',
                        category='flow',
                        element=cycle_description,
                        description=f'While loop may not have a clear exit path:  {cycle_description}',
                        suggestion='Verify that the loop condition can be satisfied to exit the loop'
                    )
                elif len(cycle) > 10:
                    # Very long cycle - might be unintended complexity
                    self._add_violation(
                        severity='low',
                        category='complexity',
                        element=f'{len(cycle)} nodes',
                        description=f'Loop contains {len(cycle)} nodes, which may indicate high complexity',
                        suggestion='Consider simplifying the loop or breaking it into smaller sub-activities'
                    )

        except Exception as e:
            # Log but don't fail validation if cycle detection has issues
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