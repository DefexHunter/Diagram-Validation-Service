"""Simple validation endpoint - auto-detect OR manual specification"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

from app.core.models import ValidationResponse, ValidationSummary, ViolationResponse, MetricsResponse, RiskLevel, DiagramFormat, DiagramType
from app.services.format_detector import FormatDetector
from app.services.diagram_type_detector import DiagramTypeDetector
from app.core.validation_engine import ValidationEngine
from app.scoring.defect_scorer import DefectScorer
from app.scoring.fuzzy_risk_classifier import FuzzyRiskClassifier

router = APIRouter(prefix="/api/diagram", tags=["Simple Validation"])


class SimpleValidationRequest(BaseModel):
    diagram_content: str = Field(..., description="Raw diagram content in any supported format")
    diagram_name: Optional[str] = Field("diagram", description="Optional name for the diagram")
    format: Optional[str] = Field(None, description="Manual format override: 'plantuml', 'mermaid', or 'xmi'. Leave empty for auto-detection.")
    diagram_type: Optional[str] = Field(None, description="Manual type override: 'class', 'sequence', 'activity', or 'usecase'. Leave empty for auto-detection.")


class SimpleValidationResponse(BaseModel):
    detected_format: Optional[str] = None
    detected_type: Optional[str] = None
    detection_method: str = Field(..., description="'auto' or 'manual'")
    detection_successful: bool

    validation_id: Optional[str] = None
    diagram_name: Optional[str] = None
    timestamp: Optional[datetime] = None
    summary: Optional[ValidationSummary] = None
    violations: Optional[List[ViolationResponse]] = None
    metrics: Optional[MetricsResponse] = None

    error: Optional[str] = None
    suggestion: Optional[str] = None


# Initialize components
validation_engine = ValidationEngine()
defect_scorer = DefectScorer()
fuzzy_classifier = FuzzyRiskClassifier()


@router.post("/validate-auto", response_model=SimpleValidationResponse)
def validate_diagram_auto(request: SimpleValidationRequest):
    """
    **FLEXIBLE VALIDATION**: Auto-detect OR manually specify format and type.

    **Mode 1 - Auto Detection (Easiest)**:
    ```json
    {
        "diagram_content": "@startuml\\nclass User\\n@enduml"
    }
    ```

    **Mode 2 - Manual Format Only**:
    ```json
    {
        "diagram_content": "...",
        "format": "plantuml"
    }
    ```

    **Mode 3 - Manual Format AND Type (Most Accurate)**:
    ```json
    {
        "diagram_content": "...",
        "format": "mermaid",
        "diagram_type": "class"
    }
    ```
    """

    detected_format = None
    detected_type = None
    detection_method = "manual" if (request.format or request.diagram_type) else "auto"

    try:
        # Step 1: Determine format (manual or auto)
        if request.format:
            detected_format = request.format.lower()
            valid_formats = [DiagramFormat.PLANTUML.value, DiagramFormat.MERMAID.value, DiagramFormat.XMI.value]
            if detected_format not in valid_formats:
                return SimpleValidationResponse(
                    detected_format=detected_format,
                    detected_type=None,
                    detection_method="manual",
                    detection_successful=False,
                    error=f"Invalid format '{detected_format}'. Must be one of: {', '.join(valid_formats)}",
                    suggestion="Use 'plantuml', 'mermaid', or 'xmi'"
                )
        else:
            format_detector = FormatDetector()
            detected_format = format_detector.detect_format(request.diagram_content)

            if not detected_format:
                return SimpleValidationResponse(
                    detected_format=None,
                    detected_type=None,
                    detection_method="auto",
                    detection_successful=False,
                    error="Could not auto-detect diagram format.",
                    suggestion="Please specify 'format' manually: 'plantuml', 'mermaid', or 'xmi'"
                )

        # Step 2: Determine diagram type (manual or auto)
        if request.diagram_type:
            detected_type = request.diagram_type.lower()
            valid_types = [DiagramType.CLASS.value, DiagramType.SEQUENCE.value, DiagramType.ACTIVITY.value, DiagramType.USECASE.value]
            if detected_type not in valid_types:
                return SimpleValidationResponse(
                    detected_format=detected_format,
                    detected_type=detected_type,
                    detection_method="manual",
                    detection_successful=False,
                    error=f"Invalid diagram type '{detected_type}'. Must be one of: {', '.join(valid_types)}",
                    suggestion="Use 'class', 'sequence', 'activity', or 'usecase'"
                )
        else:
            type_detector = DiagramTypeDetector()
            detected_type = type_detector.detect_type(request.diagram_content, detected_format)

            if not detected_type:
                return SimpleValidationResponse(
                    detected_format=detected_format,
                    detected_type=None,
                    detection_method="auto" if not request.format else "partial",
                    detection_successful=False,
                    error=f"Could not auto-detect diagram type. Format is '{detected_format}' but type is unclear.",
                    suggestion="Please specify 'diagram_type' manually: 'class', 'sequence', 'activity', or 'usecase'"
                )

        # Step 3: Validate the diagram
        result = validation_engine.validate(
            content=request.diagram_content,
            diagram_type=detected_type,
            format=detected_format
        )

        diagram = result['diagram']
        violations = result['violations']

        # Step 4: Calculate scores and metrics
        score_data = defect_scorer.calculate_score(violations)

        # Calculate metrics based on diagram type
        metrics = None
        if detected_type == 'class':
            complexity_data = defect_scorer.calculate_complexity(diagram)
            metrics = MetricsResponse(
                total_classes=complexity_data['total_classes'],
                total_relationships=complexity_data['total_relationships'],
                total_attributes=complexity_data['total_attributes'],
                total_methods=complexity_data['total_methods'],
                avg_methods_per_class=complexity_data['avg_methods_per_class'],
                complexity_score=complexity_data['complexity_score']
            )

        elif detected_type == 'activity':
            from app.schemas.activity_diagram_schema import NodeType

            total_nodes = len(diagram.nodes)
            total_actions = len([n for n in diagram.nodes if n.node_type == NodeType.ACTION])
            total_decisions = len([n for n in diagram.nodes if n.node_type == NodeType.DECISION])
            total_forks = len([n for n in diagram.nodes if n.node_type == NodeType.FORK])
            total_joins = len([n for n in diagram.nodes if n.node_type == NodeType.JOIN])
            cyclomatic = total_decisions + 1

            complexity_score = (
                total_actions * 1.0 +
                total_decisions * 2.0 +
                total_forks * 1.5 +
                total_joins * 1.5
            )

            metrics = MetricsResponse(
                complexity_score=complexity_score,
                total_nodes=total_nodes,
                total_actions=total_actions,
                total_decisions=total_decisions,
                total_forks=total_forks,
                total_joins=total_joins,
                cyclomatic_complexity=cyclomatic
            )

        elif detected_type == 'sequence':
            total_participants = len(diagram.participants) if hasattr(diagram, 'participants') else 0
            total_messages = len(diagram.messages) if hasattr(diagram, 'messages') else 0
            complexity_score = total_participants * 1.0 + total_messages * 0.5
            metrics = MetricsResponse(complexity_score=complexity_score)

        elif detected_type == 'usecase':
            total_actors = len(diagram.actors) if hasattr(diagram, 'actors') else 0
            total_use_cases = len(diagram.use_cases) if hasattr(diagram, 'use_cases') else 0
            complexity_score = total_actors * 1.0 + total_use_cases * 1.5
            metrics = MetricsResponse(
                complexity_score=complexity_score,
                total_actors=total_actors,
                total_use_cases=total_use_cases
            )

        # Default metrics if none calculated
        if metrics is None:
            metrics = MetricsResponse(complexity_score=0.0)

        # Step 5: Calculate risk assessment using fuzzy logic
        # ✅ CORRECT: Use 'complexity_score' parameter name
        risk_result = fuzzy_classifier.classify_risk(
            defect_score=score_data['total_score'],
            complexity_score=metrics.complexity_score
        )

        # Map risk level string to enum (handle uppercase from classifier)
        risk_level_str = str(risk_result['risk_level']).lower()
        risk_level_map = {
            'low': RiskLevel.LOW,
            'medium': RiskLevel.MEDIUM,
            'high': RiskLevel.HIGH
        }
        risk_level = risk_level_map.get(risk_level_str, RiskLevel.MEDIUM)

        # Step 6: Build summary
        summary = ValidationSummary(
            total_violations=len(violations),
            high=score_data['severity_counts']['high'],
            medium=score_data['severity_counts']['medium'],
            low=score_data['severity_counts']['low'],
            defect_score=float(score_data['total_score']),
            risk_level=risk_level,
            risk_score=risk_result['risk_score'],
            confidence=risk_result['confidence']
        )

        # Step 7: Convert violations to response model
        # ✅ FIXED: Proper field mapping to match ViolationResponse model
        violation_responses = [
            ViolationResponse(
                id=v['id'],
                severity=v['severity'],
                category=v.get('category', 'general'),  # Use 'category' or default
                element=v['element'],
                description=v.get('message', v.get('description', '')),  # Try 'message' then 'description'
                suggestion=v.get('suggestion', v.get('recommendation'))  # Try 'suggestion' then 'recommendation'
            ) for v in violations
        ]

        # Return complete response
        return SimpleValidationResponse(
            detected_format=detected_format,
            detected_type=detected_type,
            detection_method=detection_method,
            detection_successful=True,
            validation_id=str(uuid.uuid4()),
            diagram_name=request.diagram_name,
            timestamp=datetime.now(),
            summary=summary,
            violations=violation_responses,
            metrics=metrics,
            error=None,
            suggestion=None
        )

    except ValueError as e:
        return SimpleValidationResponse(
            detected_format=detected_format,
            detected_type=detected_type,
            detection_method=detection_method,
            detection_successful=False,
            error=f"Validation error: {str(e)}",
            suggestion="Check that your diagram syntax is correct for the specified format and type"
        )

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"Validation error: {error_detail}")

        return SimpleValidationResponse(
            detected_format=detected_format,
            detected_type=detected_type,
            detection_method=detection_method,
            detection_successful=False,
            error=f"Unexpected error during validation: {str(e)}",
            suggestion="Please check your diagram content or contact support"
        )