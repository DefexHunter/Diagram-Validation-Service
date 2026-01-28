from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import Optional
import uuid
from datetime import datetime

from app.core.models import (
    ValidationRequest, ValidationResponse, ValidationSummary,
    ViolationResponse, MetricsResponse, DiagramType, RiskLevel
)
from app.core.validation_engine import ValidationEngine
from app.scoring.defect_scorer import DefectScorer
from app.scoring.fuzzy_risk_classifier import FuzzyRiskClassifier

router = APIRouter(prefix="/api/diagram", tags=["Diagram Validation"])

# Initialize components
validation_engine = ValidationEngine()
defect_scorer = DefectScorer()
fuzzy_classifier = FuzzyRiskClassifier()


@router.post("/validate", response_model=ValidationResponse)
def validate_diagram(request: ValidationRequest):
    """
    Validate a diagram and return comprehensive analysis

    Request body:
    {
        "diagram_content": "Diagram text content (PlantUML or Mermaid)",
        "diagram_name":  "my_diagram.mmd",
        "diagram_type": "class",
        "format": "mermaid"  # or "plantuml"
    }
    """
    try:
        # Map DiagramType enum to string for validation engine
        diagram_type_map = {
            DiagramType.CLASS: 'class',
            DiagramType.SEQUENCE: 'sequence',
            DiagramType.ACTIVITY: 'activity',
            DiagramType.USECASE: 'usecase'
        }

        diagram_type_str = diagram_type_map.get(request.diagram_type, 'class')

        # Get format from request (defaults to plantuml)
        format_str = request.format.value if hasattr(request, 'format') else 'plantuml'

        # Use validation engine with format
        result = validation_engine.validate(
            content=request.diagram_content,
            diagram_type=diagram_type_str,
            format=format_str
        )

        diagram = result['diagram']
        violations = result['violations']

        # Calculate defect score
        score_data = defect_scorer.calculate_score(violations)

        # Calculate metrics based on diagram type
        if diagram_type_str == 'class':
            complexity_data = defect_scorer.calculate_complexity(diagram)
            additional_metrics = defect_scorer.calculate_additional_metrics(diagram, violations)

            metrics = MetricsResponse(
                total_classes=complexity_data['total_classes'],
                total_relationships=complexity_data['total_relationships'],
                total_attributes=complexity_data['total_attributes'],
                total_methods=complexity_data['total_methods'],
                avg_methods_per_class=complexity_data['avg_methods_per_class'],
                complexity_score=complexity_data['complexity_score']
            )

        elif diagram_type_str == 'activity':
            # Activity diagram metrics
            from app.schemas.activity_diagram_schema import NodeType

            total_nodes = len(diagram.nodes)
            total_actions = len([n for n in diagram.nodes if n.node_type == NodeType.ACTION])
            total_decisions = len([n for n in diagram.nodes if n.node_type == NodeType.DECISION])
            total_forks = len([n for n in diagram.nodes if n.node_type == NodeType.FORK])
            total_joins = len([n for n in diagram.nodes if n.node_type == NodeType.JOIN])

            # Cyclomatic complexity:  decisions + 1
            cyclomatic = total_decisions + 1

            # Complexity score for activity diagrams
            complexity_score = (
                    total_actions * 1.0 +
                    total_decisions * 2.0 +
                    total_forks * 1.5 +
                    len(diagram.flows) * 0.5
            )

            metrics = MetricsResponse(
                total_nodes=total_nodes,
                total_actions=total_actions,
                total_decisions=total_decisions,
                total_forks=total_forks,
                total_joins=total_joins,
                cyclomatic_complexity=cyclomatic,
                complexity_score=complexity_score
            )

        elif diagram_type_str == 'usecase':
            total_actors = len(diagram.actors)
            total_usecases = len(diagram.use_cases)
            total_relationships = len(diagram.relationships)

            # Complexity score
            complexity_score = (
                    total_actors * 1.0 +
                    total_usecases * 2.0 +
                    total_relationships * 0.5
            )

            metrics = MetricsResponse(
                total_actors=total_actors,
                total_use_cases=total_usecases,
                total_relationships=total_relationships,
                complexity_score=complexity_score
            )

        else:
            # Default metrics for sequence or other diagrams
            metrics = MetricsResponse(
                complexity_score=len(violations) * 2.0
            )

        # Fuzzy logic risk classification
        risk_assessment = fuzzy_classifier.classify_risk(
            defect_score=score_data['total_score'],
            complexity_score=metrics.complexity_score
        )

        # Ensure risk_level is properly formatted (lowercase)
        risk_level_str = str(risk_assessment['risk_level']).lower()

        # Validate it's a valid risk level
        valid_risk_levels = ['low', 'medium', 'high']
        if risk_level_str not in valid_risk_levels:
            risk_level_str = 'low'  # Default fallback

        # Build response
        validation_response = ValidationResponse(
            validation_id=str(uuid.uuid4()),
            diagram_name=request.diagram_name,
            diagram_type=request.diagram_type,
            timestamp=datetime.utcnow(),
            summary=ValidationSummary(
                total_violations=len(violations),
                high=score_data['severity_counts']['high'],
                medium=score_data['severity_counts']['medium'],
                low=score_data['severity_counts']['low'],
                defect_score=score_data['total_score'],
                risk_level=RiskLevel(risk_level_str),
                risk_score=risk_assessment['risk_score'],
                confidence=risk_assessment['confidence']
            ),
            violations=[
                ViolationResponse(
                    id=v['id'],
                    severity=v['severity'],
                    category=v.get('category', 'general'),
                    element=v['element'],
                    description=v.get('message', v.get('description', '')),
                    suggestion=v.get('suggestion', v.get('recommendation'))
                ) for v in violations
            ],
            metrics=metrics
        )

        return validation_response

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/supported-types")
async def get_supported_types():
    """Get list of supported diagram types"""
    from app.parsers.parser_factory import ParserFactory
    return {
        "supported_types": ParserFactory.supported_types(),
        "description": "List of diagram types that can be validated"
    }