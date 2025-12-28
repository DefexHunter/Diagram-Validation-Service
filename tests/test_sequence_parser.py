import pytest
from app.parsers.sequence_diagram_parser import SequenceDiagramParser
from app.schemas.sequence_diagram_schema import MessageType


def test_simple_sequence_diagram():
    """Test parsing a simple sequence diagram"""
    content = """
    @startuml
    participant User
    participant System

    User -> System: login()
    System --> User: success
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.participants) == 2
    assert len(diagram.messages) == 2
    assert diagram.messages[0].label == "login()"
    assert diagram.messages[1].message_type == MessageType.RETURN


def test_actor_definition():
    """Test actor vs participant"""
    content = """
    @startuml
    actor User
    participant Database

    User -> Database: query
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.participants) == 2
    assert diagram.participants[0].stereotype == 'actor'
    assert diagram.participants[1].stereotype == 'participant'


def test_message_types():
    """Test different message arrow types"""
    content = """
    @startuml
    participant A
    participant B

    A -> B: sync message
    A ->> B: async message
    A --> B: return message
    A ->* B: create message
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.messages) == 4
    assert diagram.messages[0].message_type == MessageType.SYNC
    assert diagram.messages[1].message_type == MessageType.ASYNC
    assert diagram.messages[2].message_type == MessageType.RETURN
    assert diagram.messages[3].message_type == MessageType.CREATE


def test_notes():
    """Test note parsing"""
    content = """
    @startuml
    participant A

    note left A: This is a note
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.notes) == 1
    assert diagram.notes[0].position == 'left'
    assert diagram.notes[0].participant == 'A'