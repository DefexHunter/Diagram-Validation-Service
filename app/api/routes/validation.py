from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
from typing import Optional
import uuid
from datetime import datetime

from app.core.models import (
    ValidationRequest, ValidationResponse, ValidationSummary,
    ViolationResponse, MetricsResponse, DiagramType, RiskLevel
)
from app.parsers.class_diagram_parser import PlantUMLParser
from app.validators.validator_engine import ValidatorEngine
from app.scoring.defect_scorer import DefectScorer
from app.scoring.fuzzy_risk_classifier import FuzzyRiskClassifier

router = APIRouter(prefix="/api/diagram", tags=["Diagram Validation"])

# Initialize components
plantuml_parser = PlantUMLParser()
validator_engine = ValidatorEngine()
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
        # Step 1: Parse diagram
        if request.diagram_type == DiagramType.PLANTUML:
            diagram = plantuml_parser.parse(request.diagram_content)
            print(f"DEBUG: Parsed {len(diagram.classes)} classes:")
            for cls in diagram.classes:
                print(f"  - {cls.name}:  {len(cls.attributes)} attrs, {len(cls.methods)} methods")
            print(f"DEBUG: Parsed {len(diagram.relationships)} relationships:")
            for rel in diagram.relationships:
                print(f"  - {rel.source} -> {rel.target} ({rel.type})")
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Diagram type '{request.diagram_type}' not yet supported"
            )

        # Step 2: Run validators
        validator_engine.reset()
        violations = validator_engine.validate_all(diagram)

        # Step 3: Calculate defect score
        score_data = defect_scorer.calculate_score(violations)
        complexity_data = defect_scorer.calculate_complexity(diagram)
        additional_metrics = defect_scorer.calculate_additional_metrics(diagram, violations)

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