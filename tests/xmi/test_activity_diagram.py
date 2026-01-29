import pytest
from app.parsers.xmi.activity_diagram_parser import XMIActivityDiagramParser
from app.schemas.activity_diagram_schema import (
    ActivityDiagram, NodeType, InitialNode, FinalNode,
    Action, DecisionNode, MergeNode, ForkNode, JoinNode, Flow, Partition
)
from app.validators.activity_diagram_validators.flow_validator import FlowValidator
from app.validators.activity_diagram_validators.node_validator import NodeValidator
from app.validators.activity_diagram_validators.synchronization_validator import SynchronizationValidator
from app.validators.activity_diagram_validators.completeness_validator import CompletenessValidator


class TestXMIActivityDiagramParser:
    """Test suite for XMI Activity Diagram Parser"""

    @pytest.fixture
    def parser(self):
        """Create parser instance for tests"""
        return XMIActivityDiagramParser()

    def test_simple_linear_flow(self, parser):
        """Test parsing a simple linear activity diagram"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Simple Process">
            <node xmi:type="uml:InitialNode" xmi:id="initial1" name="Start"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action1" name="Process Data"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="final1" name="End"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="initial1" target="action1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow2" source="action1" target="final1"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        assert isinstance(diagram, ActivityDiagram)
        assert len(diagram.nodes) == 3
        assert len(diagram.flows) == 2

        # Check initial node
        initial = next(n for n in diagram.nodes if n.id == "initial1")
        assert initial.node_type == NodeType.INITIAL

        # Check action
        action = next(n for n in diagram.nodes if n.id == "action1")
        assert action.node_type == NodeType.ACTION
        assert action.label == "Process Data"

    def test_decision_and_merge(self, parser):
        """Test parsing decision and merge nodes"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Decision Process">
            <node xmi:type="uml:InitialNode" xmi:id="initial1"/>
            <node xmi:type="uml:DecisionNode" xmi:id="decision1" name="Check Status"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action1" name="Handle Success"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action2" name="Handle Failure"/>
            <node xmi:type="uml:MergeNode" xmi:id="merge1"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="final1"/>

            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="initial1" target="decision1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow2" source="decision1" target="action1" guard="success"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow3" source="decision1" target="action2" guard="failure"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow4" source="action1" target="merge1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow5" source="action2" target="merge1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow6" source="merge1" target="final1"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        # Check decision node
        decision = next(n for n in diagram.nodes if n.node_type == NodeType.DECISION)
        assert decision.id == "decision1"

        # Check merge node
        merge = next(n for n in diagram.nodes if n.node_type == NodeType.MERGE)
        assert merge.id == "merge1"

        # Check guards on flows
        guarded_flows = [f for f in diagram.flows if f.guard is not None]
        assert len(guarded_flows) >= 2

    def test_fork_and_join(self, parser):
        """Test parsing fork and join nodes for parallel execution"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Parallel Process">
            <node xmi:type="uml:InitialNode" xmi:id="initial1"/>
            <node xmi:type="uml:ForkNode" xmi:id="fork1"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action1" name="Task 1"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action2" name="Task 2"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action3" name="Task 3"/>
            <node xmi:type="uml:JoinNode" xmi:id="join1"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="final1"/>

            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="initial1" target="fork1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow2" source="fork1" target="action1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow3" source="fork1" target="action2"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow4" source="fork1" target="action3"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow5" source="action1" target="join1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow6" source="action2" target="join1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow7" source="action3" target="join1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow8" source="join1" target="final1"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        # Check fork node
        fork = next(n for n in diagram.nodes if n.node_type == NodeType.FORK)
        assert fork.id == "fork1"
        outgoing = diagram.get_outgoing_flows(fork.id)
        assert len(outgoing) == 3  # Three parallel branches

        # Check join node
        join = next(n for n in diagram.nodes if n.node_type == NodeType.JOIN)
        assert join.id == "join1"
        incoming = diagram.get_incoming_flows(join.id)
        assert len(incoming) == 3  # Three branches joining

    def test_activity_partitions(self, parser):
        """Test parsing activity partitions (swimlanes)"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Cross-Functional Process">
            <partition xmi:type="uml:ActivityPartition" xmi:id="part1" name="Customer">
                <node idref="action1"/>
                <node idref="action2"/>
            </partition>
            <partition xmi:type="uml:ActivityPartition" xmi:id="part2" name="System">
                <node idref="action3"/>
                <node idref="action4"/>
            </partition>

            <node xmi:type="uml:InitialNode" xmi:id="initial1"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action1" name="Submit Order"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action2" name="Confirm Receipt"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action3" name="Validate Order"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action4" name="Process Payment"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="final1"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        assert len(diagram.partitions) == 2

        # Check partition names
        partition_names = [p.name for p in diagram.partitions]
        assert "Customer" in partition_names
        assert "System" in partition_names

        # Check node assignments
        customer_part = next(p for p in diagram.partitions if p.name == "Customer")
        assert len(customer_part.nodes) == 2

    def test_flow_final_vs_activity_final(self, parser):
        """Test distinguishing between FlowFinalNode and ActivityFinalNode"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Multi-End Process">
            <node xmi:type="uml:InitialNode" xmi:id="initial1"/>
            <node xmi:type="uml:DecisionNode" xmi:id="decision1"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action1" name="Main Path"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action2" name="Alternative Path"/>
            <node xmi:type="uml:FlowFinalNode" xmi:id="flowfinal1"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="activityfinal1"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        # Check for flow final node
        flow_final = next(n for n in diagram.nodes if n.id == "flowfinal1")
        assert isinstance(flow_final, FinalNode)
        assert flow_final.is_flow_final == True
        assert flow_final.node_type == NodeType.FINAL

        # Check for activity final node
        activity_final = next(n for n in diagram.nodes if n.id == "activityfinal1")
        assert isinstance(activity_final, FinalNode)
        assert activity_final.is_flow_final == False
        assert activity_final.node_type == NodeType.ACTIVITY_FINAL

    def test_nested_decisions(self, parser):
        """Test parsing nested decision structures (3 levels deep)"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Login Authentication">
            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act1" name="Enter Credentials"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act2" name="Validate Format"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec1" name="Format Valid?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act3" name="Check Database"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec2" name="User Exists?"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec3" name="Password Correct?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act4" name="Create Session"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act5" name="Grant Access"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act6" name="Log Failed Attempt"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act7" name="Show Error"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act8" name="Show User Not Found"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act9" name="Show Format Error"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        decisions = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]
        assert len(decisions) >= 3  # At least 3 decision points

        # Verify we have actions in both branches
        actions = [n for n in diagram.nodes if n.node_type == NodeType.ACTION]
        assert len(actions) >= 6  # Multiple actions in different branches

    def test_supports_diagram_type(self, parser):
        """Test supports_diagram_type method"""
        assert parser.supports_diagram_type('activity') is True
        assert parser.supports_diagram_type('Activity') is True
        assert parser.supports_diagram_type('ACTIVITY') is True
        assert parser.supports_diagram_type('class') is False
        assert parser.supports_diagram_type('sequence') is False

    def test_empty_diagram(self, parser):
        """Test parsing an empty or minimal diagram"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Empty Process">
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        assert isinstance(diagram, ActivityDiagram)
        assert len(diagram.nodes) == 0
        assert len(diagram.flows) == 0

    def test_complex_ecommerce_checkout(self, parser):
        """Test complex e-commerce checkout workflow"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="E-commerce Checkout">
            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act1" name="Add Items to Cart"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec1" name="Cart Empty?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act2" name="Show Empty Cart Message"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act3" name="View Cart"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act4" name="Proceed to Checkout"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act5" name="Enter Shipping Info"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act6" name="Select Payment Method"/>
            <node xmi:type="uml:ForkNode" xmi:id="fork1"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act7" name="Validate Address"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act8" name="Calculate Shipping"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act9" name="Apply Discounts"/>
            <node xmi:type="uml:JoinNode" xmi:id="join1"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act10" name="Display Order Summary"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec2" name="Confirm Order?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act11" name="Process Payment"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec3" name="Payment Successful?"/>
            <node xmi:type="uml:ForkNode" xmi:id="fork2"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act12" name="Update Inventory"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act13" name="Generate Invoice"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act14" name="Send Confirmation Email"/>
            <node xmi:type="uml:JoinNode" xmi:id="join2"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act15" name="Show Success Page"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act16" name="Show Payment Error"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act17" name="Cancel Order"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end1"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end2"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        decisions = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]
        forks = [n for n in diagram.nodes if n.node_type == NodeType.FORK]

        assert len(decisions) >= 3  # Multiple decision points
        assert len(forks) >= 2  # Multiple fork points

    def test_cicd_pipeline(self, parser):
        """Test CI/CD pipeline with parallel checks"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="CI/CD Pipeline">
            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act1" name="Receive Git Push"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act2" name="Clone Repository"/>
            <node xmi:type="uml:ForkNode" xmi:id="fork1"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act3" name="Run Unit Tests"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act4" name="Run Linting"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act5" name="Security Scan"/>
            <node xmi:type="uml:JoinNode" xmi:id="join1"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec1" name="All Checks Passed?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act6" name="Build Docker Image"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act7" name="Push to Registry"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec2" name="Deploy to Staging?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act8" name="Deploy"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act9" name="Run Integration Tests"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec3" name="Tests Pass?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act10" name="Promote to Production"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act11" name="Rollback"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act12" name="Notify Team"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        forks = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        decisions = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]

        assert len(forks) > 0  # Parallel test execution
        assert len(decisions) >= 3  # Multiple decision gates

    def test_medical_diagnosis_workflow(self, parser):
        """Test medical diagnosis and treatment workflow"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Medical Diagnosis">
            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act1" name="Patient Registration"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act2" name="Triage Assessment"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec1" name="Urgent Care Needed?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act3" name="Emergency Treatment"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act4" name="Initial Examination"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act5" name="Document Symptoms"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act6" name="Check Vital Signs"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec2" name="Further Tests?"/>
            <node xmi:type="uml:ForkNode" xmi:id="fork1" name="Order Multiple Tests"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act7" name="Blood Test"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act8" name="Imaging Scan"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act9" name="ECG Test"/>
            <node xmi:type="uml:JoinNode" xmi:id="join1" name="Compile Results"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act10" name="Doctor Reviews Results"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec3" name="Clear Diagnosis?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act11" name="Specialist Consultation"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act12" name="Create Treatment Plan"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        # Verify medical workflow structure
        assert len(diagram.nodes) >= 15

        # Verify parallel test ordering
        fork_nodes = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        join_nodes = [n for n in diagram.nodes if n.node_type == NodeType.JOIN]

        assert len(fork_nodes) >= 1
        assert len(join_nodes) >= 1

    def test_loan_approval_with_swimlanes(self, parser):
        """Test loan approval workflow with multiple actors (swimlanes)"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Loan Approval Process">
            <partition xmi:type="uml:ActivityPartition" xmi:id="part1" name="Customer">
                <node idref="act1"/>
                <node idref="act2"/>
                <node idref="act3"/>
            </partition>
            <partition xmi:type="uml:ActivityPartition" xmi:id="part2" name="AutomatedSystem">
                <node idref="act4"/>
                <node idref="dec1"/>
                <node idref="act5"/>
                <node idref="act6"/>
                <node idref="dec2"/>
            </partition>
            <partition xmi:type="uml:ActivityPartition" xmi:id="part3" name="LoanOfficer">
                <node idref="act7"/>
                <node idref="act8"/>
                <node idref="dec3"/>
            </partition>
            <partition xmi:type="uml:ActivityPartition" xmi:id="part4" name="Manager">
                <node idref="act9"/>
                <node idref="dec4"/>
            </partition>

            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act1" name="Submit Application"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act2" name="Provide Additional Info"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act3" name="Review Decision"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act4" name="Receive Application"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec1" name="Data Complete?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act5" name="Run Credit Check"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act6" name="Calculate Risk Score"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec2" name="Auto Approve?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act7" name="Manual Review"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act8" name="Request Documents"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec3" name="Approve?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act9" name="Manager Review"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec4" name="Manager Approve?"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        # Verify swimlanes/partitions
        assert len(diagram.partitions) == 4
        partition_names = [p.name for p in diagram.partitions]
        assert "Customer" in partition_names
        assert "AutomatedSystem" in partition_names
        assert "LoanOfficer" in partition_names
        assert "Manager" in partition_names

    def test_error_handling_invalid_xml(self, parser):
        """Test error handling for invalid XML"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1"
            <node xmi:type="uml:InitialNode"
        """

        with pytest.raises(ValueError):
            parser.parse(xmi_content)

    def test_diagram_serialization(self, parser):
        """Test that parsed diagram can be serialized to dict"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Test Process">
            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:DecisionNode" xmi:id="decision"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action" name="Action"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="start" target="decision"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow2" source="decision" target="action" guard="yes"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow3" source="action" target="end"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        # Test to_dict serialization
        diagram_dict = diagram.to_dict()

        assert 'name' in diagram_dict
        assert 'diagram_type' in diagram_dict
        assert 'nodes' in diagram_dict
        assert 'flows' in diagram_dict
        assert 'partitions' in diagram_dict

        assert len(diagram_dict['nodes']) == 4
        assert len(diagram_dict['flows']) == 3
        assert diagram_dict['diagram_type'] == 'activity'

    def test_utility_methods(self, parser):
        """Test diagram utility methods"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Utility Test">
            <node xmi:type="uml:InitialNode" xmi:id="A"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="B" name="Process"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="C"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="A" target="B"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow2" source="B" target="C"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)

        # Test get_node_by_id
        node_a = diagram.get_node_by_id("A")
        assert node_a is not None
        assert node_a.id == "A"

        # Test get_incoming_flows
        incoming_b = diagram.get_incoming_flows("B")
        assert len(incoming_b) == 1
        assert incoming_b[0].from_node == "A"

        # Test get_outgoing_flows
        outgoing_b = diagram.get_outgoing_flows("B")
        assert len(outgoing_b) == 1
        assert outgoing_b[0].to_node == "C"

        # Test get_elements
        elements = diagram.get_elements()
        assert len(elements) == 5  # 3 nodes + 2 flows


class TestXMIActivityDiagramValidators:
    """Test validators with XMI activity diagrams"""

    @pytest.fixture
    def parser(self):
        return XMIActivityDiagramParser()

    def test_flow_validator_dead_end(self, parser):
        """Test detection of dead-end nodes"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Dead End Test">
            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action1" name="Action A"/>
            <node xmi:type="uml:DecisionNode" xmi:id="decision1"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action2" name="Action B"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action3" name="Action C"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="start" target="action1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow2" source="action1" target="decision1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow3" source="decision1" target="action2" guard="yes"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow4" source="decision1" target="action3" guard="no"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)
        validator = FlowValidator()
        violations = validator.validate(diagram)

        # Should detect missing end node and dead ends
        assert any('dead end' in v['description'].lower() or
                   'no outgoing' in v['description'].lower()
                   for v in violations)

    def test_flow_validator_unreachable_nodes(self, parser):
        """Test detection of unreachable nodes"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Unreachable Test">
            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action1" name="Action 1"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action2" name="Unreachable Action"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="start" target="action1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow2" source="action1" target="end"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)
        validator = FlowValidator()
        violations = validator.validate(diagram)

        # Should detect unreachable node
        assert any('unreachable' in v['description'].lower() for v in violations)

    def test_node_validator_decision_branches(self, parser):
        """Test decision node branch validation"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Decision Test">
            <node xmi:type="uml:DecisionNode" xmi:id="decision1" name="Decision"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action1" name="Action 1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="decision1" target="action1"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)
        validator = NodeValidator()
        violations = validator.validate(diagram)

        # Should detect decision with insufficient branches
        assert any('outgoing flow' in v['description'].lower() for v in violations)

    def test_synchronization_validator_unbalanced_fork_join(self, parser):
        """Test detection of unbalanced fork/join"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Unbalanced Fork Test">
            <node xmi:type="uml:ForkNode" xmi:id="fork1" name="Fork"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action1" name="Task 1"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="action2" name="Task 2"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="fork1" target="action1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow2" source="fork1" target="action2"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)
        validator = SynchronizationValidator()
        violations = validator.validate(diagram)

        # Should detect unbalanced fork/join
        assert any('fork' in v['description'].lower() and
                   'join' in v['description'].lower()
                   for v in violations)

    def test_completeness_validator_missing_start(self, parser):
        """Test detection of missing start node"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="No Start Test">
            <node xmi:type="uml:OpaqueAction" xmi:id="action1" name="Action 1"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)
        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        # Should detect missing initial node
        assert any('initial' in v['description'].lower() or
                   'start' in v['description'].lower()
                   for v in violations)

    def test_completeness_validator_too_simple(self, parser):
        """Test complexity check for overly simple diagrams"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Simple Test">
            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end"/>
        </uml:Activity>
        """

        diagram = parser.parse(xmi_content)
        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        # Should detect overly simple diagram
        assert any('simple' in v['description'].lower() for v in violations)


