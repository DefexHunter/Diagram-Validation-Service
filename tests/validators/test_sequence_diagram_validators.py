"""Comprehensive tests for all sequence diagram validators"""
import pytest
from app.schemas.sequence_diagram_schema import (
    SequenceDiagram, Participant, Message, MessageType, ActivationBox,
    CombinedFragment, FragmentType, InteractionOperand
)
from app.validators.sequence_diagram_validators.message_validator import MessageValidator
from app.validators.sequence_diagram_validators.lifeline_validator import LifelineValidator
from app.validators.sequence_diagram_validators.timing_validator import TimingValidator
from app.validators.sequence_diagram_validators.completeness_validator import CompletenessValidator
from app.validators.sequence_diagram_validators.sequence_flow_validator import SequenceFlowValidator
from app.validators.sequence_diagram_validators.activation_validator import ActivationValidator
from app.validators.sequence_diagram_validators.fragment_validator import FragmentValidator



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


class TestFragmentValidator:
    """Test Combined Fragment validation in sequence diagrams"""

    @pytest.fixture
    def basic_diagram(self):
        """Create a basic diagram with participants and messages"""
        return SequenceDiagram(
            name="test",
            participants=[
                Participant(name="User"),
                Participant(name="System"),
                Participant(name="Database")
            ],
            messages=[
                Message(from_participant="User", to_participant="System",
                        label="request()", message_type=MessageType.SYNC, sequence_number=1),
                Message(from_participant="System", to_participant="Database",
                        label="query()", message_type=MessageType.SYNC, sequence_number=2),
                Message(from_participant="Database", to_participant="System",
                        label="result", message_type=MessageType.RETURN, sequence_number=3),
                Message(from_participant="System", to_participant="User",
                        label="response()", message_type=MessageType.RETURN, sequence_number=4)
            ]
        )

    def test_alt_fragment_with_single_operand(self, basic_diagram):
        """Test that alt fragments with only one operand are flagged"""
        basic_diagram.fragments = [
            CombinedFragment(
                id='alt1',
                fragment_type=FragmentType.ALT,
                name='check_condition',
                operands=[
                    InteractionOperand(guard='[success]', messages=['1'])
                ],  # Only 1 operand - should violate
                covered_lifelines=['User', 'System']
            )
        ]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Should detect alt with insufficient operands
        alt_violations = [v for v in violations if 'operand' in v.get('description', '').lower()]
        assert len(alt_violations) == 1
        assert 'only 1 operand' in alt_violations[0]['description'].lower()
        assert alt_violations[0]['severity'] == 'high'

    def test_loop_fragment_missing_guard_condition(self, basic_diagram):
        """Test that loop fragments without guard conditions are flagged"""
        basic_diagram.fragments = [
            CombinedFragment(
                id='loop1',
                fragment_type=FragmentType.LOOP,
                name='polling_loop',
                operands=[
                    InteractionOperand(guard=None, messages=['1', '2'])  # No guard
                ],
                covered_lifelines=['System', 'Database']
            )
        ]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Should detect missing loop guard
        loop_violations = [v for v in violations if 'loop' in v.get('element', '').lower()
                           and 'guard' in v.get('description', '').lower()]
        assert len(loop_violations) == 1
        assert 'missing guard condition' in loop_violations[0]['description'].lower()
        assert loop_violations[0]['severity'] == 'medium'

    def test_excessive_fragment_nesting_depth(self, basic_diagram):
        """Test that deeply nested fragments are flagged"""
        # Create deeply nested fragments (depth 4)
        level_4 = CombinedFragment(
            id='frag4',
            fragment_type=FragmentType.OPT,
            name='level4',
            operands=[InteractionOperand(guard='[condition4]', messages=['4'])]
        )
        level_3 = CombinedFragment(
            id='frag3',
            fragment_type=FragmentType.ALT,
            name='level3',
            operands=[
                InteractionOperand(guard='[a]', messages=['3']),
                InteractionOperand(guard='[b]', messages=[])
            ],
            nested_fragments=[level_4]
        )
        level_2 = CombinedFragment(
            id='frag2',
            fragment_type=FragmentType.LOOP,
            name='level2',
            operands=[InteractionOperand(guard='[while true]', messages=['2'])],
            nested_fragments=[level_3]
        )
        level_1 = CombinedFragment(
            id='frag1',
            fragment_type=FragmentType.ALT,
            name='level1',
            operands=[
                InteractionOperand(guard='[x]', messages=['1']),
                InteractionOperand(guard='[y]', messages=[])
            ],
            nested_fragments=[level_2]
        )

        basic_diagram.fragments = [level_1]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Should detect excessive nesting (depth > 3)
        nesting_violations = [v for v in violations if 'nested' in v.get('description', '').lower()
                              and v.get('category') == 'complexity']
        assert len(nesting_violations) >= 1
        assert '4 levels deep' in nesting_violations[0]['description'].lower()
        assert nesting_violations[0]['severity'] == 'medium'

    def test_overlapping_fragments_detected(self, basic_diagram):
        """Test that overlapping fragments covering same messages are flagged"""
        basic_diagram.fragments = [
            CombinedFragment(
                id='frag1',
                fragment_type=FragmentType.ALT,
                name='fragment1',
                operands=[
                    InteractionOperand(guard='[path1]', messages=['1', '2']),
                    InteractionOperand(guard='[path2]', messages=['3'])
                ],
                covered_lifelines=['User', 'System'],
                start_message_index=0,
                end_message_index=2
            ),
            CombinedFragment(
                id='frag2',
                fragment_type=FragmentType.OPT,
                name='fragment2',
                operands=[
                    InteractionOperand(guard='[optional]', messages=['1', '2'])
                ],
                covered_lifelines=['User', 'System'],
                start_message_index=0,
                end_message_index=1  # Overlaps with frag1
            )
        ]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Should detect overlapping fragments
        overlap_violations = [v for v in violations if 'overlap' in v.get('description', '').lower()]
        assert len(overlap_violations) == 1
        assert 'overlapping fragments' in overlap_violations[0]['description'].lower()
        assert overlap_violations[0]['severity'] == 'high'

    def test_valid_alt_fragment_with_two_operands(self, basic_diagram):
        """Test that valid alt fragment with 2+ operands passes"""
        basic_diagram.fragments = [
            CombinedFragment(
                id='alt1',
                fragment_type=FragmentType.ALT,
                name='valid_alt',
                operands=[
                    InteractionOperand(guard='[success]', messages=['1', '2']),
                    InteractionOperand(guard='[failure]', messages=['3', '4'])
                ],
                covered_lifelines=['User', 'System', 'Database']
            )
        ]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Should NOT have any alt operand violations
        alt_violations = [v for v in violations if 'alt' in v.get('element', '').lower()
                          and 'operand' in v.get('description', '').lower()]
        assert len(alt_violations) == 0

    def test_valid_loop_fragment_with_guard(self, basic_diagram):
        """Test that loop fragment with guard condition passes"""
        basic_diagram.fragments = [
            CombinedFragment(
                id='loop1',
                fragment_type=FragmentType.LOOP,
                name='valid_loop',
                operands=[
                    InteractionOperand(
                        guard='[hasMoreItems]',
                        messages=['2', '3'],
                        min_occurs=0,
                        max_occurs=10
                    )
                ],
                covered_lifelines=['System', 'Database']
            )
        ]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Should NOT have loop guard violations
        loop_violations = [v for v in violations if 'loop' in v.get('element', '').lower()
                           and 'guard' in v.get('description', '').lower()]
        assert len(loop_violations) == 0

    def test_opt_fragment_without_guard_warning(self, basic_diagram):
        """Test that opt fragment without guard gets low severity warning"""
        basic_diagram.fragments = [
            CombinedFragment(
                id='opt1',
                fragment_type=FragmentType.OPT,
                name='optional_behavior',
                operands=[
                    InteractionOperand(guard=None, messages=['2'])  # No guard
                ],
                covered_lifelines=['System']
            )
        ]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Should have low severity warning for opt without guard
        opt_violations = [v for v in violations if 'opt' in v.get('element', '').lower()
                          and 'guard' in v.get('description', '').lower()]
        assert len(opt_violations) == 1
        assert opt_violations[0]['severity'] == 'low'

    def test_no_fragments_no_violations(self, basic_diagram):
        """Test that diagram without fragments has no fragment violations"""
        # Don't add any fragments
        basic_diagram.fragments = []

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Should have no violations
        assert len(violations) == 0

    def test_acceptable_nesting_depth(self, basic_diagram):
        """Test that nesting depth of 3 or less is acceptable"""
        # Create nesting at exactly depth 3 (acceptable)
        level_3 = CombinedFragment(
            id='frag3',
            fragment_type=FragmentType.OPT,
            name='level3',
            operands=[InteractionOperand(guard='[c]', messages=['3'])]
        )
        level_2 = CombinedFragment(
            id='frag2',
            fragment_type=FragmentType.ALT,
            name='level2',
            operands=[
                InteractionOperand(guard='[a]', messages=['2']),
                InteractionOperand(guard='[b]', messages=[])
            ],
            nested_fragments=[level_3]
        )
        level_1 = CombinedFragment(
            id='frag1',
            fragment_type=FragmentType.LOOP,
            name='level1',
            operands=[InteractionOperand(guard='[while x]', messages=['1'])],
            nested_fragments=[level_2]
        )

        basic_diagram.fragments = [level_1]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Should NOT have nesting violations (depth 3 is acceptable)
        nesting_violations = [v for v in violations if 'nested' in v.get('description', '').lower()]
        assert len(nesting_violations) == 0

    def test_multiple_alt_fragments_no_overlap(self, basic_diagram):
        """Test that multiple non-overlapping alt fragments are valid"""
        basic_diagram.fragments = [
            CombinedFragment(
                id='alt1',
                fragment_type=FragmentType.ALT,
                name='first_choice',
                operands=[
                    InteractionOperand(guard='[x]', messages=['1']),
                    InteractionOperand(guard='[y]', messages=['2'])
                ],
                covered_lifelines=['User', 'System'],
                start_message_index=0,
                end_message_index=1
            ),
            CombinedFragment(
                id='alt2',
                fragment_type=FragmentType.ALT,
                name='second_choice',
                operands=[
                    InteractionOperand(guard='[a]', messages=['3']),
                    InteractionOperand(guard='[b]', messages=['4'])
                ],
                covered_lifelines=['System', 'Database'],
                start_message_index=2,
                end_message_index=3  # No overlap with alt1
            )
        ]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Should NOT have overlap violations
        overlap_violations = [v for v in violations if 'overlap' in v.get('description', '').lower()]
        assert len(overlap_violations) == 0

    def test_break_fragment_structure(self, basic_diagram):
        """Test break fragment validation"""
        basic_diagram.fragments = [
            CombinedFragment(
                id='loop1',
                fragment_type=FragmentType.LOOP,
                name='main_loop',
                operands=[
                    InteractionOperand(guard='[while processing]', messages=['1', '2'])
                ],
                nested_fragments=[
                    CombinedFragment(
                        id='break1',
                        fragment_type=FragmentType.BREAK,
                        name='error_break',
                        operands=[
                            InteractionOperand(guard='[error occurred]', messages=['3'])
                        ],
                        covered_lifelines=['System']
                    )
                ]
            )
        ]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Break fragments are valid when nested in loops
        # Should have no critical violations
        critical_violations = [v for v in violations if v.get('severity') == 'critical']
        assert len(critical_violations) == 0

    def test_par_fragment_with_multiple_operands(self, basic_diagram):
        """Test parallel fragment with concurrent operations"""
        basic_diagram.fragments = [
            CombinedFragment(
                id='par1',
                fragment_type=FragmentType.PAR,
                name='parallel_processing',
                operands=[
                    InteractionOperand(guard=None, messages=['1', '2']),  # Thread 1
                    InteractionOperand(guard=None, messages=['3', '4'])  # Thread 2
                ],
                covered_lifelines=['System', 'Database']
            )
        ]

        validator = FragmentValidator()
        violations = validator.validate(basic_diagram)

        # Par fragments don't require guards (parallel execution)
        # Should have no violations for missing guards
        guard_violations = [v for v in violations if 'guard' in v.get('description', '').lower()]
        assert len(guard_violations) == 0


