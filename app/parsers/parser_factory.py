from typing import List, Tuple
from app.parsers.base_parser import AbstractDiagramParser
from app.parsers.puml.class_diagram_parser import ClassDiagramParser
from app.parsers.puml.sequence_diagram_parser import SequenceDiagramParser
from app.parsers.puml.activity_diagram_parser import ActivityDiagramParser
from app.parsers.puml.use_case_diagram_parser import UseCaseDiagramParser
from app.parsers.mermaid.class_diagram_parser import MermaidClassDiagramParser
from app.parsers.mermaid.sequence_diagram_parser import MermaidSequenceDiagramParser
from app.parsers.mermaid.activity_diagram_parser import MermaidActivityDiagramParser
from app.parsers.mermaid.use_case_diagram_parser import MermaidUseCaseDiagramParser
from app.parsers.xmi.class_diagram_parser import XMIClassDiagramParser
from app.parsers.xmi.sequence_diagram_parser import XMISequenceDiagramParser
from app.parsers.xmi.activity_diagram_parser import XMIActivityDiagramParser
from app.parsers.xmi.use_case_diagram_parser import XMIUseCaseDiagramParser

class ParserFactory:
    """Factory to create appropriate parser based on diagram type AND format"""

    # Format: (diagram_type, format) -> ParserClass
    _parsers = {
        # PlantUML parsers
        ('class', 'plantuml'): ClassDiagramParser,
        ('sequence', 'plantuml'): SequenceDiagramParser,
        ('activity', 'plantuml'): ActivityDiagramParser,
        ('usecase', 'plantuml'): UseCaseDiagramParser,

        # Mermaid parsers
        ('class', 'mermaid'): MermaidClassDiagramParser,
        ('sequence', 'mermaid'): MermaidSequenceDiagramParser,
        ('activity', 'mermaid'): MermaidActivityDiagramParser,
        ('usecase', 'mermaid'): MermaidUseCaseDiagramParser,

        # XMI parsers
        ('class', 'xmi'): XMIClassDiagramParser,
        ('sequence', 'xmi'): XMISequenceDiagramParser,
        ('activity', 'xmi'): XMIActivityDiagramParser,
        ('usecase', 'xmi'): XMIUseCaseDiagramParser,
    }

    @classmethod
    def create_parser(cls, diagram_type: str, format: str = 'plantuml') -> AbstractDiagramParser:
        """Create parser for given diagram type and format"""
        key = (diagram_type.lower(), format.lower())
        parser_class = cls._parsers.get(key)

        if not parser_class:
            raise ValueError(
                f"Unsupported combination: diagram_type={diagram_type}, format={format}. "
                f"Supported: {cls.supported_combinations()}"
            )

        return parser_class()

    @classmethod
    def supported_types(cls) -> List[str]:
        """Return list of supported diagram types (legacy method)"""
        return list(set(diagram_type for diagram_type, _ in cls._parsers.keys()))

    @classmethod
    def supported_formats(cls) -> List[str]:
        """Return list of supported formats"""
        return list(set(format for _, format in cls._parsers.keys()))

    @classmethod
    def supported_combinations(cls) -> List[Tuple[str, str]]:
        """Return list of supported (diagram_type, format) combinations"""
        return list(cls._parsers.keys())