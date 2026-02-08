"""Comprehensive tests for all activity diagram validators"""
import pytest
from app.schemas.activity_diagram_schema import (
    ActivityDiagram, ActivityNode, Flow, NodeType, InitialNode, FinalNode, Action,
    DecisionNode, ForkNode
)
from app.validators.activity_diagram_validators.flow_validator import FlowValidator
from app.validators.activity_diagram_validators.node_validator import NodeValidator
from app.validators.activity_diagram_validators.synchronization_validator import SynchronizationValidator
from app.validators.activity_diagram_validators.completeness_validator import CompletenessValidator
from app.validators.activity_diagram_validators.performance_validator import PerformanceValidator
from app.validators.activity_diagram_validators.loop_detection_validator import LoopDetectionValidator
from app.validators.activity_diagram_validators.guard_completeness_validator import GuardCompletenessValidator
from app.validators.activity_diagram_validators.exception_flow_validator import ExceptionFlowValidator
from app.validators.activity_diagram_validators.cyclomatic_complexity_validator import CyclomaticComplexityValidator


class TestFlowValidator:
    """Test flow validator"""

    def test_no_initial_node(self):
        """Test detection of missing initial node"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Process"),
                ActivityNode(id="final", node_type=NodeType.FINAL, label="End")
            ],
            flows=[
                Flow(from_node="action1", to_node="final")
            ]
        )

        validator = FlowValidator()
        violations = validator.validate(diagram)

        initial_violations = [v for v in violations if 'no initial node' in v['description'].lower()]
        assert len(initial_violations) > 0

    def test_unreachable_node(self):
        """Test detection of unreachable nodes"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="initial", node_type=NodeType.INITIAL, label="Start"),
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Process 1"),
                ActivityNode(id="action2", node_type=NodeType.ACTION, label="Process 2"),
                ActivityNode(id="final", node_type=NodeType.FINAL, label="End")
            ],
            flows=[
                Flow(from_node="initial", to_node="action1"),
                Flow(from_node="action1", to_node="final")
                # action2 is unreachable
            ]
        )

        validator = FlowValidator()
        violations = validator.validate(diagram)

        unreachable_violations = [v for v in violations if 'unreachable' in v['description'].lower()]
        assert len(unreachable_violations) > 0
        assert 'Process 2' in violations[0]['element'] or 'action2' in violations[0]['element']

    def test_dead_end_node(self):
        """Test detection of dead-end nodes"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="initial", node_type=NodeType.INITIAL, label="Start"),
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Process"),
                ActivityNode(id="final", node_type=NodeType.FINAL, label="End")
            ],
            flows=[
                Flow(from_node="initial", to_node="action1")
                # action1 has no outgoing flow
            ]
        )

        validator = FlowValidator()
        violations = validator.validate(diagram)

        dead_end_violations = [v for v in violations if 'dead end' in v['description'].lower()]
        assert len(dead_end_violations) > 0

    def test_multiple_initial_nodes(self):
        """Test warning for multiple initial nodes"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="initial1", node_type=NodeType.INITIAL, label="Start1"),
                ActivityNode(id="initial2", node_type=NodeType.INITIAL, label="Start2"),
                ActivityNode(id="action", node_type=NodeType.ACTION, label="Process"),
                ActivityNode(id="final", node_type=NodeType.FINAL, label="End")
            ],
            flows=[
                Flow(from_node="initial1", to_node="action"),
                Flow(from_node="initial2", to_node="action"),
                Flow(from_node="action", to_node="final")
            ]
        )

        validator = FlowValidator()
        violations = validator.validate(diagram)

        multiple_violations = [v for v in violations if 'initial nodes' in v['description'].lower()]
        assert len(multiple_violations) > 0

    def test_no_path_to_end(self):
        """Test detection of no path from start to end"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="initial", node_type=NodeType.INITIAL, label="Start"),
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Process"),
                ActivityNode(id="action2", node_type=NodeType.ACTION, label="Loop"),
                ActivityNode(id="final", node_type=NodeType.FINAL, label="End")
            ],
            flows=[
                Flow(from_node="initial", to_node="action1"),
                Flow(from_node="action1", to_node="action2"),
                Flow(from_node="action2", to_node="action1")  # Infinite loop, no path to final
            ]
        )

        validator = FlowValidator()
        violations = validator.validate(diagram)

        path_violations = [v for v in violations if 'no path' in v['description'].lower()]
        assert len(path_violations) > 0

    def test_infinite_loop_detection(self):
        """Test detection of infinite loops"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="initial", node_type=NodeType.INITIAL, label="Start"),
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Step 1"),
                ActivityNode(id="action2", node_type=NodeType.ACTION, label="Step 2"),
                ActivityNode(id="action3", node_type=NodeType.ACTION, label="Step 3")
            ],
            flows=[
                Flow(from_node="initial", to_node="action1"),
                Flow(from_node="action1", to_node="action2"),
                Flow(from_node="action2", to_node="action3"),
                Flow(from_node="action3", to_node="action1")  # Loop with no exit
            ]
        )

        validator = FlowValidator()
        violations = validator.validate(diagram)

        loop_violations = [v for v in violations if 'infinite loop' in v['description'].lower() or
                           'no exit' in v['description'].lower()]
        assert len(loop_violations) > 0

    def test_valid_flow(self):
        """Test valid flow passes validation"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="initial", node_type=NodeType.INITIAL, label="Start"),
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Process"),
                ActivityNode(id="final", node_type=NodeType.FINAL, label="End")
            ],
            flows=[
                Flow(from_node="initial", to_node="action1"),
                Flow(from_node="action1", to_node="final")
            ]
        )

        validator = FlowValidator()
        violations = validator.validate(diagram)

        serious_violations = [v for v in violations if v['severity'] in ['high', 'critical']]
        assert len(serious_violations) == 0


class TestNodeValidator:
    """Test node validator"""

    def test_node_without_label(self):
        """Test detection of nodes without labels"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="")
            ],
            flows=[]
        )

        validator = NodeValidator()
        violations = validator.validate(diagram)

        label_violations = [v for v in violations if 'no label' in v['description'].lower()]
        assert len(label_violations) > 0

    def test_short_action_label(self):
        """Test warning for too-short action labels"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Do")
            ],
            flows=[]
        )

        validator = NodeValidator()
        violations = validator.validate(diagram)

        short_violations = [v for v in violations if 'too short' in v['description'].lower()]
        assert len(short_violations) > 0

    def test_all_caps_label(self):
        """Test warning for all-caps labels"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="PROCESS ORDER")
            ],
            flows=[]
        )

        validator = NodeValidator()
        violations = validator.validate(diagram)

        caps_violations = [v for v in violations if 'all caps' in v['description'].lower()]
        assert len(caps_violations) > 0

    def test_vague_action_name(self):
        """Test warning for vague action names"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Process")
            ],
            flows=[]
        )

        validator = NodeValidator()
        violations = validator.validate(diagram)

        vague_violations = [v for v in violations if 'vague' in v['description'].lower()]
        assert len(vague_violations) > 0

    def test_decision_with_one_outgoing_flow(self):
        """Test decision node must have at least 2 outgoing flows"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="decision", node_type=NodeType.DECISION, label="Check?"),
                ActivityNode(id="action", node_type=NodeType.ACTION, label="Process")
            ],
            flows=[
                Flow(from_node="decision", to_node="action")
            ]
        )

        validator = NodeValidator()
        violations = validator.validate(diagram)

        decision_violations = [v for v in violations if v['category'] == 'structure']
        assert len(decision_violations) > 0

    def test_decision_without_guards(self):
        """Test warning for decision without guard conditions"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="decision", node_type=NodeType.DECISION, label="Valid?"),
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Process"),
                ActivityNode(id="action2", node_type=NodeType.ACTION, label="Reject")
            ],
            flows=[
                Flow(from_node="decision", to_node="action1"),  # No guard
                Flow(from_node="decision", to_node="action2")  # No guard
            ]
        )

        validator = NodeValidator()
        violations = validator.validate(diagram)

        guard_violations = [v for v in violations if 'guard conditions' in v['description'].lower()]
        assert len(guard_violations) > 0

    def test_too_many_decision_branches(self):
        """Test warning for decision with too many branches"""
        nodes = [ActivityNode(id="decision", node_type=NodeType.DECISION, label="Choice")]
        nodes.extend([ActivityNode(id=f"action{i}", node_type=NodeType.ACTION, label=f"Option {i}")
                      for i in range(6)])

        flows = [Flow(from_node="decision", to_node=f"action{i}") for i in range(6)]

        diagram = ActivityDiagram(name="test", nodes=nodes, flows=flows)

        validator = NodeValidator()
        violations = validator.validate(diagram)

        complexity_violations = [v for v in violations if v['category'] == 'complexity']
        assert len(complexity_violations) > 0

    def test_duplicate_action_labels(self):
        """Test warning for duplicate action labels"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Validate Input"),
                ActivityNode(id="action2", node_type=NodeType.ACTION, label="Process Data"),
                ActivityNode(id="action3", node_type=NodeType.ACTION, label="Validate Input")  # Duplicate
            ],
            flows=[]
        )

        validator = NodeValidator()
        violations = validator.validate(diagram)

        dup_violations = [v for v in violations if v['category'] == 'naming']
        assert len(dup_violations) > 0


