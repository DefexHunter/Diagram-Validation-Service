from lark import Lark, Transformer
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.sequence_diagram_schema import *

SEQUENCE_GRAMMAR = r"""
    start: statement+

    statement: participant_def
             | message
             | activation
             | note

    participant_def:  PARTICIPANT_KW NAME (AS NAME)?
                   | ACTOR_KW NAME

    message: NAME arrow NAME ":" label

    arrow: SYNC_ARROW | ASYNC_ARROW | RETURN_ARROW | CREATE_ARROW

    activation: ACTIVATE_KW NAME
              | DEACTIVATE_KW NAME

    note: NOTE_KW position NAME ":" label

    position:  LEFT_KW | RIGHT_KW | OVER_KW
    label: /[^\n]+/

    PARTICIPANT_KW: "participant"i
    ACTOR_KW: "actor"i
    AS: "as"i
    ACTIVATE_KW: "activate"i
    DEACTIVATE_KW: "deactivate"i
    NOTE_KW: "note"i
    LEFT_KW: "left"i
    RIGHT_KW: "right"i
    OVER_KW: "over"i

    SYNC_ARROW: "->"
    ASYNC_ARROW: "->>"
    RETURN_ARROW:  "-->"
    CREATE_ARROW:  "->*"

    NAME: /[A-Za-z_][A-Za-z0-9_]*/

    %import common.WS
    %ignore WS
    %ignore /@startuml/
    %ignore /@enduml/
"""


class SequenceDiagramTransformer(Transformer):
    """Transform parsed tree into SequenceDiagram objects"""

    def __init__(self):
        self.participants = []
        self.messages = []
        self.activations = []
        self.notes = []
        self.line_number = 0

    def reset(self):
        self.participants = []
        self.messages = []
        self.activations = []
        self.notes = []
        self.line_number = 0

    # Transform methods here...


class SequenceDiagramParser(AbstractDiagramParser):
    def __init__(self):
        self.parser = Lark(SEQUENCE_GRAMMAR, parser='lalr', start='start')
        self.transformer = SequenceDiagramTransformer()

    def parse(self, content: str) -> SequenceDiagram:
        self.transformer.reset()
        tree = self.parser.parse(content)
        return self.transformer.transform(tree)

    def supports_diagram_type(self, diagram_type: str) -> bool:
        return diagram_type.lower() == "sequence"