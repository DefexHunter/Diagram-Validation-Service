from typing import List, Dict, Tuple
from app.schemas.class_diagram_schema import Diagram


class DefectScorer:
    """Calculate numerical defect scores from violations"""

    # Severity weights
    SEVERITY_WEIGHTS = {
        'high': 3,
        'medium': 2,
        'low': 1
    }

    def __init__(self):
        pass

    def calculate_score(self, violations: List[Dict]) -> Dict:
        """
        Calculate total defect score and severity breakdown

        Returns:
            {
                'total_score': int,
                'severity_counts': {'high': int, 'medium':  int, 'low': int},
                'violation_types': {'type_name': count}
            }
        """
        total_score = 0
        severity_counts = {'high': 0, 'medium': 0, 'low': 0}
        violation_types = {}

        for violation in violations:
            severity = violation.get('severity', 'low')
            # ✅ FIXED: Handle both 'type' (old format) and 'category' (new format)
            v_type = violation.get('category') or violation.get('type', 'unknown')

            # Add to score
            total_score += self.SEVERITY_WEIGHTS.get(severity, 1)

            # Count by severity
            if severity in severity_counts:
                severity_counts[severity] += 1

            # Count by type
            violation_types[v_type] = violation_types.get(v_type, 0) + 1

        return {
            'total_score': total_score,
            'severity_counts': severity_counts,
            'violation_types': violation_types
        }

    def calculate_complexity(self, diagram: Diagram) -> Dict:
        """
        Calculate diagram complexity metrics

        Returns:
            {
                'total_classes': int,
                'total_relationships': int,
                'total_attributes': int,
                'total_methods': int,
                'avg_methods_per_class': float,
                'complexity_score': float
            }
        """
        total_classes = len(diagram.classes)
        total_relationships = len(diagram.relationships)
        total_attributes = sum(len(cls.attributes) for cls in diagram.classes)
        total_methods = sum(len(cls.methods) for cls in diagram.classes)

        avg_methods_per_class = (
            total_methods / total_classes if total_classes > 0 else 0
        )

        # Complexity score formula:
        # Base:  number of classes
        # + 0.5 per relationship
        # + 0.1 per method
        # + 0.05 per attribute
        complexity_score = (
                total_classes +
                (total_relationships * 0.5) +
                (total_methods * 0.1) +
                (total_attributes * 0.05)
        )

        return {
            'total_classes': total_classes,
            'total_relationships': total_relationships,
            'total_attributes': total_attributes,
            'total_methods': total_methods,
            'avg_methods_per_class': round(avg_methods_per_class, 2),
            'complexity_score': round(complexity_score, 2)
        }

    def calculate_additional_metrics(self, diagram: Diagram, violations: List[Dict]) -> Dict:
        """
        Calculate additional quality metrics

        Returns:
            {
                'max_inheritance_depth': int,
                'orphaned_classes': int,
                'god_classes': int,
                'circular_dependencies': int
            }
        """
        # ✅ FIXED: Handle both 'type' and 'category' fields
        orphaned = len([v for v in violations
                        if v.get('category') == 'completeness' and 'no relationships' in v.get('description', '')])

        god_classes = len([v for v in violations
                           if 'god class' in v.get('description', '').lower()])

        circular_deps = len([v for v in violations
                             if v.get('category') == 'structure' and 'circular' in v.get('description', '').lower()])

        # Calculate max inheritance depth
        from app.schemas.class_diagram_schema import RelationshipType
        import networkx as nx

        inheritance_graph = nx.DiGraph()
        for rel in diagram.relationships:
            if rel.type == RelationshipType.INHERITANCE:
                inheritance_graph.add_edge(rel.source, rel.target)

        max_depth = 0
        if len(inheritance_graph.nodes()) > 0:
            roots = [node for node in inheritance_graph.nodes()
                     if inheritance_graph.in_degree(node) == 0]

            for root in roots:
                try:
                    depths = nx.single_source_shortest_path_length(inheritance_graph, root)
                    depth = max(depths.values()) if depths else 0
                    max_depth = max(max_depth, depth)
                except:
                    pass

        return {
            'max_inheritance_depth': max_depth,
            'orphaned_classes': orphaned,
            'god_classes': god_classes,
            'circular_dependencies': circular_deps
        }