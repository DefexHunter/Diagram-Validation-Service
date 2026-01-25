from typing import List
from app.parsers.base_parser import AbstractDiagramParser
from app.parsers.class_diagram_parser import ClassDiagramParser
from app.parsers.sequence_diagram_parser import SequenceDiagramParser
from app. parsers.activity_diagram_parser import ActivityDiagramParser
from app.parsers.use_case_diagram_parser import UseCaseDiagramParser


class ParserFactory:
    """Factory to create appropriate parser based on diagram type"""

    _parsers = {
        'class': ClassDiagramParser,
        'sequence': SequenceDiagramParser,
        'activity': ActivityDiagramParser,
        'usecase' : UseCaseDiagramParser,
    }

    @classmethod
    def create_parser(cls, diagram_type: str) -> AbstractDiagramParser:
        parser_class = cls._parsers. get(diagram_type. lower())
        if not parser_class:
            raise ValueError(f"Unsupported diagram type: {diagram_type}")
        return parser_class()

    @classmethod
    def supported_types(cls) -> List[str]:
        return list(cls._parsers.keys())