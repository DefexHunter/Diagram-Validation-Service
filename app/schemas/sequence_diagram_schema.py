from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum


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
    participant: str
    start_line: int
    end_line: int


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

    def __post_init__(self):
        self.diagram_type = DiagramType.SEQUENCE