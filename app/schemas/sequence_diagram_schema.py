from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum
from app.schemas.base_schema import BaseDiagram, DiagramType


class MessageType(Enum):
    SYNC = "synchronous"
    ASYNC = "asynchronous"
    RETURN = "return"
    CREATE = "create"
    DESTROY = "destroy"


class FragmentType(Enum):
    """Types of Combined Fragments in UML 2.x"""
    ALT = "alt"          # Alternative (if-then-else)
    OPT = "opt"          # Optional (if with no else)
    LOOP = "loop"        # Loop/iteration
    BREAK = "break"      # Break from enclosing fragment
    PAR = "par"          # Parallel execution
    CRITICAL = "critical"  # Critical region (atomic)
    NEG = "neg"          # Negative/invalid scenario
    ASSERT = "assert"    # Assertion
    STRICT = "strict"    # Strict sequencing
    SEQ = "seq"          # Weak sequencing
    IGNORE = "ignore"    # Ignored messages
    CONSIDER = "consider"  # Considered messages
    REF = "ref"          # Reference to another interaction


@dataclass
class Participant:
    name: str
    alias: Optional[str] = None
    stereotype: Optional[str] = None  # actor, boundary, control, entity


@dataclass
class Message:
    from_participant: str
    to_participant: str
    label: str
    message_type: MessageType = MessageType.SYNC
    sequence_number: Optional[int] = None


@dataclass
class ActivationBox:
    participant: str
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    start_message: Optional[int] = None
    end_message: Optional[int] = None


@dataclass
class Note:
    content: str
    position: str  # left, right, over
    participant: Optional[str] = None


@dataclass
class InteractionOperand:
    """Operand within a combined fragment (e.g., if/else branches)"""
    guard: Optional[str] = None  # Guard condition (e.g., "[x > 0]")
    messages: List[str] = field(default_factory=list)  # Message IDs in this operand
    min_occurs: Optional[int] = None  # For loop: minimum iterations
    max_occurs: Optional[int] = None  # For loop: maximum iterations


@dataclass
class CombinedFragment:
    """UML Combined Fragment (interaction operator)"""
    id: str
    fragment_type: FragmentType
    name: Optional[str] = None
    operands: List[InteractionOperand] = field(default_factory=list)
    covered_lifelines: List[str] = field(default_factory=list)  # Participants covered
    nested_fragments: List['CombinedFragment'] = field(default_factory=list)
    start_message_index: Optional[int] = None  # For message range tracking
    end_message_index: Optional[int] = None


@dataclass
class SequenceDiagram(BaseDiagram):
    participants: List[Participant] = field(default_factory=list)
    messages: List[Message] = field(default_factory=list)
    activations: List[ActivationBox] = field(default_factory=list)
    notes: List[Note] = field(default_factory=list)
    fragments: List[CombinedFragment] = field(default_factory=list)
    diagram_type: DiagramType = field(default=DiagramType.SEQUENCE, init=False)

    def get_elements(self) -> List[Any]:
        """Return all diagram elements for validation"""
        return (
                self.participants +
                self.messages +
                self.activations +
                self.notes +
                self.fragments
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize diagram to dictionary"""
        return {
            'name': self.name,
            'diagram_type': self.diagram_type.value,
            'participants': [
                {
                    'name': p.name,
                    'alias': p.alias,
                    'stereotype': p.stereotype
                } for p in self.participants
            ],
            'messages': [
                {
                    'from_participant': m.from_participant,
                    'to_participant': m.to_participant,
                    'label': m.label,
                    'message_type': m.message_type.value,
                    'sequence_number': m.sequence_number
                } for m in self.messages
            ],
            'activations': [
                {
                    'participant': a.participant,
                    'start_line': a.start_line,
                    'end_line': a.end_line
                } for a in self.activations
            ],
            'notes': [
                {
                    'content': n.content,
                    'position': n.position,
                    'participant': n.participant
                } for n in self.notes
            ],
            'fragments': [
                {
                    'id': f.id,
                    'type': f.fragment_type.value,
                    'name': f.name,
                    'operands': [
                        {
                            'guard': op.guard,
                            'messages': op.messages,
                            'min_occurs': op.min_occurs,
                            'max_occurs': op.max_occurs
                        } for op in f.operands
                    ],
                    'covered_lifelines': f.covered_lifelines,
                    'start_message_index': f.start_message_index,
                    'end_message_index': f.end_message_index,
                    'nested_fragments': self._serialize_nested_fragments(f.nested_fragments)
                } for f in self.fragments
            ]
        }

    def _serialize_nested_fragments(self, fragments: List[CombinedFragment]) -> List[Dict[str, Any]]:
        """Recursively serialize nested fragments"""
        return [
            {
                'id': f.id,
                'type': f.fragment_type.value,
                'name': f.name,
                'operands': [
                    {
                        'guard': op.guard,
                        'messages': op.messages,
                        'min_occurs': op.min_occurs,
                        'max_occurs': op.max_occurs
                    } for op in f.operands
                ],
                'covered_lifelines': f.covered_lifelines,
                'start_message_index': f.start_message_index,
                'end_message_index': f.end_message_index,
                'nested_fragments': self._serialize_nested_fragments(f.nested_fragments)
            } for f in fragments
        ]