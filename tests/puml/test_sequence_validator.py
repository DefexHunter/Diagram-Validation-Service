import pytest
from app.schemas.sequence_diagram_schema import (
    SequenceDiagram, Participant, Message, MessageType
)
from app.validators.sequence_diagram_validators.message_validator import MessageValidator
from app.validators.sequence_diagram_validators.lifeline_validator import LifelineValidator


def test_message_validator_empty_label():
    """Test that messages without labels are caught"""
    diagram = SequenceDiagram(
        name="test",
        participants=[
            Participant(name="A"),
            Participant(name="B")
        ],
        messages=[
            Message(from_participant="A", to_participant="B", label="")
        ]
    )

    validator = MessageValidator()
    violations = validator.validate(diagram)

    assert len(violations) > 0
    assert any(v['type'] == 'message_naming' for v in violations)


def test_message_validator_undefined_participant():
    """Test dangling message detection"""
    diagram = SequenceDiagram(
        name="test",
        participants=[
            Participant(name="A")
        ],
        messages=[
            Message(from_participant="A", to_participant="B", label="test")
        ]
    )

    validator = MessageValidator()
    violations = validator.validate(diagram)

    assert len(violations) > 0
    assert any(v['type'] == 'message_integrity' for v in violations)


def test_lifeline_validator_unused_participant():
    """Test unused participant detection"""
    diagram = SequenceDiagram(
        name="test",
        participants=[
            Participant(name="A"),
            Participant(name="B"),
            Participant(name="C")  # Unused
        ],
        messages=[
            Message(from_participant="A", to_participant="B", label="test")
        ]
    )

    validator = LifelineValidator()
    violations = validator.validate(diagram)

    assert len(violations) > 0
    assert any(v['type'] == 'unused_participant' for v in violations)


def test_lifeline_validator_duplicate_participant():
    """Test duplicate participant detection"""
    diagram = SequenceDiagram(
        name="test",
        participants=[
            Participant(name="A"),
            Participant(name="A")  # Duplicate
        ],
        messages=[]
    )

    validator = LifelineValidator()
    violations = validator.validate(diagram)

    assert len(violations) > 0
    assert any(v['type'] == 'duplicate_participant' for v in violations)