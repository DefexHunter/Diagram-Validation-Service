from abc import ABC, abstractmethod
from app.schemas.base_schema import BaseDiagram


class AbstractDiagramParser(ABC):
    """Base interface for all diagram parsers"""

    @abstractmethod
    def parse(self, content: str) -> BaseDiagram:
        """Parse diagram content and return typed diagram object"""
        pass

    @abstractmethod
    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if parser supports given diagram type"""
        pass