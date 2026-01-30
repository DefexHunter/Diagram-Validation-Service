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
    """Represents activation/execution specification on a lifeline"""
    participant: str
    start_message: Optional[int] = None  # Message sequence number that starts activation
    end_message: Optional[int] = None  # Message sequence number that ends activation

    # For backwards compatibility with parsers
    @property
    def start(self):
        return self.start_message is not None

    @property
    def end(self):
        return self.end_message is not None


@dataclass
class Note:
    content: str
    position: str  # left, right, over
    participant: Optional[str] = None


@dataclass
class SequenceDiagram(BaseDiagram):
    participants: List[Participant] = field(default_factory=list)
    messages: List[Message] = field(default_factory=list)
    activations: List[ActivationBox] = field(default_factory=list)
    notes: List[Note] = field(default_factory=list)
    diagram_type: DiagramType = field(default=DiagramType.SEQUENCE, init=False)



    def get_elements(self) -> List[Any]:
        """Return all diagram elements for validation"""
        return (
                self.participants +
                self.messages +
                self.activations +
                self.notes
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
            ]
        }