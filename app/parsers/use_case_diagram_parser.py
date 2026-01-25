from lark import Lark, Transformer, Token, Tree, v_args
from app.schemas.use_case_diagram_schema import (
    UseCaseDiagram, Actor, UseCase, UseCaseRelationship,
    ActorType, RelationType, SystemBoundary
)
from app.parsers.base_parser import AbstractDiagramParser
from typing import List, Optional
import re

# Simplified and robust grammar
USE_CASE_GRAMMAR = r"""
    start: statement+

    statement: actor_stmt
             | usecase_stmt  
             | relationship_stmt

    actor_stmt: "actor" actor_name

    usecase_stmt: "usecase" usecase_name
                | "(" usecase_name ")"

    relationship_stmt: rel_name arrow rel_name label?

    arrow: "-->" | "<--" | "--"
         | "..>" | "<.." | ".."
         | "<|--" | "--|>"

    label: ":" /[^\n]+/

    actor_name: quoted_str | word_seq
    usecase_name: quoted_str | word_seq
    rel_name: quoted_str | word_seq

    quoted_str: "\"" /[^"]+/ "\""
    word_seq: WORD+

    WORD: /[A-Za-z0-9_]+/

    %import common.WS
    %ignore WS
"""


class UseCaseTransformer(Transformer):
    """Transform parsed tree into UseCaseDiagram objects"""

    def __init__(self):
        super().__init__()
        self.actors: List[Actor] = []
        self.use_cases: List[UseCase] = []
        self.relationships: List[UseCaseRelationship] = []
        self.system_boundaries: List[SystemBoundary] = []

    def reset(self):
        """Clear accumulated parsed data"""
        self.actors = []
        self.use_cases = []
        self.relationships = []
        self.system_boundaries = []

    def start(self, items):
        """Return the complete diagram - this is the final transformation"""
        return UseCaseDiagram(
            name="use_case_diagram",
            actors=self.actors,
            use_cases=self.use_cases,
            relationships=self.relationships,
            system_boundaries=self.system_boundaries
        )

    def statement(self, items):
        """Process a statement - return the processed item"""
        return items[0] if items else None

    def actor_stmt(self, items):
        """Parse actor statement"""
        actor_name = items[0] if items else None

        if actor_name and not any(a.name == actor_name for a in self.actors):
            actor = Actor(name=actor_name, actor_type=ActorType.HUMAN)
            self.actors.append(actor)
        return None  # Don't need to return, we've stored it

    def usecase_stmt(self, items):
        """Parse use case statement"""
        uc_name = items[0] if items else None

        if uc_name and not any(uc.name == uc_name for uc in self.use_cases):
            use_case = UseCase(name=uc_name)
            self.use_cases.append(use_case)
        return None

    def relationship_stmt(self, items):
        """Parse relationship statement"""
        if len(items) < 3:
            return None

        source = items[0]
        arrow_str = items[1]
        target = items[2]
        label_text = items[3] if len(items) > 3 else None

        rel_type = self._map_relationship_type(arrow_str, label_text)

        relationship = UseCaseRelationship(
            source=source,
            target=target,
            relation_type=rel_type,
            label=label_text
        )
        self.relationships.append(relationship)
        return None

    def actor_name(self, items):
        """Extract actor name from children"""
        return self._extract_name(items)

    def usecase_name(self, items):
        """Extract use case name from children"""
        return self._extract_name(items)

    def rel_name(self, items):
        """Extract relationship name from children"""
        return self._extract_name(items)

    def quoted_str(self, items):
        """Handle quoted string"""
        if items:
            return str(items[0]).strip('"')
        return None

    def word_seq(self, items):
        """Handle sequence of words"""
        return ' '.join(str(item) for item in items if isinstance(item, Token))

    def arrow(self, items):
        """Return arrow symbol as string"""
        return str(items[0]) if items else None

    def label(self, items):
        """Return label text"""
        return str(items[0]).strip() if items else None

    def _extract_name(self, items) -> Optional[str]:
        """Extract name from items (could be quoted string or word sequence)"""
        if not items:
            return None

        # If it's already a string (from quoted_str or word_seq), return it
        if isinstance(items[0], str):
            return items[0]

        # Otherwise extract from tokens
        parts = []
        for item in items:
            if isinstance(item, Token):
                text = str(item).strip('"')
                parts.append(text)
            elif isinstance(item, str):
                return item

        return ' '.join(parts) if parts else None

    def _map_relationship_type(self, arrow: Optional[str], label: Optional[str]) -> RelationType:
        """Map arrow and label to relationship type"""
        # Check label first
        if label:
            label_lower = label.lower()
            if 'include' in label_lower:
                return RelationType.INCLUDE
            elif 'extend' in label_lower:
                return RelationType.EXTEND

        # Map by arrow
        if arrow:
            arrow = arrow.strip()
            if arrow in ['<|--', '--|>']:
                return RelationType.GENERALIZATION
            elif arrow in ['..>', '<..', '..']:
                return RelationType.INCLUDE

        return RelationType.ASSOCIATION


