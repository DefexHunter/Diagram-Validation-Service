from typing import List, Dict
from app.validators.base_validator import AbstractValidator
from app.schemas.sequence_diagram_schema import SequenceDiagram


class LifelineValidator(AbstractValidator):
    """Validates participant lifelines"""

    def validate(self, diagram: SequenceDiagram) -> List[Dict]:
        self. reset()

        self._check_participant_naming(diagram)
        self._check_unused_participants(diagram)
        self._check_duplicate_participants(diagram)

        return self.violations

    def _check_participant_naming(self, diagram: SequenceDiagram):
        """Check part   icipant naming conventions"""
        for participant in diagram.participants:
            # Check empty names
            if not participant.name or len(participant.name. strip()) == 0:
                self. violations.append({
                    'id': self._next_id(),
                    'type': 'participant_naming',
                    'severity': 'high',
                    'element': '<empty>',
                    'message':  "Participant has no name",
                    'recommendation': "Provide a meaningful name for the participant",
                    'line_number': None
                })
                continue

            # Check naming convention (PascalCase or camelCase)
            if not participant.name[0].isupper() and not participant.name[0].islower():
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'participant_naming',
                    'severity': 'medium',
                    'element': participant.name,
                    'message': f"Participant '{participant.name}' should start with a letter",
                    'recommendation': "Use PascalCase for actor/object names",
                    'line_number': None
                })

    def _check_unused_participants(self, diagram: SequenceDiagram):
        """Find participants that never send or receive messages"""
        participant_names = {p.name for p in diagram. participants}
        used_participants = set()

        for msg in diagram.messages:
            used_participants.add(msg.from_participant)
            used_participants.add(msg.to_participant)

        unused = participant_names - used_participants

        for participant in unused:
            self.violations.append({
                'id': self._next_id(),
                'type': 'unused_participant',
                'severity': 'medium',
                'element': participant,
                'message': f"Participant '{participant}' is declared but never used",
                'recommendation': "Remove unused participant or add interactions involving it",
                'line_number':  None
            })

    def _check_duplicate_participants(self, diagram: SequenceDiagram):
        """Check for duplicate participant definitions"""
        seen = set()

        for participant in diagram.participants:
            if participant.name in seen:
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'duplicate_participant',
                    'severity': 'high',
                    'element': participant.name,
                    'message': f"Participant '{participant.name}' is defined multiple times",
                    'recommendation':  "Remove duplicate participant definition",
                    'line_number': None
                })
            seen.add(participant.name)