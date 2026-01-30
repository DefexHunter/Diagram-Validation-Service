"""Completeness validator for use case diagrams"""
from app.schemas.use_case_diagram_schema import UseCaseDiagram, RelationType
from app.validators.base_validator import AbstractValidator
from typing import List, Dict


class CompletenessValidator(AbstractValidator):
    """Validates completeness of use case diagrams"""

    def validate(self, diagram: UseCaseDiagram) -> List[Dict]:
        self.reset()

        self._check_diagram_not_empty(diagram)
        self._check_actor_use_case_ratio(diagram)
        self._check_include_extend_semantics(diagram)
        self._check_generalization_depth(diagram)
        self._check_orphaned_relationships(diagram)
        self._check_use_case_naming_patterns(diagram)
        self._check_actor_naming_patterns(diagram)

        return self.violations

    def _check_diagram_not_empty(self, diagram: UseCaseDiagram):
        """Check diagram is not empty"""
        if len(diagram.actors) == 0 and len(diagram.use_cases) == 0:
            self._add_violation(
                severity='high',
                category='completeness',
                element='diagram',
                description='Use case diagram is completely empty',
                suggestion='Add actors and use cases to describe system functionality'
            )

    def _check_actor_use_case_ratio(self, diagram: UseCaseDiagram):
        """Check for reasonable actor to use case ratio"""
        actor_count = len(diagram.actors)
        uc_count = len(diagram.use_cases)

        if actor_count == 0 or uc_count == 0:
            return  # Already flagged by other validators

        ratio = uc_count / actor_count

        if ratio > 15:
            self._add_violation(
                severity='medium',
                category='complexity',
                element='diagram',
                description=f'High use case to actor ratio ({ratio:.1f}:1)',
                suggestion='Consider splitting into multiple diagrams or adding more actors'
            )

        if ratio < 0.5:
            self._add_violation(
                severity='low',
                category='completeness',
                element='diagram',
                description=f'Low use case to actor ratio ({ratio:.1f}:1) - more actors than use cases',
                suggestion='Verify all actors have sufficient use cases or remove unused actors'
            )

    def _check_include_extend_semantics(self, diagram: UseCaseDiagram):
        """Check proper use of include and extend"""
        includes = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        extends = [r for r in diagram.relationships if r.relation_type == RelationType.EXTEND]

        # Check for excessive includes
        if len(includes) > len(diagram.use_cases) * 0.5:
            self._add_violation(
                severity='low',
                category='design',
                element='diagram',
                description=f'High number of <<include>> relationships ({len(includes)})',
                suggestion='Verify that included use cases are truly common functionality'
            )

        # Check for rare extends (might indicate misuse)
        if len(extends) > 0:
            for rel in extends:
                # Extension should be optional/conditional
                # The base use case should be functional without extension
                source_rels = [r for r in diagram.relationships if r.source == rel.source]
                if len(source_rels) == 1:
                    # Only relationship is the extend - might be better as include
                    self._add_violation(
                        severity='low',
                        category='design',
                        element=f'{rel.source} → {rel.target}',
                        description=f'Use case "{rel.source}" only extends "{rel.target}"',
                        suggestion='Consider if <<include>> is more appropriate if this is mandatory functionality'
                    )

    def _check_generalization_depth(self, diagram: UseCaseDiagram):
        """Check actor/use case generalization depth"""
        import networkx as nx

        # Build generalization graph
        gen_graph = nx.DiGraph()
        for rel in diagram.relationships:
            if rel.relation_type == RelationType.GENERALIZATION:
                gen_graph.add_edge(rel.target, rel.source)  # Parent -> Child

        # Find depth
        if len(gen_graph.nodes()) > 0:
            roots = [n for n in gen_graph.nodes() if gen_graph.in_degree(n) == 0]

            for root in roots:
                try:
                    descendants = nx.descendants(gen_graph, root)
                    for desc in descendants:
                        paths = list(nx.all_simple_paths(gen_graph, root, desc))
                        for path in paths:
                            depth = len(path) - 1
                            if depth > 3:
                                self._add_violation(
                                    severity='medium',
                                    category='design',
                                    element=' → '.join(path),
                                    description=f'Generalization hierarchy depth of {depth} is too deep',
                                    suggestion='Consider flattening hierarchy or using composition'
                                )
                except:
                    pass

    def _check_orphaned_relationships(self, diagram: UseCaseDiagram):
        """Check for relationships referencing non-existent elements"""
        actor_names = {a.name for a in diagram.actors}
        uc_names = {uc.name for uc in diagram.use_cases}
        all_names = actor_names | uc_names

        for rel in diagram.relationships:
            if rel.source not in all_names:
                self._add_violation(
                    severity='high',
                    category='integrity',
                    element=f'{rel.source} → {rel.target}',
                    description=f'Relationship source "{rel.source}" does not exist',
                    suggestion='Define the actor or use case, or remove the relationship'
                )

            if rel.target not in all_names:
                self._add_violation(
                    severity='high',
                    category='integrity',
                    element=f'{rel.source} → {rel.target}',
                    description=f'Relationship target "{rel.target}" does not exist',
                    suggestion='Define the actor or use case, or remove the relationship'
                )

    def _check_use_case_naming_patterns(self, diagram: UseCaseDiagram):
        """Check for consistent use case naming patterns"""
        # Check for inconsistent formats
        formats = {'verb_first': 0, 'noun_first': 0}

        verbs = ['add', 'create', 'update', 'delete', 'view', 'search', 'validate',
                 'process', 'manage', 'generate', 'send', 'receive', 'login', 'logout',
                 'register', 'submit', 'approve', 'reject', 'export', 'import', 'browse',
                 'place', 'make', 'pay', 'apply', 'borrow', 'return', 'reserve', 'cancel',
                 'modify', 'remove', 'list', 'display', 'print', 'download', 'upload']

        for uc in diagram.use_cases:
            words = uc.name.split()
            if len(words) > 0:
                first_word = words[0].lower()
                if first_word in verbs:
                    formats['verb_first'] += 1
                else:
                    formats['noun_first'] += 1

        # Check for inconsistency
        total = sum(formats.values())
        if total > 3:  # Only check if there are enough use cases
            verb_ratio = formats['verb_first'] / total
            if 0.2 < verb_ratio < 0.8:  # Mixed
                self._add_violation(
                    severity='low',
                    category='consistency',
                    element='diagram',
                    description=f'Mixed use case naming patterns: {formats["verb_first"]} verb-first, {formats["noun_first"]} noun-first',
                    suggestion='Use consistent naming pattern (recommended: verb-noun format like "View Products")'
                )

    def _check_actor_naming_patterns(self, diagram: UseCaseDiagram):
        """Check actor naming patterns"""
        for actor in diagram.actors:
            # Check for role indicators
            if ' ' not in actor.name and len(actor.name) > 15:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=actor.name,
                    description=f'Actor name "{actor.name}" is very long without spaces',
                    suggestion='Consider using more concise name or adding spaces'
                )

            # Check for generic names
            generic_names = ['user', 'admin', 'system', 'actor', 'person']
            if actor.name.lower() in generic_names:
                self._add_violation(
                    severity='low',
                    category='naming',
                    element=actor.name,
                    description=f'Actor name "{actor.name}" is too generic',
                    suggestion='Use more specific role name (e.g., "Customer", "Bank Manager")'
                )