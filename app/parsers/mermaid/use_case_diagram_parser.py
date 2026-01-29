# app/parsers/mermaid/mermaid_use_case_diagram_parser.py

from lark import Lark, Transformer, Token, Tree
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.use_case_diagram_schema import (
    UseCaseDiagram, Actor, UseCase, UseCaseRelationship,
    ActorType, RelationType, SystemBoundary
)
from typing import List, Optional, Dict
import re

# Mermaid-style Use Case Diagram Grammar
MERMAID_USE_CASE_GRAMMAR = r"""
    start: statement*

    statement: diagram_directive
             | actor_stmt
             | usecase_stmt
             | relationship_stmt
             | boundary_start
             | boundary_end

    diagram_directive: "useCaseDiagram"
                     | "usecase-diagram"

    actor_stmt: "actor" actor_name actor_stereotype?

    actor_stereotype: STEREOTYPE_TOKEN

    usecase_stmt: "usecase" usecase_name
                | "(" usecase_name ")"
                | "[" usecase_name "]"

    relationship_stmt: entity_name arrow entity_name rel_label?

    arrow: GENERALIZATION_ARROW
         | DOTTED_ARROW
         | SOLID_ARROW
         | SIMPLE_ARROW

    // Separate tokens with priority
    GENERALIZATION_ARROW.10: "--|>" | "<|--"
    DOTTED_ARROW.9: "..>" | "<.."
    SOLID_ARROW.8: "-->" | "<--"
    SIMPLE_ARROW.7: "--" | ".."

    rel_label: ":" label_text
             | STEREOTYPE_LABEL

    boundary_start: "boundary" boundary_name
                  | "rectangle" boundary_name

    boundary_end: "end"

    actor_name: QUOTED_NAME | SIMPLE_NAME
    usecase_name: QUOTED_NAME | SIMPLE_NAME
    entity_name: QUOTED_NAME | SIMPLE_NAME
    boundary_name: QUOTED_NAME | SIMPLE_NAME
    label_text: /[^<\n]+/

    STEREOTYPE_TOKEN: "<<" /[^>]+/ ">>"
    STEREOTYPE_LABEL: ":" /\s*/ "<<" /[^>]+/ ">>"
    QUOTED_NAME: "\"" /[^"]+/ "\""
               | "'" /[^']+/ "'"
    SIMPLE_NAME: /[A-Za-z_][A-Za-z0-9_]*/

    COMMENT: /%%[^\n]*/

    %import common.WS
    %ignore WS
    %ignore COMMENT
"""


