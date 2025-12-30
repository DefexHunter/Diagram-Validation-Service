from app.schemas.activity_diagram_schema import ActivityDiagram, NodeType, Action, DecisionNode
from app.validators.base_validator import AbstractValidator
from typing import List, Dict
import re


class NodeValidator(AbstractValidator):
    """Validates individual node properties and naming conventions"""

    def validate(self, diagram: ActivityDiagram) -> List[Dict]:
        """Run all node validations"""
        self.reset()

        self._validate_node_naming(diagram)
        self._validate_decision_nodes(diagram)
        self._check_duplicate_labels(diagram)
        self._validate_action_descriptions(diagram)

        return self.violations

    def _validate_node_naming(self, diagram: ActivityDiagram):
        """Check naming conventions for nodes"""
        for node in diagram.nodes:
            # Skip system nodes
            if node.node_type in [NodeType.INITIAL, NodeType.FINAL, NodeType.ACTIVITY_FINAL]:
                continue

            label = node.label
            if not label:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=node.id,
                    description=f'Node "{node.id}" has no label',
                    suggestion='Add a descriptive label to improve diagram readability'
                )
                continue

            # Check for too short labels
            if len(label) < 3 and node.node_type == NodeType.ACTION:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=label,
                    description=f'Action label "{label}" is too short',
                    suggestion='Use descriptive action names (e.g., "Validate Input" instead of "Val")'
                )

            # Check for all caps (should use sentence case)
            if label.isupper() and len(label) > 3:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=label,
                    description=f'Action label "{label}" is in all caps',
                    suggestion='Use sentence case for better readability (e.g., "Process Order" not "PROCESS ORDER")'
                )

            # Check for vague names
            vague_terms = ['do something', 'process', 'handle', 'manage', 'action', 'step']
            if any(vague in label.lower() for vague in vague_terms) and len(label.split()) < 3:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=label,
                    description=f'Action label "{label}" is vague',
                    suggestion='Use specific action names that clearly describe what happens (e.g., "Validate User Credentials")'
                )

    def _validate_decision_nodes(self, diagram: ActivityDiagram):
        """Validate decision node properties"""
        for node in diagram.nodes:
            if node.node_type != NodeType.DECISION:
                continue

            outgoing = diagram.get_outgoing_flows(node.id)

            # Decision should have at least 2 outgoing flows
            if len(outgoing) < 2:
                self._add_violation(
                    severity='high',
                    category='structure',
                    element=node.label or node.id,
                    description=f'Decision node "{node.label or node.id}" has only {len(outgoing)} outgoing flow(s)',
                    suggestion='Decision nodes should have at least 2 outgoing flows (true/false branches)'
                )

            # Check if guards are specified
            guarded_flows = [f for f in outgoing if f.guard]
            if len(guarded_flows) == 0 and len(outgoing) > 1:
                self._add_violation(
                    severity='medium',
                    category='completeness',
                    element=node.label or node.id,
                    description=f'Decision node "{node.label or node.id}" has no guard conditions on outgoing flows',
                    suggestion='Add guard conditions [condition] to clarify when each path is taken'
                )

            # Warn if too many branches
            if len(outgoing) > 4:
                self._add_violation(
                    severity='low',
                    category='complexity',
                    element=node.label or node.id,
                    description=f'Decision node "{node.label or node.id}" has {len(outgoing)} branches',
                    suggestion='Consider simplifying or breaking into multiple decision nodes'
                )

    def _check_duplicate_labels(self, diagram: ActivityDiagram):
        """Check for duplicate action labels"""
        label_counts = {}

        for node in diagram.nodes:
            if node.node_type == NodeType.ACTION and node.label:
                label_counts[node.label] = label_counts.get(node.label, 0) + 1

        for label, count in label_counts.items():
            if count > 1:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=label,
                    description=f'Action label "{label}" appears {count} times',
                    suggestion='Use unique labels or add context to distinguish actions'
                )

    def _validate_action_descriptions(self, diagram: ActivityDiagram):
        """Check action nodes for proper verb usage"""
        for node in diagram.nodes:
            if node.node_type != NodeType.ACTION or not node.label:
                continue

            label = node.label.strip()

            # Actions should start with a verb
            words = label.split()
            if words:
                first_word = words[0].lower()

                # List of common action verbs
                action_verbs = [
                    'create', 'read', 'update', 'delete', 'process', 'validate',
                    'send', 'receive', 'calculate', 'generate', 'check', 'verify',
                    'save', 'load', 'display', 'show', 'hide', 'open', 'close',
                    'start', 'stop', 'begin', 'end', 'initialize', 'execute',
                    'perform', 'handle', 'manage', 'configure', 'setup', 'prepare'
                ]

                # Check if starts with verb or common patterns
                starts_with_verb = any(first_word.startswith(verb) for verb in action_verbs)

                if not starts_with_verb and len(words) > 1:
                    self._add_violation(
                        severity='low',
                        category='naming',
                        element=label,
                        description=f'Action "{label}" may not start with an action verb',
                        suggestion='Start action labels with a verb (e.g., "Validate Order" instead of "Order Validation")'
                    )