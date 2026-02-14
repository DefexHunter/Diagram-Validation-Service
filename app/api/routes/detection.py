"""API routes for format and diagram type detection"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List

from app.core.models import DiagramFormat, DiagramType
from app.services.format_detector import FormatDetector
from app.services.diagram_type_detector import DiagramTypeDetector
from app.parsers.parser_factory import ParserFactory

router = APIRouter(prefix="/api/diagram", tags=["Format & Type Detection"])


# Request/Response Models
class DetectFormatRequest(BaseModel):
    content: str = Field(..., description="Raw diagram content")


class DetectFormatResponse(BaseModel):
    detected_format: Optional[str] = Field(None, description="Detected format: plantuml, mermaid, or xmi")
    confidence: str = Field(..., description="Detection confidence: high, medium, low")
    all_possible_formats: List[str] = Field(default_factory=list, description="All formats that might match")


class DetectTypeRequest(BaseModel):
    content: str = Field(..., description="Raw diagram content")
    format: Optional[str] = Field(None, description="Optional format hint to improve detection")


class DetectTypeResponse(BaseModel):
    detected_type: Optional[str] = Field(None, description="Detected type: class, sequence, activity, or usecase")
    format: Optional[str] = Field(None, description="Detected or provided format")
    confidence: str = Field(..., description="Detection confidence: high, medium, low")


class ValidateFormatRequest(BaseModel):
    content: str = Field(..., description="Raw diagram content")
    format: str = Field(..., description="Format to validate against: plantuml, mermaid, or xmi")


class ValidateFormatResponse(BaseModel):
    is_valid: bool = Field(..., description="Whether the content is valid for the specified format")
    format: str = Field(..., description="The format that was validated")
    error_message: Optional[str] = Field(None, description="Error message if validation failed")


class SupportedFormatsResponse(BaseModel):
    formats: List[str] = Field(..., description="List of supported diagram formats")
    types: List[str] = Field(..., description="List of supported diagram types")
    combinations: List[dict] = Field(..., description="Valid format-type combinations")


# Endpoints
@router.post("/detect-format", response_model=DetectFormatResponse)
def detect_format(request: DetectFormatRequest):
    """
    Detect the diagram format from content

    Automatically identifies if the content is PlantUML, Mermaid, or XMI format.
    """
    detector = FormatDetector()
    detected = detector.detect_format(request.content)

    # Determine confidence
    confidence = "low"
    possible_formats = []

    if detected:
        possible_formats.append(detected)
        confidence = "high"
    else:
        # Check which formats might be valid
        for fmt in [DiagramFormat.PLANTUML.value, DiagramFormat.MERMAID.value, DiagramFormat.XMI.value]:
            is_valid, _ = detector.validate_format_syntax(request.content, fmt)
            if is_valid:
                possible_formats.append(fmt)

        if len(possible_formats) == 1:
            detected = possible_formats[0]
            confidence = "medium"
        elif len(possible_formats) > 1:
            confidence = "low"

    return DetectFormatResponse(
        detected_format=detected,
        confidence=confidence,
        all_possible_formats=possible_formats
    )


@router.post("/detect-type", response_model=DetectTypeResponse)
def detect_type(request: DetectTypeRequest):
    """
    Detect the diagram type from content

    Automatically identifies if the diagram is a class, sequence, activity, or use case diagram.
    Optionally accepts a format hint to improve detection accuracy.
    """
    detector = DiagramTypeDetector()
    format_detector = FormatDetector()

    # Detect format if not provided
    format_type = request.format
    if not format_type:
        format_type = format_detector.detect_format(request.content)

    # Detect diagram type
    detected_type = detector.detect_type(request.content, format_type)

    # Determine confidence
    confidence = "medium"
    if detected_type and format_type:
        confidence = "high"
    elif not detected_type:
        confidence = "low"

    return DetectTypeResponse(
        detected_type=detected_type,
        format=format_type,
        confidence=confidence
    )


@router.post("/validate-format", response_model=ValidateFormatResponse)
def validate_format(request: ValidateFormatRequest):
    """
    Validate that diagram content has valid syntax for the specified format

    Checks if the content is syntactically valid for PlantUML, Mermaid, or XMI.
    """
    detector = FormatDetector()

    # Validate format value
    valid_formats = [DiagramFormat.PLANTUML.value, DiagramFormat.MERMAID.value, DiagramFormat.XMI.value]
    if request.format.lower() not in valid_formats:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid format. Must be one of: {', '.join(valid_formats)}"
        )

    is_valid, error_message = detector.validate_format_syntax(request.content, request.format.lower())

    return ValidateFormatResponse(
        is_valid=is_valid,
        format=request.format.lower(),
        error_message=error_message
    )


@router.get("/supported", response_model=SupportedFormatsResponse)
def get_supported_formats_and_types():
    """
    Get list of supported diagram formats, types, and their valid combinations

    Returns all formats and diagram types supported by the validation service.
    """
    formats = ParserFactory.supported_formats()
    types = ParserFactory.supported_types()
    combinations = [
        {"diagram_type": dt, "format": fmt}
        for dt, fmt in ParserFactory.supported_combinations()
    ]

    return SupportedFormatsResponse(
        formats=formats,
        types=types,
        combinations=combinations
    )


@router.post("/auto-detect", response_model=dict)
def auto_detect_all(request: DetectFormatRequest):
    """
    Automatically detect both format and diagram type from content

    Convenience endpoint that detects both format and type in a single call.
    """
    format_detector = FormatDetector()
    type_detector = DiagramTypeDetector()

    # Detect format
    detected_format = format_detector.detect_format(request.content)

    # Detect type
    detected_type = type_detector.detect_type(request.content, detected_format)

    # Validate if both detected
    can_validate = False
    if detected_format and detected_type:
        try:
            parser = ParserFactory.create_parser(detected_type, detected_format)
            can_validate = True
        except ValueError:
            can_validate = False

    return {
        "detected_format": detected_format,
        "detected_type": detected_type,
        "can_validate": can_validate,
        "ready_for_validation": detected_format is not None and detected_type is not None,
        "suggestion": "Use /api/diagram/validate endpoint with these parameters" if can_validate else "Manual format/type specification may be required"
    }