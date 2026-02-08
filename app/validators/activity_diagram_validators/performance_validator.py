"""Performance and efficiency validator for activity diagrams"""
from app.schemas.activity_diagram_schema import ActivityDiagram, NodeType
from app.validators.base_validator import AbstractValidator
from typing import List, Dict
import networkx as nx


class PerformanceValidator(AbstractValidator):
    """Validates performance characteristics of activity diagrams"""

    def validate(self, diagram: ActivityDiagram) -> List[Dict]:
        self.reset()

        self._check_excessive_decisions(diagram)
        self._check_long_paths(diagram)
        self._check_bottlenecks(diagram)
        self._check_redundant_paths(diagram)
        self._check_missing_merge_after_decision(diagram)
        self._check_excessive_parallelism(diagram)

        return self.violations

    def _check_excessive_decisions(self, diagram: ActivityDiagram):
        """Check for too many decision nodes"""
        decisions = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]
        actions = [n for n in diagram.nodes if n.node_type == NodeType.ACTION]

        if len(decisions) > 10:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='diagram',
                description=f'Diagram has {len(decisions)} decision nodes',
                suggestion='Consider simplifying logic or splitting into sub-activities'
            )

        # Check decision to action ratio
        if len(actions) > 0:
            ratio = len(decisions) / len(actions)
            if ratio > 0.5:
                self._add_violation(
                    severity='low',
                    category='complexity',
                    element='diagram',
                    description=f'High decision to action ratio ({ratio:.2f})',
                    suggestion='Diagram may be too complex - consider simplification'
                )

    def _check_long_paths(self, diagram: ActivityDiagram):
        """Check for very long execution paths"""
        graph = self._build_graph(diagram)

        initial_nodes = [n for n in diagram.nodes if n.node_type == NodeType.INITIAL]
        final_nodes = [n for n in diagram.nodes if n.node_type in [NodeType.FINAL, NodeType.ACTIVITY_FINAL]]

        if not initial_nodes or not final_nodes:
            return

        try:
            for initial in initial_nodes:
                for final in final_nodes:
                    if nx.has_path(graph, initial.id, final.id):
                        # Get all simple paths
                        paths = list(nx.all_simple_paths(graph, initial.id, final.id))
                        for path in paths:
                            # Count only action nodes in path
                            action_count = sum(1 for node_id in path
                                               if diagram.get_node_by_id(node_id)
                                               and diagram.get_node_by_id(node_id).node_type == NodeType.ACTION)

                            if action_count > 15:
                                self._add_violation(
                                    severity='medium',
                                    category='complexity',
                                    element='execution path',
                                    description=f'Execution path has {action_count} actions',
                                    suggestion='Consider breaking into smaller sub-activities or using call activity nodes'
                                )
                                break
        except:
            pass

    def _check_bottlenecks(self, diagram: ActivityDiagram):
        """Check for potential bottlenecks (high fan-in nodes)"""
        fan_in = {}
        for flow in diagram.flows:
            fan_in[flow.to_node] = fan_in.get(flow.to_node, 0) + 1

        for node_id, count in fan_in.items():
            if count > 5:
                node = diagram.get_node_by_id(node_id)
                if node and node.node_type == NodeType.ACTION:
                    self._add_violation(
                        severity='low',
                        category='performance',
                        element=node.label or node.id,
                        description=f'Action node "{node.label or node.id}" has {count} incoming flows',
                        suggestion='This may be a bottleneck - consider if this is intentional'
                    )

    def _check_redundant_paths(self, diagram: ActivityDiagram):
        """Check for redundant parallel paths doing same thing"""
        # Find fork-join pairs
        forks = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        joins = [n for n in diagram.nodes if n.node_type == NodeType.JOIN]

        for fork in forks:
            fork_outgoing = diagram.get_outgoing_flows(fork.id)

            # Get actions immediately after fork
            immediate_actions = []
            for flow in fork_outgoing:
                target = diagram.get_node_by_id(flow.to_node)
                if target and target.node_type == NodeType.ACTION:
                    immediate_actions.append(target)

            # Check for similar labels
            if len(immediate_actions) > 1:
                labels = [a.label.lower() if a.label else '' for a in immediate_actions]
                # Simple check: if labels are very similar, might be redundant
                for i in range(len(labels)):
                    for j in range(i + 1, len(labels)):
                        if labels[i] and labels[j]:
                            # Check similarity (simple word overlap)
                            words_i = set(labels[i].split())
                            words_j = set(labels[j].split())
                            if len(words_i & words_j) > len(words_i) * 0.7:
                                self._add_violation(
                                    severity='low',
                                    category='design',
                                    element=f'{immediate_actions[i].label} | {immediate_actions[j].label}',
                                    description='Parallel paths have similar action labels',
                                    suggestion='Verify if parallel execution is necessary or if actions should be combined'
                                )

    def _check_missing_merge_after_decision(self, diagram: ActivityDiagram):
        """Check if decision branches merge properly"""
        decisions = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]
        merges = [n for n in diagram.nodes if n.node_type == NodeType.MERGE]

        if len(decisions) > len(merges) + 1:
            self._add_violation(
                severity='low',
                category='structure',
                element='diagram',
                description=f'Diagram has {len(decisions)} decisions but only {len(merges)} merge nodes',
                suggestion='Ensure decision branches merge appropriately'
            )

    def _check_excessive_parallelism(self, diagram: ActivityDiagram):
        """Check for too many parallel paths"""
        forks = [n for n in diagram.nodes if n.node_type == NodeType.FORK]

        for fork in forks:
            outgoing = diagram.get_outgoing_flows(fork.id)
            if len(outgoing) > 5:
                self._add_violation(
                    severity='medium',
                    category='complexity',
                    element=fork.label or fork.id,
                    description=f'Fork node creates {len(outgoing)} parallel paths',
                    suggestion='Too many parallel paths may indicate complexity - consider grouping or simplification'
                )

    def _build_graph(self, diagram: ActivityDiagram) -> nx.DiGraph:
        """Build directed graph from activity diagram"""
        graph = nx.DiGraph()
        for node in diagram.nodes:
            graph.add_node(node.id)
        for flow in diagram.flows:
            graph.add_edge(flow.from_node, flow.to_node)
        return graph