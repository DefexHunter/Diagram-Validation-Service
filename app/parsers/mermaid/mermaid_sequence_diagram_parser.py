# app/parsers/mermaid/mermaid_sequence_diagram_parser.py

from lark import Lark, Transformer, Token
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.sequence_diagram_schema import (
    SequenceDiagram, Participant, Message, MessageType,
    ActivationBox, Note
)
from typing import List
import re

# Mermaid Sequence Diagram Grammar
MERMAID_SEQUENCE_GRAMMAR = r"""
    start: statement*

    statement: diagram_directive
             | participant_stmt
             | message_stmt
             | activation_stmt
             | note_stmt
             | loop_stmt
             | alt_stmt

    diagram_directive: "sequenceDiagram"

    participant_stmt: "participant" NAME
                    | "participant" NAME "as" QUOTED_TEXT
                    | "actor" NAME
                    | "actor" NAME "as" QUOTED_TEXT

    message_stmt: NAME arrow NAME ":" message_text
                | NAME arrow NAME

    arrow: ARROW_TOKEN
    ARROW_TOKEN: "->>" | "-->>" | "-->" | "->>" | "-)" | "--)" | "-x" | "--x" | "->+" | "-->+" | "->>+" | "-->>+" | "->-" | "-->-" | "->>-" | "-->>-"

    activation_stmt: "activate" NAME
                   | "deactivate" NAME

    note_stmt: "Note" note_position NAME ":" note_text
             | "Note" "over" NAME "," NAME ":" note_text
             | "Note" "over" NAME ":" note_text

    note_position: "left of" | "right of"

    loop_stmt: "loop" loop_text statement* "end"
    alt_stmt: "alt" alt_text statement* "else" statement* "end"
              | "alt" alt_text statement* "end"

    message_text: MESSAGE_TEXT
    note_text: MESSAGE_TEXT
    loop_text: MESSAGE_TEXT
    alt_text: MESSAGE_TEXT

    NAME: /[A-Za-z_][A-Za-z0-9_]*/
    QUOTED_TEXT: /[^\n]+/
    MESSAGE_TEXT: /[^\n]+/

    COMMENT: /%%[^\n]*/

    %import common.WS
    %ignore WS
    %ignore COMMENT
"""


