from app.validators.base_validator import AbstractValidator
from app.schemas.use_case_diagram_schema import UseCaseDiagram, ActorType
from typing import List, Dict


class ActorValidator(AbstractValidator):
    """Validates actor definitions and naming"""

    def validate(self, diagram: UseCaseDiagram) -> List[Dict]:
        self.reset()

        self._check_actor_naming(diagram)
        self._check_unused_actors(diagram)
        self._check_duplicate_actors(diagram)
        self._validate_actor_count(diagram)

        return self.violations

    def _check_actor_naming(self, diagram: UseCaseDiagram):
        """Validate actor naming conventions"""
        for actor in diagram.actors:
            # Empty name
            if not actor.name or len(actor.name.strip()) == 0:
                self._add_violation(
                    severity='high',
                    category='naming',
                    element='<empty>',
                    description='Actor has no name',
                    suggestion='Provide a meaningful name for the actor (e.g., "Customer", "Admin")'
                )
                continue

            # Too short
            if len(actor.name) < 3:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=actor.name,
                    description=f'Actor name "{actor.name}" is too short',
                    suggestion='Use descriptive actor names (minimum 3 characters)'
                )

            # All uppercase (unless it's an acronym)
            if actor.name.isupper() and len(actor.name) > 4:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=actor.name,
                    description=f'Actor name "{actor.name}" is in all caps',
                    suggestion='Use proper case for actor names (e.g., "System Administrator" not "SYSTEM ADMINISTRATOR")'
                )

    def _check_unused_actors(self, diagram: UseCaseDiagram):
        """Find actors not connected to any use cases"""
        actor_names = {a.name for a in diagram.actors}
        used_actors = set()

        for rel in diagram.relationships:
            # Check if source or target is an actor
            if diagram.get_actor_by_name(rel.source):
                used_actors.add(rel.source)
            if diagram.get_actor_by_name(rel.target):
                used_actors.add(rel.target)

        unused = actor_names - used_actors

        for actor_name in unused:
            self._add_violation(
                severity='medium',
                category='completeness',
                element=actor_name,
                description=f'Actor "{actor_name}" is not connected to any use cases',
                suggestion='Connect actor to relevant use cases or remove if unused'
            )

    def _check_duplicate_actors(self, diagram: UseCaseDiagram):
        """Check for duplicate actor names"""
        seen = set()
        for actor in diagram.actors:
            if actor.name in seen:
                self._add_violation(
                    severity='high',
                    category='integrity',
                    element=actor.name,
                    description=f'Actor "{actor.name}" is defined multiple times',
                    suggestion='Remove duplicate actor definitions'
                )
            seen.add(actor.name)

    def _validate_actor_count(self, diagram: UseCaseDiagram):
        """Check if diagram has appropriate number of actors"""
        actor_count = len(diagram.actors)

        if actor_count == 0:
            self._add_violation(
                severity='high',
                category='completeness',
                element='diagram',
                description='Use case diagram has no actors',
                suggestion='Add at least one actor who interacts with the system'
            )

        if actor_count > 15:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='diagram',
                description=f'Use case diagram has {actor_count} actors',
                suggestion='Consider breaking into multiple diagrams or consolidating similar actors'
            )