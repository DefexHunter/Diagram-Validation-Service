from lark import Lark, Transformer, Token, Tree, v_args
from app.schemas.use_case_diagram_schema import (
    UseCaseDiagram, Actor, UseCase, UseCaseRelationship,
    ActorType, RelationType, SystemBoundary
)
from app.parsers.base_parser import AbstractDiagramParser
from typing import List, Optional, Dict
import re

USE_CASE_GRAMMAR = r"""
    start: statement+

    statement: actor_stmt
             | usecase_stmt  
             | relationship_stmt

    actor_stmt: "actor" actor_name

    usecase_stmt: "usecase" usecase_name
                | "(" usecase_name ")"

    relationship_stmt: rel_name arrow rel_name label?

    arrow: GENERALIZATION_ARROW | DOTTED_ARROW | SOLID_ARROW | SIMPLE_ARROW

    GENERALIZATION_ARROW.10: "--|>" | "<|--"
    DOTTED_ARROW.9: "..>" | "<.." 
    SOLID_ARROW.8: "-->" | "<--"
    SIMPLE_ARROW.7: ".." | "--"

    label: ":" /[^\n]+/

    actor_name: QUOTED | WORDS
    usecase_name: QUOTED | WORDS
    rel_name: QUOTED | WORDS

    QUOTED: "\"" /[^"]+/ "\""
    WORDS: WORD+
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
        self.alias_map: Dict[str, str] = {}

    def reset(self):
        """Clear accumulated parsed data"""
        self.actors = []
        self.use_cases = []
        self.relationships = []
        self.system_boundaries = []
        self.alias_map = {}

    def start(self, items):
        """Return the complete diagram"""
        return UseCaseDiagram(
            name="use_case_diagram",
            actors=self.actors,
            use_cases=self.use_cases,
            relationships=self.relationships,
            system_boundaries=self.system_boundaries
        )

    def statement(self, items):
        """Process a statement"""
        return items[0] if items else None

    def actor_stmt(self, items):
        """Parse actor statement"""
        actor_name = items[0] if items else None

        if actor_name and not any(a.name == actor_name for a in self.actors):
            actor = Actor(name=actor_name, actor_type=ActorType.HUMAN)
            self.actors.append(actor)
        return None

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

        # Resolve aliases to actual names
        source_resolved = self.alias_map.get(source, source)
        target_resolved = self.alias_map.get(target, target)

        rel_type = self._map_relationship_type(arrow_str, label_text)

        relationship = UseCaseRelationship(
            source=source_resolved,
            target=target_resolved,
            relation_type=rel_type,
            label=label_text
        )
        self.relationships.append(relationship)
        return None

    def actor_name(self, items):
        """Extract actor name"""
        return self._extract_name(items)

    def usecase_name(self, items):
        """Extract use case name"""
        return self._extract_name(items)

    def rel_name(self, items):
        """Extract relationship name"""
        return self._extract_name(items)

    def arrow(self, items):
        """Return arrow symbol as string"""
        if items and len(items) > 0:
            item = items[0]
            if isinstance(item, Token):
                # The token value contains the actual arrow string
                return str(item.value)
            return str(item)
        return "--"

    def label(self, items):
        """Return label text"""
        return str(items[0]).strip() if items else None

    def _extract_name(self, items) -> Optional[str]:
        """Extract name from items"""
        if not items:
            return None

        if isinstance(items[0], str):
            return items[0]

        for item in items:
            if isinstance(item, Token):
                if item.type == 'QUOTED':
                    return str(item.value).strip('"')
                elif item.type == 'WORDS':
                    return str(item.value)
                elif item.type == 'WORD':
                    return str(item.value)

        parts = []
        for item in items:
            if isinstance(item, Token):
                parts.append(str(item.value))
            elif isinstance(item, str):
                return item

        return ' '.join(parts) if parts else None

    def QUOTED(self, token):
        """Handle quoted strings"""
        return str(token).strip('"')

    def WORDS(self, tokens):
        """Handle multiple words"""
        if isinstance(tokens, list):
            return ' '.join(str(t) for t in tokens)
        return str(tokens)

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


class UseCaseDiagramParser(AbstractDiagramParser):
    """Parser for PlantUML use case diagrams"""

    def __init__(self):
        try:
            self.parser = Lark(USE_CASE_GRAMMAR, parser='lalr', start='start')
        except Exception as e:
            print(f"Warning: Using Earley parser due to LALR conflicts")
            self.parser = Lark(USE_CASE_GRAMMAR, parser='earley', start='start')

        self.transformer = UseCaseTransformer()

    def parse(self, content: str) -> UseCaseDiagram:
        """Parse use case diagram content"""
        try:
            self.transformer.reset()

            # Preprocess content and extract alias mappings
            content, alias_map = self._preprocess(content)

            # Store alias map in transformer
            self.transformer.alias_map = alias_map

            if not content.strip():
                return UseCaseDiagram(name="empty_diagram")

            tree = self.parser.parse(content)
            diagram = self.transformer.transform(tree)

            return diagram

        except Exception as e:
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to parse use case diagram: {str(e)}")

    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if parser supports given diagram type"""
        return diagram_type.lower() == "usecase"

    def _preprocess(self, content: str) -> tuple[str, Dict[str, str]]:
        """Clean and prepare content for parsing - TWO PASS approach"""
        lines = []
        alias_map = {}
        raw_lines = []

        # FIRST PASS: Collect all lines and build alias map
        for line in content.split('\n'):
            line = line.strip()

            if not line:
                continue

            if line.startswith("'") or line.startswith("//"):
                continue

            skip_keywords = [
                '@startuml', '@enduml', 'title', 'skinparam', 'note',
                'left to right direction', 'top to bottom direction',
                'scale', 'package', 'rectangle', 'footer', 'header'
            ]
            if any(line.lower().startswith(kw) for kw in skip_keywords):
                continue

            if line in ['}', '{'] or line.startswith('}') or line.startswith('{'):
                continue

            raw_lines.append(line)

            # Extract aliases from actor definitions
            actor_alias_match = re.match(r'actor\s+"([^"]+)"\s+as\s+(\w+)', line, re.IGNORECASE)
            if actor_alias_match:
                full_name = actor_alias_match.group(1)
                alias = actor_alias_match.group(2)
                alias_map[alias] = full_name
                continue

            actor_simple_alias = re.match(r'actor\s+([A-Za-z0-9_]+)\s+as\s+(\w+)', line, re.IGNORECASE)
            if actor_simple_alias:
                full_name = actor_simple_alias.group(1)
                alias = actor_simple_alias.group(2)
                alias_map[alias] = full_name
                continue

            # Extract aliases from usecase definitions
            uc_alias_match = re.match(r'usecase\s+"([^"]+)"\s+as\s+(\w+)', line, re.IGNORECASE)
            if uc_alias_match:
                full_name = uc_alias_match.group(1)
                alias = uc_alias_match.group(2)
                alias_map[alias] = full_name
                continue

        # SECOND PASS: Process lines with alias resolution
        for line in raw_lines:
            # Handle: usecase "Name" as UC1
            usecase_match = re.match(r'usecase\s+"([^"]+)"\s+as\s+(\w+)', line, re.IGNORECASE)
            if usecase_match:
                uc_name = usecase_match.group(1)
                line = f'usecase "{uc_name}"'
                lines.append(line)
                continue

            # Add this pattern BEFORE usecase_simple in the preprocessing:

            # Handle: usecase "Name" (quoted, no alias)
            usecase_quoted_simple = re.match(r'usecase\s+"([^"]+)"$', line, re.IGNORECASE)
            if usecase_quoted_simple:
                uc_name = usecase_quoted_simple.group(1)
                line = f'usecase "{uc_name}"'
                lines.append(line)
                continue

            # Handle: usecase Name (single word without quotes)
            usecase_simple = re.match(r'usecase\s+(\w+)(?:\s+as\s+\w+)?$', line, re.IGNORECASE)
            if usecase_simple:
                uc_name = usecase_simple.group(1)
                actual_name = alias_map.get(uc_name, uc_name)
                if ' ' in actual_name:
                    line = f'usecase "{actual_name}"'
                else:
                    line = f'usecase {actual_name}'
                lines.append(line)
                continue

            # Handle: actor "Name" as alias
            actor_match = re.match(r'actor\s+"([^"]+)"(?:\s+as\s+(\w+))?', line, re.IGNORECASE)
            if actor_match:
                actor_name = actor_match.group(1)
                line = f'actor "{actor_name}"'
                lines.append(line)
                continue

            # Handle: actor Name (single word)
            actor_simple = re.match(r'actor\s+([A-Za-z0-9_]+)(?:\s+as\s+\w+)?$', line, re.IGNORECASE)
            if actor_simple:
                actor_name = actor_simple.group(1)
                actual_name = alias_map.get(actor_name, actor_name)
                if ' ' in actual_name:
                    line = f'actor "{actual_name}"'
                else:
                    line = f'actor {actual_name}'
                lines.append(line)
                continue

            # Handle relationships - with alias resolution
            # IMPROVED: Better pattern for quoted strings with any characters
            rel_match = re.match(
                r'^("([^"]+)"|(\w+))\s+(--\|>|<\|--|-->|<--|--|\.\.>|<\.\.|\.\.)\s+("([^"]+)"|(\w+))(?:\s*:\s*<<(\w+)>>)?$',
                line
            )

            if rel_match:
                # Extract source - either group 2 (quoted) or group 3 (unquoted)
                source = rel_match.group(2) if rel_match.group(2) else rel_match.group(3)
                arrow = rel_match.group(4)
                # Extract target - either group 6 (quoted) or group 7 (unquoted)
                target = rel_match.group(6) if rel_match.group(6) else rel_match.group(7)
                stereotype = rel_match.group(8)

                # Quote names if they have spaces or special chars
                if ' ' in source or any(c in source for c in '()-:'):
                    source_str = f'"{source}"'
                else:
                    source_str = source

                if ' ' in target or any(c in target for c in '()-:'):
                    target_str = f'"{target}"'
                else:
                    target_str = target

                # Build line
                if stereotype:
                    line = f'{source_str} {arrow} {target_str} : {stereotype}'
                else:
                    line = f'{source_str} {arrow} {target_str}'

                lines.append(line)
                continue

        result = '\n'.join(lines)
        return result, alias_map