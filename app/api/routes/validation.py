from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import Optional
import uuid
from datetime import datetime

from app.core.models import (
    ValidationRequest, ValidationResponse, ValidationSummary,
    ViolationResponse, MetricsResponse, DiagramType, RiskLevel
)
# REMOVE:  from app.parsers.class_diagram_parser import PlantUMLParser
# REMOVE: from app.validators.validator_engine import ValidatorEngine
from app.core.validation_engine import ValidationEngine  # ADD NEW ENGINE
from app.scoring.defect_scorer import DefectScorer
from app.scoring.fuzzy_risk_classifier import FuzzyRiskClassifier

router = APIRouter(prefix="/api/diagram", tags=["Diagram Validation"])

# Initialize components
validation_engine = ValidationEngine()  # NEW ENGINE
defect_scorer = DefectScorer()
fuzzy_classifier = FuzzyRiskClassifier()


@router.post("/validate", response_model=ValidationResponse)
async def validate_diagram(request: ValidationRequest):
    """
    Validate a diagram and return comprehensive analysis

    Request body:
    {
        "diagram_content": "PlantUML text content",
        "diagram_name": "my_diagram.puml",
        "diagram_type": "plantuml"
    }
    """
    try:
        # Map DiagramType enum to string for validation engine
        diagram_type_map = {
            DiagramType.PLANTUML: 'class',  # PlantUML maps to class diagrams
            DiagramType.SEQUENCE: 'sequence'
            # Future: Add other mappings
        }

        diagram_type_str = diagram_type_map.get(request.diagram_type, 'class')

        # Use NEW validation engine
        result = validation_engine.validate(
            content=request.diagram_content,
            diagram_type=diagram_type_str
        )

        diagram = result['diagram']
        violations = result['violations']

        # Step 3: Calculate defect score
        score_data = defect_scorer.calculate_score(violations)

        # For class diagrams, calculate complexity
        if diagram_type_str == 'class':
            complexity_data = defect_scorer.calculate_complexity(diagram)
            additional_metrics = defect_scorer.calculate_additional_metrics(diagram, violations)
        else:
            # Default metrics for non-class diagrams
            complexity_data = {
                'total_classes': 0,
                'total_relationships': 0,
                'total_attributes': 0,
                'total_methods': 0,
                'avg_methods_per_class': 0.0,
                'complexity_score': 0.0
            }
            additional_metrics = {
                'max_inheritance_depth': 0,
                'orphaned_classes': 0
            }

        # Step 4: Fuzzy logic risk classification
        risk_assessment = fuzzy_classifier.classify_risk(
            defect_score=score_data['total_score'],
            complexity_score=complexity_data['complexity_score']
        )

        # Step 5: Build response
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
                risk_level=RiskLevel(risk_assessment['risk_level']),
                risk_score=risk_assessment['risk_score'],
                confidence=risk_assessment['confidence']
            ),
            violations=[
                ViolationResponse(**v) for v in violations
            ],
            metrics=MetricsResponse(
                total_classes=complexity_data['total_classes'],
                total_relationships=complexity_data['total_relationships'],
                total_attributes=complexity_data['total_attributes'],
                total_methods=complexity_data['total_methods'],
                complexity_score=complexity_data['complexity_score'],
                avg_methods_per_class=complexity_data['avg_methods_per_class'],
                max_inheritance_depth=additional_metrics['max_inheritance_depth'],
                orphaned_classes=additional_metrics['orphaned_classes']
            )
        )

        return validation_response

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Parsing error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.post("/validate/file")
async def validate_diagram_file(file: UploadFile = File(...)):
    """
    Upload a . puml file for validation
    """
    try:
        # Read file content
        content = await file.read()
        diagram_content = content.decode('utf-8')

        # Create request
        request = ValidationRequest(
            diagram_content=diagram_content,
            diagram_name=file.filename,
            diagram_type=DiagramType.PLANTUML
        )

        # Reuse validation logic
        return await validate_diagram(request)

    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be valid UTF-8 text")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File processing error: {str(e)}")


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "diagram-validation"}