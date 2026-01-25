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

    arrow: "--|>" | "<|--" | "..>" | "<.." | "-->" | "<--" | ".." | "--"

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

        # DEBUG: Print what we received
        print(f"DEBUG relationship_stmt: arrow_str type={type(arrow_str)}, value={repr(arrow_str)}")

        # Arrow might be a Tree - extract the actual string
        if isinstance(arrow_str, Tree):
            print(f"  Arrow is Tree, children={arrow_str.children}")
            if arrow_str.children:
                arrow_str = str(arrow_str.children[0])
                print(f"  Extracted: {repr(arrow_str)}")

        # Resolve aliases to actual names
        source_resolved = self.alias_map.get(source, source)
        target_resolved = self.alias_map.get(target, target)

        print(f"  Before mapping: arrow={repr(arrow_str)}")
        rel_type = self._map_relationship_type(arrow_str, label_text)
        print(f"  After mapping: rel_type={rel_type.value}")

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
        """Return arrow symbol as string - DON'T return a Tree"""
        if items and len(items) > 0:
            item = items[0]
            if isinstance(item, Token):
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
        print(f"    _map_relationship_type: arrow={repr(arrow)}, label={repr(label)}")

        # Check label first
        if label:
            label_lower = label.lower()
            if 'include' in label_lower:
                print(f"    -> INCLUDE (from label)")
                return RelationType.INCLUDE
            elif 'extend' in label_lower:
                print(f"    -> EXTEND (from label)")
                return RelationType.EXTEND

        # Map by arrow
        if arrow:
            print(f"    Checking arrow: {repr(arrow)}")
            print(f"    arrow == '--|>': {arrow == '--|>'}")
            print(f"    arrow == '<|--': {arrow == '<|--'}")

            # Generalization arrows (inheritance)
            if arrow == '<|--' or arrow == '--|>':
                print(f"    -> GENERALIZATION")
                return RelationType.GENERALIZATION
            # Include/Extend (dotted arrows)
            elif arrow == '..>' or arrow == '<..' or arrow == '..':
                print(f"    -> INCLUDE (from arrow)")
                return RelationType.INCLUDE
            # Association (solid arrows)
            elif arrow == '-->' or arrow == '<--' or arrow == '--':
                print(f"    -> ASSOCIATION (from arrow)")
                return RelationType.ASSOCIATION

        print(f"    -> ASSOCIATION (default)")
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
            rel_match = re.match(
                r'^(["\w\s]+|"[^"]+")\s+(--\|>|<\|--|-->|<--|--|\.\.>|<\.\.|\.\.)\s+(["\w\s]+|"[^"]+)(?:\s*:\s*<<(\w+)>>)?$',
                line
            )

            if rel_match:
                source_raw = rel_match.group(1).strip()
                arrow = rel_match.group(2)
                target_raw = rel_match.group(3).strip()
                stereotype = rel_match.group(4)

                source = source_raw.strip('"').strip()
                target = target_raw.strip('"').strip()

                # Quote names if they have spaces
                if ' ' in source:
                    source_str = f'"{source}"'
                else:
                    source_str = source

                if ' ' in target:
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