class TestSequenceFlowValidator:
    """Test sequence flow and ordering validator"""

    def test_message_sequence_number_gaps(self):
        """Test detection of large gaps in sequence numbers"""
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
                    label="request1",
                    message_type=MessageType.SYNC
                ),
                Message(
                    sequence_number=50,  # Large gap
                    from_participant="Server",
                    to_participant="Client",
                    label="response1",
                    message_type=MessageType.RETURN
                )
            ]
        )

        validator = SequenceFlowValidator()
        violations = validator.validate(diagram)

        gap_violations = [v for v in violations if 'gap' in v['description'].lower()]
        assert len(gap_violations) > 0

    def test_unmatched_synchronous_call(self):
        """Test sync call without return"""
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
                )
                # Missing return message
            ]
        )

        validator = SequenceFlowValidator()
        violations = validator.validate(diagram)

        flow_violations = [v for v in violations if v['category'] == 'flow']
        assert len(flow_violations) > 0
        assert any('without return' in v['description'].lower() for v in flow_violations)

    def test_return_without_call(self):
        """Test return message without preceding call"""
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
                    message_type=MessageType.RETURN  # No preceding call
                )
            ]
        )

        validator = SequenceFlowValidator()
        violations = validator.validate(diagram)

        assert any('without matching' in v['description'].lower() for v in violations)

    def test_create_destroy_order(self):
        """Test participant created multiple times"""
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
                    label="create",
                    message_type=MessageType.CREATE
                ),
                Message(
                    sequence_number=2,
                    from_participant="Factory",
                    to_participant="Object",
                    label="create again",
                    message_type=MessageType.CREATE  # Duplicate creation
                )
            ]
        )

        validator = SequenceFlowValidator()
        violations = validator.validate(diagram)

        lifecycle_violations = [v for v in violations if v['category'] == 'lifecycle']
        assert len(lifecycle_violations) > 0
        assert any('multiple times' in v['description'].lower() for v in lifecycle_violations)

    def test_destroy_before_create(self):
        """Test participant destroyed before creation"""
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
                    message_type=MessageType.DESTROY  # Destroyed before created
                )
            ]
        )

        validator = SequenceFlowValidator()
        violations = validator.validate(diagram)

        assert any('before being created' in v['description'].lower() for v in violations)

    def test_balanced_call_return_pattern(self):
        """Test properly balanced call-return passes"""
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

        validator = SequenceFlowValidator()
        violations = validator.validate(diagram)

        flow_violations = [v for v in violations if v['category'] == 'flow']
        assert len(flow_violations) == 0

    def test_high_async_message_ratio(self):
        """Test warning for too many async messages"""
        messages = []
        for i in range(15):
            messages.append(Message(
                sequence_number=i,
                from_participant="Client",
                to_participant="Server",
                label=f"async_msg_{i}",
                message_type=MessageType.ASYNC
            ))

        diagram = SequenceDiagram(
            name="test",
            participants=[
                Participant(name="Client"),
                Participant(name="Server")
            ],
            messages=messages
        )

        validator = SequenceFlowValidator()
        violations = validator.validate(diagram)

        design_violations = [v for v in violations if v['category'] == 'design']
        assert len(design_violations) > 0
        assert any('asynchronous' in v['description'].lower() for v in design_violations)


