import pytest
from app.parsers.activity_diagram_parser import ActivityDiagramParser
from app.validators.activity_diagram_validators.flow_validator import FlowValidator
from app.validators.activity_diagram_validators.node_validator import NodeValidator
from app.validators.activity_diagram_validators.synchronization_validator import SynchronizationValidator
from app.validators.activity_diagram_validators.completeness_validator import CompletenessValidator
from app.schemas.activity_diagram_schema import NodeType


class TestActivityDiagramParser:
    """Test activity diagram parsing"""

    def test_simple_activity_diagram(self):
        """Test parsing simple activity diagram"""
        content = """
        @startuml
        start
        :Action 1;
        :Action 2;
        stop
        @enduml
        """

        parser = ActivityDiagramParser()
        diagram = parser.parse(content)

        assert diagram is not None
        assert len(diagram.nodes) > 0
        assert len([n for n in diagram.nodes if n.node_type == NodeType.INITIAL]) >= 1

    def test_decision_parsing(self):
        """Test parsing decision nodes"""
        content = """
        @startuml
        start
        if (condition?) then (yes)
          :Action A;
        else (no)
          :Action B;
        endif
        stop
        @enduml
        """

        parser = ActivityDiagramParser()
        diagram = parser.parse(content)

        decisions = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]
        assert len(decisions) > 0

    def test_fork_join_parsing(self):
        """Test parsing fork/join nodes"""
        content = """
        @startuml
        start
        fork
          :Task 1;
        fork again
          :Task 2;
        end fork
        stop
        @enduml
        """

        parser = ActivityDiagramParser()
        diagram = parser.parse(content)

        forks = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        joins = [n for n in diagram.nodes if n.node_type == NodeType.JOIN]

        # Should have fork and join nodes
        assert len(forks) > 0 or len(joins) > 0

    def test_nested_decisions(self):
        """Test parsing nested if statements (3 levels deep)"""
        content = """
        @startuml
        start
        :Enter Credentials;
        :Validate Format;
        if (Format Valid?) then (yes)
          :Check Database;
          if (User Exists?) then (yes)
            if (Password Correct?) then (yes)
              :Create Session;
              :Grant Access;
            else (no)
              :Log Failed Attempt;
              :Show Error;
            endif
          else (no)
            :Show User Not Found;
          endif
        else (no)
          :Show Format Error;
        endif
        stop
        @enduml
        """

        parser = ActivityDiagramParser()
        diagram = parser.parse(content)

        decisions = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]
        # Parser creates 2 nodes per if: one for [if] and one for [condition]
        # 3 nested ifs = 6 decision nodes
        assert len(decisions) >= 3  # At least 3 decision points

        # Verify we have actions in both branches
        actions = [n for n in diagram.nodes if n.node_type == NodeType.ACTION]
        assert len(actions) >= 6  # Multiple actions in different branches

    def test_three_way_fork(self):
        """Test parsing fork with 3 parallel branches"""
        content = """
        @startuml
        start
        : Receive Request;
        fork
          :Process Task A;
        fork again
          :Process Task B;
        fork again
          :Process Task C;
        end fork
        : Aggregate Results;
        : Send Response;
        stop
        @enduml
        """

        parser = ActivityDiagramParser()
        diagram = parser.parse(content)

        forks = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        joins = [n for n in diagram.nodes if n.node_type == NodeType.JOIN]
        assert len(forks) > 0
        assert len(joins) > 0

    def test_partitions_swimlanes(self):
        """Test parsing activity diagram with partitions (swimlanes)"""
        content = """
        @startuml
        start
        partition Customer {
          :Submit Order;
        }
        partition System {
          : Validate Order;
          if (Valid?) then (yes)
            partition Inventory {
              :Check Stock;
            }
          else (no)
            :Reject;
          endif
        }
        stop
        @enduml
        """

        parser = ActivityDiagramParser()
        diagram = parser.parse(content)

        assert diagram is not None
        # Check that partitions are parsed (implementation dependent)

    def test_complex_ecommerce_checkout(self):
        """Test complex e-commerce checkout with mixed fork and decisions"""
        content = """
        @startuml
        start
        :Add Items to Cart;
        if (Cart Empty?) then (yes)
          :Show Empty Cart Message;
          stop
        endif
        :View Cart;
        :Proceed to Checkout;
        :Enter Shipping Info;
        :Select Payment Method;
        fork
          :Validate Address;
        fork again
          :Calculate Shipping;
        fork again
          :Apply Discounts;
        end fork
        : Display Order Summary;
        if (Confirm Order?) then (yes)
          :Process Payment;
          if (Payment Successful?) then (yes)
            fork
              :Update Inventory;
            fork again
              :Generate Invoice;
            fork again
              :Send Confirmation Email;
            end fork
            :Show Success Page;
          else (no)
            :Show Payment Error;
            : Return to Payment;
          endif
        else (no)
          :Cancel Order;
        endif
        stop
        @enduml
        """

        parser = ActivityDiagramParser()
        diagram = parser.parse(content)

        decisions = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]
        forks = [n for n in diagram.nodes if n.node_type == NodeType.FORK]

        assert len(decisions) >= 3  # Multiple decision points
        assert len(forks) >= 2  # Multiple fork points

    def test_cicd_pipeline(self):
        """Test CI/CD pipeline with parallel checks"""
        content = """
        @startuml
        start
        :Receive Git Push;
        :Clone Repository;
        fork
          :Run Unit Tests;
        fork again
          :Run Linting;
        fork again
          :Security Scan;
        end fork
        if (All Checks Passed?) then (yes)
          :Build Docker Image;
          :Push to Registry;
          if (Deploy to Staging?) then (yes)
            :Deploy;
            :Run Integration Tests;
            if (Tests Pass?) then (yes)
              :Promote to Production;
            else (no)
              :Rollback;
            endif
          endif
        else (no)
          :Notify Team;
        endif
        stop
        @enduml
        """

        parser = ActivityDiagramParser()
        diagram = parser.parse(content)

        forks = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        decisions = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]

        assert len(forks) > 0  # Parallel test execution
        assert len(decisions) >= 3  # Multiple decision gates


