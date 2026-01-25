from app.validators.base_validator import AbstractValidator
from app.schemas.use_case_diagram_schema import UseCaseDiagram, RelationType
from typing import List, Dict


class RelationshipValidator(AbstractValidator):
    """Validates relationships in use case diagrams"""

    def validate(self, diagram: UseCaseDiagram) -> List[Dict]:
        self.reset()

        self._validate_association_rules(diagram)
        self._validate_include_extend(diagram)
        self._validate_generalization(diagram)
        self._check_circular_dependencies(diagram)

        return self.violations

    def _validate_association_rules(self, diagram: UseCaseDiagram):
        """Validate actor-usecase associations"""
        for rel in diagram.relationships:
            if rel.relation_type != RelationType.ASSOCIATION:
                continue

            source_actor = diagram.get_actor_by_name(rel.source)
            target_actor = diagram.get_actor_by_name(rel.target)
            source_uc = diagram.get_usecase_by_name(rel.source)
            target_uc = diagram.get_usecase_by_name(rel.target)

            # Association should be between actor and use case
            if (source_actor and target_actor) or (source_uc and target_uc):
                self._add_violation(
                    severity='high',
                    category='relationship',
                    element=f'{rel.source} → {rel.target}',
                    description='Association should connect actor to use case, not actor-to-actor or usecase-to-usecase',
                    suggestion='Use generalization for actor/usecase hierarchies, or include/extend for use case relationships'
                )

    def _validate_include_extend(self, diagram: UseCaseDiagram):
        """Validate <<include>> and <<extend>> relationships"""
        for rel in diagram.relationships:
            if rel.relation_type not in [RelationType.INCLUDE, RelationType.EXTEND]:
                continue

            source_uc = diagram.get_usecase_by_name(rel.source)
            target_uc = diagram.get_usecase_by_name(rel.target)

            # Include/Extend must be between use cases
            if not source_uc or not target_uc:
                self._add_violation(
                    severity='high',
                    category='relationship',
                    element=f'{rel.source} → {rel.target}',
                    description=f'<<{rel.relation_type.value}>> relationship must be between two use cases',
                    suggestion='Ensure both source and target are use cases, not actors'
                )

    def _validate_generalization(self, diagram: UseCaseDiagram):
        """Validate generalization relationships"""
        for rel in diagram.relationships:
            if rel.relation_type != RelationType.GENERALIZATION:
                continue

            source_actor = diagram.get_actor_by_name(rel.source)
            target_actor = diagram.get_actor_by_name(rel.target)
            source_uc = diagram.get_usecase_by_name(rel.source)
            target_uc = diagram.get_usecase_by_name(rel.target)

            # Generalization should be actor-to-actor OR usecase-to-usecase
            if (source_actor and target_uc) or (source_uc and target_actor):
                self._add_violation(
                    severity='high',
                    category='relationship',
                    element=f'{rel.source} → {rel.target}',
                    description='Generalization cannot mix actors and use cases',
                    suggestion='Generalization should connect two actors OR two use cases'
                )

    def _check_circular_dependencies(self, diagram: UseCaseDiagram):
        """Detect circular include/extend relationships"""
        try:
            import networkx as nx
        except ImportError:
            # If networkx is not available, skip this check
            return

        # Build directed graph of include/extend relationships
        G = nx.DiGraph()

        for rel in diagram.relationships:
            if rel.relation_type in [RelationType.INCLUDE, RelationType.EXTEND]:
                G.add_edge(rel.source, rel.target)

        # Find cycles
        try:
            cycles = list(nx.simple_cycles(G))
            for cycle in cycles:
                cycle_str = ' → '.join(cycle + [cycle[0]])
                self._add_violation(
                    severity='high',
                    category='structure',
                    element=cycle_str,
                    description=f'Circular dependency detected in include/extend relationships',
                    suggestion='Remove circular dependencies to avoid infinite inclusion'
                )
        except Exception:
            # If cycle detection fails for any reason, skip this optional check
            pass