"""Comprehensive tests for all activity diagram validators"""
import pytest
from app.schemas.activity_diagram_schema import (
    ActivityDiagram, ActivityNode, Flow, NodeType, Partition
)
from app.validators.activity_diagram_validators.flow_validator import FlowValidator
from app.validators.activity_diagram_validators.node_validator import NodeValidator
from app.validators.activity_diagram_validators.synchronization_validator import SynchronizationValidator
from app.validators.activity_diagram_validators.completeness_validator import CompletenessValidator
from app.validators.activity_diagram_validators.performance_validator import PerformanceValidator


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

        print(f"\n=== Fork Violations Debug ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('description')} [{v.get('category')}]")

        fork_violations = [v for v in violations
                           if v.get('category') == 'synchronization' and
                           'fork' in v.get('element', '').lower()]
        assert len(fork_violations) > 0, f"Expected fork violations, got: {violations}"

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

        print(f"\n=== Join Violations Debug ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('description')} [{v.get('category')}]")

        join_violations = [v for v in violations
                           if v.get('category') == 'synchronization' and
                           'join' in v.get('element', '').lower()]
        assert len(join_violations) > 0, f"Expected join violations, got: {violations}"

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

        corresponding_violations = [v for v in violations if 'no corresponding join' in v['description'].lower()]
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


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])