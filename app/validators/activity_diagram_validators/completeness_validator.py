import networkx as nx
from app.schemas.activity_diagram_schema import ActivityDiagram, NodeType
from app.validators.base_validator import AbstractValidator
from typing import List, Dict


class CompletenessValidator(AbstractValidator):
    """Validates diagram completeness and coverage"""

    def validate(self, diagram: ActivityDiagram) -> List[Dict]:
        """Run all completeness validations"""
        self.reset()

        self._check_start_end_nodes(diagram)
        self._validate_partitions(diagram)
        self._check_complexity(diagram)
        self._calculate_cyclomatic_complexity(diagram)
        self._validate_guard_coverage(diagram)
        self._check_path_coverage(diagram)

        return self.violations

    def _check_start_end_nodes(self, diagram: ActivityDiagram):
        """Verify presence of start and end nodes"""
        initial_count = len([n for n in diagram.nodes if n.node_type == NodeType.INITIAL])
        final_count = len([n for n in diagram.nodes if n.node_type in [NodeType.FINAL, NodeType.ACTIVITY_FINAL]])

        if initial_count == 0:
            self._add_violation(
                severity='high',
                category='completeness',
                element='diagram',
                description='Activity diagram is missing an initial node',
                suggestion='Add a start node ((*) or start) to indicate where execution begins'
            )

        if final_count == 0:
            self._add_violation(
                severity='medium',
                category='completeness',
                element='diagram',
                description='Activity diagram is missing a final node',
                suggestion='Add an end node (stop or end) to indicate where execution completes'
            )

    def _validate_partitions(self, diagram: ActivityDiagram):
        """Validate partition/swimlane usage"""
        if not diagram.partitions:
            return

        # Check if all nodes are assigned to partitions
        partitioned_nodes = set()
        for partition in diagram.partitions:
            partitioned_nodes.update(partition.nodes)

        all_action_nodes = {n.id for n in diagram.nodes if n.node_type == NodeType.ACTION}
        unpartitioned = all_action_nodes - partitioned_nodes

        if unpartitioned and len(diagram.partitions) > 0:
            self._add_violation(
                severity='low',
                category='organization',
                element='diagram',
                description=f'{len(unpartitioned)} action node(s) are not assigned to any partition',
                suggestion='Consider assigning all activities to partitions for better organization'
            )

        # Check for empty partitions
        for partition in diagram.partitions:
            if not partition.nodes:
                self._add_violation(
                    severity='low',
                    category='organization',
                    element=partition.name,
                    description=f'Partition "{partition.name}" is empty',
                    suggestion='Remove empty partitions or add activities to them'
                )

    def _check_complexity(self, diagram: ActivityDiagram):
        """Check diagram complexity metrics"""
        node_count = len([n for n in diagram.nodes if n.node_type == NodeType.ACTION])
        decision_count = len([n for n in diagram.nodes if n.node_type == NodeType.DECISION])
        flow_count = len(diagram.flows)

        # Check for too many nodes
        if node_count > 30:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='diagram',
                description=f'Activity diagram has {node_count} action nodes',
                suggestion='Consider breaking into sub-activities or using hierarchical decomposition'
            )

        # Check for too many decisions (cyclomatic complexity indicator)
        if decision_count > 10:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='diagram',
                description=f'Activity diagram has {decision_count} decision nodes',
                suggestion='High number of decisions increases complexity - consider simplifying logic'
            )

        # Check for too simple diagram
        if node_count < 2 and decision_count == 0:
            self._add_violation(
                severity='low',
                category='completeness',
                element='diagram',
                description='Activity diagram is very simple (less than 2 actions, no decisions)',
                suggestion='Consider if this diagram provides enough detail to be useful'
            )

    def _calculate_cyclomatic_complexity(self, diagram: ActivityDiagram):
        """Calculate McCabe's Cyclomatic Complexity: M = E - N + 2P"""
        if len(diagram.nodes) == 0:
            return

        # Build graph
        graph = nx.DiGraph()

        for node in diagram.nodes:
            graph.add_node(node.id)

        for flow in diagram.flows:
            graph.add_edge(flow.from_node, flow.to_node)

        # Calculate components
        edges = graph.number_of_edges()
        nodes = graph.number_of_nodes()

        # For directed graphs, use weakly connected components
        try:
            components = nx.number_weakly_connected_components(graph)
        except:
            components = 1

        # McCabe's formula: M = E - N + 2P
        # For activity diagrams, we simplify to: M = decision_nodes + 1
        # This is more intuitive and standard for control flow
        decision_count = len([n for n in diagram.nodes if n.node_type == NodeType.DECISION])
        fork_count = len([n for n in diagram.nodes if n.node_type == NodeType.FORK])

        complexity = decision_count + fork_count + 1

        # Report based on standard thresholds
        if complexity > 20:
            self._add_violation(
                severity='high',
                category='complexity',
                element='diagram',
                description=f'Very high cyclomatic complexity: {complexity} (>20 is very complex)',
                suggestion='Strongly consider refactoring into smaller sub-processes'
            )
        elif complexity > 10:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='diagram',
                description=f'High cyclomatic complexity: {complexity} (>10 is complex)',
                suggestion='Consider refactoring into smaller, more manageable sub-processes'
            )
        elif complexity > 5:
            self._add_violation(
                severity='low',
                category='complexity',
                element='diagram',
                description=f'Moderate cyclomatic complexity: {complexity}',
                suggestion='Complexity is acceptable but monitor if diagram grows'
            )

    def _validate_guard_coverage(self, diagram: ActivityDiagram):
        """Validate that decision nodes have proper guard conditions"""
        for node in diagram.nodes:
            if node.node_type != NodeType.DECISION:
                continue

            outgoing = diagram.get_outgoing_flows(node.id)

            # Check if all outgoing flows have guards
            unguarded = [f for f in outgoing if not f.guard or f.guard.strip() == '']

            if unguarded:
                self._add_violation(
                    severity='medium',
                    category='completeness',
                    element=node.label or node.id,
                    description=f'Decision node "{node.label or node.id}" has {len(unguarded)} outgoing flow(s) without guards',
                    suggestion='Add guard conditions (e.g., [yes], [no], [valid]) to all decision branches'
                )

    def _check_path_coverage(self, diagram: ActivityDiagram):
        """Check if all paths from start to end are valid"""
        initial_nodes = [n for n in diagram.nodes if n.node_type == NodeType.INITIAL]
        final_nodes = [n for n in diagram.nodes if n.node_type in [NodeType.FINAL, NodeType.ACTIVITY_FINAL]]

        if not initial_nodes or not final_nodes:
            return

        # Build graph
        graph = nx.DiGraph()
        for node in diagram.nodes:
            graph.add_node(node.id)
        for flow in diagram.flows:
            graph.add_edge(flow.from_node, flow.to_node)

        # Check reachability
        for initial in initial_nodes:
            for final in final_nodes:
                try:
                    if not nx.has_path(graph, initial.id, final.id):
                        self._add_violation(
                            severity='medium',
                            category='flow',
                            element=f"{initial.label or initial.id} → {final.label or final.id}",
                            description=f"No path exists from start to end node",
                            suggestion="Ensure there is at least one complete path through the diagram"
                        )
                except:
                    pass