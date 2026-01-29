# app/parsers/puml/class_diagram_parser.py

from lark import Lark, Transformer, Token, Tree
from app.schemas.class_diagram_schema import (
    Diagram, Class, Attribute, Method, Relationship,
    Visibility, RelationshipType
)
from app.parsers.base_parser import AbstractDiagramParser
from typing import List, Dict, Any
import re

# PlantUML Grammar - FIXED to handle both param formats
PLANTUML_GRAMMAR = r"""
    start: statement+

    statement: class_def
             | relationship

    class_def: CLASS_KW NAME class_body?
             | INTERFACE_KW NAME class_body?
             | ABSTRACT_KW CLASS_KW NAME class_body?

    class_body: "{" member* "}"

    member: attribute
          | method

    attribute: visibility? NAME ":" NAME    -> attribute_with_type
             | visibility? NAME              -> attribute_no_type

    method: visibility? NAME "(" params? ")" (":" NAME)?

    params: param ("," param)*
          |

    param: NAME NAME        -> param_type_name
         | NAME ":" NAME    -> param_name_type
         | NAME             -> param_name_only

    relationship: NAME mult? arrow mult? NAME label?

    mult: QUOTED_STRING

    arrow: ARROW_TOKEN
    ARROW_TOKEN: "<|--" | "--|>" | "<|.." | "..|>" | "*--" | "--*" | "o--" | "--o" | "-->" | "<--" | "..>" | "<.." | "--" | ".."

    label: ":" LABEL_TEXT
    LABEL_TEXT: /[^\n]+/

    visibility: VISIBILITY_TOKEN
    VISIBILITY_TOKEN: "+" | "-" | "#" | "~"

    CLASS_KW: "class"i
    INTERFACE_KW: "interface"i
    ABSTRACT_KW: "abstract"i
    QUOTED_STRING: "\"" /[^"]+/ "\""
    NAME: /[A-Za-z_][A-Za-z0-9_]*/

    %import common.WS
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

        for item in items:
            if isinstance(item, Token):
                if item.type == 'ABSTRACT_KW':
                    is_abstract = True
                elif item.type == 'INTERFACE_KW':
                    is_interface = True
                elif item.type == 'CLASS_KW':
                    pass
                elif item.type == 'NAME':
                    if class_name is None:
                        class_name = str(item)
            elif isinstance(item, (Attribute, Method)):
                members.append(item)
            elif isinstance(item, list):
                members.extend(item)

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

    def class_body(self, items):
        """Return list of members"""
        return [item for item in items if item is not None]

    def visibility(self, items):
        """Extract visibility token"""
        if items and isinstance(items[0], Token):
            return str(items[0])
        return None

    def params(self, items):
        """Parse method parameters - returns list of params"""
        return [item for item in items if item is not None]

    def param_type_name(self, items):
        """Parse parameter: TYPE NAME"""
        if len(items) >= 2:
            param_type = str(items[0])
            param_name = str(items[1])
            return {'name': param_name, 'type': param_type}
        return None

    def param_name_type(self, items):
        """Parse parameter: NAME : TYPE"""
        if len(items) >= 2:
            param_name = str(items[0])
            param_type = str(items[1])
            return {'name': param_name, 'type': param_type}
        return None

    def param_name_only(self, items):
        """Parse parameter: NAME"""
        if items:
            param_name = str(items[0])
            return {'name': param_name, 'type': None}
        return None

    def member(self, items):
        """Return the member (attribute or method)"""
        return items[0] if items else None

    def attribute_with_type(self, items):
        """Parse attribute with type: visibility? NAME : NAME"""
        visibility = Visibility.PRIVATE
        name = None
        attr_type = None

        for item in items:
            if isinstance(item, str) and item in ['+', '-', '#', '~']:
                visibility = self._map_visibility(item)
            elif isinstance(item, Token) and item.type == 'NAME':
                if name is None:
                    name = str(item)
                else:
                    attr_type = str(item)

        return Attribute(name=name, type=attr_type, visibility=visibility)

    def attribute_no_type(self, items):
        """Parse attribute without type: visibility? NAME"""
        visibility = Visibility.PRIVATE
        name = None

        for item in items:
            if isinstance(item, str) and item in ['+', '-', '#', '~']:
                visibility = self._map_visibility(item)
            elif isinstance(item, Token) and item.type == 'NAME':
                name = str(item)

        return Attribute(name=name, type="Object", visibility=visibility)

    def method(self, items):
        """Parse method"""
        visibility = Visibility.PUBLIC
        name = None
        return_type = None
        params = []

        for item in items:
            if isinstance(item, str) and item in ['+', '-', '#', '~']:
                visibility = self._map_visibility(item)
            elif isinstance(item, Token) and item.type == 'NAME':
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

    def mult(self, items):
        """Extract multiplicity"""
        if items and isinstance(items[0], Token) and items[0].type == 'QUOTED_STRING':
            return str(items[0]).strip('"').strip("'")
        return None

    def arrow(self, items):
        """Extract arrow token"""
        if items and isinstance(items[0], Token):
            return str(items[0])
        return None

    def label(self, items):
        """Extract label text"""
        if items:
            for item in items:
                if isinstance(item, Token) and item.type == 'LABEL_TEXT':
                    return str(item)
        return None

    def relationship(self, items):
        """Parse relationship"""
        source = None
        source_mult = None
        arrow_type = None
        target_mult = None
        target = None
        label_text = None

        for item in items:
            if isinstance(item, Token) and item.type == 'NAME':
                if source is None:
                    source = str(item)
                else:
                    target = str(item)
            elif isinstance(item, str):
                if arrow_type is None and item in ["<|--", "--|>", "<|..", "..|>", "*--", "--*",
                                                   "o--", "--o", "-->", "<--", "..>", "<..", "--", ".."]:
                    arrow_type = item
                elif source_mult is None and source is not None and arrow_type is None:
                    source_mult = item
                elif target_mult is None and arrow_type is not None and target is not None:
                    target_mult = item
                else:
                    label_text = item

        if not source or not target:
            return None

        self._ensure_class_exists(source)
        self._ensure_class_exists(target)

        rel_type_info = self._arrow_to_type(arrow_type) if arrow_type else (RelationshipType.ASSOCIATION, False)

        if isinstance(rel_type_info, tuple):
            rel_type, is_reversed = rel_type_info
        else:
            rel_type = rel_type_info
            is_reversed = False

        if is_reversed:
            source, target = target, source
            source_mult, target_mult = target_mult, source_mult

        rel = Relationship(
            source=source,
            target=target,
            type=rel_type,
            source_multiplicity=source_mult,
            target_multiplicity=target_mult,
            label=label_text
        )

        self.relationships.append(rel)
        return rel

    def _ensure_class_exists(self, class_name: str):
        """Create class if it doesn't exist (for relationships to undeclared classes)"""
        if not any(c.name == class_name for c in self.classes):
            cls = Class(
                name=class_name,
                attributes=[],
                methods=[],
                is_abstract=False,
                is_interface=False
            )
            self.classes.append(cls)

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
        """Map arrow to relationship type and direction"""
        # Left-pointing arrows
        if arrow in ["<|--", "<|.."]:
            return (RelationshipType.INHERITANCE, True)
        elif arrow in ["<--"]:
            return (RelationshipType.ASSOCIATION, True)
        elif arrow in ["<.."]:
            return (RelationshipType.DEPENDENCY, True)
        elif arrow in ["--*"]:
            return (RelationshipType.COMPOSITION, True)
        elif arrow in ["--o"]:
            return (RelationshipType.AGGREGATION, True)

        # Right-pointing arrows
        elif arrow in ["--|>", "..|>"]:
            return (RelationshipType.INHERITANCE, False)
        elif arrow in ["-->"]:
            return (RelationshipType.ASSOCIATION, False)
        elif arrow in ["..>"]:
            return (RelationshipType.DEPENDENCY, False)
        elif arrow in ["*--"]:
            return (RelationshipType.COMPOSITION, False)
        elif arrow in ["o--"]:
            return (RelationshipType.AGGREGATION, False)

        # Bidirectional
        elif arrow in ["--"]:
            return (RelationshipType.ASSOCIATION, False)
        elif arrow in [".."]:
            return (RelationshipType.DEPENDENCY, False)
        else:
            return (RelationshipType.ASSOCIATION, False)


