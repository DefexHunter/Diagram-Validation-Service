from lark import Lark, Transformer, Token
from app.schemas.class_diagram_schema import (
    Diagram, Class, Attribute, Method, Relationship,
    Visibility, RelationshipType
)
from app.parsers.base_parser import AbstractDiagramParser
from typing import List
import re

# Mermaid Class Diagram Grammar
MERMAID_CLASS_GRAMMAR = r"""
    start: statement+

    statement: class_def
             | relationship
             | class_member

    class_def: "classDiagram"                    -> classDiagram_directive
             | "class" NAME                      -> simple_class
             | "class" NAME "{" "}"              -> empty_class
             | "class" NAME "~" NAME "~"         -> generic_class
             | "class" NAME "{" member_block "}" -> class_with_members

    member_block: member+

    member: visibility? type_prefix? NAME NAME  -> attribute_member
          | visibility? NAME "(" params? ")" return_type? -> method_member

    class_member: NAME ":" visibility? type_prefix? NAME NAME           -> standalone_attribute
                | NAME ":" visibility? NAME "(" params? ")" return_type? -> standalone_method

    relationship: NAME cardinality? arrow cardinality? NAME label?

    arrow: INHERITANCE_ARROW | COMPOSITION_ARROW | AGGREGATION_ARROW 
         | ASSOCIATION_ARROW | LINK_ARROW | DEPENDENCY_ARROW

    cardinality: QUOTED_STRING

    label: ":" LABEL_TEXT

    visibility: VISIBILITY_SYM

    type_prefix: "~" | "$"  // ~ for generic, $ for static

    return_type: ":" NAME
               | NAME       // Mermaid allows both styles

    params: param ("," param)*
    param: NAME NAME?       // type name or just name

    INHERITANCE_ARROW: "<|--" | "--|>"
    COMPOSITION_ARROW: "*--" | "--*"
    AGGREGATION_ARROW: "o--" | "--o"
    ASSOCIATION_ARROW: "-->" | "<--"
    LINK_ARROW: "--"
    DEPENDENCY_ARROW: "..>" | "<.."

    VISIBILITY_SYM: "+" | "-" | "#" | "~"

    QUOTED_STRING: "\\"" /[^"]+/ "\\""
    LABEL_TEXT: /[^\n]+/
    NAME: /[A-Za-z_][A-Za-z0-9_]*/

    %import common.WS
    %ignore WS
    %ignore /%%[^\n]*/  // Mermaid comments
"""


