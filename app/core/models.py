from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from enum import Enum
from datetime import datetime


class DiagramType(str, Enum):
    PLANTUML = "plantuml"
    SEQUENCE = "sequence"
    XMI = "xmi"
    DRAWIO = "drawio"


class SeverityLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RiskLevel(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ViolationResponse(BaseModel):
    id: int
    type: str
    severity: SeverityLevel
    element:  Optional[str] = None
    message: str
    recommendation: Optional[str] = None
    line_number: Optional[int] = None


class MetricsResponse(BaseModel):
    total_classes: int
    total_relationships: int
    total_attributes: int
    total_methods: int
    complexity_score: float
    avg_methods_per_class: float
    max_inheritance_depth: int
    orphaned_classes: int


class ValidationSummary(BaseModel):
    total_violations: int
    high:  int
    medium: int
    low: int
    defect_score: int
    risk_level: RiskLevel
    risk_score: float
    confidence: float


class ValidationResponse(BaseModel):
    validation_id: str
    diagram_name: str
    diagram_type: DiagramType
    timestamp: datetime
    summary: ValidationSummary
    violations: List[ViolationResponse]
    metrics: MetricsResponse


class ValidationRequest(BaseModel):
    diagram_content: str
    diagram_name: str
    diagram_type:  DiagramType = DiagramType.PLANTUML