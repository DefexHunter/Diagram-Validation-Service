from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Any
from enum import Enum


class DiagramType(Enum):
    CLASS = "class"
    SEQUENCE = "sequence"
    ACTIVITY = "activity"
    STATE = "state"
    USECASE = "usecase"


@dataclass
class BaseDiagram(ABC):
    """Base class for all diagram types"""
    name: str
    diagram_type: DiagramType

    @abstractmethod
    def get_elements(self) -> List[Any]:
        """Return all diagram elements for validation"""
        pass

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Serialize diagram to dictionary"""
        pass