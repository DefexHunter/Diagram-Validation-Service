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
        self._validate_guard_coverage(diagram)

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
            # No partitions is okay, just informational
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
                suggestion='High number of decisions increases complexity.  Consider simplifying logic'
            )

        # Check for very simple diagrams (might be incomplete)
        if node_count < 2 and decision_count == 0:
            self._add_violation(
                severity='low',
                category='completeness',
                element='diagram',
                description='Activity diagram appears very simple',
                suggestion='Verify if all activities are captured'
            )

    def _validate_guard_coverage(self, diagram: ActivityDiagram):
        """Check guard condition coverage on decision branches"""
        for node in diagram.nodes:
            if node.node_type != NodeType.DECISION:
                continue

            outgoing = diagram.get_outgoing_flows(node.id)
            guards = [f.guard for f in outgoing if f.guard]

            # Check for common patterns
            has_true = any(g and 'true' in g.lower() for g in guards)
            has_false = any(g and 'false' in g.lower() for g in guards)
            has_else = any(g and 'else' in g.lower() for g in guards)

            # For boolean decisions, should have true and false
            if len(outgoing) == 2 and len(guards) == 2:
                if not ((has_true and has_false) or has_else):
                    self._add_violation(
                        severity='low',
                        category='completeness',
                        element=node.label or node.id,
                        description=f'Decision node "{node.label or node.id}" binary branches lack clear true/false guards',
                        suggestion='Use [true]/[false] or [condition]/[else] for clarity'
                    )

            # Check for overlapping or ambiguous guards
            if len(guards) > 1:
                # Simple heuristic: check for exact duplicates
                unique_guards = set(g.lower() for g in guards if g)
                if len(unique_guards) < len(guards):
                    self._add_violation(
                        severity='medium',
                        category='completeness',
                        element=node.label or node.id,
                        description=f'Decision node "{node.label or node.id}" has duplicate guard conditions',
                        suggestion='Ensure guard conditions are mutually exclusive and complete'
                    )