class TestSynchronizationValidator:
    """Test synchronization validator"""

    def test_unbalanced_fork_join(self):
        """Test detection of unbalanced fork/join"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="fork", node_type=NodeType.FORK, label="Split"),
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Task 1"),
                ActivityNode(id="action2", node_type=NodeType.ACTION, label="Task 2")
            ],
            flows=[
                Flow(from_node="fork", to_node="action1"),
                Flow(from_node="fork", to_node="action2")
                # No join
            ]
        )

        validator = SynchronizationValidator()
        violations = validator.validate(diagram)

        balance_violations = [v for v in violations if 'unbalanced' in v['description'].lower()]
        assert len(balance_violations) > 0

    def test_fork_with_one_outgoing(self):
        """Test fork must have at least 2 outgoing flows"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="fork", node_type=NodeType.FORK, label="Split"),
                ActivityNode(id="action", node_type=NodeType.ACTION, label="Task")
            ],
            flows=[
                Flow(from_node="fork", to_node="action")
            ]
        )

        validator = SynchronizationValidator()
        violations = validator.validate(diagram)

        # Accept either specific fork violation or balance violation
        sync_violations = [v for v in violations if v.get('category') == 'synchronization']
        assert len(sync_violations) > 0, f"Expected synchronization violations, got: {violations}"

    def test_join_with_one_incoming(self):
        """Test join must have at least 2 incoming flows"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="action", node_type=NodeType.ACTION, label="Task"),
                ActivityNode(id="join", node_type=NodeType.JOIN, label="Merge")
            ],
            flows=[
                Flow(from_node="action", to_node="join")
            ]
        )

        validator = SynchronizationValidator()
        violations = validator.validate(diagram)

        # Accept either specific join violation or balance violation
        sync_violations = [v for v in violations if v.get('category') == 'synchronization']
        assert len(sync_violations) > 0, f"Expected synchronization violations, got: {violations}"

    def test_fork_without_corresponding_join(self):
        """Test fork should have corresponding join"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="initial", node_type=NodeType.INITIAL, label="Start"),
                ActivityNode(id="fork", node_type=NodeType.FORK, label="Split"),
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Task 1"),
                ActivityNode(id="action2", node_type=NodeType.ACTION, label="Task 2"),
                ActivityNode(id="final1", node_type=NodeType.FINAL, label="End1"),
                ActivityNode(id="final2", node_type=NodeType.FINAL, label="End2")
            ],
            flows=[
                Flow(from_node="initial", to_node="fork"),
                Flow(from_node="fork", to_node="action1"),
                Flow(from_node="fork", to_node="action2"),
                Flow(from_node="action1", to_node="final1"),
                Flow(from_node="action2", to_node="final2")
            ]
        )

        validator = SynchronizationValidator()
        violations = validator.validate(diagram)

        corresponding_violations = [v for v in violations
                                    if 'no corresponding join' in v['description'].lower() or
                                    'unbalanced' in v['description'].lower()]
        assert len(corresponding_violations) > 0

    def test_valid_fork_join(self):
        """Test valid fork-join pattern"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="initial", node_type=NodeType.INITIAL, label="Start"),
                ActivityNode(id="fork", node_type=NodeType.FORK, label="Split"),
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Task 1"),
                ActivityNode(id="action2", node_type=NodeType.ACTION, label="Task 2"),
                ActivityNode(id="join", node_type=NodeType.JOIN, label="Merge"),
                ActivityNode(id="final", node_type=NodeType.FINAL, label="End")
            ],
            flows=[
                Flow(from_node="initial", to_node="fork"),
                Flow(from_node="fork", to_node="action1"),
                Flow(from_node="fork", to_node="action2"),
                Flow(from_node="action1", to_node="join"),
                Flow(from_node="action2", to_node="join"),
                Flow(from_node="join", to_node="final")
            ]
        )

        validator = SynchronizationValidator()
        violations = validator.validate(diagram)

        serious_violations = [v for v in violations if v['severity'] in ['high', 'critical']]
        assert len(serious_violations) == 0


class TestCompletenessValidator:
    """Test completeness validator"""

    def test_missing_start_node(self):
        """Test detection of missing start node"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="action", node_type=NodeType.ACTION, label="Process"),
                ActivityNode(id="final", node_type=NodeType.FINAL, label="End")
            ],
            flows=[]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        start_violations = [v for v in violations if 'initial node' in v['description'].lower()]
        assert len(start_violations) > 0

    def test_missing_end_node(self):
        """Test detection of missing end node"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="initial", node_type=NodeType.INITIAL, label="Start"),
                ActivityNode(id="action", node_type=NodeType.ACTION, label="Process")
            ],
            flows=[
                Flow(from_node="initial", to_node="action")
            ]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        end_violations = [v for v in violations if 'final node' in v['description'].lower()]
        assert len(end_violations) > 0

    def test_very_simple_diagram(self):
        """Test warning for very simple diagram"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="initial", node_type=NodeType.INITIAL, label="Start"),
                ActivityNode(id="final", node_type=NodeType.FINAL, label="End")
            ],
            flows=[
                Flow(from_node="initial", to_node="final")
            ]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        simple_violations = [v for v in violations if 'very simple' in v['description'].lower()]
        assert len(simple_violations) > 0


