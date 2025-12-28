# app/validators/sequence_diagram_validators/lifeline_validator.py

from typing import List, Dict
from app.validators.base_validator import AbstractValidator
from app.schemas.sequence_diagram_schema import SequenceDiagram


class LifelineValidator(AbstractValidator):
    """Validates participant lifelines"""

    def validate(self, diagram: SequenceDiagram) -> List[Dict]:
        self.reset()

        self._check_participant_naming(diagram)
        self._check_unused_participants(diagram)
        self._check_duplicate_participants(diagram)

        return self.violations

    def _check_participant_naming(self, diagram: SequenceDiagram):
        """Check participant naming conventions"""
        for participant in diagram.participants:
            # Check empty names
            if not participant.name or len(participant.name.strip()) == 0:
                self._add_violation(
                    severity='error',
                    category='participant_naming',
                    element='<empty>',
                    description="Participant has no name",
                    suggestion="Provide a meaningful name for the participant"
                )
                continue

            # Check naming convention (PascalCase or camelCase)
            if not participant.name[0].isupper() and not participant.name[0].islower():
                self._add_violation(
                    severity='warning',
                    category='participant_naming',
                    element=participant.name,
                    description=f"Participant '{participant.name}' should start with a letter",
                    suggestion="Use PascalCase for actor/object names"
                )

    def _check_unused_participants(self, diagram: SequenceDiagram):
        """Find participants that never send or receive messages"""
        participant_names = {p.name for p in diagram.participants}
        used_participants = set()

        for msg in diagram.messages:
            used_participants.add(msg.from_participant)
            used_participants.add(msg.to_participant)

        unused = participant_names - used_participants

        for participant in unused:
            self._add_violation(
                severity='warning',
                category='unused_participant',
                element=participant,
                description=f"Participant '{participant}' is declared but never used",
                suggestion="Remove unused participant or add interactions involving it"
            )

    def _check_duplicate_participants(self, diagram: SequenceDiagram):
        """Check for duplicate participant definitions"""
        seen = set()

        for participant in diagram.participants:
            if participant.name in seen:
                self._add_violation(
                    severity='error',
                    category='duplicate_participant',
                    element=participant.name,
                    description=f"Participant '{participant.name}' is defined multiple times",
                    suggestion="Remove duplicate participant definition"
                )
            seen.add(participant.name)