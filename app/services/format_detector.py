"""Service to detect diagram format from content"""
import re
import xml.etree.ElementTree as ET
from typing import Optional
from app.core.models import DiagramFormat


class FormatDetector:
    """Detect diagram format (PlantUML, Mermaid, XMI) from content"""

    @staticmethod
    def detect_format(content: str) -> Optional[str]:
        """
        Detect the format of diagram content

        Returns:
            'plantuml', 'mermaid', 'xmi', or None if unknown
        """
        content_stripped = content.strip()

        # Check for XMI (XML-based)
        if FormatDetector._is_xmi(content_stripped):
            return DiagramFormat.XMI.value

        # Check for PlantUML
        if FormatDetector._is_plantuml(content_stripped):
            return DiagramFormat.PLANTUML.value

        # Check for Mermaid
        if FormatDetector._is_mermaid(content_stripped):
            return DiagramFormat.MERMAID.value

        return None

    @staticmethod
    def _is_xmi(content: str) -> bool:
        """Check if content is XMI format"""
        try:
            # XMI is XML-based
            if not content.startswith('<?xml') and not content.startswith('<xmi:') and not content.startswith('<uml:'):
                return False

            root = ET.fromstring(content)
            # Check for XMI or UML namespace
            namespaces = ['xmi', 'uml', 'XMI', 'UML']
            for ns in namespaces:
                if ns in root.tag or any(ns in key for key in root.attrib.keys()):
                    return True
            return False
        except ET.ParseError:
            return False

    @staticmethod
    def _is_plantuml(content: str) -> bool:
        """Check if content is PlantUML format"""
        # PlantUML starts with @startuml or @startXXX and ends with @enduml or @endXXX
        plantuml_patterns = [
            r'@startuml',
            r'@startclass',
            r'@startsequence',
            r'@startactivity',
            r'@startusecase'
        ]

        content_lower = content.lower()
        return any(pattern in content_lower for pattern in plantuml_patterns)

    @staticmethod
    def _is_mermaid(content: str) -> bool:
        """Check if content is Mermaid format"""
        # Mermaid diagram type declarations
        mermaid_patterns = [
            r'^\s*classDiagram',
            r'^\s*sequenceDiagram',
            r'^\s*stateDiagram',
            r'^\s*flowchart',
            r'^\s*graph\s+(TD|TB|BT|RL|LR)',
        ]

        for pattern in mermaid_patterns:
            if re.search(pattern, content, re.MULTILINE | re.IGNORECASE):
                return True
        return False

    @staticmethod
    def validate_format_syntax(content: str, format_type: str) -> tuple[bool, Optional[str]]:
        """
        Validate if content has valid syntax for the given format

        Returns:
            (is_valid, error_message)
        """
        if format_type == DiagramFormat.XMI.value:
            return FormatDetector._validate_xmi_syntax(content)
        elif format_type == DiagramFormat.PLANTUML.value:
            return FormatDetector._validate_plantuml_syntax(content)
        elif format_type == DiagramFormat.MERMAID.value:
            return FormatDetector._validate_mermaid_syntax(content)
        else:
            return False, f"Unknown format: {format_type}"

    @staticmethod
    def _validate_xmi_syntax(content: str) -> tuple[bool, Optional[str]]:
        """Validate XMI XML syntax"""
        try:
            ET.fromstring(content)
            return True, None
        except ET.ParseError as e:
            return False, f"Invalid XMI/XML syntax: {str(e)}"

    @staticmethod
    def _validate_plantuml_syntax(content: str) -> tuple[bool, Optional[str]]:
        """Validate basic PlantUML syntax"""
        content_lower = content.lower()

        # Check for start tag
        has_start = any(tag in content_lower for tag in
                        ['@startuml', '@startclass', '@startsequence', '@startactivity', '@startusecase'])
        if not has_start:
            return False, "Missing PlantUML start tag (@startuml, @startclass, etc.)"

        # Check for end tag
        has_end = any(
            tag in content_lower for tag in ['@enduml', '@endclass', '@endsequence', '@endactivity', '@endusecase'])
        if not has_end:
            return False, "Missing PlantUML end tag (@enduml, @endclass, etc.)"

        return True, None

    @staticmethod
    def _validate_mermaid_syntax(content: str) -> tuple[bool, Optional[str]]:
        """Validate basic Mermaid syntax"""
        mermaid_headers = ['classdiagram', 'sequencediagram', 'statediagram', 'flowchart', 'graph']
        content_lower = content.lower().replace(' ', '')

        if not any(header in content_lower for header in mermaid_headers):
            return False, "Missing Mermaid diagram type declaration (classDiagram, sequenceDiagram, etc.)"

        return True, None