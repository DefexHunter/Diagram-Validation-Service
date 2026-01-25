from lark import Lark, Transformer, Token, Tree
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.sequence_diagram_schema import *
import re

SEQUENCE_GRAMMAR = r"""
    start: statement+

    statement:   participant_def
             | message
             | activation
             | note

    participant_def:  PARTICIPANT_KW NAME (AS NAME)?
                   | ACTOR_KW NAME (AS NAME)?

    message: NAME arrow NAME ":" label    -> message_with_label
           | NAME arrow NAME ":"          -> message_empty_label  
           | NAME arrow NAME              -> message_no_label

    arrow:  SYNC_ARROW | ASYNC_ARROW | RETURN_ARROW | CREATE_ARROW

    activation: ACTIVATE_KW NAME
              | DEACTIVATE_KW NAME

    note: NOTE_KW position OF_KW NAME ":" label
        | NOTE_KW position NAME ":" label
        | NOTE_KW OVER_KW NAME ":" label

    position: LEFT_KW | RIGHT_KW

    label:  LABEL_TEXT

    PARTICIPANT_KW: "participant"i
    ACTOR_KW:  "actor"i
    AS:  "as"i
    ACTIVATE_KW: "activate"i
    DEACTIVATE_KW: "deactivate"i
    NOTE_KW: "note"i
    LEFT_KW: "left"i
    RIGHT_KW: "right"i
    OVER_KW: "over"i
    OF_KW: "of"i

    SYNC_ARROW: "->"
    ASYNC_ARROW: "->>"
    RETURN_ARROW: "-->"
    CREATE_ARROW:  "->*"

    NAME:   /[A-Za-z_][A-Za-z0-9_]*/
    LABEL_TEXT. 2: /[^\n]+/

    %import common.WS
    %ignore WS
    %ignore /@startuml/
    %ignore /@enduml/
    %ignore /'[^\n]*/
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

    def start(self, items):
        """Create final SequenceDiagram object"""
        return SequenceDiagram(
            name="sequence_diagram",
            participants=self.participants,
            messages=self.messages,
            activations=self.activations,
            notes=self.notes
        )

    def participant_def(self, items):
        """Parse participant or actor definition"""
        name = None
        alias = None
        stereotype = None

        for item in items:
            if isinstance(item, Token):
                if item.type == 'ACTOR_KW':
                    stereotype = 'actor'
                elif item.type == 'PARTICIPANT_KW':
                    stereotype = 'participant'
                elif item.type == 'NAME':
                    if name is None:
                        name = str(item)
                    else:
                        alias = str(item)

        participant = Participant(
            name=name,
            alias=alias,
            stereotype=stereotype
        )

        self.participants.append(participant)
        return participant

    def message_with_label(self, items):
        """Handle message with label"""
        return self._build_message(items)

    def message_empty_label(self, items):
        """Handle message with colon but no label"""
        return self._build_message(items, force_empty_label=True)

    def message_no_label(self, items):
        """Handle message without colon"""
        return self._build_message(items, force_empty_label=True)

    def _build_message(self, items, force_empty_label=False):
        """Build message from items"""
        from_participant = None
        to_participant = None
        arrow_type = None
        label = None

        for item in items:
            if isinstance(item, Token):
                if item.type == 'NAME':
                    if from_participant is None:
                        from_participant = str(item)
                    else:
                        to_participant = str(item)
                elif item.type in ['SYNC_ARROW', 'ASYNC_ARROW', 'RETURN_ARROW', 'CREATE_ARROW']:
                    arrow_type = str(item)
                elif item.type == 'LABEL_TEXT':
                    label = str(item).strip()
            elif isinstance(item, Tree):
                if item.data == 'arrow':
                    for child in item.children:
                        if isinstance(child, Token):
                            arrow_type = str(child)
                elif item.data == 'label':
                    label = self._extract_label(item)

        if force_empty_label:
            label = ""

        message_type = self._arrow_to_message_type(arrow_type)
        self.line_number += 1

        message = Message(
            from_participant=from_participant or "Unknown",
            to_participant=to_participant or "Unknown",
            label=label or "",
            message_type=message_type,
            sequence_number=self.line_number
        )

        self.messages.append(message)
        return message

    def activation(self, items):
        """Parse activation/deactivation"""
        participant = None
        is_activate = False

        for item in items:
            if isinstance(item, Token):
                if item.type == 'ACTIVATE_KW':
                    is_activate = True
                elif item.type == 'DEACTIVATE_KW':
                    is_activate = False
                elif item.type == 'NAME':
                    participant = str(item)

        if participant:
            if is_activate:
                activation = ActivationBox(
                    participant=participant,
                    start_line=self.line_number,
                    end_line=-1  # To be determined later
                )
                self.activations.append(activation)

        return None

    def note(self, items):
        """Parse note"""
        position = None
        participant = None
        content = None

        for item in items:
            if isinstance(item, Token):
                if item.type in ['LEFT_KW', 'RIGHT_KW', 'OVER_KW']:
                    position = str(item).lower()
                elif item.type == 'NAME':
                    participant = str(item)
                elif item.type == 'LABEL_TEXT':
                    content = str(item).strip()
            elif isinstance(item, Tree):
                if item.data == 'position':
                    for child in item.children:
                        if isinstance(child, Token):
                            position = str(child).lower()
                elif item.data == 'label':
                    content = self._extract_label(item)

        note = Note(
            content=content or "",
            position=position or "right",
            participant=participant
        )

        self.notes.append(note)
        return note

    def label(self, items):
        """Return label tree for later extraction"""
        return Tree('label', items)

    def _extract_label(self, tree: Tree) -> str:
        """Extract label text from tree"""
        for child in tree.children:
            if isinstance(child, Token):
                return str(child).strip()
        return ""

    def _arrow_to_message_type(self, arrow: str) -> MessageType:
        """Map arrow symbol to MessageType enum"""
        if not arrow:
            return MessageType.SYNC
        mapping = {
            '->': MessageType.SYNC,
            '->>': MessageType.ASYNC,
            '-->': MessageType.RETURN,
            '->*': MessageType.CREATE
        }
        return mapping.get(arrow, MessageType.SYNC)


class SequenceDiagramParser(AbstractDiagramParser):
    """Parser for PlantUML sequence diagrams"""

    def __init__(self):
        self.parser = Lark(SEQUENCE_GRAMMAR, parser='lalr', start='start')
        self.transformer = SequenceDiagramTransformer()

    def parse(self, content: str) -> SequenceDiagram:
        """Parse sequence diagram content"""
        try:
            self.transformer.reset()

            # Preprocess content
            content = self._preprocess(content)

            # Parse
            tree = self.parser.parse(content)

            # Transform
            diagram = self.transformer.transform(tree)

            return diagram

        except Exception as e:
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to parse sequence diagram: {str(e)}")

    def supports_diagram_type(self, diagram_type: str) -> bool:
        """Check if parser supports given diagram type"""
        return diagram_type.lower() == "sequence"

    def _preprocess(self, content: str) -> str:
        """Clean and prepare content for parsing"""
        # Remove comments
        content = re.sub(r"'.*?$", '', content, flags=re.MULTILINE)

        # Remove empty lines
        content = '\n'.join(line for line in content.split('\n') if line.strip())

        return content