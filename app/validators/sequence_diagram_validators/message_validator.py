from app.validators.base_validator import AbstractValidator
from app.schemas.sequence_diagram_schema import SequenceDiagram
from typing import List, Dict


class MessageValidator(AbstractValidator):
    """Validates message interactions"""

    def validate(self, diagram: SequenceDiagram) -> List[Dict]:
        self.reset()

        self._check_message_naming(diagram)
        self._check_dangling_messages(diagram)

        return self.violations

    def _check_message_naming(self, diagram: SequenceDiagram):
        """Ensure messages have meaningful names"""
        for msg in diagram.messages:
            if not msg.label or len(msg.label.strip()) == 0:
                self._add_violation(
                    severity='high',
                    category='naming',
                    element=f"{msg.from_participant} -> {msg.to_participant}",
                    description="Message has no label",
                    suggestion="Add a descriptive label to the message"
                )

    def _check_dangling_messages(self, diagram: SequenceDiagram):
        """Check for messages to/from non-existent participants"""
        participant_names = {p.name for p in diagram.participants}

        for msg in diagram.messages:
            if msg.from_participant not in participant_names:
                self._add_violation(
                    severity='high',
                    category='integrity',
                    element=msg.from_participant,
                    description=f"Message from undefined participant: {msg.from_participant}",
                    suggestion=f"Define participant '{msg.from_participant}' before using it"
                )

            if msg.to_participant not in participant_names:
                self._add_violation(
                    severity='high',
                    category='integrity',
                    element=msg.to_participant,
                    description=f"Message to undefined participant: {msg.to_participant}",
                    suggestion=f"Define participant '{msg.to_participant}' before using it"
                )