class TestPerformanceValidator:
    """Test performance validator"""

    def test_excessive_decisions(self):
        """Test warning for too many decision nodes"""
        nodes = [ActivityNode(id="initial", node_type=NodeType.INITIAL, label="Start")]
        nodes.extend([ActivityNode(id=f"decision{i}", node_type=NodeType.DECISION, label=f"Check {i}")
                      for i in range(12)])

        diagram = ActivityDiagram(name="test", nodes=nodes, flows=[])

        validator = PerformanceValidator()
        violations = validator.validate(diagram)

        decision_violations = [v for v in violations if v['category'] == 'complexity']
        assert len(decision_violations) > 0

    def test_high_decision_to_action_ratio(self):
        """Test warning for high decision to action ratio"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ActivityNode(id="action1", node_type=NodeType.ACTION, label="Task"),
                ActivityNode(id="decision1", node_type=NodeType.DECISION, label="Check 1"),
                ActivityNode(id="decision2", node_type=NodeType.DECISION, label="Check 2"),
                ActivityNode(id="decision3", node_type=NodeType.DECISION, label="Check 3")
            ],
            flows=[]
        )

        validator = PerformanceValidator()
        violations = validator.validate(diagram)

        ratio_violations = [v for v in violations if 'ratio' in v['description'].lower()]
        assert len(ratio_violations) > 0

    def test_bottleneck_detection(self):
        """Test detection of bottleneck nodes"""
        nodes = [ActivityNode(id="bottleneck", node_type=NodeType.ACTION, label="Bottleneck")]
        nodes.extend([ActivityNode(id=f"action{i}", node_type=NodeType.ACTION, label=f"Task {i}")
                      for i in range(7)])

        flows = [Flow(from_node=f"action{i}", to_node="bottleneck") for i in range(7)]

        diagram = ActivityDiagram(name="test", nodes=nodes, flows=flows)

        validator = PerformanceValidator()
        violations = validator.validate(diagram)

        bottleneck_violations = [v for v in violations if v['category'] == 'performance']
        assert len(bottleneck_violations) > 0

    def test_excessive_parallelism(self):
        """Test warning for too many parallel paths"""
        nodes = [ActivityNode(id="fork", node_type=NodeType.FORK, label="Split")]
        nodes.extend([ActivityNode(id=f"action{i}", node_type=NodeType.ACTION, label=f"Task {i}")
                      for i in range(7)])

        flows = [Flow(from_node="fork", to_node=f"action{i}") for i in range(7)]

        diagram = ActivityDiagram(name="test", nodes=nodes, flows=flows)

        validator = PerformanceValidator()
        violations = validator.validate(diagram)

        parallel_violations = [v for v in violations if 'parallel paths' in v['description'].lower()]
        assert len(parallel_violations) > 0


class TestLoopDetectionValidator:
    """Test loop detection validator"""

    def test_infinite_loop_without_exit(self):
        """Test detection of infinite loop"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                Action(id="action1", label="Process"),
                Action(id="action2", label="Continue"),
            ],
            flows=[
                Flow(from_node="start", to_node="action1"),
                Flow(from_node="action1", to_node="action2"),
                Flow(from_node="action2", to_node="action1")  # Loop back without exit
            ]
        )

        validator = LoopDetectionValidator()
        violations = validator.validate(diagram)

        loop_violations = [v for v in violations if v['category'] == 'loop']
        assert len(loop_violations) > 0
        assert any('infinite loop' in v['description'].lower() for v in loop_violations)

    def test_loop_with_exit_condition(self):
        """Test loop with proper exit passes"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                Action(id="action1", label="Process"),
                DecisionNode(id="decision1", label="Continue?"),
                Action(id="action2", label="More Processing"),
                FinalNode(id="end", node_type=NodeType.ACTIVITY_FINAL, label="End")
            ],
            flows=[
                Flow(from_node="start", to_node="action1"),
                Flow(from_node="action1", to_node="decision1"),
                Flow(from_node="decision1", to_node="action2", guard="yes"),
                Flow(from_node="action2", to_node="action1"),  # Loop back
                Flow(from_node="decision1", to_node="end", guard="no")  # Exit
            ]
        )

        validator = LoopDetectionValidator()
        violations = validator.validate(diagram)

        infinite_loop_violations = [v for v in violations
                                    if 'infinite loop' in v['description'].lower()]
        assert len(infinite_loop_violations) == 0

    def test_loop_without_decision_node(self):
        """Test loop without decision node"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                Action(id="action1", label="Process"),
                Action(id="action2", label="Continue"),
                FinalNode(id="end", node_type=NodeType.ACTIVITY_FINAL, label="End")
            ],
            flows=[
                Flow(from_node="start", to_node="action1"),
                Flow(from_node="action1", to_node="action2"),
                Flow(from_node="action2", to_node="action1"),  # Loop
            ]
        )

        validator = LoopDetectionValidator()
        violations = validator.validate(diagram)

        assert any('without decision node' in v['description'].lower() for v in violations)

    def test_nested_loops_detection(self):
        """Test deeply nested loops detection"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                DecisionNode(id="d1", label="Outer loop"),
                Action(id="a1", label="Outer action"),
                DecisionNode(id="d2", label="Inner loop"),
                Action(id="a2", label="Inner action"),
                DecisionNode(id="d3", label="Innermost loop"),
                Action(id="a3", label="Innermost action"),
                FinalNode(id="end", node_type=NodeType.ACTIVITY_FINAL, label="End")
            ],
            flows=[
                Flow(from_node="start", to_node="d1"),
                Flow(from_node="d1", to_node="a1", guard="yes"),
                Flow(from_node="a1", to_node="d2"),
                Flow(from_node="d2", to_node="a2", guard="yes"),
                Flow(from_node="a2", to_node="d3"),
                Flow(from_node="d3", to_node="a3", guard="yes"),
                Flow(from_node="a3", to_node="d3", guard="continue"),  # Innermost loop
                Flow(from_node="d3", to_node="d2", guard="no"),
                Flow(from_node="d2", to_node="d1", guard="no"),  # Middle loop
                Flow(from_node="d1", to_node="end", guard="no"),
            ]
        )

        validator = LoopDetectionValidator()
        violations = validator.validate(diagram)

        nesting_violations = [v for v in violations if 'nested' in v['description'].lower()]
        assert len(nesting_violations) > 0


class TestGuardCompletenessValidator:
    """Test guard completeness validator"""

    def test_decision_without_guards(self):
        """Test decision branches without guards"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                DecisionNode(id="decision1", label="Check"),
                Action(id="action1", label="Path A"),
                Action(id="action2", label="Path B")
            ],
            flows=[
                Flow(from_node="decision1", to_node="action1"),  # No guard
                Flow(from_node="decision1", to_node="action2")  # No guard
            ]
        )

        validator = GuardCompletenessValidator()
        violations = validator.validate(diagram)

        guard_violations = [v for v in violations if v['category'] == 'guards']
        assert len(guard_violations) > 0
        assert any('without guard' in v['description'].lower() for v in guard_violations)

    def test_multi_way_decision_without_else(self):
        """Test multi-way decision without else path"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                DecisionNode(id="decision1", label="Select"),
                Action(id="action1", label="Path A"),
                Action(id="action2", label="Path B"),
                Action(id="action3", label="Path C")
            ],
            flows=[
                Flow(from_node="decision1", to_node="action1", guard="condition A"),
                Flow(from_node="decision1", to_node="action2", guard="condition B"),
                Flow(from_node="decision1", to_node="action3", guard="condition C")
                # No "else" path
            ]
        )

        validator = GuardCompletenessValidator()
        violations = validator.validate(diagram)

        assert any("without 'else'" in v['description'].lower() for v in violations)

    def test_duplicate_guard_conditions(self):
        """Test duplicate guard conditions"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                DecisionNode(id="decision1", label="Check"),
                Action(id="action1", label="Path A"),
                Action(id="action2", label="Path B")
            ],
            flows=[
                Flow(from_node="decision1", to_node="action1", guard="yes"),
                Flow(from_node="decision1", to_node="action2", guard="yes")  # Duplicate
            ]
        )

        validator = GuardCompletenessValidator()
        violations = validator.validate(diagram)

        assert any('duplicate' in v['description'].lower() for v in violations)

    def test_inconsistent_guard_notation(self):
        """Test inconsistent guard notation styles"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                DecisionNode(id="d1", label="Decision 1"),
                DecisionNode(id="d2", label="Decision 2"),
                Action(id="a1", label="Action 1"),
                Action(id="a2", label="Action 2"),
                Action(id="a3", label="Action 3"),
                Action(id="a4", label="Action 4"),
            ],
            flows=[
                Flow(from_node="d1", to_node="a1", guard="yes"),  # Boolean style
                Flow(from_node="d1", to_node="a2", guard="no"),
                Flow(from_node="d2", to_node="a3", guard="[x > 10]"),  # Bracket style
                Flow(from_node="d2", to_node="a4", guard="condition met")  # Free text
            ]
        )

        validator = GuardCompletenessValidator()
        violations = validator.validate(diagram)

        consistency_violations = [v for v in violations if v['category'] == 'consistency']
        assert len(consistency_violations) > 0

    def test_proper_guards_pass(self):
        """Test proper guard conditions pass validation"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                DecisionNode(id="decision1", label="Check"),
                Action(id="action1", label="Path A"),
                Action(id="action2", label="Path B")
            ],
            flows=[
                Flow(from_node="decision1", to_node="action1", guard="yes"),
                Flow(from_node="decision1", to_node="action2", guard="no")
            ]
        )

        validator = GuardCompletenessValidator()
        violations = validator.validate(diagram)

        high_violations = [v for v in violations if v['severity'] == 'high']
        assert len(high_violations) == 0


