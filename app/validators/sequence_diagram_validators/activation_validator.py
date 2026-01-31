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
            # Check for incomplete activations
            if activation.end_line is None:
                self._add_violation(
                    severity='medium',
                    category='activation',
                    element=activation.participant,
                    description=f"Activation on '{activation.participant}' has no end",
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
            # Sort by start line
            sorted_activations = sorted(activations, key=lambda a: a.start_line)

            for i in range(len(sorted_activations) - 1):
                current = sorted_activations[i]
                next_act = sorted_activations[i + 1]

                if current.end_line is None or next_act.end_line is None:
                    continue

                # Check for overlap
                if next_act.start_line < current.end_line:
                    # This could be nested (valid) or overlapping (invalid)
                    if next_act.end_line <= current.end_line:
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