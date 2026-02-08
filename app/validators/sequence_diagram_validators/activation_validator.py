from app.validators.base_validator import AbstractValidator
from app.schemas.sequence_diagram_schema import SequenceDiagram, MessageType
from typing import List, Dict


class ActivationValidator(AbstractValidator):
    """Validates activation boxes (execution specifications)"""

    def validate(self, diagram: SequenceDiagram) -> List[Dict]:
        self.reset()

        self._check_activation_consistency(diagram)
        self._check_activation_nesting(diagram)
        self._check_activation_message_alignment(diagram)

        return self.violations

    def _check_activation_consistency(self, diagram: SequenceDiagram):
        """Check activation box start/end consistency"""
        for activation in diagram.activations:
            # Determine which mode: line-based or message-based
            uses_lines = activation.start_line is not None
            uses_messages = activation.start_message is not None

            if uses_lines:
                # Line-based validation
                if activation.end_line is None:
                    self._add_violation(
                        severity='medium',
                        category='activation',
                        element=activation.participant,
                        description=f"Activation on '{activation.participant}' has no end line",
                        suggestion="Add deactivation point or end the activation box"
                    )
                    continue

                # Check for invalid ranges
                if activation.end_line <= activation.start_line:
                    self._add_violation(
                        severity='high',
                        category='activation',
                        element=activation.participant,
                        description=f"Activation end ({activation.end_line}) before or same as start ({activation.start_line})",
                        suggestion="Ensure activation ends after it starts"
                    )

                # Check for very short activations (might be errors)
                if activation.end_line - activation.start_line == 1:
                    self._add_violation(
                        severity='low',
                        category='activation',
                        element=activation.participant,
                        description=f"Very short activation on '{activation.participant}'",
                        suggestion="Verify if activation represents actual processing time"
                    )

            elif uses_messages:
                # Message-based validation
                if activation.end_message is None:
                    self._add_violation(
                        severity='medium',
                        category='activation',
                        element=activation.participant,
                        description=f"Activation on '{activation.participant}' has no end message",
                        suggestion="Add deactivation message or end the activation box"
                    )
                    continue

                # Check for invalid message ordering
                if activation.end_message <= activation.start_message:
                    self._add_violation(
                        severity='high',
                        category='activation',
                        element=activation.participant,
                        description=f"Activation end message ({activation.end_message}) before or same as start ({activation.start_message})",
                        suggestion="Ensure activation ends after it starts"
                    )

    def _check_activation_nesting(self, diagram: SequenceDiagram):
        """Check for overlapping or improperly nested activations"""
        participant_activations = {}

        # Group by participant
        for activation in diagram.activations:
            if activation.participant not in participant_activations:
                participant_activations[activation.participant] = []
            participant_activations[activation.participant].append(activation)

        # Check each participant's activations
        for participant, activations in participant_activations.items():
            # Sort by start (use whichever is available)
            sorted_activations = sorted(
                activations,
                key=lambda a: a.start_line if a.start_line is not None else a.start_message or 0
            )

            for i in range(len(sorted_activations) - 1):
                current = sorted_activations[i]
                next_act = sorted_activations[i + 1]

                # Get end values
                current_end = current.end_line if current.end_line is not None else current.end_message
                next_start = next_act.start_line if next_act.start_line is not None else next_act.start_message
                next_end = next_act.end_line if next_act.end_line is not None else next_act.end_message

                if current_end is None or next_end is None or next_start is None:
                    continue

                # Check for overlap
                if next_start < current_end:
                    # This could be nested (valid) or overlapping (invalid)
                    if next_end <= current_end:
                        # Nested - this is valid
                        pass
                    else:
                        # Overlapping but not nested
                        self._add_violation(
                            severity='high',
                            category='activation',
                            element=participant,
                            description=f"Overlapping activations on '{participant}'",
                            suggestion="Activations should either be sequential or properly nested"
                        )

    def _check_activation_message_alignment(self, diagram: SequenceDiagram):
        """Check that activations align with message calls"""
        for activation in diagram.activations:
            participant = activation.participant

            # Find messages that should trigger this activation
            messages_to_participant = [
                msg for msg in diagram.messages
                if msg.to_participant == participant and msg.message_type == MessageType.SYNC
            ]

            if not messages_to_participant:
                self._add_violation(
                    severity='low',
                    category='activation',
                    element=participant,
                    description=f"Activation on '{participant}' has no corresponding incoming messages",
                    suggestion="Activations typically correspond to message handling"
                )