# app/parsers/mermaid/mermaid_class_diagram_parser.py

from lark import Lark, Transformer, Token
from app.schemas.class_diagram_schema import (
    Diagram, Class, Attribute, Method, Relationship,
    Visibility, RelationshipType
)
from app.parsers.base_parser import AbstractDiagramParser
from typing import List

# Mermaid Class Diagram Grammar
MERMAID_CLASS_GRAMMAR = r"""
    start: statement*

    statement: diagram_directive
             | relationship_stmt
             | class_member_external
             | class_decl

    diagram_directive: "classDiagram"

    class_decl: "class" NAME class_body?

    class_body: "{" class_member_internal* "}"

    class_member_internal: visibility? NAME "(" param_list ")" NAME?  -> method
                         | visibility? NAME NAME                       -> attribute

    class_member_external: NAME ":" visibility? NAME "(" param_list ")" NAME? -> external_method
                         | NAME ":" visibility? NAME NAME                      -> external_attribute

    relationship_stmt: NAME arrow NAME (":" label)?

    arrow: "<|--" | "--|>" | "*--" | "--*" | "o--" | "--o" 
         | "-->" | "<--" | "..>" | "<.." | "--"

    param_list: (NAME NAME? ("," NAME NAME?)*)?

    visibility: "+" | "-" | "#" | "~"

    NAME: /[A-Za-z_][A-Za-z0-9_]*/
    label: /[^\n]+/

    COMMENT: /%%[^\n]*/

    %import common.WS
    %ignore WS
    %ignore COMMENT
"""


