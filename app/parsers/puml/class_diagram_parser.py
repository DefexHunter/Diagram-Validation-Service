from lark import Lark, Transformer, Token, Tree
from app.schemas.class_diagram_schema import (
    Diagram, Class, Attribute, Method, Relationship,
    Visibility, RelationshipType
)
from app.parsers.base_parser import AbstractDiagramParser
from typing import List, Dict, Any
import re

# Simplified PlantUML Grammar
PLANTUML_GRAMMAR = r"""
    start: statement+

    statement: class_def
             | relationship

    class_def: CLASS_KW NAME "{" member* "}"
             | INTERFACE_KW NAME "{" member* "}"
             | ABSTRACT_KW CLASS_KW NAME "{" member* "}"

    member: attribute
          | method

    attribute: visibility? NAME ":" NAME

    method: visibility? NAME "(" params? ")" (":" NAME)?

    params: param ("," param)*
          |
    
    param: NAME (":" NAME)?
    
    relationship: NAME mult? arrow mult? NAME label?

    mult:  QUOTED_STRING
    arrow: ARROW_SYM
    label: ":" /[^\n]+/

    visibility:  VISIBILITY_SYM

    CLASS_KW: "class"i
    INTERFACE_KW:  "interface"i
    ABSTRACT_KW: "abstract"i
    VISIBILITY_SYM: "+" | "-" | "#" | "~"
    ARROW_SYM: "<|--" | "--|>" | "<|.." | "..|>" | "*--" | "--*" | "o--" | "--o" | "-->" | "<--" | "..>" | "<.." | "--" | ".."
    QUOTED_STRING: "\"" /[^"]+/ "\""
    NAME: /[A-Za-z_][A-Za-z0-9_]*/

    %import common. WS
    %ignore WS
    %ignore /'[^\n]*/
    %ignore /@startuml/
    %ignore /@enduml/
"""


class PlantUMLTransformer(Transformer):
    """Transform parsed tree into Diagram objects"""

    def __init__(self):
        super().__init__()
        self.classes: List[Class] = []
        self.relationships: List[Relationship] = []

    def reset(self):
        """Clear accumulated parsed data"""
        self.classes = []
        self.relationships = []

    def start(self, items):
        return Diagram(
            name="parsed_diagram",
            classes=self.classes,
            relationships=self.relationships
        )

    def class_def(self, items):
        """Parse class definition"""
        is_abstract = False
        is_interface = False
        class_name = None
        members = []

        # Check for keywords
        has_abstract = False
        has_interface = False
        has_class = False

        for item in items:
            if isinstance(item, Token):
                if item.type == 'ABSTRACT_KW':
                    is_abstract = True
                    has_abstract = True
                elif item.type == 'INTERFACE_KW':
                    is_interface = True
                    has_interface = True
                elif item.type == 'CLASS_KW':
                    has_class = True
                elif item.type == 'NAME':
                    if class_name is None:
                        class_name = str(item)
            elif isinstance(item, (Attribute, Method)):
                members.append(item)
            elif isinstance(item, list):
                members.extend(item)

        # Separate attributes and methods
        attributes = [m for m in members if isinstance(m, Attribute)]
        methods = [m for m in members if isinstance(m, Method)]

        cls = Class(
            name=class_name,
            attributes=attributes,
            methods=methods,
            is_abstract=is_abstract,
            is_interface=is_interface
        )

        self.classes.append(cls)
        return cls

    def params(self, items):
        """Parse method parameters - returns list of params"""
        params_list = []
        for item in items:
            if isinstance(item, dict):  # param with type
                params_list.append(item)
            elif isinstance(item, Token) and item.type == 'NAME':
                params_list.append({'name': str(item), 'type': None})
        return params_list

    def param(self, items):
        """Parse single parameter with optional type"""
        param_name = None
        param_type = None

        for item in items:
            if isinstance(item, Token) and item.type == 'NAME':
                if param_name is None:
                    param_name = str(item)
                else:
                    param_type = str(item)

        return {'name': param_name, 'type': param_type}

    def member(self, items):
        """Return the member (attribute or method)"""
        return items[0] if items else None

    def attribute(self, items):
        """Parse attribute"""
        visibility = Visibility.PRIVATE
        name = None
        attr_type = None

        for item in items:
            if isinstance(item, Token):
                if item.type == 'VISIBILITY_SYM':
                    visibility = self._map_visibility(str(item))
                elif item.type == 'NAME':
                    if name is None:
                        name = str(item)
                    else:
                        attr_type = str(item)

        return Attribute(name=name, type=attr_type, visibility=visibility)

    def method(self, items):
        """Parse method"""
        visibility = Visibility.PUBLIC
        name = None
        return_type = None
        params = []

        for item in items:
            if isinstance(item, Token):
                if item.type == 'VISIBILITY_SYM':
                    visibility = self._map_visibility(str(item))
                elif item.type == 'NAME':
                    if name is None:
                        name = str(item)
                    else:
                        return_type = str(item)
            elif isinstance(item, list):
                params = item

        return Method(
            name=name,
            return_type=return_type,
            visibility=visibility,
            parameters=params
        )

    def relationship(self, items):
        """Parse relationship"""
        source = None
        source_mult = None
        arrow = None
        target_mult = None
        target = None
        label = None

        for item in items:
            if isinstance(item, Token):
                if item.type == 'NAME':
                    if source is None:
                        source = str(item)
                    else:
                        target = str(item)
                elif item.type == 'ARROW_SYM':
                    arrow = str(item)
            elif isinstance(item, Tree):
                if item.data == 'mult':
                    mult_value = self._extract_mult(item)
                    if source is not None and arrow is None:
                        source_mult = mult_value
                    else:
                        target_mult = mult_value
                elif item.data == 'arrow':
                    arrow = self._extract_arrow(item)
                elif item.data == 'label':
                    label = self._extract_label(item)

        # Map arrow to relationship type and check if reversed
        rel_type_info = self._arrow_to_type(arrow) if arrow else (RelationshipType.ASSOCIATION, False)

        if isinstance(rel_type_info, tuple):
            rel_type, is_reversed = rel_type_info
        else:
            rel_type = rel_type_info
            is_reversed = False

        # Reverse source/target if arrow points left
        if is_reversed:
            source, target = target, source
            source_mult, target_mult = target_mult, source_mult

        rel = Relationship(
            source=source or "Unknown",
            target=target or "Unknown",
            type=rel_type,
            source_multiplicity=source_mult,
            target_multiplicity=target_mult,
            label=label
        )

        self.relationships.append(rel)
        return rel

    def mult(self, items):
        """Return mult tree"""
        return Tree('mult', items)

    def arrow(self, items):
        """Return arrow tree"""
        return Tree('arrow', items)

    def label(self, items):
        """Return label tree"""
        return Tree('label', items)

    def _extract_mult(self, tree: Tree) -> str:
        """Extract multiplicity from tree"""
        for child in tree.children:
            if isinstance(child, Token) and child.type == 'QUOTED_STRING':
                return str(child).strip('"').strip("'")
        return None

    def _extract_arrow(self, tree: Tree) -> str:
        """Extract arrow from tree"""
        for child in tree.children:
            if isinstance(child, Token) and child.type == 'ARROW_SYM':
                return str(child)
        return None

    def _extract_label(self, tree: Tree) -> str:
        """Extract label from tree"""
        for child in tree.children:
            if isinstance(child, Token):
                return str(child).strip()
        return None

    def _map_visibility(self, symbol: str) -> Visibility:
        """Map visibility symbol to enum"""
        mapping = {
            '+': Visibility.PUBLIC,
            '-': Visibility.PRIVATE,
            '#': Visibility.PROTECTED,
            '~': Visibility.PACKAGE
        }
        return mapping.get(symbol, Visibility.PUBLIC)

    def _arrow_to_type(self, arrow: str) -> tuple:
        """
        Map arrow to relationship type and direction
        Returns:  (RelationshipType, reversed:  bool)
        """
        # Left-pointing arrows (need to reverse source/target)
        if arrow in ["<|--", "<|.."]:
            return (RelationshipType.INHERITANCE, True)
        elif arrow in ["<--", "<.."]:
            return (RelationshipType.ASSOCIATION, True)
        elif arrow in ["--*"]:
            return (RelationshipType.COMPOSITION, True)
        elif arrow in ["--o"]:
            return (RelationshipType.AGGREGATION, True)

        # Right-pointing arrows (normal direction)
        elif arrow in ["--|>", "..|>"]:
            return (RelationshipType.INHERITANCE, False)
        elif arrow in ["-->", "..>"]:
            return (RelationshipType.ASSOCIATION, False)
        elif arrow in ["*--"]:
            return (RelationshipType.COMPOSITION, False)
        elif arrow in ["o--"]:
            return (RelationshipType.AGGREGATION, False)

        # Bidirectional or undirected
        elif arrow in ["--", ".."]:
            return (RelationshipType.ASSOCIATION, False)

        else:
            return (RelationshipType.ASSOCIATION, False)


