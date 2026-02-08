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

            # ✅ IMPROVED: Report high efferent coupling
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

            # ✅ IMPROVED: Calculate and report instability
            total_coupling = efferent + afferent

            if total_coupling > 0:
                instability = efferent / total_coupling

                # ✅ Check multiple problematic scenarios

                # Scenario 1: High instability with many dependents (original check)
                if instability > 0.8 and afferent > 5:
                    self._add_violation(
                        severity='medium',
                        category='stability',
                        element=cls.name,
                        description=f"Unstable class with many dependents (Instability={instability:.2f}, Ca={afferent})",
                        suggestion="Make this class more stable or reduce its dependents."
                    )

                # ✅ Scenario 2: High instability with moderate dependents
                elif instability > 0.75 and afferent >= 3:
                    self._add_violation(
                        severity='low',
                        category='stability',
                        element=cls.name,
                        description=f"Moderately unstable class with dependents (Instability={instability:.2f}, Ca={afferent})",
                        suggestion="Consider stabilizing this class to reduce ripple effects."
                    )

                # ✅ Scenario 3: Perfect instability (I=1.0) with any dependents
                elif instability == 1.0 and afferent > 0:
                    self._add_violation(
                        severity='medium',
                        category='stability',
                        element=cls.name,
                        description=f"Maximally unstable class with dependents (Instability=1.0, Ca={afferent})",
                        suggestion="This class has no incoming dependencies but many outgoing. Consider if it should depend on abstractions instead."
                    )

                # ✅ Scenario 4: High total coupling
                elif total_coupling > 15:
                    self._add_violation(
                        severity='medium',
                        category='coupling',
                        element=cls.name,
                        description=f"High total coupling: Ce={efferent}, Ca={afferent}, Total={total_coupling}",
                        suggestion="Class is highly interconnected. Consider breaking it down or introducing interfaces."
                    )

    def _check_cohesion_metrics(self, diagram: Diagram):
        """Check Lack of Cohesion of Methods (LCOM)"""
        for cls in diagram.classes:
            if len(cls.methods) < 2:
                continue  # Need at least 2 methods

            # ✅ IMPROVED: Better heuristic for method-attribute relationships
            method_attribute_usage = {}

            for method in cls.methods:
                used_attributes = set()
                method_name_lower = method.name.lower()

                for attr in cls.attributes:
                    attr_name_lower = attr.name.lower()

                    # Check multiple heuristics:
                    # 1. Attribute name in method name
                    if attr_name_lower in method_name_lower:
                        used_attributes.add(attr.name)
                    # 2. Method name in attribute name
                    elif method_name_lower.replace('get', '').replace('set', '') in attr_name_lower:
                        used_attributes.add(attr.name)
                    # 3. Check for common prefixes (get/set/is)
                    elif method_name_lower.startswith('get') or method_name_lower.startswith('set'):
                        clean_method = method_name_lower.replace('get', '').replace('set', '')
                        if clean_method == attr_name_lower:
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

                # ✅ IMPROVED: Graduated severity
                if lcom > 0.9:
                    self._add_violation(
                        severity='high',
                        category='cohesion',
                        element=cls.name,
                        description=f"Very low cohesion detected (LCOM={lcom:.2f})",
                        suggestion="Methods share almost no attributes. Strong candidate for splitting into multiple classes."
                    )
                elif lcom > 0.8:
                    self._add_violation(

                        severity='medium',
                        category='cohesion',
                        element=cls.name,
                        description=f"Low cohesion detected (LCOM={lcom:.2f})",
                        suggestion="Methods don't share many attributes. Consider splitting into multiple classes."
                    )
                elif lcom > 0.6:
                    self._add_violation(
                        severity='low',
                        category='cohesion',
                        element=cls.name,
                        description=f"Moderate cohesion (LCOM={lcom:.2f})",
                        suggestion="Consider if this class has a single, well-defined responsibility."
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