from app.validators.base_validator import AbstractValidator
from app.schemas.sequence_diagram_schema import SequenceDiagram, MessageType
from typing import List, Dict, Set


class SequenceFlowValidator(AbstractValidator):
    """Validates message ordering, flow consistency, and temporal logic"""

    def validate(self, diagram: SequenceDiagram) -> List[Dict]:
        self.reset()

        self._check_message_ordering(diagram)
        self._check_synchronous_flow_balance(diagram)
        self._check_async_temporal_issues(diagram)
        self._check_create_destroy_order(diagram)

        return self.violations

    def _check_message_ordering(self, diagram: SequenceDiagram):
        """Validate message sequence numbers are properly ordered"""
        if len(diagram.messages) == 0:
            return

        # Check for gaps in sequence numbers
        sequence_numbers = [msg.sequence_number for msg in diagram.messages
                            if msg.sequence_number is not None]

        if not sequence_numbers:
            return  # No sequence numbers assigned

        sequence_numbers.sort()

        # Check for large gaps
        for i in range(len(sequence_numbers) - 1):
            gap = sequence_numbers[i + 1] - sequence_numbers[i]
            if gap > 10:  # Configurable threshold
                self._add_violation(
                    severity='low',
                    category='ordering',
                    element=f"Messages {sequence_numbers[i]}-{sequence_numbers[i + 1]}",
                    description=f"Large gap in sequence numbers: {gap}",
                    suggestion="Consider renumbering messages for better readability"
                )

    def _check_synchronous_flow_balance(self, diagram: SequenceDiagram):
        """Check that synchronous calls have matching returns"""
        call_stack = {}  # Track open calls per participant pair

        for idx, msg in enumerate(diagram.messages):
            pair = (msg.from_participant, msg.to_participant)
            reverse_pair = (msg.to_participant, msg.from_participant)

            if msg.message_type == MessageType.SYNC:
                # Track the call
                if reverse_pair not in call_stack:
                    call_stack[reverse_pair] = []
                call_stack[reverse_pair].append(idx)

            elif msg.message_type == MessageType.RETURN:
                # Match with corresponding call
                if pair not in call_stack or len(call_stack[pair]) == 0:
                    self._add_violation(
                        severity='medium',
                        category='flow',
                        element=f"{msg.from_participant} → {msg.to_participant}",
                        description=f"Return message without matching synchronous call",
                        suggestion="Ensure each return follows a synchronous call"
                    )
                else:
                    # Pop the matching call
                    call_stack[pair].pop()

        # Check for unclosed calls
        for pair, call_indices in call_stack.items():
            if call_indices:
                self._add_violation(
                    severity='medium',
                    category='flow',
                    element=f"{pair[1]} → {pair[0]}",
                    description=f"{len(call_indices)} synchronous call(s) without return message",
                    suggestion="Add return messages to complete the call-return pattern"
                )

    def _check_async_temporal_issues(self, diagram: SequenceDiagram):
        """Check for temporal issues with asynchronous messages"""
        async_messages = [msg for msg in diagram.messages
                          if msg.message_type == MessageType.ASYNC]

        if len(async_messages) > len(diagram.messages) * 0.7:
            self._add_violation(
                severity='low',
                category='design',
                element='diagram',
                description=f"{len(async_messages)} of {len(diagram.messages)} messages are asynchronous",
                suggestion="High ratio of async messages - verify this reflects actual system behavior"
            )

    def _check_create_destroy_order(self, diagram: SequenceDiagram):
        """Validate create/destroy message ordering"""
        participant_lifecycle = {}  # Track creation and destruction

        for msg in diagram.messages:
            if msg.message_type == MessageType.CREATE:
                if msg.to_participant in participant_lifecycle:
                    self._add_violation(
                        severity='high',
                        category='lifecycle',
                        element=msg.to_participant,
                        description=f"Participant '{msg.to_participant}' created multiple times",
                        suggestion="Remove duplicate creation or use different participant instances"
                    )
                participant_lifecycle[msg.to_participant] = 'created'

            elif msg.message_type == MessageType.DESTROY:
                if msg.to_participant not in participant_lifecycle:
                    self._add_violation(
                        severity='medium',
                        category='lifecycle',
                        element=msg.to_participant,
                        description=f"Participant '{msg.to_participant}' destroyed before being created",
                        suggestion="Add creation message before destruction"
                    )
                elif participant_lifecycle[msg.to_participant] == 'destroyed':
                    self._add_violation(
                        severity='high',
                        category='lifecycle',
                        element=msg.to_participant,
                        description=f"Participant '{msg.to_participant}' destroyed multiple times",
                        suggestion="Remove duplicate destruction message"
                    )
                else:
                    participant_lifecycle[msg.to_participant] = 'destroyed'