from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum
class DiagramFormat(str, Enum):
    PLANTUML = "plantuml"
    MERMAID = "mermaid"
    XMI = "xmi"

class DiagramType(str, Enum):
    CLASS = "class"
    SEQUENCE = "sequence"
    ACTIVITY = "activity"
    USECASE = "usecase"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ValidationRequest(BaseModel):
    diagram_content: str = Field(..., description="Diagram content")
    diagram_name: str = Field(..., description="Name of the diagram file")
    diagram_type: DiagramType = Field(..., description="Type of diagram")
    format: DiagramFormat = Field(default=DiagramFormat.PLANTUML, description="Diagram format")


class ViolationResponse(BaseModel):
    id: int
    severity: str
    category: str
    element: str
    description: str
    suggestion: Optional[str] = None


class ValidationSummary(BaseModel):
    total_violations: int
    high: int
    medium: int
    low: int
    defect_score: float
    risk_level: RiskLevel
    risk_score: float
    confidence: float


class MetricsResponse(BaseModel):
    total_classes: Optional[int] = 0
    total_relationships: Optional[int] = 0
    total_attributes: Optional[int] = 0
    total_methods: Optional[int] = 0
    avg_methods_per_class: Optional[float] = 0.0
    complexity_score: float

    # Activity diagram specific metrics
    total_nodes: Optional[int] = 0
    total_actions: Optional[int] = 0
    total_decisions: Optional[int] = 0
    total_forks: Optional[int] = 0
    total_joins: Optional[int] = 0
    cyclomatic_complexity: Optional[int] = 0

    # Use case diagram specific metrics
    total_actors: Optional[int] = 0
    total_use_cases: Optional[int] = 0


class ValidationResponse(BaseModel):
    validation_id: str
    diagram_name: str
    diagram_type: DiagramType
    timestamp: datetime
    summary: ValidationSummary
    violations: List[ViolationResponse]
    metrics: MetricsResponse