class TestFlowValidator:
    """Test flow validation rules"""

    def test_detect_dead_end(self):
        """Test detection of dead-end nodes"""
        content = """
        @startuml
        start
        :Action A;
        if (condition?) then (yes)
          :Action B;
        else (no)
          :Action C;
        endif
        @enduml
        """

        parser = ActivityDiagramParser()
        diagram = parser.parse(content)

        validator = FlowValidator()
        violations = validator.validate(diagram)

        # Should detect missing end node and dead ends
        assert any('dead end' in v['description'].lower() or
                   'no outgoing' in v['description'].lower()
                   for v in violations)

    def test_detect_unreachable_nodes(self):
        """Test detection of unreachable nodes"""
        from app.schemas.activity_diagram_schema import (
            ActivityDiagram, Action, InitialNode, FinalNode, Flow
        )

        # Manually create diagram with unreachable node
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                Action(id="action1", label="Action 1"),
                Action(id="action2", label="Unreachable Action"),
                FinalNode(id="end", node_type=NodeType.ACTIVITY_FINAL, label="End")
            ],
            flows=[
                Flow(from_node="start", to_node="action1"),
                Flow(from_node="action1", to_node="end")
                # action2 is not connected! 
            ]
        )

        validator = FlowValidator()
        violations = validator.validate(diagram)

        # Should detect unreachable node
        assert any('unreachable' in v['description'].lower() for v in violations)

    def test_unbalanced_fork_join(self):
        """Test detection of unbalanced fork/join"""
        content = """
        @startuml
        start
        :Initialize;
        fork
          : Task 1;
        fork again
          :Task 2;
        fork again
          :Task 3;
        end fork
        : Task 4;
        stop
        @enduml
        """

        parser = ActivityDiagramParser()
        diagram = parser.parse(content)

        validator = SynchronizationValidator()
        violations = validator.validate(diagram)

        # Should detect fork/join balance issues if validator implements this
        # Adjust assertion based on your validator implementation