class TestXMIActivityDiagramIntegration:
    """Integration tests with full validation pipeline"""

    @pytest.fixture
    def parser(self):
        return XMIActivityDiagramParser()

    def test_full_validation_pipeline(self):
        """Test complete validation from parsing to scoring"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Order Process">
            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act1" name="Receive Order"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act2" name="Validate Order"/>
            <node xmi:type="uml:DecisionNode" xmi:id="dec1" name="Valid?"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act3" name="Process Payment"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act4" name="Ship Order"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act5" name="Reject Order"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="start" target="act1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow2" source="act1" target="act2"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow3" source="act2" target="dec1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow4" source="dec1" target="act3" guard="yes"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow5" source="dec1" target="act5" guard="no"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow6" source="act3" target="act4"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow7" source="act4" target="end"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow8" source="act5" target="end"/>
        </uml:Activity>
        """

        from app.core.validation_engine import ValidationEngine

        # Note: ValidationEngine needs to support XMI format
        # This may need adjustment based on your validation engine implementation
        engine = ValidationEngine()
        result = engine.validate(xmi_content, 'activity', format='xmi')

        assert result is not None
        assert 'diagram' in result
        assert 'violations' in result
        assert isinstance(result['violations'], list)

    def test_good_diagram_quality(self, parser):
        """Test well-formed activity diagram has minimal violations"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Activity xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                      xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                      xmi:id="activity1" name="Quality Process">
            <node xmi:type="uml:InitialNode" xmi:id="start"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act1" name="Initialize System"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act2" name="Process Data"/>
            <node xmi:type="uml:OpaqueAction" xmi:id="act3" name="Complete Task"/>
            <node xmi:type="uml:ActivityFinalNode" xmi:id="end"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow1" source="start" target="act1"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow2" source="act1" target="act2"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow3" source="act2" target="act3"/>
            <edge xmi:type="uml:ControlFlow" xmi:id="flow4" source="act3" target="end"/>
        </uml:Activity>
        """

        from app.core.validation_engine import ValidationEngine

        engine = ValidationEngine()
        result = engine.validate(xmi_content, 'activity', format='xmi')

        # Should have no high severity violations
        high_severity = [v for v in result['violations'] if v['severity'] == 'high']
        assert len(high_severity) == 0, f"Expected no high severity violations, but got: {high_severity}"