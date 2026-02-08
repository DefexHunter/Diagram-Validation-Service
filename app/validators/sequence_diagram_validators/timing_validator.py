from app.validators.base_validator import AbstractValidator
from app.schemas.sequence_diagram_schema import SequenceDiagram, MessageType
from typing import List, Dict


class TimingValidator(AbstractValidator):
    """Validates timing, ordering, and lifecycle of messages"""

    def validate(self, diagram: SequenceDiagram) -> List[Dict]:
        self.reset()

        self._check_return_without_call(diagram)
        self._check_self_message_naming(diagram)
        self._check_activation_boxes(diagram)
        self._check_message_after_destroy(diagram)
        self._check_sequence_numbers(diagram)

        return self.violations

    def _check_return_without_call(self, diagram: SequenceDiagram):
        """Check for return messages without corresponding calls"""
        calls = {}
        
        for msg in diagram.messages:
            pair = (msg.from_participant, msg.to_participant)
            reverse_pair = (msg.to_participant, msg.from_participant)
            
            if msg.message_type == MessageType.SYNC:
                calls[pair] = calls.get(pair, 0) + 1
            elif msg.message_type == MessageType.RETURN:
                if reverse_pair not in calls or calls[reverse_pair] == 0:
                    self._add_violation(
                        severity='medium',
                        category='timing',
                        element=f"{msg.from_participant} → {msg.to_participant}",
                        description=f"Return message without corresponding call",
                        suggestion="Ensure each return message has a preceding synchronous call"
                    )
                else:
                    calls[reverse_pair] -= 1

    def _check_self_message_naming(self, diagram: SequenceDiagram):
        """Check that self-messages have labels"""
        for msg in diagram.messages:
            if msg.from_participant == msg.to_participant:
                if not msg.label or len(msg.label.strip()) == 0:
                    self._add_violation(
                        severity='low',
                        category='naming',
                        element=msg.from_participant,
                        description=f"Self-message on '{msg.from_participant}' has no label",
                        suggestion="Add a descriptive label to clarify the internal operation"
                    )

    def _check_activation_boxes(self, diagram: SequenceDiagram):
        """Check for activations without deactivation"""
        for activation in diagram.activations:
            # Check both line-based and message-based
            has_end = False
            
            if activation.start_line is not None:
                if activation.end_line is not None:
                    has_end = True
            
            if activation.start_message is not None:
                if activation.end_message is not None:
                    has_end = True
            
            if not has_end:
                self._add_violation(
                    severity='low',
                    category='activation',
                    element=activation.participant,
                    description=f"Activation on '{activation.participant}' has no deactivation",
                    suggestion="Add corresponding deactivation or end point"
                )

    def _check_message_after_destroy(self, diagram: SequenceDiagram):
        """Check for messages sent to destroyed participants"""
        destroyed_participants = set()
        
        for msg in diagram.messages:
            if msg.message_type == MessageType.DESTROY:
                destroyed_participants.add(msg.to_participant)
            
            if msg.to_participant in destroyed_participants and msg.message_type != MessageType.DESTROY:
                self._add_violation(
                    severity='high',
                    category='lifecycle',
                    element=msg.to_participant,
                    description=f"Message sent to '{msg.to_participant}' after it was destroyed",
                    suggestion="Remove messages sent after participant destruction"
                )

    def _check_sequence_numbers(self, diagram: SequenceDiagram):
        """Check for duplicate sequence numbers"""
        seen_numbers = set()
        
        for msg in diagram.messages:
            if msg.sequence_number is not None:
                if msg.sequence_number in seen_numbers:
                    self._add_violation(
                        severity='medium',
                        category='numbering',
                        element=f"Message {msg.sequence_number}",
                        description=f"Duplicate sequence number: {msg.sequence_number}",
                        suggestion="Ensure each message has a unique sequence number"
                    )
                seen_numbers.add(msg.sequence_number)