class UseCaseDiagramParser(AbstractDiagramParser):
    """Parser for PlantUML use case diagrams"""

    def __init__(self):
        try:
            self.parser = Lark(USE_CASE_GRAMMAR, parser='lalr', start='start')
        except Exception as e:
            # Fallback to Earley parser if LALR fails
            print(f"Warning: Using Earley parser due to LALR conflicts")
            self.parser = Lark(USE_CASE_GRAMMAR, parser='earley', start='start')

        self.transformer = UseCaseTransformer()

    def parse(self, content: str) -> UseCaseDiagram:
        """Parse use case diagram content"""
        try:
            self.transformer.reset()

            # Preprocess content
            content = self._preprocess(content)

            # Debug output (uncomment to see what's being parsed)
            # print("=== PREPROCESSED CONTENT ===")
            # print(repr(content))
            # print("=== END ===")

            if not content.strip():
                # Return empty diagram if no content
                return UseCaseDiagram(name="empty_diagram")

            # Parse
            tree = self.parser.parse(content)

            # Debug: print parse tree
            # print("=== PARSE TREE ===")
            # print(tree.pretty())
            # print("=== END ===")

            # Transform
            diagram = self.transformer.transform(tree)

            return diagram

        except Exception as e:
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to parse use case diagram: {str(e)}")

    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if parser supports given diagram type"""
        return diagram_type.lower() == "usecase"

    def _preprocess(self, content: str) -> str:
        """Clean and prepare content for parsing"""
        lines = []

        for line in content.split('\n'):
            line = line.strip()

            # Skip empty lines
            if not line:
                continue

            # Skip comments
            if line.startswith("'") or line.startswith("//"):
                continue

            # Skip PlantUML directives
            if line.lower().startswith('@startuml') or line.lower().startswith('@enduml'):
                continue

            if line.startswith('title') or line.startswith('skinparam') or line.startswith('note'):
                continue

            # Handle different use case notations
            # Convert: (Use Case) to usecase "Use Case"
            paren_match = re.match(r'^\((.+?)\)\s*(?:as\s+(\w+))?$', line)
            if paren_match:
                uc_name = paren_match.group(1)
                line = f'usecase "{uc_name}"'

            # Handle: usecase UC1 as "Use Case Name"
            # Convert to: usecase "Use Case Name"
            usecase_as_match = re.match(r'usecase\s+(\w+)\s+as\s+"([^"]+)"', line)
            if usecase_as_match:
                uc_name = usecase_as_match.group(2)
                line = f'usecase "{uc_name}"'

            # Handle: usecase "Name" as UC1
            # Keep as: usecase "Name"
            usecase_quoted_match = re.match(r'usecase\s+"([^"]+)"\s+(?:as\s+\w+)?', line)
            if usecase_quoted_match:
                uc_name = usecase_quoted_match.group(1)
                line = f'usecase "{uc_name}"'

            # Handle: actor :Name:
            # Convert to: actor Name
            actor_colon_match = re.match(r'actor\s+:([^:]+):', line)
            if actor_colon_match:
                actor_name = actor_colon_match.group(1).strip()
                line = f'actor "{actor_name}"'

            # Handle: actor Name as Alias
            actor_as_match = re.match(r'actor\s+([^\s]+)\s+as\s+(\w+)', line)
            if actor_as_match:
                actor_name = actor_as_match.group(1).strip('"')
                line = f'actor "{actor_name}"'

            # Handle stereotypes in relationships
            # UC1 ..> UC2 : <<include>>
            rel_match = re.match(r'(\S+)\s+(-->|<--|--|\.\.|\.\.>|<\.\.|<\|--|--\|>)\s+(\S+)\s+:\s+<<(\w+)>>', line)
            if rel_match:
                source = rel_match.group(1).strip('"')
                arrow = rel_match.group(2)
                target = rel_match.group(3).strip('"')
                stereotype = rel_match.group(4)
                line = f'"{source}" {arrow} "{target}" : {stereotype}'

            # Handle simple relationships without stereotypes
            # Customer --> Login
            simple_rel_match = re.match(r'^(\S+)\s+(-->|<--|--|\.\.|\.\.>|<\.\.|<\|--|--\|>)\s+(\S+)$', line)
            if simple_rel_match and not line.startswith('actor') and not line.startswith('usecase'):
                source = simple_rel_match.group(1).strip('"')
                arrow = simple_rel_match.group(2)
                target = simple_rel_match.group(3).strip('"')
                line = f'"{source}" {arrow} "{target}"'

            # Handle rectangle/package (system boundary)
            if line.startswith('rectangle') or line.startswith('package'):
                continue

            # Skip closing braces
            if line == '}' or line == '{':
                continue

            lines.append(line)

        result = '\n'.join(lines)
        return result