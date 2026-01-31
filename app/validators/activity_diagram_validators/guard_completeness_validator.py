from app.validators.base_validator import AbstractValidator
from app.schemas.activity_diagram_schema import ActivityDiagram, NodeType
from typing import List, Dict, Set


class GuardCompletenessValidator(AbstractValidator):
    """Validates guard condition coverage and completeness"""

    def validate(self, diagram: ActivityDiagram) -> List[Dict]:
        self.reset()

        self._check_decision_guard_coverage(diagram)
        self._check_guard_mutual_exclusivity(diagram)
        self._check_guard_naming_consistency(diagram)

        return self.violations

    def _check_decision_guard_coverage(self, diagram: ActivityDiagram):
        """Ensure all decision branches have guards"""
        for node in diagram.nodes:
            if node.node_type != NodeType.DECISION:
                continue

            outgoing = diagram.get_outgoing_flows(node.id)

            if len(outgoing) < 2:
                continue  # NodeValidator handles this

            # Count flows with guards
            flows_with_guards = [f for f in outgoing if f.guard and f.guard.strip()]
            flows_without_guards = len(outgoing) - len(flows_with_guards)

            if flows_without_guards > 0:
                self._add_violation(
                    severity='medium',
                    category='guards',
                    element=node.label or node.id,
                    description=f"Decision node has {flows_without_guards} branch(es) without guard conditions",
                    suggestion="Add guard conditions to all decision branches for clarity"
                )

            # Check for 'else' or default path
            guards = [f.guard.lower() for f in flows_with_guards if f.guard]
            has_else = any('else' in g for g in guards)

            if len(outgoing) > 2 and not has_else:
                self._add_violation(
                    severity='low',
                    category='guards',
                    element=node.label or node.id,
                    description=f"Multi-way decision without 'else' path",
                    suggestion="Consider adding an 'else' or default branch for completeness"
                )

    def _check_guard_mutual_exclusivity(self, diagram: ActivityDiagram):
        """Check that decision guards are mutually exclusive"""
        for node in diagram.nodes:
            if node.node_type != NodeType.DECISION:
                continue

            outgoing = diagram.get_outgoing_flows(node.id)
            guards = [f.guard for f in outgoing if f.guard and f.guard.strip()]

            if len(guards) < 2:
                continue

            # Simple heuristic checks
            guard_lower = [g.lower().strip() for g in guards]

            # Check for obvious contradictions or duplicates
            if len(guard_lower) != len(set(guard_lower)):
                self._add_violation(
                    severity='high',
                    category='guards',
                    element=node.label or node.id,
                    description="Duplicate guard conditions detected",
                    suggestion="Guard conditions should be mutually exclusive"
                )

            # Check for opposite conditions
            for i, g1 in enumerate(guard_lower):
                for g2 in guard_lower[i + 1:]:
                    if self._are_opposite_conditions(g1, g2):
                        # This is good! Guards are properly exclusive
                        pass
                    elif self._might_overlap(g1, g2):
                        self._add_violation(
                            severity='low',
                            category='guards',
                            element=node.label or node.id,
                            description=f"Guard conditions might overlap: '{g1}' and '{g2}'",
                            suggestion="Ensure guard conditions are mutually exclusive"
                        )

    def _check_guard_naming_consistency(self, diagram: ActivityDiagram):
        """Check guard naming patterns"""
        guard_patterns = set()

        for flow in diagram.flows:
            if flow.guard and flow.guard.strip():
                guard = flow.guard.strip()

                # Check for boolean pattern consistency
                if guard.lower() in ['yes', 'true', '1']:
                    guard_patterns.add('boolean_yes')
                elif guard.lower() in ['no', 'false', '0']:
                    guard_patterns.add('boolean_no')
                elif guard.startswith('[') and guard.endswith(']'):
                    guard_patterns.add('bracket_notation')
                else:
                    guard_patterns.add('free_text')

        if len(guard_patterns) > 2:
            self._add_violation(
                severity='low',
                category='consistency',
                element='diagram',
                description=f"Inconsistent guard notation styles detected: {', '.join(guard_patterns)}",
                suggestion="Use consistent guard notation throughout the diagram"
            )

    def _are_opposite_conditions(self, g1: str, g2: str) -> bool:
        """Check if two guards are opposite (e.g., yes/no, true/false)"""
        opposites = [
            ({'yes', 'true', '1'}, {'no', 'false', '0'}),
            ({'success'}, {'failure', 'error'}),
            ({'valid'}, {'invalid'}),
        ]

        g1 = g1.lower().strip('[]() ')
        g2 = g2.lower().strip('[]() ')

        for set1, set2 in opposites:
            if (g1 in set1 and g2 in set2) or (g1 in set2 and g2 in set1):
                return True

        return False

    def _might_overlap(self, g1: str, g2: str) -> bool:
        """Simple heuristic to detect potentially overlapping conditions"""
        # Very basic check - you can enhance this
        if 'else' in g1.lower() or 'else' in g2.lower():
            return False  # else is meant to catch everything

        # If guards share significant keywords, they might overlap
        keywords1 = set(g1.lower().split())
        keywords2 = set(g2.lower().split())

        common = keywords1 & keywords2

        # If they share more than half their keywords, potential overlap
        if len(common) > len(keywords1) * 0.5 or len(common) > len(keywords2) * 0.5:
            return True

        return False