class MermaidClassTransformer(Transformer):
    """Transform Mermaid syntax into Class Diagram objects"""

    def __init__(self):
        super().__init__()
        self.classes: List[Class] = []
        self.relationships: List[Relationship] = []
        self.current_class_name = None
        self.class_dict = {}  # Track classes by name

    def reset(self):
        self.classes = []
        self.relationships = []
        self.current_class_name = None
        self.class_dict = {}

    def start(self, items):
        return Diagram(
            name="mermaid_class_diagram",
            classes=list(self.class_dict.values()),
            relationships=self.relationships
        )

    def classDiagram_directive(self, items):
        """Ignore classDiagram keyword"""
        return None

    def simple_class(self, items):
        """class ClassName"""
        class_name = str(items[0])
        self._ensure_class(class_name)
        return None

    def empty_class(self, items):
        """class ClassName {}"""
        class_name = str(items[0])
        self._ensure_class(class_name)
        return None

    def generic_class(self, items):
        """class ClassName~T~"""
        class_name = str(items[0]) + "~" + str(items[1]) + "~"
        self._ensure_class(class_name)
        return None

    def class_with_members(self, items):
        """class ClassName { members }"""
        class_name = str(items[0])
        self.current_class_name = class_name
        self._ensure_class(class_name)

        # Members are processed by member_block
        members = items[1] if len(items) > 1 else []
        if members:
            for member in members:
                if isinstance(member, Attribute):
                    self.class_dict[class_name].attributes.append(member)
                elif isinstance(member, Method):
                    self.class_dict[class_name].methods.append(member)

        self.current_class_name = None
        return None

    def member_block(self, items):
        """Return list of members"""
        return [item for item in items if item is not None]

    def attribute_member(self, items):
        """Parse attribute inside class block"""
        visibility = Visibility.PUBLIC
        type_name = None
        attr_name = None
        is_static = False

        for item in items:
            if isinstance(item, Token):
                if item.type == 'VISIBILITY_SYM':
                    visibility = self._parse_visibility(str(item))
                elif item.type == 'NAME':
                    if type_name is None:
                        type_name = str(item)
                    else:
                        attr_name = str(item)
            elif isinstance(item, str):
                if item == '$':
                    is_static = True

        return Attribute(
            name=attr_name or "unknown",
            type=type_name or "unknown",
            visibility=visibility
        )

    def method_member(self, items):
        """Parse method inside class block"""
        visibility = Visibility.PUBLIC
        method_name = None
        return_type = None
        params = []

        for item in items:
            if isinstance(item, Token):
                if item.type == 'VISIBILITY_SYM':
                    visibility = self._parse_visibility(str(item))
                elif item.type == 'NAME':
                    if method_name is None:
                        method_name = str(item)
                    else:
                        return_type = str(item)
            elif isinstance(item, list):
                params = item

        return Method(
            name=method_name or "unknown",
            parameters=params,
            return_type=return_type or "void",
            visibility=visibility
        )

    def standalone_attribute(self, items):
        """ClassName : +int count"""
        class_name = str(items[0])
        self._ensure_class(class_name)

        visibility = Visibility.PUBLIC
        type_name = None
        attr_name = None

        for item in items[1:]:
            if isinstance(item, Token):
                if item.type == 'VISIBILITY_SYM':
                    visibility = self._parse_visibility(str(item))
                elif item.type == 'NAME':
                    if type_name is None:
                        type_name = str(item)
                    else:
                        attr_name = str(item)

        attr = Attribute(
            name=attr_name or "unknown",
            type=type_name or "unknown",
            visibility=visibility
        )

        self.class_dict[class_name].attributes.append(attr)
        return None

    def standalone_method(self, items):
        """ClassName : +getCount() int"""
        class_name = str(items[0])
        self._ensure_class(class_name)

        visibility = Visibility.PUBLIC
        method_name = None
        return_type = None
        params = []

        for item in items[1:]:
            if isinstance(item, Token):
                if item.type == 'VISIBILITY_SYM':
                    visibility = self._parse_visibility(str(item))
                elif item.type == 'NAME':
                    if method_name is None:
                        method_name = str(item)
                    else:
                        return_type = str(item)
            elif isinstance(item, list):
                params = item

        method = Method(
            name=method_name or "unknown",
            parameters=params,
            return_type=return_type or "void",
            visibility=visibility
        )

        self.class_dict[class_name].methods.append(method)
        return None

    def relationship(self, items):
        """Parse relationship between classes"""
        source = str(items[0])
        target = None
        arrow_type = None
        label = None

        self._ensure_class(source)

        for item in items[1:]:
            if isinstance(item, Token):
                if item.type in ['INHERITANCE_ARROW', 'COMPOSITION_ARROW', 'AGGREGATION_ARROW',
                                 'ASSOCIATION_ARROW', 'LINK_ARROW', 'DEPENDENCY_ARROW']:
                    arrow_type = str(item)
                elif item.type == 'NAME':
                    target = str(item)
                elif item.type == 'LABEL_TEXT':
                    label = str(item)

        if target:
            self._ensure_class(target)
            rel_type = self._parse_relationship_type(arrow_type)

            rel = Relationship(
                source=source,
                target=target,
                type=rel_type,
                label=label
            )
            self.relationships.append(rel)

        return None

    def _ensure_class(self, class_name: str):
        """Create class if it doesn't exist"""
        if class_name not in self.class_dict:
            cls = Class(
                name=class_name,
                attributes=[],
                methods=[],
                is_abstract=False,
                is_interface=False
            )
            self.class_dict[class_name] = cls

    def _parse_visibility(self, symbol: str) -> Visibility:
        mapping = {
            '+': Visibility.PUBLIC,
            '-': Visibility.PRIVATE,
            '#': Visibility.PROTECTED,
            '~': Visibility.PACKAGE
        }
        return mapping.get(symbol, Visibility.PUBLIC)

    def _parse_relationship_type(self, arrow: str) -> RelationshipType:
        """Map Mermaid arrows to relationship types"""
        mapping = {
            '<|--': RelationshipType.INHERITANCE,
            '--|>': RelationshipType.INHERITANCE,
            '*--': RelationshipType.COMPOSITION,
            '--*': RelationshipType.COMPOSITION,
            'o--': RelationshipType.AGGREGATION,
            '--o': RelationshipType.AGGREGATION,
            '-->': RelationshipType.ASSOCIATION,
            '<--': RelationshipType.ASSOCIATION,
            '--': RelationshipType.ASSOCIATION,
            '..>': RelationshipType.DEPENDENCY,
            '<..': RelationshipType.DEPENDENCY,
        }
        return mapping.get(arrow, RelationshipType.ASSOCIATION)


class MermaidClassDiagramParser(AbstractDiagramParser):
    """Parser for Mermaid class diagrams"""

    def __init__(self):
        self.parser = Lark(MERMAID_CLASS_GRAMMAR, start='start', parser='lalr')
        self.transformer = MermaidClassTransformer()

    def parse(self, content: str) -> Diagram:
        """Parse Mermaid class diagram content"""
        # Clean content
        content = self._preprocess(content)

        try:
            tree = self.parser.parse(content)
            self.transformer.reset()
            diagram = self.transformer.transform(tree)
            return diagram
        except Exception as e:
            raise ValueError(f"Failed to parse Mermaid class diagram: {str(e)}")

    def _preprocess(self, content: str) -> str:
        """Clean up Mermaid content"""
        # Remove extra whitespace
        lines = [line.strip() for line in content.split('\n')]
        # Remove empty lines
        lines = [line for line in lines if line and not line.startswith('%%')]
        return '\n'.join(lines)

    def supports_diagram_type(self, diagram_type: str) -> bool:
        return diagram_type.lower() == 'class'