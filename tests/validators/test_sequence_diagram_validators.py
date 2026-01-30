"""Comprehensive tests for all sequence diagram validators"""
import pytest
from app.schemas.sequence_diagram_schema import (
    SequenceDiagram, Participant, Message, MessageType, ActivationBox, Note
)
from app.validators.sequence_diagram_validators.message_validator import MessageValidator
from app.validators.sequence_diagram_validators.lifeline_validator import LifelineValidator
from app.validators.sequence_diagram_validators.timing_validator import TimingValidator
from app.validators.sequence_diagram_validators.completeness_validator import CompletenessValidator


class TestMessageValidator:
    """Test message validator"""

    def test_message_without_label(self):
        """Test detection of messages without labels"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Client",
                    to_participant="Server",
                    label="",  # Empty label
                    message_type=MessageType.SYNC
                )
            ]
        )

        validator = MessageValidator()
        violations = validator.validate(diagram)

        naming_violations = [v for v in violations if v['type'] == 'message_naming']
        assert len(naming_violations) > 0

    def test_dangling_message_source(self):
        """Test message from non-existent participant"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Server")],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="NonExistent",
                    to_participant="Server",
                    label="request",
                    message_type=MessageType.SYNC
                )
            ]
        )

        validator = MessageValidator()
        violations = validator.validate(diagram)

        dangling_violations = [v for v in violations if 'dangling' in v['type'].lower()]
        assert len(dangling_violations) > 0

    def test_dangling_message_target(self):
        """Test message to non-existent participant"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Client")],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Client",
                    to_participant="NonExistent",
                    label="request",
                    message_type=MessageType.SYNC
                )
            ]
        )

        validator = MessageValidator()
        violations = validator.validate(diagram)

        dangling_violations = [v for v in violations if 'dangling' in v['type'].lower()]
        assert len(dangling_violations) > 0

    def test_valid_messages(self):
        """Test valid messages pass validation"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Client",
                    to_participant="Server",
                    label="request()",
                    message_type=MessageType.SYNC
                ),
                Message(
                    sequence_number=2,
                    from_participant="Server",
                    to_participant="Client",
                    label="response",
                    message_type=MessageType.RETURN
                )
            ]
        )

        validator = MessageValidator()
        violations = validator.validate(diagram)

        serious_violations = [v for v in violations if v['severity'] in ['high', 'critical']]
        assert len(serious_violations) == 0


class TestLifelineValidator:
    """Test lifeline (participant) validator"""

    def test_participant_without_name(self):
        """Test detection of participants without names"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="")],
            messages=[]
        )

        validator = LifelineValidator()
        violations = validator.validate(diagram)

        naming_violations = [v for v in violations if v['type'] == 'participant_naming']
        assert len(naming_violations) > 0

    def test_unused_participant(self):
        """Test detection of unused participants"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server"),
                Participant(name="Unused")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Client",
                    to_participant="Server",
                    label="request",
                    message_type=MessageType.SYNC
                )
            ]
        )

        validator = LifelineValidator()
        violations = validator.validate(diagram)

        unused_violations = [v for v in violations if v['type'] == 'unused_participant']
        assert len(unused_violations) == 1
        assert 'Unused' in violations[0]['element']

    def test_duplicate_participants(self):
        """Test detection of duplicate participant names"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server"),
                Participant(name="Client")  # Duplicate
            ],
            messages=[]
        )

        validator = LifelineValidator()
        violations = validator.validate(diagram)

        dup_violations = [v for v in violations if v['type'] == 'duplicate_participant']
        assert len(dup_violations) > 0

    def test_all_participants_used(self):
        """Test all participants used passes validation"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Client",
                    to_participant="Server",
                    label="request",
                    message_type=MessageType.SYNC
                ),
                Message(
                    sequence_number=2,
                    from_participant="Server",
                    to_participant="Client",
                    label="response",
                    message_type=MessageType.RETURN
                )
            ]
        )

        validator = LifelineValidator()
        violations = validator.validate(diagram)

        unused_violations = [v for v in violations if v['type'] == 'unused_participant']
        assert len(unused_violations) == 0


