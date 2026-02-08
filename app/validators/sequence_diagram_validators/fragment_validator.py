from app.validators.base_validator import AbstractValidator
from app.schemas.sequence_diagram_schema import SequenceDiagram, FragmentType
from typing import List, Dict


class FragmentValidator(AbstractValidator):
    """Validates interaction fragments (alt, loop, opt, break, par, critical, etc.)"""

    def validate(self, diagram: SequenceDiagram) -> List[Dict]:
        self.reset()

        # Note: If your schema doesn't have fragments yet, these will be placeholders
        # You'll need to extend SequenceDiagram schema to support fragments

        self._check_fragment_structure(diagram)
        self._check_nested_fragments(diagram)
        self._check_fragment_coverage(diagram)

        return self.violations

    def _check_fragment_structure(self, diagram: SequenceDiagram):
        """Check fragment structure and guards"""
        # Check if diagram has fragments attribute
        if not hasattr(diagram, 'fragments'):
            return  # No fragments to validate

        for fragment in diagram.fragments:
            # Validate alt fragments have at least 2 operands
            if fragment.fragment_type == FragmentType.ALT:
                if len(fragment.operands) < 2:
                    self._add_violation(
                        severity='high',
                        category='fragment',
                        element=fragment.name or 'alt fragment',
                        description=f"Alt fragment has only {len(fragment.operands)} operand(s)",
                        suggestion="Alt fragments should have at least 2 alternative paths (if-else)"
                    )

            # Validate loop fragments have guard conditions
            if fragment.fragment_type == FragmentType.LOOP:
                if not fragment.operands or not fragment.operands[0].guard:
                    self._add_violation(
                        severity='medium',
                        category='fragment',
                        element=fragment.name or 'loop fragment',
                        description="Loop fragment missing guard condition",
                        suggestion="Add loop condition (e.g., 'loop [while hasMore]')"
                    )

            # Check opt fragments
            if fragment.fragment_type == FragmentType.OPT:
                if not fragment.operands or not fragment.operands[0].guard:
                    self._add_violation(
                        severity='low',
                        category='fragment',
                        element=fragment.name or 'opt fragment',
                        description="Optional fragment missing guard condition",
                        suggestion="Add condition to clarify when optional behavior occurs"
                    )

    def _check_nested_fragments(self, diagram: SequenceDiagram):
        """Check for excessive fragment nesting"""
        if not hasattr(diagram, 'fragments'):
            return

        max_depth = 3  # Configurable threshold

        for fragment in diagram.fragments:
            depth = self._calculate_nesting_depth(fragment)

            if depth > max_depth:
                self._add_violation(
                    severity='medium',
                    category='complexity',
                    element=fragment.name or 'fragment',
                    description=f"Fragment nested {depth} levels deep",
                    suggestion=f"Consider refactoring to reduce nesting (max recommended: {max_depth})"
                )

    def _check_fragment_coverage(self, diagram: SequenceDiagram):
        """Check that fragments cover messages properly"""
        if not hasattr(diagram, 'fragments'):
            return

        # Check for overlapping fragments
        for i, frag1 in enumerate(diagram.fragments):
            for frag2 in diagram.fragments[i + 1:]:
                if self._fragments_overlap(frag1, frag2):
                    self._add_violation(
                        severity='high',
                        category='fragment',
                        element=f"{frag1.name or 'fragment'} and {frag2.name or 'fragment'}",
                        description="Overlapping fragments detected",
                        suggestion="Fragments should not overlap - restructure your interaction logic"
                    )

    def _calculate_nesting_depth(self, fragment, current_depth=1) -> int:
        """Recursively calculate nesting depth"""
        if not hasattr(fragment, 'nested_fragments') or not fragment.nested_fragments:
            return current_depth

        max_nested_depth = current_depth
        for nested in fragment.nested_fragments:
            depth = self._calculate_nesting_depth(nested, current_depth + 1)
            max_nested_depth = max(max_nested_depth, depth)

        return max_nested_depth

    def _fragments_overlap(self, frag1, frag2) -> bool:
        """Check if two fragments overlap in message coverage"""
        # Method 1: Check by message indices
        if (frag1.start_message_index is not None and frag1.end_message_index is not None and
                frag2.start_message_index is not None and frag2.end_message_index is not None):
            # Check if ranges overlap
            return not (frag1.end_message_index < frag2.start_message_index or
                        frag2.end_message_index < frag1.start_message_index)

        # Method 2: Check by message IDs in operands
        frag1_messages = set()
        for operand in frag1.operands:
            if hasattr(operand, 'messages'):
                frag1_messages.update(operand.messages)

        frag2_messages = set()
        for operand in frag2.operands:
            if hasattr(operand, 'messages'):
                frag2_messages.update(operand.messages)

        # Check if there's any intersection
        return bool(frag1_messages & frag2_messages)