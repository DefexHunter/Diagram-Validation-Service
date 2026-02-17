"""Service to detect diagram type from content"""
import re
from typing import Optional
from app.core.models import DiagramType, DiagramFormat


class DiagramTypeDetector:
    """Detect diagram type (class, sequence, activity, usecase) from content"""

    @staticmethod
    def detect_type(content: str, format_type: Optional[str] = None) -> Optional[str]:
        """
        Detect the type of diagram from content

        Args:
            content: Diagram content
            format_type: Optional format hint (plantuml, mermaid, xmi)

        Returns:
            'class', 'sequence', 'activity', 'usecase', or None if unknown
        """
        if format_type == DiagramFormat.PLANTUML.value:
            return DiagramTypeDetector._detect_plantuml_type(content)
        elif format_type == DiagramFormat.MERMAID.value:
            return DiagramTypeDetector._detect_mermaid_type(content)
        elif format_type == DiagramFormat.XMI.value:
            return DiagramTypeDetector._detect_xmi_type(content)
        else:
            # Try all detection methods
            result = DiagramTypeDetector._detect_plantuml_type(content)
            if result:
                return result

            result = DiagramTypeDetector._detect_mermaid_type(content)
            if result:
                return result

            result = DiagramTypeDetector._detect_xmi_type(content)
            if result:
                return result

        return None

    @staticmethod
    def _detect_plantuml_type(content: str) -> Optional[str]:
        """Detect diagram type from PlantUML content"""
        content_lower = content.lower()

        # Check explicit start tags
        if '@startclass' in content_lower or 'class ' in content_lower:
            return DiagramType.CLASS.value

        if '@startsequence' in content_lower or ('participant' in content_lower and '->' in content):
            return DiagramType.SEQUENCE.value

        if '@startactivity' in content_lower or ('start' in content_lower and 'stop' in content_lower):
            return DiagramType.ACTIVITY.value

        if '@startusecase' in content_lower or ('actor' in content_lower and 'usecase' in content_lower):
            return DiagramType.USECASE.value

        # Fallback: check for class diagram patterns
        class_patterns = [r'class\s+\w+', r'interface\s+\w+', r'abstract\s+class', r'\w+\s*:\s*\w+']
        if any(re.search(pattern, content, re.IGNORECASE) for pattern in class_patterns):
            return DiagramType.CLASS.value

        # Check for sequence diagram arrows
        if '->' in content or '-->' in content:
            return DiagramType.SEQUENCE.value

        return None

    @staticmethod
    def _detect_mermaid_type(content: str) -> Optional[str]:
        """Detect diagram type from Mermaid content"""
        content_lower = content.lower().replace(' ', '')

        if 'classdiagram' in content_lower:
            return DiagramType.CLASS.value

        if 'sequencediagram' in content_lower:
            return DiagramType.SEQUENCE.value

        # Mermaid uses flowchart/graph for activity-like diagrams
        if 'flowchart' in content_lower or re.search(r'graph\s+(td|tb|bt|rl|lr)', content_lower):
            return DiagramType.ACTIVITY.value

        if 'statediagram' in content_lower:
            return DiagramType.ACTIVITY.value

        return None

    @staticmethod
    def _detect_xmi_type(content: str) -> Optional[str]:
        """Detect diagram type from XMI content"""
        import xml.etree.ElementTree as ET

        try:
            root = ET.fromstring(content)

            # Check for UML diagram type attributes or elements
            content_lower = content.lower()

            if 'uml:class' in content_lower or 'packagedelement' in content_lower:
                return DiagramType.CLASS.value

            if 'uml:interaction' in content_lower or 'message' in content_lower:
                return DiagramType.SEQUENCE.value

            if 'uml:activity' in content_lower or 'activitynode' in content_lower:
                return DiagramType.ACTIVITY.value

            if 'uml:usecase' in content_lower or 'actor' in content_lower:
                return DiagramType.USECASE.value

        except ET.ParseError:
            pass

        return None