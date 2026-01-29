# app/parsers/mermaid/mermaid_sequence_diagram_parser.py

from lark import Lark, Transformer, Token
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.sequence_diagram_schema import (
    SequenceDiagram, Participant, Message, MessageType,
    ActivationBox, Note
)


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

    participant_stmt: PARTICIPANT_KW NAME (AS_KW quoted_text)?
                    | ACTOR_KW NAME (AS_KW quoted_text)?

    message_stmt: NAME arrow NAME ":" message_text
                | NAME arrow NAME

    arrow: ARROW_TOKEN
    ARROW_TOKEN: "-->>+" | "-->>-" | "-->>" | "->>+" | "->>-" | "->>" 
               | "-->+" | "-->-" | "-->" | "->+" | "->-" | "->" 
               | "--)" | "--x" | "-)" | "-x"

    activation_stmt: ACTIVATE_KW NAME
                   | DEACTIVATE_KW NAME

    note_stmt: NOTE_KW note_position NAME ":" message_text
             | NOTE_KW OVER_KW NAME "," NAME ":" message_text
             | NOTE_KW OVER_KW NAME ":" message_text

    note_position: "left" "of" -> left_of
                 | "right" "of" -> right_of

    loop_stmt: LOOP_KW loop_text statement* END_KW

    alt_stmt: ALT_KW alt_text statement* ELSE_KW statement* END_KW
            | ALT_KW alt_text statement* END_KW

    message_text: /[^\n]+/
    quoted_text: /[^\n]+/
    loop_text: /[^\n]+/
    alt_text: /[^\n]+/

    PARTICIPANT_KW: "participant"
    ACTOR_KW: "actor"
    AS_KW: "as"
    ACTIVATE_KW: "activate"
    DEACTIVATE_KW: "deactivate"
    NOTE_KW: "Note"
    OVER_KW: "over"
    LOOP_KW: "loop"
    ALT_KW: "alt"
    ELSE_KW: "else"
    END_KW: "end"

    NAME: /[A-Za-z_][A-Za-z0-9_]*/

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
        """Parse: participant Alice or actor Bob as Alice Smith"""
        name = None
        alias = None
        stereotype = "participant"

        for item in items:
            if isinstance(item, Token):
                if item.type == 'ACTOR_KW':
                    stereotype = "actor"
                elif item.type == 'PARTICIPANT_KW':
                    stereotype = "participant"
                elif item.type == 'NAME':
                    name = str(item)
            elif isinstance(item, str):
                # Quoted text from quoted_text rule
                alias = item.strip()

        # Create participant if doesn't exist
        if name and not any(p.name == name for p in self.participants):
            participant = Participant(
                name=name,
                alias=alias,
                stereotype=stereotype
            )
            self.participants.append(participant)

        return None

    def message_stmt(self, items):
        """Parse: Alice->>Bob: Hello or Alice->>Bob"""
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
                # Arrow or message text
                if arrow_type is None:
                    arrow_type = item
                else:
                    label = item.strip()

        # Auto-create participants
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

    def quoted_text(self, items):
        """Extract quoted text"""
        if items and isinstance(items[0], Token):
            return str(items[0]).strip()
        return ""

    def activation_stmt(self, items):
        """Parse: activate Alice or deactivate Alice"""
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

        if participant and is_activate:
            activation = ActivationBox(
                participant=participant,
                start_line=self.sequence_number,
                end_line=-1
            )
            self.activations.append(activation)

        return None

    def note_stmt(self, items):
        """Parse all note variations"""
        position = "right"
        participant = None
        content = ""

        for item in items:
            if isinstance(item, Token):
                if item.type == 'OVER_KW':
                    position = "over"
                elif item.type == 'NAME':
                    if participant is None:
                        participant = str(item)
            elif isinstance(item, str):
                # Could be position ("left" or "right") or content
                if item in ["left", "right"]:
                    position = item
                else:
                    content = item.strip()

        note = Note(
            content=content,
            position=position,
            participant=participant
        )
        self.notes.append(note)
        return None

    def note_position(self, items):
        """Extract note position"""
        # Note: the aliases left_of and right_of are handled in note_stmt
        return None  # Handled directly in note_stmt

    def left_of(self, items):
        """Handle left of position"""
        return "left"

    def right_of(self, items):
        """Handle right of position"""
        return "right"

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

        mapping = {
            # Synchronous arrows (solid lines)
            '->': MessageType.SYNC,
            '->>': MessageType.SYNC,  # FIX: Changed from ASYNC to SYNC
            '->+': MessageType.SYNC,
            '->>+': MessageType.SYNC,  # FIX: Changed from ASYNC to SYNC
            '->-': MessageType.SYNC,
            '->>-': MessageType.SYNC,  # FIX: Changed from ASYNC to SYNC

            # Return arrows (dashed lines)
            '-->': MessageType.RETURN,
            '-->>': MessageType.RETURN,  # FIX: Changed from ASYNC to RETURN
            '-->+': MessageType.RETURN,
            '-->>+': MessageType.RETURN,  # FIX: Changed from ASYNC to RETURN
            '-->-': MessageType.RETURN,
            '-->>-': MessageType.RETURN,  # FIX: Changed from ASYNC to RETURN

            # Async arrows (open arrowheads)
            '-)': MessageType.ASYNC,
            '--)': MessageType.RETURN,

            # Destroy arrows
            '-x': MessageType.DESTROY,
            '--x': MessageType.DESTROY,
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