from app.schemas.activity_diagram_schema import ActivityDiagram, NodeType, ForkNode, JoinNode
from app.validators.base_validator import AbstractValidator
from typing import List, Dict, Set
import networkx as nx


class SynchronizationValidator(AbstractValidator):
    """Validates fork/join synchronization and parallel flow correctness"""

    def validate(self, diagram: ActivityDiagram) -> List[Dict]:
        """Run all synchronization validations"""
        self.reset()

        self._check_fork_join_balance(diagram)
        self._validate_fork_structure(diagram)
        self._validate_join_structure(diagram)
        self._check_parallel_paths(diagram)

        return self.violations

    def _check_fork_join_balance(self, diagram: ActivityDiagram):
        """Check if forks and joins are balanced"""
        fork_count = len([n for n in diagram.nodes if n.node_type == NodeType.FORK])
        join_count = len([n for n in diagram.nodes if n.node_type == NodeType.JOIN])

        if fork_count != join_count:
            self._add_violation(
                severity='medium',
                category='synchronization',
                element='diagram',
                description=f'Unbalanced fork/join:  {fork_count} fork(s) and {join_count} join(s)',
                suggestion='Each fork should have a corresponding join to synchronize parallel flows'
            )

    def _validate_fork_structure(self, diagram: ActivityDiagram):
        """Validate fork node structure"""
        for node in diagram.nodes:
            if node.node_type != NodeType.FORK:
                continue

            outgoing = diagram.get_outgoing_flows(node.id)
            incoming = diagram.get_incoming_flows(node.id)

            # Fork should have at least 2 outgoing flows
            if len(outgoing) < 2:
                self._add_violation(
                    severity='high',
                    category='synchronization',
                    element=node.label or node.id,
                    description=f'Fork node "{node.label or node.id}" has only {len(outgoing)} outgoing flow(s)',
                    suggestion='Fork nodes should split into at least 2 parallel paths'
                )

            # Fork should typically have 1 incoming flow (just a warning if more)
            if len(incoming) > 1:
                self._add_violation(
                    severity='low',
                    category='synchronization',
                    element=node.label or node.id,
                    description=f'Fork node "{node.label or node.id}" has {len(incoming)} incoming flows',
                    suggestion='Fork nodes typically have a single incoming flow'
                )

            # Check for guards on fork outgoing flows (unusual)
            guarded = [f for f in outgoing if f.guard]
            if guarded:
                self._add_violation(
                    severity='low',
                    category='synchronization',
                    element=node.label or node.id,
                    description=f'Fork node "{node.label or node.id}" has guard conditions on outgoing flows',
                    suggestion='Fork creates parallel flows without conditions. Consider using a decision node instead'
                )

    def _validate_join_structure(self, diagram: ActivityDiagram):
        """Validate join node structure"""
        for node in diagram.nodes:
            if node.node_type != NodeType.JOIN:
                continue

            incoming = diagram.get_incoming_flows(node.id)
            outgoing = diagram.get_outgoing_flows(node.id)

            # Join should have at least 2 incoming flows
            if len(incoming) < 2:
                self._add_violation(
                    severity='high',
                    category='synchronization',
                    element=node.label or node.id,
                    description=f'Join node "{node.label or node.id}" has only {len(incoming)} incoming flow(s)',
                    suggestion='Join nodes should synchronize at least 2 parallel paths'
                )

            # Join should have exactly 1 outgoing flow
            if len(outgoing) != 1:
                self._add_violation(
                    severity='medium',
                    category='synchronization',
                    element=node.label or node.id,
                    description=f'Join node "{node.label or node.id}" has {len(outgoing)} outgoing flow(s)',
                    suggestion='Join nodes should have exactly one outgoing flow'
                )

    def _check_parallel_paths(self, diagram: ActivityDiagram):
        """Check parallel paths between fork and join"""
        graph = self._build_graph(diagram)

        fork_nodes = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        join_nodes = [n for n in diagram.nodes if n.node_type == NodeType.JOIN]

        for fork in fork_nodes:
            # Find all reachable join nodes
            reachable_joins = []
            for join in join_nodes:
                try:
                    if nx.has_path(graph, fork.id, join.id):
                        reachable_joins.append(join)
                except:
                    pass

            if not reachable_joins:
                self._add_violation(
                    severity='high',
                    category='synchronization',
                    element=fork.label or fork.id,
                    description=f'Fork "{fork.label or fork.id}" has no corresponding join node',
                    suggestion='Add a join node to synchronize parallel paths'
                )
                continue

            # Check the closest join
            closest_join = reachable_joins[0] if reachable_joins else None
            if closest_join:
                # Verify all parallel paths reach the join
                outgoing = diagram.get_outgoing_flows(fork.id)
                paths_to_join = 0

                for flow in outgoing:
                    try:
                        if nx.has_path(graph, flow.to_node, closest_join.id):
                            paths_to_join += 1
                    except:
                        pass

                if paths_to_join < len(outgoing):
                    self._add_violation(
                        severity='medium',
                        category='synchronization',
                        element=f'{fork.label or fork.id} → {closest_join.label or closest_join.id}',
                        description=f'Only {paths_to_join} of {len(outgoing)} parallel paths from fork reach the join',
                        suggestion='Ensure all parallel paths converge at the join node'
                    )

    def _build_graph(self, diagram: ActivityDiagram) -> nx.DiGraph:
        """Build directed graph from activity diagram"""
        graph = nx.DiGraph()

        for node in diagram.nodes:
            graph.add_node(node.id)

        for flow in diagram.flows:
            graph.add_edge(flow.from_node, flow.to_node)

        return graph