class ClassDiagramParser(AbstractDiagramParser):
    """Main PlantUML parser interface"""

    def __init__(self):
        try:
            self.parser = Lark(PLANTUML_GRAMMAR, parser='lalr', start='start', maybe_placeholders=False)
        except Exception:
            self.parser = Lark(PLANTUML_GRAMMAR, parser='earley', start='start')

        self.transformer = PlantUMLTransformer()

    def parse(self, content: str) -> Diagram:
        """Parse PlantUML content and return Diagram object"""
        try:
            self.transformer.reset()
            content = self._preprocess(content)
            tree = self.parser.parse(content)
            diagram = self.transformer.transform(tree)
            return diagram
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to parse PlantUML: {str(e)}")

    def supports_diagram_type(self, diagram_type: str) -> bool:
        return diagram_type.lower() == "class"

    def _preprocess(self, content: str) -> str:
        """Clean and prepare content for parsing"""
        content = re.sub(r'@startuml.*?\n', '', content, flags=re.IGNORECASE)
        content = re.sub(r'@enduml.*?\n?', '', content, flags=re.IGNORECASE)
        content = re.sub(r"'.*?$", '', content, flags=re.MULTILINE)

        # Normalize arrows
        content = re.sub(r'\s*<\|\s*--\s*', ' <|-- ', content)
        content = re.sub(r'\s*<\|\s*\.\.\s*', ' <|.. ', content)
        content = re.sub(r'\s*--\s*\|>\s*', ' --|> ', content)
        content = re.sub(r'\s*\.\.\s*\|>\s*', ' ..|> ', content)
        content = re.sub(r'\s*\*\s*--\s*', ' *-- ', content)
        content = re.sub(r'\s*--\s*\*\s*', ' --* ', content)
        content = re.sub(r'\s*o\s*--\s*', ' o-- ', content)
        content = re.sub(r'\s*--\s*o\s*', ' --o ', content)
        content = re.sub(r'\s*--\s*>\s*', ' --> ', content)
        content = re.sub(r'\s*<\s*--\s*', ' <-- ', content)
        content = re.sub(r'\s*\.\.\s*>\s*', ' ..> ', content)
        content = re.sub(r'\s*<\s*\.\.\s*', ' <.. ', content)

        content = '\n'.join(line for line in content.split('\n') if line.strip())
        return content