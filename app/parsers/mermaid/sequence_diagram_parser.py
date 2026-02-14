# app/parsers/mermaid/sequence_diagram_parser.py

from lark import Lark, Transformer, Token
from app.parsers.base_parser import AbstractDiagramParser
from app.schemas.sequence_diagram_schema import (
    SequenceDiagram, Participant, Message, MessageType,
    ActivationBox, Note
)

MERMAID_SEQUENCE_GRAMMAR = r"""
    start: statement*

    statement: diagram_directive
             | title_directive
             | participant_stmt
             | message_stmt
             | activation_stmt
             | note_stmt
             | loop_stmt
             | alt_stmt

    diagram_directive: "sequenceDiagram"

    title_directive: "title" title_text

    participant_stmt: PARTICIPANT_KW NAME (AS_KW quoted_text)?
                    | PARTICIPANT_KW QUOTED_NAME (AS_KW quoted_text)?
                    | ACTOR_KW NAME (AS_KW quoted_text)?
                    | ACTOR_KW QUOTED_NAME (AS_KW quoted_text)?
                    | DATABASE_KW NAME (AS_KW quoted_text)?
                    | DATABASE_KW QUOTED_NAME (AS_KW quoted_text)?

    message_stmt: NAME arrow NAME ":" message_text
                | NAME arrow QUOTED_NAME ":" message_text
                | QUOTED_NAME arrow NAME ":" message_text
                | QUOTED_NAME arrow QUOTED_NAME ":" message_text
                | NAME arrow NAME
                | NAME arrow QUOTED_NAME
                | QUOTED_NAME arrow NAME
                | QUOTED_NAME arrow QUOTED_NAME

    arrow: ARROW_TOKEN
    ARROW_TOKEN: "-->>+" | "-->>-" | "-->>" | "->>+" | "->>-" | "->>" 
               | "-->+" | "-->-" | "-->" | "->+" | "->-" | "->" 
               | "--)" | "--x" | "-)" | "-x"

    activation_stmt: ACTIVATE_KW NAME
                   | DEACTIVATE_KW NAME
                   | ACTIVATE_KW QUOTED_NAME
                   | DEACTIVATE_KW QUOTED_NAME

    note_stmt: NOTE_KW note_position NAME ":" message_text
             | NOTE_KW note_position QUOTED_NAME ":" message_text
             | NOTE_KW OVER_KW NAME "," NAME ":" message_text
             | NOTE_KW OVER_KW NAME "," QUOTED_NAME ":" message_text
             | NOTE_KW OVER_KW QUOTED_NAME "," NAME ":" message_text
             | NOTE_KW OVER_KW QUOTED_NAME "," QUOTED_NAME ":" message_text
             | NOTE_KW OVER_KW NAME ":" message_text
             | NOTE_KW OVER_KW QUOTED_NAME ":" message_text

    note_position: "left" "of" -> left_of
                 | "right" "of" -> right_of

    loop_stmt: LOOP_KW loop_text statement* END_KW

    alt_stmt: ALT_KW alt_text statement* ELSE_KW statement* END_KW
            | ALT_KW alt_text statement* END_KW

    title_text: /[^\n]+/
    message_text: /[^\n]+/
    quoted_text: /[^\n]+/
    loop_text: /[^\n]+/
    alt_text: /[^\n]+/

    PARTICIPANT_KW: "participant"
    ACTOR_KW: "actor"
    DATABASE_KW: "database"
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
    QUOTED_NAME: /"[^"]+"/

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
        self.title = None
        # ✅ NEW: Map aliases to full names for lookups
        self.alias_map = {}  # alias -> full_name

    def reset(self):
        self.participants = []
        self.messages = []
        self.activations = []
        self.notes = []
        self.sequence_number = 0
        self.title = None
        self.alias_map = {}

    def start(self, items):
        diagram_name = self.title if self.title else "mermaid_sequence_diagram"
        return SequenceDiagram(
            name=diagram_name,
            participants=self.participants,
            messages=self.messages,
            activations=self.activations,
            notes=self.notes
        )

    def diagram_directive(self, items):
        return None

    def title_directive(self, items):
        """Parse: title Some Title"""
        if items and isinstance(items[0], Token):
            self.title = str(items[0]).strip()
        return None

    def title_text(self, items):
        """Extract title text"""
        if items and isinstance(items[0], Token):
            return str(items[0]).strip()
        return ""

    def _unquote_name(self, name: str) -> str:
        """Remove quotes from quoted names"""
        if name.startswith('"') and name.endswith('"'):
            return name[1:-1]
        return name

    def participant_stmt(self, items):
        """Parse: participant Alice, actor Bob, database DB, or with quotes"""
        full_name = None
        alias = None
        stereotype = "participant"

        for item in items:
            if isinstance(item, Token):
                if item.type == 'ACTOR_KW':
                    stereotype = "actor"
                elif item.type == 'PARTICIPANT_KW':
                    stereotype = "participant"
                elif item.type == 'DATABASE_KW':
                    stereotype = "database"
                elif item.type == 'NAME':
                    if alias is None:  # First NAME is either full name or will be aliased
                        full_name = str(item)
                elif item.type == 'QUOTED_NAME':
                    if full_name is None:  # First QUOTED_NAME
                        full_name = self._unquote_name(str(item))
            elif isinstance(item, str):
                # Quoted text from quoted_text rule - this is the alias
                alias = item.strip()

        # ✅ FIX: If alias is provided, use alias as the primary name
        # and store the mapping
        if alias:
            primary_name = alias
            # Store both the full name and alias in the map for reverse lookups
            self.alias_map[alias] = full_name
            self.alias_map[full_name] = alias
        else:
            primary_name = full_name

        # Create participant if doesn't exist (using primary_name)
        if primary_name and not any(p.name == primary_name for p in self.participants):
            participant = Participant(
                name=primary_name,
                alias=full_name if alias else None,  # Store full name as alias if we have one
                stereotype=stereotype
            )
            self.participants.append(participant)

        return None

    def message_stmt(self, items):
        """Parse: Alice->>Bob: Hello or Alice->>Bob (with quoted names supported)"""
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
                elif item.type == 'QUOTED_NAME':
                    name = self._unquote_name(str(item))
                    if from_participant is None:
                        from_participant = name
                    else:
                        to_participant = name
            elif isinstance(item, str):
                # Arrow or message text
                if arrow_type is None:
                    arrow_type = item
                else:
                    label = item.strip()

        # ✅ FIX: Resolve aliases before creating message
        from_participant = self._resolve_participant_name(from_participant)
        to_participant = self._resolve_participant_name(to_participant)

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
        """Parse: activate Alice or deactivate Alice (with quoted names)"""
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
                elif item.type == 'QUOTED_NAME':
                    participant = self._unquote_name(str(item))

        # ✅ FIX: Resolve alias
        participant = self._resolve_participant_name(participant)

        if participant and is_activate:
            activation = ActivationBox(
                participant=participant,
                start_line=self.sequence_number,
                end_line=-1
            )
            self.activations.append(activation)

        return None

    def note_stmt(self, items):
        """Parse all note variations (with quoted names)"""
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
                elif item.type == 'QUOTED_NAME':
                    if participant is None:
                        participant = self._unquote_name(str(item))
            elif isinstance(item, str):
                # Could be position ("left" or "right") or content
                if item in ["left", "right"]:
                    position = item
                else:
                    content = item.strip()

        # ✅ FIX: Resolve alias
        participant = self._resolve_participant_name(participant)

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

    def _resolve_participant_name(self, name: str) -> str:
        """
        Resolve a participant name to its canonical form.
        If the name is an alias, return the alias (which is the primary name).
        If the name is a full name that has an alias, return the alias.
        Otherwise, return the name as-is.
        """
        if not name:
            return name

        # Check if this name has a mapping (either it's an alias or has an alias)
        if name in self.alias_map:
            # Find which is the alias (the shorter one, or the one that exists in participants)
            mapped_name = self.alias_map[name]
            # Return whichever one is actually used as a participant name
            if any(p.name == name for p in self.participants):
                return name
            elif any(p.name == mapped_name for p in self.participants):
                return mapped_name

        return name

    def _ensure_participant(self, name: str):
        """Create participant if doesn't exist"""
        # ✅ FIX: Resolve the name first
        resolved_name = self._resolve_participant_name(name)

        if not any(p.name == resolved_name for p in self.participants):
            participant = Participant(
                name=resolved_name,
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
            '->>': MessageType.SYNC,
            '->+': MessageType.SYNC,
            '->>+': MessageType.SYNC,
            '->-': MessageType.SYNC,
            '->>-': MessageType.SYNC,

            # Return arrows (dashed lines)
            '-->': MessageType.RETURN,
            '-->>': MessageType.RETURN,
            '-->+': MessageType.RETURN,
            '-->>+': MessageType.RETURN,
            '-->-': MessageType.RETURN,
            '-->>-': MessageType.RETURN,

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