class TestTimingValidator:
    """Test timing and order validator"""

    def test_return_without_call(self):
        """Test return message without corresponding call"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Server",
                    to_participant="Client",
                    label="response",
                    message_type=MessageType.RETURN  # Return without call
                )
            ]
        )

        validator = TimingValidator()
        violations = validator.validate(diagram)

        timing_violations = [v for v in violations if v['category'] == 'timing']
        assert len(timing_violations) > 0

    def test_self_message_without_label(self):
        """Test self-message should have label"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Service",
                    to_participant="Service",
                    label="",  # No label
                    message_type=MessageType.SYNC
                )
            ]
        )

        validator = TimingValidator()
        violations = validator.validate(diagram)

        naming_violations = [v for v in violations if v['category'] == 'naming']
        assert len(naming_violations) > 0

    def test_activation_without_deactivation(self):
        """Test activation without corresponding deactivation"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[],
            activations=[
                ActivationBox(participant="Service", start_message=1)  # No end_message
            ]
        )

        validator = TimingValidator()
        violations = validator.validate(diagram)

        activation_violations = [v for v in violations if v['category'] == 'activation']
        assert len(activation_violations) > 0

    def test_message_after_destroy(self):
        """Test messages sent after participant is destroyed"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Factory"),
                Participant(name="Object")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Factory",
                    to_participant="Object",
                    label="destroy",
                    message_type=MessageType.DESTROY
                ),
                Message(
                    sequence_number=2,
                    from_participant="Factory",
                    to_participant="Object",
                    label="afterDestroy",  # Should not happen
                    message_type=MessageType.SYNC
                )
            ]
        )

        validator = TimingValidator()
        violations = validator.validate(diagram)

        lifecycle_violations = [v for v in violations if v['category'] == 'lifecycle']
        assert len(lifecycle_violations) > 0

    def test_sequence_numbers_out_of_order(self):
        """Test sequence numbers should be in ascending order"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Client",
                    to_participant="Server",
                    label="first",
                    message_type=MessageType.SYNC
                ),
                Message(
                    sequence_number=1,  # Same number
                    from_participant="Server",
                    to_participant="Client",
                    label="second",
                    message_type=MessageType.RETURN
                )
            ]
        )

        validator = TimingValidator()
        violations = validator.validate(diagram)

        numbering_violations = [v for v in violations if v['category'] == 'numbering']
        assert len(numbering_violations) > 0

    def test_valid_request_response_pattern(self):
        """Test valid request-response pattern"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Client",
                    to_participant="Server",
                    label="request()",
                    message_type=MessageType.SYNC
                ),
                Message(
                    sequence_number=2,
                    from_participant="Server",
                    to_participant="Client",
                    label="response",
                    message_type=MessageType.RETURN
                )
            ]
        )

        validator = TimingValidator()
        violations = validator.validate(diagram)

        # Should have no timing violations
        serious_violations = [v for v in violations if v['severity'] in ['high', 'critical']]
        assert len(serious_violations) == 0


class TestCompletenessValidator:
    """Test completeness validator"""

    def test_empty_diagram_no_participants(self):
        """Test diagram with no participants"""
        diagram = SequenceDiagram(
            name="test",
            participants=[],
            messages=[]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        completeness_violations = [v for v in violations if v['category'] == 'completeness']
        assert len(completeness_violations) > 0

    def test_empty_diagram_no_messages(self):
        """Test diagram with participants but no messages"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server")
            ],
            messages=[]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        completeness_violations = [v for v in violations if v['category'] == 'completeness']
        assert len(completeness_violations) > 0

    def test_single_participant_warning(self):
        """Test warning for diagram with only one participant"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Service",
                    to_participant="Service",
                    label="process",
                    message_type=MessageType.SYNC
                )
            ]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        single_participant_violations = [v for v in violations
                                         if 'only one participant' in v['description'].lower()]
        assert len(single_participant_violations) > 0

    def test_all_self_messages_warning(self):
        """Test warning when all messages are self-messages"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Service1"),
                Participant(name="Service2")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Service1",
                    to_participant="Service1",
                    label="process1",
                    message_type=MessageType.SYNC
                ),
                Message(
                    sequence_number=2,
                    from_participant="Service2",
                    to_participant="Service2",
                    label="process2",
                    message_type=MessageType.SYNC
                )
            ]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        design_violations = [v for v in violations if v['category'] == 'design']
        assert len(design_violations) > 0

    def test_method_name_uppercase_warning(self):
        """Test warning for method names starting with uppercase"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Client",
                    to_participant="Server",
                    label="GetUser()",  # Should be getUser()
                    message_type=MessageType.SYNC
                )
            ]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        naming_violations = [v for v in violations if v['category'] == 'naming']
        assert len(naming_violations) > 0

    def test_complete_valid_diagram(self):
        """Test complete and valid diagram"""
        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server"),
                Participant(name="Database")
            ],
            messages=[
                Message(
                    sequence_number=1,
                    from_participant="Client",
                    to_participant="Server",
                    label="request()",
                    message_type=MessageType.SYNC
                ),
                Message(
                    sequence_number=2,
                    from_participant="Server",
                    to_participant="Database",
                    label="query()",
                    message_type=MessageType.SYNC
                ),
                Message(
                    sequence_number=3,
                    from_participant="Database",
                    to_participant="Server",
                    label="result",
                    message_type=MessageType.RETURN
                ),
                Message(
                    sequence_number=4,
                    from_participant="Server",
                    to_participant="Client",
                    label="response",
                    message_type=MessageType.RETURN
                )
            ]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        # Should have minimal or no violations
        high_violations = [v for v in violations if v['severity'] in ['high', 'critical']]
        assert len(high_violations) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])