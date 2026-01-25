from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum
from app.schemas.base_schema import BaseDiagram, DiagramType


class ActorType(Enum):
    """Type of actor in use case diagram"""
    HUMAN = "human"          # Regular stick figure actor
    SYSTEM = "system"        # External system (rectangle with <<system>>)


class RelationType(Enum):
    """Types of relationships in use case diagrams"""
    ASSOCIATION = "association"      # Actor to use case
    INCLUDE = "include"              # <<include>> - mandatory inclusion
    EXTEND = "extend"                # <<extend>> - conditional extension
    GENERALIZATION = "generalization"  # Inheritance (actor->actor or usecase->usecase)


@dataclass
class Actor:
    """Represents an actor in the use case diagram"""
    name: str
    actor_type: ActorType = ActorType.HUMAN
    description: Optional[str] = None
    stereotype: Optional[str] = None


@dataclass
class UseCase:
    """Represents a use case in the diagram"""
    name: str
    description: Optional[str] = None
    extension_points: List[str] = field(default_factory=list)


@dataclass
class UseCaseRelationship:
    """Relationship between actors/use cases"""
    source: str  # Actor or UseCase name
    target: str  # Actor or UseCase name
    relation_type: RelationType
    label: Optional[str] = None
    condition: Optional[str] = None  # For <<extend>> relationships


@dataclass
class SystemBoundary:
    """System boundary box containing use cases"""
    name: str
    use_cases: List[str] = field(default_factory=list)  # List of use case names


@dataclass
class UseCaseDiagram(BaseDiagram):
    """Complete use case diagram structure"""
    actors: List[Actor] = field(default_factory=list)
    use_cases: List[UseCase] = field(default_factory=list)
    relationships: List[UseCaseRelationship] = field(default_factory=list)
    system_boundaries: List[SystemBoundary] = field(default_factory=list)
    diagram_type: DiagramType = field(default=DiagramType.USECASE, init=False)

    def get_elements(self) -> List[Any]:
        """Return all diagram elements for validation"""
        return self.actors + self.use_cases + self.relationships

    def get_actor_by_name(self, name: str) -> Optional[Actor]:
        """Find actor by name"""
        return next((a for a in self.actors if a.name == name), None)

    def get_usecase_by_name(self, name: str) -> Optional[UseCase]:
        """Find use case by name"""
        return next((uc for uc in self.use_cases if uc.name == name), None)

    def get_relationships_for_usecase(self, usecase_name: str) -> List[UseCaseRelationship]:
        """Get all relationships involving a use case"""
        return [r for r in self.relationships
                if r.source == usecase_name or r.target == usecase_name]

    def to_dict(self) -> Dict[str, Any]:
        """Serialize diagram to dictionary"""
        return {
            'name': self.name,
            'diagram_type': self.diagram_type.value,
            'actors': [
                {
                    'name': a.name,
                    'type': a.actor_type.value,
                    'description': a.description,
                    'stereotype': a.stereotype
                } for a in self.actors
            ],
            'use_cases': [
                {
                    'name': uc.name,
                    'description': uc.description,
                    'extension_points': uc.extension_points
                } for uc in self.use_cases
            ],
            'relationships': [
                {
                    'source': r.source,
                    'target': r.target,
                    'type': r.relation_type.value,
                    'label': r.label,
                    'condition': r.condition
                } for r in self.relationships
            ],
            'system_boundaries': [
                {
                    'name': sb.name,
                    'use_cases': sb.use_cases
                } for sb in self.system_boundaries
            ]
        }