class MermaidSequenceTransformer(Transformer):
    """Transform Mermaid sequence syntax into SequenceDiagram objects"""

    def __init__(self):
        super().__init__()
        self.participants = []
        self.messages = []
        self.activations = []
        self.notes = []
        self.sequence_number = 0

    def reset(self):
        self.participants = []
        self.messages = []
        self.activations = []
        self.notes = []
        self.sequence_number = 0

    def start(self, items):
        return SequenceDiagram(
            name="mermaid_sequence_diagram",
            participants=self.participants,
            messages=self.messages,
            activations=self.activations,
            notes=self.notes
        )

    def diagram_directive(self, items):
        return None

    def participant_stmt(self, items):
        """Parse: participant Alice or participant A as Alice"""
        name = None
        alias = None
        stereotype = "participant"

        for item in items:
            if isinstance(item, Token):
                if item.type == 'NAME':
                    if name is None:
                        name = str(item)
                elif item.type == 'QUOTED_TEXT':
                    alias = str(item)
            elif isinstance(item, str):
                if item == "actor":
                    stereotype = "actor"

        # Auto-create participant if doesn't exist
        if name and not any(p.name == name for p in self.participants):
            participant = Participant(
                name=name,
                alias=alias,
                stereotype=stereotype
            )
            self.participants.append(participant)

        return None

    def message_stmt(self, items):
        """Parse: Alice->>Bob: Hello"""
        from_participant = None
        to_participant = None
        arrow_type = None
        label = ""

        for item in items:
            if isinstance(item, Token):
                if item.type == 'NAME':
                    if from_participant is None:
                        from_participant = str(item)
                    else:
                        to_participant = str(item)
            elif isinstance(item, str):
                # Arrow from arrow() method
                if arrow_type is None:
                    arrow_type = item
                else:
                    # Message text
                    label = item

        # Auto-create participants if they don't exist
        if from_participant:
            self._ensure_participant(from_participant)
        if to_participant:
            self._ensure_participant(to_participant)

        message_type = self._arrow_to_message_type(arrow_type)
        self.sequence_number += 1

        message = Message(
            from_participant=from_participant or "Unknown",
            to_participant=to_participant or "Unknown",
            label=label,
            message_type=message_type,
            sequence_number=self.sequence_number
        )

        self.messages.append(message)
        return None

    def arrow(self, items):
        """Extract arrow token"""
        if items and isinstance(items[0], Token):
            return str(items[0])
        return None

    def message_text(self, items):
        """Extract message text"""
        if items and isinstance(items[0], Token):
            return str(items[0]).strip()
        return ""

    def activation_stmt(self, items):
        """Parse: activate Alice or deactivate Alice"""
        participant = None
        is_activate = False

        for item in items:
            if isinstance(item, Token):
                token_value = str(item)
                if token_value == "activate":
                    is_activate = True
                elif token_value == "deactivate":
                    is_activate = False
                elif item.type == 'NAME':
                    participant = str(item)

        if participant and is_activate:
            activation = ActivationBox(
                participant=participant,
                start_line=self.sequence_number,
                end_line=-1
            )
            self.activations.append(activation)

        return None

    def note_stmt(self, items):
        """Parse: Note right of Alice: Important note"""
        position = "right"
        participant = None
        content = ""

        i = 0
        while i < len(items):
            item = items[i]
            if isinstance(item, Token):
                if item.type == 'NAME':
                    participant = str(item)
            elif isinstance(item, str):
                if "left" in item:
                    position = "left"
                elif "right" in item:
                    position = "right"
                elif "over" in item:
                    position = "over"
                else:
                    content = item
            i += 1

        note = Note(
            content=content,
            position=position,
            participant=participant
        )

        self.notes.append(note)
        return None

    def note_position(self, items):
        """Extract note position"""
        if items:
            return " ".join(str(item) for item in items)
        return "right"

    def note_text(self, items):
        """Extract note text"""
        if items and isinstance(items[0], Token):
            return str(items[0]).strip()
        return ""

    def loop_stmt(self, items):
        """Parse loop - for now just skip"""
        return None

    def alt_stmt(self, items):
        """Parse alt/else - for now just skip"""
        return None

    def loop_text(self, items):
        if items and isinstance(items[0], Token):
            return str(items[0]).strip()
        return ""

    def alt_text(self, items):
        if items and isinstance(items[0], Token):
            return str(items[0]).strip()
        return ""

    def _ensure_participant(self, name: str):
        """Create participant if doesn't exist"""
        if not any(p.name == name for p in self.participants):
            participant = Participant(
                name=name,
                alias=None,
                stereotype="participant"
            )
            self.participants.append(participant)

    def _arrow_to_message_type(self, arrow: str) -> MessageType:
        """Map Mermaid arrow to MessageType"""
        if not arrow:
            return MessageType.SYNC

        # Mermaid arrow mappings
        mapping = {
            '->': MessageType.SYNC,
            '->>': MessageType.ASYNC,
            '-->': MessageType.RETURN,
            '-->>': MessageType.RETURN,
            '-)': MessageType.ASYNC,
            '--)': MessageType.RETURN,
            '-x': MessageType.DESTROY,
            '--x': MessageType.DESTROY,
            # Activation arrows
            '->+': MessageType.SYNC,
            '-->+': MessageType.RETURN,
            '->>+': MessageType.ASYNC,
            '-->>+': MessageType.RETURN,
            '->-': MessageType.SYNC,
            '-->-': MessageType.RETURN,
            '->>-': MessageType.ASYNC,
            '-->>-': MessageType.RETURN,
        }
        return mapping.get(arrow, MessageType.SYNC)


class MermaidSequenceDiagramParser(AbstractDiagramParser):
    """Parser for Mermaid sequence diagrams"""

    def __init__(self):
        try:
            self.parser = Lark(MERMAID_SEQUENCE_GRAMMAR, start='start', parser='lalr', maybe_placeholders=False)
        except Exception:
            self.parser = Lark(MERMAID_SEQUENCE_GRAMMAR, start='start', parser='earley')

        self.transformer = MermaidSequenceTransformer()

    def parse(self, content: str) -> SequenceDiagram:
        """Parse Mermaid sequence diagram content"""
        content = self._preprocess(content)

        try:
            tree = self.parser.parse(content)
            self.transformer.reset()
            diagram = self.transformer.transform(tree)
            return diagram
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise ValueError(f"Failed to parse Mermaid sequence diagram: {str(e)}")

    def _preprocess(self, content: str) -> str:
        """Clean up Mermaid content"""
        lines = [line.strip() for line in content.split('\n')]
        lines = [line for line in lines if line]
        return '\n'.join(lines)

    def supports_diagram_type(self, diagram_type: str) -> bool:
        return diagram_type.lower() == 'sequence'