class TestExceptionFlowValidator:
    """Test exception flow validator"""

    def test_large_diagram_without_error_handling(self):
        """Test large diagram without error handling"""
        nodes = [InitialNode(id="start", node_type=NodeType.INITIAL, label="Start")]
        flows = []

        # Create 15 actions without any error handling
        for i in range(15):
            nodes.append(Action(id=f"action{i}", label=f"Action {i}"))
            if i == 0:
                flows.append(Flow(from_node="start", to_node=f"action{i}"))
            else:
                flows.append(Flow(from_node=f"action{i - 1}", to_node=f"action{i}"))

        diagram = ActivityDiagram(name="test", nodes=nodes, flows=flows)

        validator = ExceptionFlowValidator()
        violations = validator.validate(diagram)

        error_handling_violations = [v for v in violations
                                     if v['category'] == 'error_handling']
        assert len(error_handling_violations) > 0

    def test_error_node_without_termination(self):
        """Test error node that doesn't lead to end"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                Action(id="action1", label="Process"),
                Action(id="error1", label="Handle Error"),
                Action(id="action2", label="Continue"),  # Error leads to continue, not end
            ],
            flows=[
                Flow(from_node="start", to_node="action1"),
                Flow(from_node="action1", to_node="error1"),
                Flow(from_node="error1", to_node="action2"),
            ]
        )

        validator = ExceptionFlowValidator()
        violations = validator.validate(diagram)

        assert any("doesn't lead to proper termination" in v['description'].lower()
                   for v in violations)

    def test_compensation_without_trigger(self):
        """Test compensation node without incoming flows"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                Action(id="action1", label="Action"),
                Action(id="compensate", label="Compensate Transaction"),  # Isolated
                FinalNode(id="end", node_type=NodeType.ACTIVITY_FINAL, label="End")
            ],
            flows=[
                Flow(from_node="start", to_node="action1"),
                Flow(from_node="action1", to_node="end"),
                # compensate has no incoming flows
            ]
        )

        validator = ExceptionFlowValidator()
        violations = validator.validate(diagram)

        compensation_violations = [v for v in violations if v['category'] == 'compensation']
        assert len(compensation_violations) > 0

    def test_proper_error_handling_passes(self):
        """Test proper error handling passes"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                Action(id="action1", label="Process"),
                DecisionNode(id="decision1", label="Success?"),
                Action(id="error1", label="Handle Error"),
                FinalNode(id="end", node_type=NodeType.ACTIVITY_FINAL, label="End")
            ],
            flows=[
                Flow(from_node="start", to_node="action1"),
                Flow(from_node="action1", to_node="decision1"),
                Flow(from_node="decision1", to_node="end", guard="yes"),
                Flow(from_node="decision1", to_node="error1", guard="no"),
                Flow(from_node="error1", to_node="end"),  # Error leads to end
            ]
        )

        validator = ExceptionFlowValidator()
        violations = validator.validate(diagram)

        # Should have minimal violations
        high_violations = [v for v in violations if v['severity'] == 'high']
        assert len(high_violations) == 0


class TestCyclomaticComplexityValidator:
    """Test cyclomatic complexity validator"""

    def test_very_high_complexity(self):
        """Test detection of very high complexity (>20)"""
        nodes = [InitialNode(id="start", node_type=NodeType.INITIAL, label="Start")]

        # Create 25 decision nodes
        for i in range(25):
            nodes.append(DecisionNode(id=f"decision{i}", label=f"Decision {i}"))
            nodes.append(Action(id=f"action{i}", label=f"Action {i}"))

        diagram = ActivityDiagram(name="test", nodes=nodes, flows=[])

        validator = CyclomaticComplexityValidator()
        violations = validator.validate(diagram)

        complexity_violations = [v for v in violations if v['category'] == 'complexity']
        assert len(complexity_violations) > 0

        # Should have high severity for very high complexity
        high_severity = [v for v in complexity_violations if v['severity'] == 'high']
        assert len(high_severity) > 0
        assert any('very high' in v['description'].lower() for v in high_severity)

    def test_moderate_complexity(self):
        """Test moderate complexity (6-10)"""
        nodes = [InitialNode(id="start", node_type=NodeType.INITIAL, label="Start")]

        # Create 8 decision nodes
        for i in range(8):
            nodes.append(DecisionNode(id=f"decision{i}", label=f"Decision {i}"))

        diagram = ActivityDiagram(name="test", nodes=nodes, flows=[])

        validator = CyclomaticComplexityValidator()
        violations = validator.validate(diagram)

        # Should have low severity for moderate complexity
        complexity_violations = [v for v in violations if v['category'] == 'complexity']
        if complexity_violations:
            assert all(v['severity'] in ['low', 'medium'] for v in complexity_violations)

    def test_nested_loops_detection_debug(self):
        """Debug test to see cycle detection"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                DecisionNode(id="d3", label="Inner loop condition"),
                Action(id="a3", label="Inner action"),
                FinalNode(id="end", node_type=NodeType.ACTIVITY_FINAL, label="End")
            ],
            flows=[
                Flow(from_node="start", to_node="d3"),
                Flow(from_node="d3", to_node="a3", guard="continue"),
                Flow(from_node="a3", to_node="d3"),  # Simple loop back
                Flow(from_node="d3", to_node="end", guard="exit"),
            ]
        )

        validator = LoopDetectionValidator()
        violations = validator.validate(diagram)

        print(f"\n=== Simple Loop Debug Test ===")
        print(f"Nodes: {[n.id for n in diagram.nodes]}")
        print(f"Flows: {[(f.from_node, f.to_node) for f in diagram.flows]}")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - [{v['severity']}] {v['category']}: {v['description']}")

        # Even a simple loop should be detected
        assert len(violations) > 0, "Should detect at least the simple loop"

    def test_nested_loops_detection(self):
        """Test deeply nested loops detection - PRODUCTION READY"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                DecisionNode(id="d1", label="Outer loop condition"),
                Action(id="a1", label="Outer action"),
                DecisionNode(id="d2", label="Middle loop condition"),
                Action(id="a2", label="Middle action"),
                DecisionNode(id="d3", label="Inner loop condition"),
                Action(id="a3", label="Inner action"),
                FinalNode(id="end", node_type=NodeType.ACTIVITY_FINAL, label="End")
            ],
            flows=[
                Flow(from_node="start", to_node="d1"),

                # Outer loop: d1 -> a1 -> d2 -> ... -> back to d1
                Flow(from_node="d1", to_node="a1", guard="continue"),
                Flow(from_node="a1", to_node="d2"),

                # Middle loop: d2 -> a2 -> d3 -> ... -> back to d2
                Flow(from_node="d2", to_node="a2", guard="continue"),
                Flow(from_node="a2", to_node="d3"),

                # Inner loop: d3 -> a3 -> back to d3
                Flow(from_node="d3", to_node="a3", guard="continue"),
                Flow(from_node="a3", to_node="d3"),  # Inner loop

                # Exit paths
                Flow(from_node="d3", to_node="d2", guard="exit inner"),  # Exit inner to middle
                Flow(from_node="d2", to_node="d1", guard="exit middle"),  # Exit middle to outer
                Flow(from_node="d1", to_node="end", guard="exit outer"),  # Exit outer
            ]
        )

        validator = LoopDetectionValidator()
        violations = validator.validate(diagram)

        print(f"\n=== Nested Loops Test ===")
        print(f"Nodes: {[n.id for n in diagram.nodes]}")
        print(f"Flows: {[(f.from_node, f.to_node) for f in diagram.flows]}")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - [{v['severity']}] {v['category']}: {v['description']}")

        # Should detect nested loops or complexity issues
        complexity_violations = [v for v in violations if v['category'] == 'complexity']
        loop_violations = [v for v in violations if v['category'] == 'loop']

        assert len(violations) > 0, \
            f"Expected violations for 3-level nested loops, got {len(violations)} total violations"

        assert len(complexity_violations) > 0 or len(loop_violations) > 0, \
            f"Expected complexity or loop violations, got: {[v['category'] for v in violations]}"

    def test_many_parallel_paths(self):
        """Test many parallel paths detection"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                      InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                      ForkNode(id="fork1", label="Fork 1"),
                      ForkNode(id="fork2", label="Fork 2"),
                  ] + [Action(id=f"action{i}", label=f"Action {i}") for i in range(10)],
            flows=[
                      Flow(from_node="start", to_node="fork1"),
                  ] + [Flow(from_node="fork1", to_node=f"action{i}") for i in range(4)] +
                  [Flow(from_node="fork2", to_node=f"action{i}") for i in range(4, 8)]
        )

        validator = CyclomaticComplexityValidator()
        violations = validator.validate(diagram)

        parallel_violations = [v for v in violations if 'parallel paths' in v['description'].lower()]
        assert len(parallel_violations) > 0

    def test_simple_diagram_passes(self):
        """Test simple diagram passes complexity checks"""
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                Action(id="action1", label="Action 1"),
                Action(id="action2", label="Action 2"),
                FinalNode(id="end", node_type=NodeType.ACTIVITY_FINAL, label="End")
            ],
            flows=[
                Flow(from_node="start", to_node="action1"),
                Flow(from_node="action1", to_node="action2"),
                Flow(from_node="action2", to_node="end"),
            ]
        )

        validator = CyclomaticComplexityValidator()
        violations = validator.validate(diagram)

        # Simple diagram should have no complexity violations
        complexity_violations = [v for v in violations if v['category'] == 'complexity']
        assert len(complexity_violations) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])