class ClassDiagramParser(AbstractDiagramParser):
    """Main PlantUML parser interface"""

    def __init__(self):
        self.parser = Lark(PLANTUML_GRAMMAR, parser='lalr', start='start')
        self.transformer = PlantUMLTransformer()

    def parse(self, content: str) -> Diagram:
        """Parse PlantUML content and return Diagram object"""
        try:

            self.transformer.reset()

            # Clean content
            content = self._preprocess(content)

            # Parse
            tree = self.parser.parse(content)

            # Debug: print tree structure
            # print("Parse tree:", tree. pretty())

            # Transform
            diagram = self.transformer.transform(tree)

            return diagram

        except Exception as e:
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to parse PlantUML:  {str(e)}")

    def supports_diagram_type(self, diagram_type: str) -> bool:  # ADD THIS METHOD
        """Check if parser supports given diagram type"""
        return diagram_type.lower() == "class"

    def _preprocess(self, content: str) -> str:
        """Clean and prepare content for parsing"""
        # Remove @startuml and @enduml
        content = re.sub(r'@startuml.*?\n', '', content, flags=re.IGNORECASE)
        content = re.sub(r'@enduml.*?\n', '', content, flags=re.IGNORECASE)

        # Remove single-line comments
        content = re.sub(r"'.*?$", '', content, flags=re.MULTILINE)

        # STEP 1: Remove ALL spaces within and around arrows first
        content = re.sub(r'\s*<\|\s*--\s*', ' <|--', content)
        content = re.sub(r'\s*<\|\s*\.\.\s*', '<|..', content)
        content = re.sub(r'\s*--\s*\|>\s*', '--|>', content)
        content = re.sub(r'\s*\.\.\s*\|>\s*', '..|>', content)
        content = re.sub(r'\s*\*\s*--\s*', '*--', content)
        content = re.sub(r'\s*--\s*\*\s*', '--*', content)
        content = re.sub(r'\s*o\s*--\s*', 'o--', content)
        content = re.sub(r'\s*--\s*o\s*', '--o', content)
        content = re.sub(r'\s*--\s*>\s*', '-->', content)
        content = re.sub(r'\s*<\s*--\s*', '<--', content)
        content = re.sub(r'\s*\.\.\s*>\s*', '..>', content)
        content = re.sub(r'\s*<\s*\.\.\s*', '<..', content)

        # Remove empty lines
        content = '\n'.join(line for line in content.split('\n') if line.strip())

        return content