class MermaidClassTransformer(Transformer):
    """Transform Mermaid syntax into Class Diagram objects"""

    def __init__(self):
        super().__init__()
        self.class_dict = {}
        self.relationships = []

    def reset(self):
        self.class_dict = {}
        self.relationships = []

    def start(self, items):
        return Diagram(
            name="mermaid_class_diagram",
            classes=list(self.class_dict.values()),
            relationships=self.relationships
        )

    def diagram_directive(self, items):
        return None

    def class_decl(self, items):
        """Parse: class ClassName { members }"""
        class_name = None
        members = []

        for item in items:
            if isinstance(item, Token) and item.type == 'NAME':
                class_name = str(item)
                break

        # Collect members
        for item in items:
            if isinstance(item, list):
                members.extend(item)
            elif isinstance(item, (Attribute, Method)):
                members.append(item)

        if class_name:
            self._ensure_class(class_name)
            for member in members:
                if isinstance(member, Attribute):
                    self.class_dict[class_name].attributes.append(member)
                elif isinstance(member, Method):
                    self.class_dict[class_name].methods.append(member)

        return None

    def class_body(self, items):
        return [item for item in items if item is not None]

    def attribute(self, items):
        """Parse: [+/-/#/~] type name"""
        visibility = Visibility.PUBLIC
        names = []

        for item in items:
            if isinstance(item, Token):
                token_value = str(item)
                if token_value in ['+', '-', '#', '~']:
                    visibility = self._str_to_visibility(token_value)
                elif item.type == 'NAME':
                    names.append(token_value)

        type_name = names[0] if len(names) > 0 else "unknown"
        attr_name = names[1] if len(names) > 1 else "unknown"

        return Attribute(name=attr_name, type=type_name, visibility=visibility)

    def method(self, items):
        """Parse: [+/-/#/~] name(params) returnType"""
        visibility = Visibility.PUBLIC
        method_name = "unknown"
        return_type = "void"
        params = []
        names = []

        for item in items:
            if isinstance(item, Token):
                token_value = str(item)
                if token_value in ['+', '-', '#', '~']:
                    visibility = self._str_to_visibility(token_value)
                elif item.type == 'NAME':
                    names.append(token_value)
            elif isinstance(item, list):
                params = item

        if len(names) > 0:
            method_name = names[0]
        if len(names) > 1:
            return_type = names[-1]

        return Method(
            name=method_name,
            parameters=params,
            return_type=return_type,
            visibility=visibility
        )

    def external_attribute(self, items):
        """Parse: ClassName : [+/-/#/~] type name"""
        class_name = None
        visibility = Visibility.PUBLIC
        names = []

        for item in items:
            if isinstance(item, Token):
                token_value = str(item)
                if token_value in ['+', '-', '#', '~']:
                    visibility = self._str_to_visibility(token_value)
                elif item.type == 'NAME':
                    names.append(token_value)

        if len(names) >= 3:
            class_name = names[0]
            type_name = names[1]
            attr_name = names[2]
        elif len(names) >= 2:
            class_name = names[0]
            attr_name = names[1]
            type_name = "unknown"
        else:
            return None

        if class_name:
            self._ensure_class(class_name)
            attr = Attribute(name=attr_name, type=type_name, visibility=visibility)
            self.class_dict[class_name].attributes.append(attr)

        return None

    def external_method(self, items):
        """Parse: ClassName : [+/-/#/~] name(params) returnType"""
        class_name = None
        visibility = Visibility.PUBLIC
        method_name = "unknown"
        return_type = "void"
        params = []
        names = []

        for item in items:
            if isinstance(item, Token):
                token_value = str(item)
                if token_value in ['+', '-', '#', '~']:
                    visibility = self._str_to_visibility(token_value)
                elif item.type == 'NAME':
                    names.append(token_value)
            elif isinstance(item, list):
                params = item

        if len(names) >= 2:
            class_name = names[0]
            method_name = names[1]
        if len(names) >= 3:
            return_type = names[2]

        if class_name:
            self._ensure_class(class_name)
            method = Method(
                name=method_name,
                parameters=params,
                return_type=return_type,
                visibility=visibility
            )
            self.class_dict[class_name].methods.append(method)

        return None

    def param_list(self, items):
        """Parse parameters"""
        params = []
        current_type = None

        for item in items:
            if isinstance(item, Token) and item.type == 'NAME':
                name = str(item)
                if current_type is None:
                    current_type = name
                else:
                    params.append(f"{current_type} {name}")
                    current_type = None

        if current_type:
            params.append(current_type)

        return params

    def relationship_stmt(self, items):
        """Parse: ClassName arrow ClassName [: label]"""
        source = None
        target = None
        arrow_type = None
        label_text = None

        for item in items:
            if isinstance(item, Token):
                if item.type == 'NAME':
                    if source is None:
                        source = str(item)
                    else:
                        target = str(item)
                else:
                    # Arrow or label
                    token_value = str(item)
                    if arrow_type is None and token_value in ['<|--', '--|>', '*--', '--*', 'o--', '--o', '-->', '<--',
                                                              '..>', '<..', '--']:
                        arrow_type = token_value
                    else:
                        label_text = token_value

        if source and target:
            self._ensure_class(source)
            self._ensure_class(target)

            rel_type = self._arrow_to_relationship_type(arrow_type)

            rel = Relationship(
                source=source,
                target=target,
                type=rel_type,
                label=label_text
            )
            self.relationships.append(rel)

        return None

    def _ensure_class(self, class_name: str):
        if class_name not in self.class_dict:
            self.class_dict[class_name] = Class(
                name=class_name,
                attributes=[],
                methods=[],
                is_abstract=False,
                is_interface=False
            )

    def _str_to_visibility(self, vis_str: str) -> Visibility:
        mapping = {
            "+": Visibility.PUBLIC,
            "-": Visibility.PRIVATE,
            "#": Visibility.PROTECTED,
            "~": Visibility.PACKAGE
        }
        return mapping.get(vis_str, Visibility.PUBLIC)

    def _arrow_to_relationship_type(self, arrow_str: str) -> RelationshipType:
        mapping = {
            "<|--": RelationshipType.INHERITANCE,
            "--|>": RelationshipType.INHERITANCE,
            "*--": RelationshipType.COMPOSITION,
            "--*": RelationshipType.COMPOSITION,
            "o--": RelationshipType.AGGREGATION,
            "--o": RelationshipType.AGGREGATION,
            "-->": RelationshipType.ASSOCIATION,
            "<--": RelationshipType.ASSOCIATION,
            "..>": RelationshipType.DEPENDENCY,
            "<..": RelationshipType.DEPENDENCY,
            "--": RelationshipType.ASSOCIATION
        }
        return mapping.get(arrow_str, RelationshipType.ASSOCIATION)


class MermaidClassDiagramParser(AbstractDiagramParser):
    """Parser for Mermaid class diagrams"""

    def __init__(self):
        # Use Earley parser - handles ambiguous grammars better
        self.parser = Lark(MERMAID_CLASS_GRAMMAR, start='start', parser='earley')
        self.transformer = MermaidClassTransformer()

    def parse(self, content: str) -> Diagram:
        """Parse Mermaid class diagram content"""
        content = self._preprocess(content)

        try:
            tree = self.parser.parse(content)
            self.transformer.reset()
            diagram = self.transformer.transform(tree)
            return diagram
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to parse Mermaid class diagram: {str(e)}")

    def _preprocess(self, content: str) -> str:
        """Clean up Mermaid content"""
        # Remove leading/trailing whitespace from each line
        lines = [line.strip() for line in content.split('\n')]
        # Remove empty lines
        lines = [line for line in lines if line]
        return '\n'.join(lines)

    def supports_diagram_type(self, diagram_type: str) -> bool:
        return diagram_type.lower() == 'class'