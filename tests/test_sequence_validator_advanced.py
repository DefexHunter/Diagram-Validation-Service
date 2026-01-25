from app.schemas.sequence_diagram_schema import (
    SequenceDiagram, Participant, Message, MessageType
)
from app.validators.sequence_diagram_validators.message_validator import MessageValidator
from app.validators.sequence_diagram_validators.lifeline_validator import LifelineValidator


def test_complex_diagram_with_violations():
    """Test complex diagram with multiple validation issues"""
    diagram = SequenceDiagram(
        name="complex_with_violations",
        participants=[
            Participant(name="A"),
            Participant(name="B"),
            Participant(name="C"),
            Participant(name="D"),  # Unused
            Participant(name="A"),  # Duplicate
        ],
        messages=[
            Message(from_participant="A", to_participant="B", label="test1"),
            Message(from_participant="B", to_participant="E", label="test2"),  # Undefined participant
            Message(from_participant="A", to_participant="C", label=""),  # Empty label
        ]
    )

    # Test message validator
    message_validator = MessageValidator()
    message_violations = message_validator.validate(diagram)

    assert len(message_violations) >= 2  # Empty label + undefined participant

    # Test lifeline validator
    lifeline_validator = LifelineValidator()
    lifeline_violations = lifeline_validator.validate(diagram)

    assert len(lifeline_violations) >= 2  # Unused participant + duplicate


def test_self_messages():
    """Test messages from a participant to itself"""
    diagram = SequenceDiagram(
        name="self_message",
        participants=[
            Participant(name="Service")
        ],
        messages=[
            Message(from_participant="Service", to_participant="Service", label="internal process")
        ]
    )

    validator = MessageValidator()
    violations = validator.validate(diagram)

    # Self-messages should be valid
    assert all(v['type'] != 'message_integrity' for v in violations)


def test_return_message_pairing():
    """Test that return messages should pair with request messages"""
    diagram = SequenceDiagram(
        name="return_pairing",
        participants=[
            Participant(name="A"),
            Participant(name="B")
        ],
        messages=[
            Message(from_participant="A", to_participant="B", label="request", message_type=MessageType.SYNC),
            Message(from_participant="B", to_participant="A", label="response", message_type=MessageType.RETURN)
        ]
    )

    validator = MessageValidator()
    violations = validator.validate(diagram)

    # Properly paired messages should not create violations
    # Adjust based on your validator's return message pairing logic
    assert len(violations) == 0