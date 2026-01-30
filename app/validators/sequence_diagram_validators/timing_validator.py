"""Timing and order validator for sequence diagrams"""
from app.schemas.sequence_diagram_schema import SequenceDiagram, MessageType
from app.validators.base_validator import AbstractValidator
from typing import List, Dict


class TimingValidator(AbstractValidator):
    """Validates message timing, order, and temporal consistency"""

    def validate(self, diagram: SequenceDiagram) -> List[Dict]:
        self.reset()

        self._check_return_without_call(diagram)
        self._check_message_to_self(diagram)
        self._check_activation_consistency(diagram)
        self._check_create_message_placement(diagram)
        self._check_destroy_message_placement(diagram)
        self._check_message_sequence_numbers(diagram)

        return self.violations

    def _check_return_without_call(self, diagram: SequenceDiagram):
        """Check for return messages without corresponding call"""
        # Track active calls
        active_calls = {}  # (from, to) -> message

        for msg in diagram.messages:
            key = (msg.from_participant, msg.to_participant)
            reverse_key = (msg.to_participant, msg.from_participant)

            if msg.message_type in [MessageType.SYNC, MessageType.ASYNC]:
                # Record call
                active_calls[key] = msg

            elif msg.message_type == MessageType.RETURN:
                # Check if there's a corresponding call
                if reverse_key not in active_calls:
                    self._add_violation(
                        severity='medium',
                        category='timing',
                        element=f'{msg.from_participant} → {msg.to_participant}',
                        description=f'Return message from "{msg.from_participant}" to "{msg.to_participant}" has no corresponding call',
                        suggestion='Ensure return messages correspond to previous call messages'
                    )
                else:
                    # Clear the call
                    del active_calls[reverse_key]

    def _check_message_to_self(self, diagram: SequenceDiagram):
        """Check self-messages for validity"""
        for msg in diagram.messages:
            if msg.from_participant == msg.to_participant:
                # Self-message should have a label
                if not msg.label or msg.label.strip() == '':
                    self._add_violation(
                        severity='low',
                        category='naming',
                        element=msg.from_participant,
                        description=f'Self-message in "{msg.from_participant}" has no label',
                        suggestion='Add a descriptive label to self-messages for clarity'
                    )

    def _check_activation_consistency(self, diagram: SequenceDiagram):
        """Check activation box consistency"""
        activation_stack = {}  # participant -> count

        for activation in diagram.activations:
            participant = activation.participant

            if hasattr(activation, 'start_message') and activation.start_message is not None:
                # Start activation
                activation_stack[participant] = activation_stack.get(participant, 0) + 1

            if hasattr(activation, 'end_message') and activation.end_message is not None:
                # End activation
                if participant not in activation_stack or activation_stack[participant] == 0:
                    self._add_violation(
                        severity='medium',
                        category='activation',
                        element=participant,
                        description=f'Deactivation without corresponding activation for "{participant}"',
                        suggestion='Ensure activate/deactivate pairs are balanced'
                    )
                else:
                    activation_stack[participant] -= 1

        # Check for unclosed activations
        for participant, count in activation_stack.items():
            if count > 0:
                self._add_violation(
                    severity='low',
                    category='activation',
                    element=participant,
                    description=f'Participant "{participant}" has {count} unclosed activation(s)',
                    suggestion='Add deactivate statement to close activation'
                )

    def _check_create_message_placement(self, diagram: SequenceDiagram):
        """Check that create messages are sent before other messages"""
        created_participants = set()
        first_messages = {}  # participant -> first message index

        for idx, msg in enumerate(diagram.messages):
            # Track first message to each participant
            if msg.to_participant not in first_messages:
                first_messages[msg.to_participant] = idx

            # Track create messages
            if msg.message_type == MessageType.CREATE:
                created_participants.add(msg.to_participant)

        # Check if participants receive messages before being created
        for participant in created_participants:
            if participant in first_messages:
                first_msg_idx = first_messages[participant]
                first_msg = diagram.messages[first_msg_idx]

                if first_msg.message_type != MessageType.CREATE:
                    self._add_violation(
                        severity='high',
                        category='lifecycle',
                        element=participant,
                        description=f'Participant "{participant}" receives messages before being created',
                        suggestion='Ensure create message is sent before any other messages'
                    )

    def _check_destroy_message_placement(self, diagram: SequenceDiagram):
        """Check that destroy messages are sent as last message"""
        destroyed_participants = set()

        for idx, msg in enumerate(diagram.messages):
            # Track destroy messages
            if msg.message_type == MessageType.DESTROY:
                destroyed_participants.add(msg.to_participant)

                # Check if there are more messages to this participant
                for later_msg in diagram.messages[idx + 1:]:
                    if later_msg.to_participant == msg.to_participant or later_msg.from_participant == msg.to_participant:
                        self._add_violation(
                            severity='high',
                            category='lifecycle',
                            element=msg.to_participant,
                            description=f'Messages sent to/from "{msg.to_participant}" after destruction',
                            suggestion='Destroy message should be the last message involving the participant'
                        )
                        break

    def _check_message_sequence_numbers(self, diagram: SequenceDiagram):
        """Check that sequence numbers are in order"""
        prev_seq = 0
        for msg in diagram.messages:
            if msg.sequence_number:
                if msg.sequence_number <= prev_seq:
                    self._add_violation(
                        severity='low',
                        category='numbering',
                        element=f'Message {msg.sequence_number}',
                        description=f'Message sequence number {msg.sequence_number} is not in ascending order',
                        suggestion='Ensure sequence numbers are in ascending order'
                    )
                prev_seq = msg.sequence_number