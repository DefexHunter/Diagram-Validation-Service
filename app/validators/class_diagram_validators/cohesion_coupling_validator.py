from app.validators.base_validator import AbstractValidator
from app.schemas.class_diagram_schema import Diagram, RelationshipType
from typing import List, Dict, Set


class CohesionCouplingValidator(AbstractValidator):
    """Validates cohesion and coupling metrics"""

    def validate(self, diagram: Diagram) -> List[Dict]:
        self.reset()

        self._check_coupling_metrics(diagram)
        self._check_cohesion_metrics(diagram)
        self._check_feature_envy(diagram)

        return self.violations

    def _check_coupling_metrics(self, diagram: Diagram):
        """Check afferent and efferent coupling"""
        for cls in diagram.classes:
            # Efferent coupling (Ce): number of classes this class depends on
            efferent = self._count_efferent_coupling(diagram, cls.name)

            # Afferent coupling (Ca): number of classes that depend on this class
            afferent = self._count_afferent_coupling(diagram, cls.name)

            # High efferent coupling = class depends on too many others
            if efferent > 10:
                self._add_violation(
                    severity='high',
                    category='coupling',
                    element=cls.name,
                    description=f"High efferent coupling: {efferent} dependencies",
                    suggestion="Class depends on too many other classes. Apply Dependency Inversion Principle."
                )
            elif efferent > 7:
                self._add_violation(
                    severity='medium',
                    category='coupling',
                    element=cls.name,
                    description=f"Moderate efferent coupling: {efferent} dependencies",
                    suggestion="Consider reducing dependencies through abstraction."
                )

            # Calculate instability (I = Ce / (Ce + Ca))
            if efferent + afferent > 0:
                instability = efferent / (efferent + afferent)

                # Classes with high instability and many dependents are problematic
                if instability > 0.8 and afferent > 5:
                    self._add_violation(
                        severity='medium',
                        category='stability',
                        element=cls.name,
                        description=f"Unstable class with many dependents (I={instability:.2f}, Ca={afferent})",
                        suggestion="Make this class more stable or reduce its dependents."
                    )

    def _check_cohesion_metrics(self, diagram: Diagram):
        """Check Lack of Cohesion of Methods (LCOM)"""
        for cls in diagram.classes:
            if len(cls.methods) < 2:
                continue  # Need at least 2 methods

            # Simplified LCOM: check if methods share attributes
            method_attribute_usage = {}

            for method in cls.methods:
                # Simple heuristic: check if method name relates to attributes
                used_attributes = set()

                for attr in cls.attributes:
                    # Check if attribute name appears in method name (simple heuristic)
                    if attr.name.lower() in method.name.lower():
                        used_attributes.add(attr.name)

                method_attribute_usage[method.name] = used_attributes

            # Calculate shared attribute pairs
            shared_pairs = 0
            non_shared_pairs = 0

            methods_list = list(method_attribute_usage.keys())
            for i in range(len(methods_list)):
                for j in range(i + 1, len(methods_list)):
                    attrs_i = method_attribute_usage[methods_list[i]]
                    attrs_j = method_attribute_usage[methods_list[j]]

                    if attrs_i & attrs_j:  # Share at least one attribute
                        shared_pairs += 1
                    else:
                        non_shared_pairs += 1

            total_pairs = shared_pairs + non_shared_pairs

            if total_pairs > 0:
                lcom = non_shared_pairs / total_pairs

                if lcom > 0.8:
                    self._add_violation(
                        severity='medium',
                        category='cohesion',
                        element=cls.name,
                        description=f"Low cohesion detected (LCOM={lcom:.2f})",
                        suggestion="Methods don't share attributes. Consider splitting into multiple classes."
                    )

    def _check_feature_envy(self, diagram: Diagram):
        """Check for feature envy anti-pattern"""
        for cls in diagram.classes:
            # Count dependencies on other classes
            dependency_count = {}

            for rel in diagram.relationships:
                if rel.source == cls.name and rel.type in [RelationshipType.ASSOCIATION, RelationshipType.DEPENDENCY]:
                    dependency_count[rel.target] = dependency_count.get(rel.target, 0) + 1

            # If a class has many dependencies on a single other class, it might have feature envy
            for target, count in dependency_count.items():
                if count >= 3:
                    self._add_violation(
                        severity='low',
                        category='design',
                        element=cls.name,
                        description=f"Possible feature envy: {count} dependencies on '{target}'",
                        suggestion=f"Consider moving functionality closer to '{target}' or use delegation pattern."
                    )

    def _count_efferent_coupling(self, diagram: Diagram, class_name: str) -> int:
        """Count outgoing dependencies"""
        return len([r for r in diagram.relationships
                    if r.source == class_name and
                    r.type in [RelationshipType.ASSOCIATION, RelationshipType.DEPENDENCY,
                               RelationshipType.COMPOSITION, RelationshipType.AGGREGATION]])

    def _count_afferent_coupling(self, diagram: Diagram, class_name: str) -> int:
        """Count incoming dependencies"""
        return len([r for r in diagram.relationships
                    if r.target == class_name and
                    r.type in [RelationshipType.ASSOCIATION, RelationshipType.DEPENDENCY,
                               RelationshipType.COMPOSITION, RelationshipType.AGGREGATION]])