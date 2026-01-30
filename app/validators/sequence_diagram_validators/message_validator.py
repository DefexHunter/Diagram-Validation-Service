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
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'message_naming',
                    'severity': 'high',
                    'element': f"{msg.from_participant} -> {msg.to_participant}",
                    'message': "Message has no label",
                    'recommendation': "Add a descriptive label to the message",
                    'line_number': None
                })

    def _check_dangling_messages(self, diagram: SequenceDiagram):
        """Check for messages to/from non-existent participants"""
        participant_names = {p.name for p in diagram.participants}

        for msg in diagram.messages:
            if msg.from_participant not in participant_names:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'dangling_message',
                    'severity': 'high',
                    'element': f'{msg.from_participant} → {msg.to_participant}',
                    'message': f'Message from non-existent participant "{msg.from_participant}"',
                    'recommendation': 'Define the participant or fix the message source',
                    'line_number': None
                })

            if msg.to_participant not in participant_names:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'dangling_message',
                    'severity': 'high',
                    'element': f'{msg.from_participant} → {msg.to_participant}',
                    'message': f'Message to non-existent participant "{msg.to_participant}"',
                    'recommendation': 'Define the participant or fix the message target',
                    'line_number': None
                })