class MermaidUseCaseTransformer(Transformer):
    """Transform Mermaid syntax into UseCaseDiagram objects"""

    def __init__(self):
        super().__init__()
        self.actors: List[Actor] = []
        self.use_cases: List[UseCase] = []
        self.relationships: List[UseCaseRelationship] = []
        self.system_boundaries: List[SystemBoundary] = []
        self.current_boundary: Optional[str] = None

    def reset(self):
        """Clear accumulated parsed data"""
        self.actors = []
        self.use_cases = []
        self.relationships = []
        self.system_boundaries = []
        self.current_boundary = None

    def start(self, items):
        """Return complete UseCaseDiagram"""
        return UseCaseDiagram(
            name="mermaid_use_case_diagram",
            actors=self.actors,
            use_cases=self.use_cases,
            relationships=self.relationships,
            system_boundaries=self.system_boundaries
        )

    def diagram_directive(self, items):
        """Parse: useCaseDiagram"""
        return None

    def actor_stmt(self, items):
        """Parse actor statement"""
        actor_name = None
        stereotype = None

        for item in items:
            if isinstance(item, str):
                if actor_name is None:
                    actor_name = item
                else:
                    stereotype = item
            elif isinstance(item, Token) and item.type == 'STEREOTYPE_TOKEN':
                stereotype = str(item).strip('<').strip('>')

        if actor_name and not any(a.name == actor_name for a in self.actors):
            actor_type = ActorType.SYSTEM if stereotype and 'system' in stereotype.lower() else ActorType.HUMAN
            actor = Actor(
                name=actor_name,
                actor_type=actor_type,
                stereotype=stereotype
            )
            self.actors.append(actor)

        return None

    def actor_stereotype(self, items):
        """Parse actor stereotype"""
        if items and isinstance(items[0], Token) and items[0].type == 'STEREOTYPE_TOKEN':
            # Extract text from <<stereotype>>
            text = str(items[0])
            return text.strip('<').strip('>')
        return str(items[0]) if items else None

    def usecase_stmt(self, items):
        """Parse use case statement"""
        uc_name = None

        for item in items:
            if isinstance(item, str):
                uc_name = item
                break

        if uc_name and not any(uc.name == uc_name for uc in self.use_cases):
            use_case = UseCase(name=uc_name)
            self.use_cases.append(use_case)

            # Add to current boundary if active
            if self.current_boundary:
                boundary = next((b for b in self.system_boundaries if b.name == self.current_boundary), None)
                if boundary:
                    boundary.use_cases.append(uc_name)

        return None

    def relationship_stmt(self, items):
        """Parse relationship statement"""
        source = None
        target = None
        arrow_str = None
        label = None

        for item in items:
            if isinstance(item, str):
                # String items are either source, target, or extracted arrow
                if source is None:
                    source = item
                elif arrow_str is None and item in ['<|--', '--|>', '..>', '<..', '-->', '<--', '--', '..']:
                    arrow_str = item
                elif target is None:
                    target = item
                else:
                    label = item
            elif isinstance(item, Token):
                if item.type == 'STEREOTYPE_LABEL':
                    # Extract label from ": <<label>>"
                    text = str(item)
                    label = text.replace(':', '').strip().strip('<').strip('>')

        if source and target:
            rel_type = self._map_relationship_type(arrow_str, label)
            relationship = UseCaseRelationship(
                source=source,
                target=target,
                relation_type=rel_type,
                label=label
            )
            self.relationships.append(relationship)

        return None

    def arrow(self, items):
        """Parse arrow - return the actual arrow string"""
        if items:
            item = items[0]
            if isinstance(item, Token):
                # Return the actual token value (the arrow string)
                return str(item.value)
            elif isinstance(item, str):
                return item
        return None

    def rel_label(self, items):
        """Parse relationship label"""
        if items:
            for item in items:
                if isinstance(item, Token) and item.type == 'STEREOTYPE_LABEL':
                    # Extract text from ": <<label>>"
                    text = str(item)
                    return text.replace(':', '').strip().strip('<').strip('>')
                elif isinstance(item, str):
                    return item.strip()
        return None

    def boundary_start(self, items):
        """Parse: boundary Name or rectangle Name"""
        boundary_name = str(items[0]) if items else "System"
        self.current_boundary = boundary_name

        if not any(b.name == boundary_name for b in self.system_boundaries):
            boundary = SystemBoundary(name=boundary_name, use_cases=[])
            self.system_boundaries.append(boundary)

        return None

    def boundary_end(self, items):
        """Parse: end"""
        self.current_boundary = None
        return None

    def actor_name(self, items):
        """Parse actor name"""
        return self._extract_name(items)

    def usecase_name(self, items):
        """Parse use case name"""
        return self._extract_name(items)

    def entity_name(self, items):
        """Parse entity name (actor or use case)"""
        return self._extract_name(items)

    def boundary_name(self, items):
        """Parse boundary name"""
        return self._extract_name(items)

    def label_text(self, items):
        """Parse label text"""
        return str(items[0]).strip() if items else None

    def _extract_name(self, items) -> Optional[str]:
        """Extract name from items, handling quoted and unquoted names"""
        if not items:
            return None

        for item in items:
            if isinstance(item, Token):
                if item.type == 'QUOTED_NAME':
                    # Remove quotes
                    return str(item).strip('"').strip("'")
                elif item.type == 'SIMPLE_NAME':
                    return str(item)
            elif isinstance(item, str):
                return item

        return None

    def _map_relationship_type(self, arrow: Optional[str], label: Optional[str]) -> RelationType:
        """Map arrow and label to relationship type"""
        # Check label first - most specific
        if label:
            label_lower = label.lower()
            if 'include' in label_lower:
                return RelationType.INCLUDE
            elif 'extend' in label_lower:
                return RelationType.EXTEND
            elif 'generalization' in label_lower or 'inherit' in label_lower:
                return RelationType.GENERALIZATION

        # Map by arrow type
        if arrow:
            # Generalization arrows (inheritance)
            if arrow == '<|--' or arrow == '--|>':
                return RelationType.GENERALIZATION
            # Include/Extend (dotted arrows)
            elif arrow == '..>' or arrow == '<..' or arrow == '..':
                return RelationType.INCLUDE
            # Association (solid arrows)
            elif arrow == '-->' or arrow == '<--' or arrow == '--':
                return RelationType.ASSOCIATION

        return RelationType.ASSOCIATION


class MermaidUseCaseDiagramParser(AbstractDiagramParser):
    """Parser for Mermaid-style use case diagrams"""

    def __init__(self):
        self.parser = Lark(
            MERMAID_USE_CASE_GRAMMAR,
            start='start',
            parser='lalr'
        )
        self.transformer = MermaidUseCaseTransformer()

    def parse(self, content: str) -> UseCaseDiagram:
        """Parse Mermaid use case diagram content"""
        try:
            # Clean the content
            cleaned = self._preprocess(content)

            # Reset transformer state
            self.transformer.reset()

            # Parse and transform
            tree = self.parser.parse(cleaned)
            diagram = self.transformer.transform(tree)

            return diagram
        except Exception as e:
            raise ValueError(f"Failed to parse Mermaid use case diagram: {str(e)}")

    def _preprocess(self, content: str) -> str:
        """Clean and normalize Mermaid content"""
        lines = content.strip().split('\n')

        cleaned_lines = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith('```'):
                cleaned_lines.append(line)

        return '\n'.join(cleaned_lines)

    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if this parser supports the given diagram type"""
        return diagram_type.lower() in ['usecase', 'use-case', 'use_case']