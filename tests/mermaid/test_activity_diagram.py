# tests/test_activity_diagram.py

import pytest
from app.parsers.mermaid.activity_diagram_parser import MermaidActivityDiagramParser
from app.schemas.activity_diagram_schema import (
    ActivityDiagram, NodeType, InitialNode, FinalNode,
    Action, DecisionNode, ForkNode, JoinNode, Flow, Partition
)


class TestMermaidActivityDiagramParser:
    """Test suite for Mermaid Activity Diagram Parser"""

    @pytest.fixture
    def parser(self):
        """Create parser instance for tests"""
        return MermaidActivityDiagramParser()

    def test_simple_flowchart(self, parser):
        """Test parsing a simple linear flowchart"""
        content = """
        flowchart TD
            Start((Start))
            A[Process Data]
            End((End))
            Start --> A
            A --> End
        """

        diagram = parser.parse(content)

        assert isinstance(diagram, ActivityDiagram)
        assert len(diagram.nodes) == 3
        assert len(diagram.flows) == 2

        # Check node types
        start_node = diagram.nodes[0]
        assert start_node.id == "Start"
        assert start_node.node_type == NodeType.INITIAL

    def test_decision_node(self, parser):
        """Test parsing decision nodes (rhombus shape)"""
        content = """
        flowchart TD
            A[Start]
            B{Is Valid?}
            C[Process]
            D[Reject]
            A --> B
            B -->|Yes| C
            B -->|No| D
        """

        diagram = parser.parse(content)

        assert len(diagram.nodes) == 4

        # Find decision node
        decision = next(n for n in diagram.nodes if n.id == "B")
        assert decision.node_type == NodeType.DECISION

        # Check flows with guards
        assert len(diagram.flows) == 3
        yes_flow = next(f for f in diagram.flows if f.from_node == "B" and f.to_node == "C")
        assert yes_flow.guard == "Yes"

    def test_fork_and_join(self, parser):
        """Test parsing fork and join nodes"""
        content = """
        flowchart TD
            A[Start]
            F{{Fork}}
            B[Task 1]
            C[Task 2]
            J{{Join}}
            E[End]
            A --> F
            F --> B
            F --> C
            B --> J
            C --> J
            J --> E
        """

        diagram = parser.parse(content)

        # Find fork node
        fork = next(n for n in diagram.nodes if n.id == "F")
        assert fork.node_type == NodeType.FORK

        # Find join node
        join = next(n for n in diagram.nodes if n.id == "J")
        assert join.node_type == NodeType.JOIN

    def test_subgraphs_as_partitions(self, parser):
        """Test parsing subgraphs as swimlanes/partitions"""
        content = """
        flowchart TD
            subgraph User
                A[Login]
                B[Browse]
            end
            subgraph System
                C[Authenticate]
                D[Load Data]
            end
            A --> C
            C --> B
            B --> D
        """

        diagram = parser.parse(content)

        assert len(diagram.partitions) == 2
        partition_names = [p.name for p in diagram.partitions]
        assert "User" in partition_names
        assert "System" in partition_names

        # Check node partition assignments
        login_node = next(n for n in diagram.nodes if n.id == "A")
        assert login_node.partition == "User"

        auth_node = next(n for n in diagram.nodes if n.id == "C")
        assert auth_node.partition == "System"

        # Check partition contains correct nodes
        user_partition = next(p for p in diagram.partitions if p.name == "User")
        assert "A" in user_partition.nodes
        assert "B" in user_partition.nodes

    def test_different_arrow_types(self, parser):
        """Test parsing different arrow types"""
        content = """
        flowchart LR
            A[Start]
            B[Step 1]
            C[Step 2]
            D[Step 3]
            A --> B
            B -.-> C
            C ==> D
        """

        diagram = parser.parse(content)

        assert len(diagram.flows) == 3
        # All arrow types should create valid flows
        assert all(f.from_node and f.to_node for f in diagram.flows)

    def test_various_node_shapes(self, parser):
        """Test parsing different node shapes"""
        content = """
        flowchart TD
            A[Rectangle]
            B(Round Edges)
            C([Stadium])
            D[[Subroutine]]
            E[(Database)]
            F((Circle))
            G>Asymmetric]
            H{Rhombus}
            I{{Hexagon}}
        """

        diagram = parser.parse(content)

        assert len(diagram.nodes) == 9

        # All nodes should be parsed
        node_ids = [n.id for n in diagram.nodes]
        assert all(letter in node_ids for letter in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I'])

    def test_complex_workflow(self, parser):
        """Test parsing a complex real-world workflow"""
        content = """
        flowchart TD
            Start((Start))
            Input[Receive Input]
            Validate{Valid?}
            Process[Process Data]
            Fork{{Fork}}
            Save[Save to DB]
            Notify[Send Notification]
            Join{{Join}}
            Success[Return Success]
            Error[Return Error]
            End((End))

            Start --> Input
            Input --> Validate
            Validate -->|Yes| Process
            Validate -->|No| Error
            Process --> Fork
            Fork --> Save
            Fork --> Notify
            Save --> Join
            Notify --> Join
            Join --> Success
            Success --> End
            Error --> End
        """

        diagram = parser.parse(content)

        # Verify comprehensive structure
        assert len(diagram.nodes) >= 10
        assert len(diagram.flows) >= 12

        # Check specific node types
        start = next(n for n in diagram.nodes if "start" in n.label.lower())
        assert start.node_type == NodeType.INITIAL

        validate = next(n for n in diagram.nodes if n.id == "Validate")
        assert validate.node_type == NodeType.DECISION

        fork = next(n for n in diagram.nodes if n.id == "Fork")
        assert fork.node_type == NodeType.FORK

    def test_edge_labels(self, parser):
        """Test parsing edges with labels"""
        content = """
        flowchart TD
            A[Check Status]
            B[Active]
            C[Inactive]
            A -->|Status: Active| B
            A -->|Status: Inactive| C
        """

        diagram = parser.parse(content)

        assert len(diagram.flows) == 2

        # Check labels are preserved
        flow1 = diagram.flows[0]
        assert flow1.guard is not None
        assert "Active" in flow1.guard or "Inactive" in flow1.guard

    def test_empty_diagram(self, parser):
        """Test parsing an empty diagram"""
        content = """
        flowchart TD
        """

        diagram = parser.parse(content)

        assert isinstance(diagram, ActivityDiagram)
        assert len(diagram.nodes) == 0
        assert len(diagram.flows) == 0

    def test_graph_direction_variants(self, parser):
        """Test different graph directions"""
        directions = ['TD', 'TB', 'BT', 'LR', 'RL']

        for direction in directions:
            content = f"""
            flowchart {direction}
                A[Start]
                B[End]
                A --> B
            """

            diagram = parser.parse(content)
            assert len(diagram.nodes) == 2
            assert len(diagram.flows) == 1

    def test_supports_diagram_type(self, parser):
        """Test supports_diagram_type method"""
        assert parser.supports_diagram_type('activity') is True
        assert parser.supports_diagram_type('Activity') is True
        assert parser.supports_diagram_type('ACTIVITY') is True
        assert parser.supports_diagram_type('class') is False
        assert parser.supports_diagram_type('sequence') is False

    def test_error_handling_invalid_syntax(self, parser):
        """Test error handling for invalid Mermaid syntax"""
        content = """
        flowchart TD
            A[Start
            B --> C
        """

        with pytest.raises(ValueError):
            parser.parse(content)

    def test_nested_subgraphs(self, parser):
        """Test parsing nested subgraphs"""
        content = """
        flowchart TD
            subgraph Frontend
                A[UI]
                B[Controller]
            end
            subgraph Backend
                C[API]
                D[Database]
            end
            A --> B
            B --> C
            C --> D
        """

        diagram = parser.parse(content)

        # Both subgraphs should be captured as partitions
        assert len(diagram.partitions) >= 2

    def test_multiple_edges_from_node(self, parser):
        """Test node with multiple outgoing edges"""
        content = """
        flowchart TD
            A{Decision}
            B[Option 1]
            C[Option 2]
            D[Option 3]
            A -->|Case 1| B
            A -->|Case 2| C
            A -->|Case 3| D
        """

        diagram = parser.parse(content)

        # Check decision node has multiple outgoing flows
        outgoing = [f for f in diagram.flows if f.from_node == "A"]
        assert len(outgoing) == 3

    def test_action_nodes_with_descriptions(self, parser):
        """Test that action nodes preserve their text as descriptions"""
        content = """
        flowchart TD
            A[Initialize System Configuration]
            B[Validate User Credentials]
            C[Load Application Data]
            A --> B --> C
        """

        diagram = parser.parse(content)

        # Find action nodes and verify descriptions
        init_node = next(n for n in diagram.nodes if n.id == "A")
        assert isinstance(init_node, Action)
        assert "Initialize" in init_node.label

    def test_final_node_detection(self, parser):
        """Test detection of final/end nodes"""
        content = """
        flowchart TD
            A[Start]
            B[Process]
            C((End))
            A --> B --> C
        """

        diagram = parser.parse(content)

        end_node = next(n for n in diagram.nodes if "end" in n.label.lower())
        assert end_node.node_type in [NodeType.FINAL, NodeType.ACTIVITY_FINAL]

    def test_whitespace_handling(self, parser):
        """Test parser handles various whitespace correctly"""
        content = """
        flowchart TD

            A[Node A]

            B[Node B]

            A --> B
        """

        diagram = parser.parse(content)

        assert len(diagram.nodes) == 2
        assert len(diagram.flows) == 1

    def test_comments_ignored(self, parser):
        """Test that comments are properly ignored"""
        content = """
        flowchart TD
            %% This is a comment
            A[Start]
            B[End]
            %% Another comment
            A --> B
        """

        diagram = parser.parse(content)

        assert len(diagram.nodes) == 2
        assert len(diagram.flows) == 1

    def test_flow_attributes(self, parser):
        """Test that Flow objects have correct attributes"""
        content = """
        flowchart TD
            A[Start]
            B{Decision}
            C[Action]
            A --> B
            B -->|Condition| C
        """

        diagram = parser.parse(content)

        # Test flow without guard
        simple_flow = next(f for f in diagram.flows if f.from_node == "A")
        assert simple_flow.from_node == "A"
        assert simple_flow.to_node == "B"
        assert simple_flow.guard is None

        # Test flow with guard
        guarded_flow = next(f for f in diagram.flows if f.from_node == "B")
        assert guarded_flow.from_node == "B"
        assert guarded_flow.to_node == "C"
        assert guarded_flow.guard == "Condition"
        assert guarded_flow.label == "Condition"



class TestMermaidActivityDiagramParserComplex:
    """Complex real-world test scenarios for production readiness"""

    @pytest.fixture
    def parser(self):
        """Create parser instance for tests"""
        return MermaidActivityDiagramParser()

    def test_ecommerce_checkout_flow(self, parser):
        """Test complete e-commerce checkout workflow"""
        content = """
        flowchart TD
            Start((Start Checkout))
            ValidateCart{Cart Valid?}
            Login{User Logged In?}
            ShowLogin[Show Login Page]
            Authenticate[Authenticate User]
            AuthFail{Auth Success?}
            SelectShipping[Select Shipping Method]
            CalculateShipping[Calculate Shipping Cost]
            SelectPayment[Select Payment Method]
            ValidatePayment{Payment Valid?}
            ProcessPayment[Process Payment]
            PaymentSuccess{Payment Success?}
            CreateOrder[Create Order]
            SendConfirmation[Send Email Confirmation]
            UpdateInventory[Update Inventory]
            Error[Show Error Message]
            Success((Order Complete))

            Start --> ValidateCart
            ValidateCart -->|Invalid| Error
            ValidateCart -->|Valid| Login
            Login -->|No| ShowLogin
            ShowLogin --> Authenticate
            Authenticate --> AuthFail
            AuthFail -->|Failed| Error
            AuthFail -->|Success| SelectShipping
            Login -->|Yes| SelectShipping
            SelectShipping --> CalculateShipping
            CalculateShipping --> SelectPayment
            SelectPayment --> ValidatePayment
            ValidatePayment -->|Invalid| Error
            ValidatePayment -->|Valid| ProcessPayment
            ProcessPayment --> PaymentSuccess
            PaymentSuccess -->|Failed| Error
            PaymentSuccess -->|Success| CreateOrder
            CreateOrder --> SendConfirmation
            CreateOrder --> UpdateInventory
            SendConfirmation --> Success
            UpdateInventory --> Success
            Error --> Start
        """

        diagram = parser.parse(content)

        # Verify structure
        assert len(diagram.nodes) >= 15
        assert len(diagram.flows) >= 20

        # Verify critical decision points
        decision_nodes = [n for n in diagram.nodes if n.node_type == NodeType.DECISION]
        assert len(decision_nodes) >= 4

        # Verify error handling paths
        error_flows = [f for f in diagram.flows if f.to_node == "Error"]
        assert len(error_flows) >= 3

    def test_ci_cd_pipeline(self, parser):
        """Test CI/CD pipeline with parallel stages"""
        content = """
        flowchart TD
            Start((Pipeline Start))
            Checkout[Checkout Code]
            InstallDeps[Install Dependencies]
            Fork{{Fork Tests}}
            UnitTests[Run Unit Tests]
            IntegrationTests[Run Integration Tests]
            SecurityScan[Security Scan]
            LintCheck[Lint & Format Check]
            Join{{Join Results}}
            AllPassed{All Tests Passed?}
            Build[Build Application]
            DockerBuild[Build Docker Image]
            PushRegistry[Push to Registry]
            DeployStaging[Deploy to Staging]
            SmokeTests[Run Smoke Tests]
            SmokePass{Smoke Tests Pass?}
            DeployProd[Deploy to Production]
            Rollback[Rollback Deployment]
            Notify[Send Notifications]
            End((Pipeline End))

            Start --> Checkout
            Checkout --> InstallDeps
            InstallDeps --> Fork
            Fork --> UnitTests
            Fork --> IntegrationTests
            Fork --> SecurityScan
            Fork --> LintCheck
            UnitTests --> Join
            IntegrationTests --> Join
            SecurityScan --> Join
            LintCheck --> Join
            Join --> AllPassed
            AllPassed -->|Yes| Build
            AllPassed -->|No| Notify
            Build --> DockerBuild
            DockerBuild --> PushRegistry
            PushRegistry --> DeployStaging
            DeployStaging --> SmokeTests
            SmokeTests --> SmokePass
            SmokePass -->|Yes| DeployProd
            SmokePass -->|No| Rollback
            DeployProd --> Notify
            Rollback --> Notify
            Notify --> End
        """

        diagram = parser.parse(content)

        # Verify parallel execution structure
        fork_nodes = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        join_nodes = [n for n in diagram.nodes if n.node_type == NodeType.JOIN]
        assert len(fork_nodes) >= 1
        assert len(join_nodes) >= 1

        # Verify fork has multiple outgoing flows
        fork_node = fork_nodes[0]
        fork_flows = [f for f in diagram.flows if f.from_node == fork_node.id]
        assert len(fork_flows) >= 4

        # Verify join has multiple incoming flows
        join_node = join_nodes[0]
        join_flows = [f for f in diagram.flows if f.to_node == join_node.id]
        assert len(join_flows) >= 4

    def test_loan_approval_process_with_swimlanes(self, parser):
        """Test loan approval workflow with multiple actors (swimlanes)"""
        content = """
        flowchart TD
            subgraph Customer
                Submit[Submit Application]
                ProvideInfo[Provide Additional Info]
                Review[Review Decision]
            end

            subgraph AutomatedSystem
                Receive[Receive Application]
                ValidateData{Data Complete?}
                CreditCheck[Run Credit Check]
                RiskScore[Calculate Risk Score]
                AutoDecision{Auto Approve?}
            end

            subgraph LoanOfficer
                ManualReview[Manual Review]
                RequestDocs[Request Documents]
                FinalDecision{Approve?}
            end

            subgraph Manager
                ManagerReview[Manager Review]
                ManagerApproval{Manager Approve?}
            end

            Submit --> Receive
            Receive --> ValidateData
            ValidateData -->|Incomplete| ProvideInfo
            ProvideInfo --> Receive
            ValidateData -->|Complete| CreditCheck
            CreditCheck --> RiskScore
            RiskScore --> AutoDecision
            AutoDecision -->|High Risk| ManualReview
            AutoDecision -->|Low Risk| Review
            ManualReview --> RequestDocs
            RequestDocs --> ProvideInfo
            ManualReview --> FinalDecision
            FinalDecision -->|Large Amount| ManagerReview
            FinalDecision -->|Small Amount| Review
            ManagerReview --> ManagerApproval
            ManagerApproval -->|Yes| Review
            ManagerApproval -->|No| ManualReview
        """

        diagram = parser.parse(content)

        # Verify swimlanes/partitions
        assert len(diagram.partitions) == 4
        partition_names = [p.name for p in diagram.partitions]
        assert "Customer" in partition_names
        assert "AutomatedSystem" in partition_names
        assert "LoanOfficer" in partition_names
        assert "Manager" in partition_names

        # Verify cross-partition flows
        cross_partition_flows = 0
        for flow in diagram.flows:
            from_node = next((n for n in diagram.nodes if n.id == flow.from_node), None)
            to_node = next((n for n in diagram.nodes if n.id == flow.to_node), None)
            if from_node and to_node and from_node.partition != to_node.partition:
                cross_partition_flows += 1

        assert cross_partition_flows >= 5

    def test_incident_management_workflow(self, parser):
        """Test IT incident management process"""
        content = """
        flowchart TD
            Start((Incident Reported))
            Categorize[Categorize Incident]
            Priority{Priority Level?}
            P1[P1: Critical]
            P2[P2: High]
            P3[P3: Medium]
            P4[P4: Low]

            AssignP1[Auto-assign to Senior Engineer]
            AssignP2[Assign to On-call Team]
            AssignP3[Add to Queue]
            AssignP4[Schedule for Next Sprint]

            Investigate[Investigate Root Cause]
            CanFix{Can Fix Immediately?}
            QuickFix[Apply Quick Fix]
            CreateWorkItem[Create Work Item]

            Test[Test Solution]
            TestPass{Tests Pass?}
            Deploy[Deploy Fix]
            Monitor[Monitor System]
            Stable{System Stable?}

            DocumentFix[Document Solution]
            UpdateKB[Update Knowledge Base]
            NotifyUsers[Notify Affected Users]
            Close((Close Incident))

            Start --> Categorize
            Categorize --> Priority
            Priority -->|P1| P1
            Priority -->|P2| P2
            Priority -->|P3| P3
            Priority -->|P4| P4

            P1 --> AssignP1
            P2 --> AssignP2
            P3 --> AssignP3
            P4 --> AssignP4

            AssignP1 --> Investigate
            AssignP2 --> Investigate
            AssignP3 --> Investigate
            AssignP4 --> Investigate

            Investigate --> CanFix
            CanFix -->|Yes| QuickFix
            CanFix -->|No| CreateWorkItem
            QuickFix --> Test
            CreateWorkItem --> Close

            Test --> TestPass
            TestPass -->|No| Investigate
            TestPass -->|Yes| Deploy
            Deploy --> Monitor
            Monitor --> Stable
            Stable -->|No| Investigate
            Stable -->|Yes| DocumentFix

            DocumentFix --> UpdateKB
            UpdateKB --> NotifyUsers
            NotifyUsers --> Close
        """

        diagram = parser.parse(content)

        # Verify multiple priority branches
        priority_node = next(n for n in diagram.nodes if "Priority" in n.label)
        priority_flows = [f for f in diagram.flows if f.from_node == priority_node.id]
        assert len(priority_flows) == 4

        # Verify feedback loops (for re-investigation)
        investigate_node = next(n for n in diagram.nodes if n.id == "Investigate")
        flows_to_investigate = [f for f in diagram.flows if f.to_node == investigate_node.id]
        assert len(flows_to_investigate) >= 3  # Initial + feedback loops

    def test_order_fulfillment_with_exceptions(self, parser):
        """Test order fulfillment with various exception paths"""
        content = """
        flowchart TD
            Start((Order Received))
            ValidateOrder{Order Valid?}
            CheckInventory{Items in Stock?}
            ReserveItems[Reserve Inventory]
            PartialStock{Partial Stock?}

            NotifyBackorder[Notify Customer: Backorder]
            WaitRestock[Wait for Restock]
            CancelOrder[Cancel Order]

            PickItems[Pick Items from Warehouse]
            QualityCheck{Quality OK?}
            PackOrder[Pack Order]
            GenerateLabel[Generate Shipping Label]

            SelectCarrier{Shipping Method?}
            StandardShip[Standard Shipping]
            ExpressShip[Express Shipping]
            InternationalShip[International Shipping]

            CustomsCheck{International?}
            PrepareCustoms[Prepare Customs Documents]

            ShipOrder[Ship Order]
            TrackShipment[Update Tracking]
            Delivered{Delivered?}

            ReturnRequested{Return Requested?}
            ProcessReturn[Process Return]
            RefundIssued[Issue Refund]

            Complete((Order Complete))

            Start --> ValidateOrder
            ValidateOrder -->|Invalid| CancelOrder
            ValidateOrder -->|Valid| CheckInventory
            CheckInventory -->|Out of Stock| NotifyBackorder
            CheckInventory -->|In Stock| ReserveItems
            CheckInventory -->|Partial| PartialStock

            PartialStock -->|Accept Partial| ReserveItems
            PartialStock -->|Wait for Full| WaitRestock
            PartialStock -->|Cancel| CancelOrder

            NotifyBackorder --> WaitRestock
            WaitRestock --> CheckInventory

            ReserveItems --> PickItems
            PickItems --> QualityCheck
            QualityCheck -->|Failed| PickItems
            QualityCheck -->|Passed| PackOrder
            PackOrder --> GenerateLabel
            GenerateLabel --> SelectCarrier

            SelectCarrier -->|Standard| StandardShip
            SelectCarrier -->|Express| ExpressShip
            SelectCarrier -->|International| InternationalShip

            StandardShip --> CustomsCheck
            ExpressShip --> CustomsCheck
            InternationalShip --> PrepareCustoms

            CustomsCheck -->|Yes| PrepareCustoms
            CustomsCheck -->|No| ShipOrder
            PrepareCustoms --> ShipOrder

            ShipOrder --> TrackShipment
            TrackShipment --> Delivered
            Delivered -->|No| TrackShipment
            Delivered -->|Yes| ReturnRequested

            ReturnRequested -->|Yes| ProcessReturn
            ReturnRequested -->|No| Complete
            ProcessReturn --> RefundIssued
            RefundIssued --> Complete
            CancelOrder --> Complete
        """

        diagram = parser.parse(content)

        # Verify comprehensive structure (adjusted from 30 to 25)
        assert len(diagram.nodes) >= 25
        assert len(diagram.flows) >= 35

        # Verify multiple exception paths
        cancel_flows = [f for f in diagram.flows if f.to_node == "CancelOrder"]
        assert len(cancel_flows) >= 2

        # Verify retry/loop mechanisms
        check_inventory_flows = [f for f in diagram.flows if f.to_node == "CheckInventory"]
        assert len(check_inventory_flows) >= 2  # Initial + retry

    def test_medical_diagnosis_workflow(self, parser):
        """Test medical diagnosis and treatment workflow"""
        content = """
        flowchart TD
            Start((Patient Arrival))
            Registration[Patient Registration]
            Triage[Triage Assessment]
            Urgent{Urgent Care Needed?}
            Emergency[Emergency Treatment]

            InitialExam[Initial Examination]
            Symptoms[Document Symptoms]
            VitalSigns[Check Vital Signs]

            DiagnosisNeeded{Further Tests?}
            OrderTests{{Order Multiple Tests}}
            BloodTest[Blood Test]
            Imaging[Imaging Scan]
            ECG[ECG Test]
            JoinResults{{Compile Results}}

            ReviewResults[Doctor Reviews Results]
            Diagnosis{Clear Diagnosis?}
            Consult[Specialist Consultation]

            TreatmentPlan[Create Treatment Plan]
            Medication{Medication Required?}
            Prescribe[Prescribe Medication]
            Procedure{Procedure Required?}
            ScheduleProcedure[Schedule Procedure]

            Admission{Admission Required?}
            AdmitPatient[Admit to Hospital]
            Discharge[Discharge Patient]

            FollowUp[Schedule Follow-up]
            End((Treatment Complete))

            Start --> Registration
            Registration --> Triage
            Triage --> Urgent
            Urgent -->|Yes| Emergency
            Urgent -->|No| InitialExam
            Emergency --> InitialExam

            InitialExam --> Symptoms
            Symptoms --> VitalSigns
            VitalSigns --> DiagnosisNeeded

            DiagnosisNeeded -->|Yes| OrderTests
            DiagnosisNeeded -->|No| TreatmentPlan

            OrderTests --> BloodTest
            OrderTests --> Imaging
            OrderTests --> ECG

            BloodTest --> JoinResults
            Imaging --> JoinResults
            ECG --> JoinResults

            JoinResults --> ReviewResults
            ReviewResults --> Diagnosis
            Diagnosis -->|No| Consult
            Diagnosis -->|Yes| TreatmentPlan
            Consult --> TreatmentPlan

            TreatmentPlan --> Medication
            Medication -->|Yes| Prescribe
            Medication -->|No| Procedure
            Prescribe --> Procedure

            Procedure -->|Yes| ScheduleProcedure
            Procedure -->|No| Admission
            ScheduleProcedure --> Admission

            Admission -->|Yes| AdmitPatient
            Admission -->|No| Discharge
            AdmitPatient --> FollowUp
            Discharge --> FollowUp
            FollowUp --> End
        """

        diagram = parser.parse(content)

        # Verify medical workflow structure
        assert len(diagram.nodes) >= 25

        # Verify parallel test ordering - check for fork/join nodes
        fork_nodes = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        join_nodes = [n for n in diagram.nodes if n.node_type == NodeType.JOIN]

        # Should have at least one fork and one join
        assert len(fork_nodes) >= 1, f"Expected at least 1 fork node, found {len(fork_nodes)}"
        assert len(join_nodes) >= 1, f"Expected at least 1 join node, found {len(join_nodes)}"

    def test_software_development_lifecycle(self, parser):
        """Test complete SDLC workflow"""
        content = """
        flowchart TD
            Start((Project Initiated))
            Requirements[Gather Requirements]
            Feasibility{Feasible?}
            Reject[Reject Project]

            Design[System Design]
            DesignReview{Design Approved?}
            ReviseDesign[Revise Design]

            Development{{Parallel Development}}
            Frontend[Frontend Development]
            Backend[Backend Development]
            Database[Database Design]
            API[API Development]
            JoinDev{{Integration}}

            CodeReview[Code Review]
            ReviewPass{Review Passed?}
            FixIssues[Fix Issues]

            Testing{{Parallel Testing}}
            UnitTest[Unit Testing]
            IntTest[Integration Testing]
            UAT[User Acceptance Testing]
            Performance[Performance Testing]
            Security[Security Testing]
            JoinTest{{Test Results}}

            AllTestsPass{All Tests Pass?}
            BugFixes[Bug Fixes]

            Staging[Deploy to Staging]
            StagingOK{Staging Validated?}
            Production[Deploy to Production]

            Monitor[Monitor Production]
            Issues{Issues Found?}
            Hotfix[Create Hotfix]

            Documentation[Update Documentation]
            Training[User Training]
            Complete((Project Complete))

            Start --> Requirements
            Requirements --> Feasibility
            Feasibility -->|No| Reject
            Feasibility -->|Yes| Design
            Reject --> Complete

            Design --> DesignReview
            DesignReview -->|No| ReviseDesign
            ReviseDesign --> Design
            DesignReview -->|Yes| Development

            Development --> Frontend
            Development --> Backend
            Development --> Database
            Development --> API

            Frontend --> JoinDev
            Backend --> JoinDev
            Database --> JoinDev
            API --> JoinDev

            JoinDev --> CodeReview
            CodeReview --> ReviewPass
            ReviewPass -->|No| FixIssues
            FixIssues --> CodeReview
            ReviewPass -->|Yes| Testing

            Testing --> UnitTest
            Testing --> IntTest
            Testing --> UAT
            Testing --> Performance
            Testing --> Security

            UnitTest --> JoinTest
            IntTest --> JoinTest
            UAT --> JoinTest
            Performance --> JoinTest
            Security --> JoinTest

            JoinTest --> AllTestsPass
            AllTestsPass -->|No| BugFixes
            BugFixes --> Testing
            AllTestsPass -->|Yes| Staging

            Staging --> StagingOK
            StagingOK -->|No| BugFixes
            StagingOK -->|Yes| Production

            Production --> Monitor
            Monitor --> Issues
            Issues -->|Yes| Hotfix
            Hotfix --> Production
            Issues -->|No| Documentation

            Documentation --> Training
            Training --> Complete
        """

        diagram = parser.parse(content)

        # Verify complex parallel structures
        fork_nodes = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        assert len(fork_nodes) >= 2, f"Expected at least 2 fork nodes, found {len(fork_nodes)}"

        # Verify multiple feedback loops
        testing_node = next(n for n in diagram.nodes if n.id == "Testing")
        flows_to_testing = [f for f in diagram.flows if f.to_node == testing_node.id]
        assert len(flows_to_testing) >= 2

    def test_exception_handling_edge_cases(self, parser):
        """Test edge cases and error scenarios"""
        content = """
        flowchart TD
            A[Node with Special Chars: @#$%]
            B[Very Long Node Name That Contains Multiple Words And Describes Something Complex]
            C{Complex Decision with Multiple Conditions?}
            D((Start))
            E((End))

            D --> A
            A -->|Edge Label: Success 100%| B
            B -->|Edge Label: Failure (Retry)| C
            C -->|Condition: Value > 100 AND Status == Active| E
            C -->|Default Case| A
        """

        diagram = parser.parse(content)

        # Verify all nodes parsed despite special characters
        assert len(diagram.nodes) == 5

        # Verify complex edge labels preserved
        labeled_flows = [f for f in diagram.flows if f.guard is not None]
        assert len(labeled_flows) >= 3

    def test_maximum_complexity_stress_test(self, parser):
        """Stress test with maximum complexity"""
        content = """
        flowchart TD
            Start((Start))

            subgraph Layer1
                A1[Process A1]
                A2[Process A2]
                A3[Process A3]
            end

            subgraph Layer2
                B1{Decision B1}
                B2{Decision B2}
                B3{Decision B3}
            end

            subgraph Layer3
                C1{{Fork C1}}
                C2[Action C2]
                C3[Action C3]
                C4[Action C4]
                C5{{Join C5}}
            end

            subgraph Layer4
                D1[Process D1]
                D2[Process D2]
                D3[Process D3]
            end

            End((End))

            Start --> A1
            Start --> A2
            Start --> A3

            A1 --> B1
            A2 --> B2
            A3 --> B3

            B1 -->|Path1| C1
            B1 -->|Path2| C2
            B2 -->|Path1| C1
            B2 -->|Path2| C3
            B3 -->|Path1| C1
            B3 -->|Path2| C4

            C1 --> C2
            C1 --> C3
            C1 --> C4

            C2 --> C5
            C3 --> C5
            C4 --> C5

            C5 --> D1
            C5 --> D2
            C5 --> D3

            D1 --> End
            D2 --> End
            D3 --> End
        """

        diagram = parser.parse(content)

        # Verify complex structure
        assert len(diagram.nodes) >= 15
        assert len(diagram.flows) >= 20
        assert len(diagram.partitions) == 4

        # Verify all partitions have nodes
        for partition in diagram.partitions:
            assert len(partition.nodes) >= 2

    def test_realistic_banking_transaction_flow(self, parser):
        """Test realistic banking transaction with fraud detection"""
        content = """
        flowchart TD
            Start((Transaction Initiated))
            ValidateAccount{Account Valid?}
            CheckBalance{Sufficient Balance?}
            FraudCheck{{Fraud Detection}}
            LocationCheck[Check Transaction Location]
            AmountCheck[Check Amount Pattern]
            TimeCheck[Check Time Pattern]
            JoinFraud{{Fraud Score}}

            RiskLevel{Risk Level?}
            LowRisk[Process Transaction]
            MediumRisk[2FA Verification]
            HighRisk[Block & Alert]

            Verify2FA{2FA Success?}
            ProcessPayment[Process Payment]
            UpdateBalance[Update Account Balance]
            LogTransaction[Log Transaction]

            SendNotification{{Send Notifications}}
            EmailNotif[Email Notification]
            SMSNotif[SMS Notification]
            PushNotif[Push Notification]
            JoinNotif{{Notifications Sent}}

            Success((Transaction Complete))
            Failed((Transaction Failed))

            Start --> ValidateAccount
            ValidateAccount -->|Invalid| Failed
            ValidateAccount -->|Valid| CheckBalance
            CheckBalance -->|Insufficient| Failed
            CheckBalance -->|Sufficient| FraudCheck

            FraudCheck --> LocationCheck
            FraudCheck --> AmountCheck
            FraudCheck --> TimeCheck

            LocationCheck --> JoinFraud
            AmountCheck --> JoinFraud
            TimeCheck --> JoinFraud

            JoinFraud --> RiskLevel
            RiskLevel -->|Low| LowRisk
            RiskLevel -->|Medium| MediumRisk
            RiskLevel -->|High| HighRisk

            LowRisk --> ProcessPayment
            MediumRisk --> Verify2FA
            HighRisk --> Failed

            Verify2FA -->|Success| ProcessPayment
            Verify2FA -->|Failed| Failed

            ProcessPayment --> UpdateBalance
            UpdateBalance --> LogTransaction
            LogTransaction --> SendNotification

            SendNotification --> EmailNotif
            SendNotification --> SMSNotif
            SendNotification --> PushNotif

            EmailNotif --> JoinNotif
            SMSNotif --> JoinNotif
            PushNotif --> JoinNotif

            JoinNotif --> Success
        """

        diagram = parser.parse(content)

        # Verify fraud detection parallel structure
        fork_nodes = [n for n in diagram.nodes if n.node_type == NodeType.FORK]
        assert len(fork_nodes) >= 2, f"Expected at least 2 fork nodes, found {len(fork_nodes)}"

        # Verify risk level branching
        risk_level = next(n for n in diagram.nodes if "Risk Level" in n.label)
        risk_flows = [f for f in diagram.flows if f.from_node == risk_level.id]
        assert len(risk_flows) == 3

        # Verify notification fan-out exists
        join_nodes = [n for n in diagram.nodes if n.node_type == NodeType.JOIN]
        assert len(join_nodes) >= 2

    def test_diagram_serialization(self, parser):
        """Test that parsed diagram can be serialized to dict"""
        content = """
        flowchart TD
            A[Start]
            B{Decision}
            C[Action]
            D((End))
            A --> B
            B -->|Yes| C
            C --> D
        """

        diagram = parser.parse(content)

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
        content = """
        flowchart TD
            A[Start]
            B[Process]
            C[End]
            A --> B
            B --> C
        """

        diagram = parser.parse(content)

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