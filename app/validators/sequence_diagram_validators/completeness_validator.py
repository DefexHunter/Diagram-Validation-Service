"""Completeness validator for sequence diagrams"""
from app.schemas.sequence_diagram_schema import SequenceDiagram, MessageType
from app.validators.base_validator import AbstractValidator
from typing import List, Dict


class CompletenessValidator(AbstractValidator):
    """Validates completeness of sequence diagrams"""

    def validate(self, diagram: SequenceDiagram) -> List[Dict]:
        self.reset()

        self._check_diagram_not_empty(diagram)
        self._check_minimum_interaction(diagram)
        self._check_message_labels(diagram)
        self._check_async_consistency(diagram)
        self._check_loop_fragments(diagram)
        self._check_alt_fragments(diagram)

        return self.violations

    def _check_diagram_not_empty(self, diagram: SequenceDiagram):
        """Check diagram has participants and messages"""
        if len(diagram.participants) == 0:
            self._add_violation(
                severity='high',
                category='completeness',
                element='diagram',
                description='Sequence diagram has no participants',
                suggestion='Add at least two participants to show interaction'
            )

        if len(diagram.messages) == 0:
            self._add_violation(
                severity='high',
                category='completeness',
                element='diagram',
                description='Sequence diagram has no messages',
                suggestion='Add messages to show interaction between participants'
            )

    def _check_minimum_interaction(self, diagram: SequenceDiagram):
        """Check for minimum meaningful interaction"""
        if len(diagram.participants) == 1:
            self._add_violation(
                severity='medium',
                category='completeness',
                element='diagram',
                description='Sequence diagram has only one participant',
                suggestion='Add at least two participants to show interaction'
            )

        # Check if all messages are self-messages
        if len(diagram.messages) > 0:
            all_self = all(msg.from_participant == msg.to_participant for msg in diagram.messages)
            if all_self:
                self._add_violation(
                    severity='low',
                    category='design',
                    element='diagram',
                    description='All messages are self-messages',
                    suggestion='Consider adding interaction between different participants'
                )

    def _check_message_labels(self, diagram: SequenceDiagram):
        """Check message labels for consistency"""
        for msg in diagram.messages:
            if msg.label and '()' in msg.label:
                # Looks like method call
                method_name = msg.label.split('(')[0]

                # Check naming convention
                if method_name and method_name[0].isupper():
                    self._add_violation(
                        severity='low',
                        category='naming',
                        element=msg.label,
                        description=f'Message "{msg.label}" starts with uppercase letter',
                        suggestion='Method names should start with lowercase (e.g., doSomething())'
                    )

    def _check_async_consistency(self, diagram: SequenceDiagram):
        """Check async message usage patterns"""
        async_count = sum(1 for msg in diagram.messages if msg.message_type == MessageType.ASYNC)
        sync_count = sum(1 for msg in diagram.messages if msg.message_type == MessageType.SYNC)
        total = len(diagram.messages)

        if async_count > 0 and sync_count > 0:
            # Mixed async/sync - just informational
            ratio = async_count / total
            if ratio < 0.2 or ratio > 0.8:
                # Mostly one type with few of another - might be inconsistent
                self._add_violation(
                    severity='low',
                    category='consistency',
                    element='diagram',
                    description=f'Mixed synchronous ({sync_count}) and asynchronous ({async_count}) messages with imbalanced ratio',
                    suggestion='Consider if mixing sync/async is intentional or if consistency should be improved'
                )

    def _check_loop_fragments(self, diagram: SequenceDiagram):
        """Check loop fragment consistency"""
        # This is a placeholder for when loop fragments are parsed
        # For now, check if notes mention loops
        for note in diagram.notes:
            if note.text and 'loop' in note.text.lower():
                self._add_violation(
                    severity='low',
                    category='documentation',
                    element='loop',
                    description='Loop mentioned in note but not represented as combined fragment',
                    suggestion='Consider using loop combined fragment for clarity'
                )

    def _check_alt_fragments(self, diagram: SequenceDiagram):
        """Check alternative fragment consistency"""
        # Check for excessive branching indicated by alt/opt keywords in notes
        alt_count = sum(1 for note in diagram.notes if 'alt' in note.text.lower() or 'opt' in note.text.lower())

        if alt_count > 3:
            self._add_violation(
                severity='low',
                category='complexity',
                element='diagram',
                description=f'Diagram has {alt_count} alternative/optional fragments',
                suggestion='Consider splitting into multiple sequence diagrams for clarity'
            )