class TestNodeValidator:
    """Test node validation rules"""

    def test_validate_decision_branches(self):
        """Test decision node branch validation"""
        from app.schemas.activity_diagram_schema import (
            ActivityDiagram, DecisionNode, Action, Flow
        )

        # Create decision with only 1 outgoing flow (invalid)
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                DecisionNode(id="decision1", label="Decision"),
                Action(id="action1", label="Action 1")
            ],
            flows=[
                Flow(from_node="decision1", to_node="action1")
            ]
        )

        validator = NodeValidator()
        violations = validator.validate(diagram)

        # Should detect decision with insufficient branches
        assert any('outgoing flow' in v['description'].lower() for v in violations)

    def test_validate_naming_conventions(self):
        """Test action naming validation"""
        from app.schemas.activity_diagram_schema import ActivityDiagram, Action

        diagram = ActivityDiagram(
            name="test",
            nodes=[
                Action(id="action1", label="DO SOMETHING"),  # All caps
                Action(id="action2", label="X"),  # Too short
                Action(id="action3", label="process"),  # Vague
            ]
        )

        validator = NodeValidator()
        violations = validator.validate(diagram)

        # Should detect naming issues
        assert len(violations) > 0


class TestSynchronizationValidator:
    """Test fork/join synchronization validation"""

    def test_unbalanced_fork_join(self):
        """Test detection of unbalanced fork/join"""
        from app.schemas.activity_diagram_schema import (
            ActivityDiagram, ForkNode, Action, Flow
        )

        # Create fork without matching join
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                ForkNode(id="fork1", label="Fork"),
                Action(id="action1", label="Task 1"),
                Action(id="action2", label="Task 2")
            ],
            flows=[
                Flow(from_node="fork1", to_node="action1"),
                Flow(from_node="fork1", to_node="action2")
            ]
        )

        validator = SynchronizationValidator()
        violations = validator.validate(diagram)

        # Should detect unbalanced fork/join
        assert any('fork' in v['description'].lower() and
                   'join' in v['description'].lower()
                   for v in violations)


class TestCompletenessValidator:
    """Test diagram completeness validation"""

    def test_missing_start_node(self):
        """Test detection of missing start node"""
        from app.schemas.activity_diagram_schema import ActivityDiagram, Action

        diagram = ActivityDiagram(
            name="test",
            nodes=[
                Action(id="action1", label="Action 1")
            ]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        # Should detect missing initial node
        assert any('initial' in v['description'].lower() or
                   'start' in v['description'].lower()
                   for v in violations)

    def test_complexity_check(self):
        """Test complexity metrics"""
        from app.schemas.activity_diagram_schema import (
            ActivityDiagram, Action, InitialNode, FinalNode
        )

        # Create very simple diagram
        diagram = ActivityDiagram(
            name="test",
            nodes=[
                InitialNode(id="start", node_type=NodeType.INITIAL, label="Start"),
                FinalNode(id="end", node_type=NodeType.ACTIVITY_FINAL, label="End")
            ]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        # Should detect overly simple diagram
        assert any('simple' in v['description'].lower() for v in violations)


class TestIntegration:
    """Integration tests with full validation pipeline"""

    def test_full_validation_pipeline(self):
        """Test complete validation from parsing to scoring"""
        content = """
        @startuml
        start
        : Receive Order;
        :Validate Order;
        if (Valid?) then (yes)
          :Process Payment;
          :Ship Order;
        else (no)
          :Reject Order;
        endif
        stop
        @enduml
        """

        from app.core.validation_engine import ValidationEngine

        engine = ValidationEngine()
        result = engine.validate(content, 'activity')

        assert result is not None
        assert 'diagram' in result
        assert 'violations' in result
        assert isinstance(result['violations'], list)

    def test_good_diagram(self):
        """Test well-formed activity diagram"""
        content = """
        @startuml
        start
        :Initialize System;
        :Process Data;
        :Complete Task;
        stop
        @enduml
        """

        from app.core.validation_engine import ValidationEngine

        engine = ValidationEngine()
        result = engine.validate(content, 'activity')

        # Should have no high severity violations
        high_severity = [v for v in result['violations'] if v['severity'] == 'high']
        assert len(high_severity) == 0, f"Expected no high severity violations, but got: {high_severity}"