class TestActivationValidator:
    """Test activation box validator"""

    def test_activation_without_end_line(self):
        """Test activation without end line"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[],
            activations=[
                ActivationBox(
                    participant="Service",
                    start_line=1,
                    end_line=None  # ✅ No end
                )
            ]
        )

        validator = ActivationValidator()
        violations = validator.validate(diagram)

        activation_violations = [v for v in violations if v['category'] == 'activation']
        assert len(activation_violations) > 0
        assert any('no end' in v['description'].lower() for v in activation_violations)

    def test_activation_without_end_message(self):
        """Test activation without end message"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[],
            activations=[
                ActivationBox(
                    participant="Service",
                    start_message=1,
                    end_message=None  # ✅ No end
                )
            ]
        )

        validator = ActivationValidator()
        violations = validator.validate(diagram)

        activation_violations = [v for v in violations if v['category'] == 'activation']
        assert len(activation_violations) > 0
        assert any('no end' in v['description'].lower() for v in activation_violations)

    def test_activation_end_before_start_lines(self):
        """Test activation with invalid line range"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[],
            activations=[
                ActivationBox(
                    participant="Service",
                    start_line=10,
                    end_line=5  # ✅ Invalid
                )
            ]
        )

        validator = ActivationValidator()
        violations = validator.validate(diagram)

        assert any('before or same as start' in v['description'].lower() for v in violations)

    def test_activation_end_before_start_messages(self):
        """Test activation with invalid message range"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[],
            activations=[
                ActivationBox(
                    participant="Service",
                    start_message=10,
                    end_message=5  # ✅ Invalid
                )
            ]
        )

        validator = ActivationValidator()
        violations = validator.validate(diagram)

        assert any('before or same as start' in v['description'].lower() for v in violations)

    def test_very_short_activation(self):
        """Test very short activation warning"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[],
            activations=[
                ActivationBox(
                    participant="Service",
                    start_line=1,
                    end_line=2  # ✅ Very short
                )
            ]
        )

        validator = ActivationValidator()
        violations = validator.validate(diagram)

        assert any('very short' in v['description'].lower() for v in violations)

    def test_overlapping_activations(self):
        """Test overlapping (non-nested) activations"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[],
            activations=[
                ActivationBox(participant="Service", start_line=1, end_line=10),
                ActivationBox(participant="Service", start_line=5, end_line=15)  # ✅ Overlaps
            ]
        )

        validator = ActivationValidator()
        violations = validator.validate(diagram)

        overlap_violations = [v for v in violations if 'overlapping' in v['description'].lower()]
        assert len(overlap_violations) > 0

    def test_nested_activations_allowed(self):
        """Test properly nested activations are valid"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[],
            activations=[
                ActivationBox(participant="Service", start_line=1, end_line=10),
                ActivationBox(participant="Service", start_line=3, end_line=7)  # ✅ Nested inside
            ]
        )

        validator = ActivationValidator()
        violations = validator.validate(diagram)

        overlap_violations = [v for v in violations if 'overlapping' in v['description'].lower()]
        assert len(overlap_violations) == 0  # Nested is allowed

    def test_activation_without_messages(self):
        """Test activation without corresponding messages"""
        diagram = SequenceDiagram(
            name="test",
            participants=[Participant(name="Service")],
            messages=[],  # ✅ No messages
            activations=[
                ActivationBox(participant="Service", start_line=1, end_line=5)
            ]
        )

        validator = ActivationValidator()
        violations = validator.validate(diagram)

        assert any('no corresponding incoming messages' in v['description'].lower()
                  for v in violations)

    def test_valid_activations_pass(self):
        """Test valid activations pass validation"""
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
                )
            ],
            activations=[
                ActivationBox(participant="Server", start_line=1, end_line=5)
            ]
        )

        validator = ActivationValidator()
        violations = validator.validate(diagram)

        serious_violations = [v for v in violations if v['severity'] in ['high', 'critical']]
        assert len(serious_violations) == 0

    def test_message_based_activation_valid(self):
        """Test message-based activation tracking"""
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
            ],
            activations=[
                ActivationBox(
                    participant="Server",
                    start_message=1,  # ✅ Message-based
                    end_message=2
                )
            ]
        )

        validator = ActivationValidator()
        violations = validator.validate(diagram)

        serious_violations = [v for v in violations if v['severity'] in ['high', 'critical']]
        assert len(serious_violations) == 0

if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])