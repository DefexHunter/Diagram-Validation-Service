from app.validators.base_validator import AbstractValidator
from app.schemas.activity_diagram_schema import ActivityDiagram, NodeType
from typing import List, Dict


class ExceptionFlowValidator(AbstractValidator):
    """Validates exception handling and error flows"""

    def validate(self, diagram: ActivityDiagram) -> List[Dict]:
        self.reset()

        self._check_exception_handling(diagram)
        self._check_error_paths(diagram)
        self._check_compensation_flows(diagram)

        return self.violations

    def _check_exception_handling(self, diagram: ActivityDiagram):
        """Check for exception handling patterns"""
        # Look for error/exception related nodes
        error_nodes = []

        for node in diagram.nodes:
            if node.label:
                label_lower = node.label.lower()
                if any(keyword in label_lower for keyword in ['error', 'exception', 'fail', 'rollback', 'compensate']):
                    error_nodes.append(node)

        if not error_nodes and len(diagram.nodes) > 10:
            self._add_violation(
                severity='low',
                category='error_handling',
                element='diagram',
                description="Large diagram with no apparent error handling",
                suggestion="Consider adding error handling flows for robustness"
            )

    def _check_error_paths(self, diagram: ActivityDiagram):
        """Check that error paths lead to proper termination"""
        for node in diagram.nodes:
            if not node.label:
                continue

            label_lower = node.label.lower()
            is_error_node = any(keyword in label_lower for keyword in ['error', 'exception', 'fail'])

            if is_error_node:
                # Check where this error node leads
                outgoing = diagram.get_outgoing_flows(node.id)

                if len(outgoing) == 0:
                    # Dead end - might be intentional
                    pass
                else:
                    # Check if it eventually reaches a final node
                    reaches_end = self._reaches_final_node(diagram, node.id)

                    if not reaches_end:
                        self._add_violation(
                            severity='medium',
                            category='error_handling',
                            element=node.label or node.id,
                            description=f"Error node '{node.label}' doesn't lead to proper termination",
                            suggestion="Ensure error paths lead to an end node or compensation flow"
                        )

    def _check_compensation_flows(self, diagram: ActivityDiagram):
        """Check for compensation patterns in saga-like flows"""
        compensation_nodes = []

        for node in diagram.nodes:
            if node.label:
                label_lower = node.label.lower()
                if any(keyword in label_lower for keyword in ['compensate', 'rollback', 'undo', 'revert']):
                    compensation_nodes.append(node)

        if compensation_nodes:
            # Found compensation - check structure
            for comp_node in compensation_nodes:
                incoming = diagram.get_incoming_flows(comp_node.id)

                # Compensation should typically come from error/decision paths
                if not incoming:
                    self._add_violation(
                        severity='low',
                        category='compensation',
                        element=comp_node.label or comp_node.id,
                        description=f"Compensation node '{comp_node.label}' has no incoming flows",
                        suggestion="Compensation should be triggered by error conditions"
                    )

    def _reaches_final_node(self, diagram: ActivityDiagram, start_node_id: str, visited: set = None) -> bool:
        """Check if a node can reach a final node (DFS)"""
        if visited is None:
            visited = set()

        if start_node_id in visited:
            return False

        visited.add(start_node_id)

        node = diagram.get_node_by_id(start_node_id)
        if not node:
            return False

        if node.node_type in [NodeType.FINAL, NodeType.ACTIVITY_FINAL]:
            return True

        outgoing = diagram.get_outgoing_flows(start_node_id)

        for flow in outgoing:
            if self._reaches_final_node(diagram, flow.to_node, visited):
                return True

        return False