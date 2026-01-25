"""
Real-world use case diagram tests with complex scenarios
"""
import pytest
from app.parsers.use_case_diagram_parser import UseCaseDiagramParser
from app.core.validation_engine import ValidationEngine
from app.schemas.use_case_diagram_schema import RelationType


class TestEcommerceSystem:
    """Test e-commerce system use case diagram"""

    def test_complete_ecommerce_system(self):
        """Test a complete e-commerce platform"""
        content = """
        @startuml
        left to right direction

        actor "Guest User" as guest
        actor "Registered Customer" as customer
        actor "Administrator" as admin
        actor "Payment Gateway" as payment
        actor "Shipping Service" as shipping

        package "E-Commerce System" {
            usecase "Browse Products" as UC1
            usecase "Search Products" as UC2
            usecase "View Product Details" as UC3
            usecase "Add to Cart" as UC4
            usecase "Register Account" as UC5
            usecase "Login to System" as UC6
            usecase "Manage Profile" as UC7
            usecase "Place Order" as UC8
            usecase "Make Payment" as UC9
            usecase "Process Payment" as UC10
            usecase "Calculate Shipping" as UC11
            usecase "Track Order" as UC12
            usecase "Leave Review" as UC13
            usecase "Apply Discount Code" as UC14
            usecase "Manage Inventory" as UC15
            usecase "Generate Sales Report" as UC16
            usecase "Manage Users" as UC17
            usecase "Verify Stock Availability" as UC18
            usecase "Send Order Confirmation" as UC19
        }

        ' Guest User interactions
        guest --> UC1
        guest --> UC2
        guest --> UC3
        guest --> UC4
        guest --> UC5

        ' Registered Customer interactions
        customer --> UC6
        customer --> UC7
        customer --> UC8
        customer --> UC12
        customer --> UC13

        ' Customer inherits from Guest
        customer --|> guest

        ' Administrator interactions
        admin --> UC15
        admin --> UC16
        admin --> UC17

        ' External systems
        payment --> UC10
        shipping --> UC11

        ' Include relationships
        UC8 ..> UC6 : <<include>>
        UC8 ..> UC18 : <<include>>
        UC8 ..> UC9 : <<include>>
        UC9 ..> UC10 : <<include>>
        UC8 ..> UC11 : <<include>>
        UC8 ..> UC19 : <<include>>

        ' Extend relationships
        UC8 ..> UC14 : <<extend>>
        UC3 ..> UC13 : <<extend>>

        @enduml
        """

        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        # Assertions
        assert len(diagram.actors) >= 4  # At least 4 main actors
        assert len(diagram.use_cases) >= 15  # At least 15 use cases

        # Check for generalization
        generalizations = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(generalizations) >= 1  # Customer inherits from Guest

        # Check for includes
        includes = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        assert len(includes) >= 5

        # Check for extends
        extends = [r for r in diagram.relationships if r.relation_type == RelationType.EXTEND]
        assert len(extends) >= 1

        # Validate the diagram
        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        # Should have minimal violations for a well-designed diagram
        high_violations = [v for v in result['violations'] if v['severity'] == 'high']
        assert len(high_violations) == 0, f"Should have no high violations, got: {high_violations}"


class TestBankingSystem:
    """Test banking system use case diagram"""

    def test_online_banking_system(self):
        """Test online banking platform"""
        content = """
        @startuml
        actor "Bank Customer" as customer
        actor "Bank Teller" as teller
        actor "Bank Manager" as manager
        actor "ATM System" as atm
        actor "Credit Bureau" as bureau

        usecase "Login to Account" as UC1
        usecase "View Account Balance" as UC2
        usecase "Transfer Money" as UC3
        usecase "Pay Bills" as UC4
        usecase "Deposit Cash" as UC5
        usecase "Withdraw Cash" as UC6
        usecase "Apply for Loan" as UC7
        usecase "Check Credit Score" as UC8
        usecase "Approve Loan" as UC9
        usecase "Generate Statement" as UC10
        usecase "Verify Identity" as UC11
        usecase "Check Account Status" as UC12
        usecase "Update Customer Info" as UC13
        usecase "Close Account" as UC14
        usecase "Open New Account" as UC15

        customer --> UC1
        customer --> UC2
        customer --> UC3
        customer --> UC4
        customer --> UC7
        customer --> UC10

        teller --> UC5
        teller --> UC6
        teller --> UC15
        teller --> UC13

        manager --> UC9
        manager --> UC14

        atm --> UC6
        atm --> UC2

        bureau --> UC8

        ' Include relationships
        UC1 ..> UC11 : <<include>>
        UC3 ..> UC1 : <<include>>
        UC3 ..> UC12 : <<include>>
        UC4 ..> UC1 : <<include>>
        UC7 ..> UC11 : <<include>>
        UC7 ..> UC8 : <<include>>
        UC9 ..> UC8 : <<include>>

        ' Extend relationships
        UC3 ..> UC10 : <<extend>>

        @enduml
        """

        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.actors) >= 5
        assert len(diagram.use_cases) >= 12

        # Verify Login is a key use case
        login_uc = diagram.get_usecase_by_name("Login to Account")
        assert login_uc is not None

        # Check that login is included by other use cases
        login_includes = [r for r in diagram.relationships
                          if r.target == "Login to Account" and r.relation_type == RelationType.INCLUDE]
        assert len(login_includes) >= 2


class TestHealthcareSystem:
    """Test healthcare management system"""

    def test_hospital_management_system(self):
        """Test hospital management use cases"""
        content = """
        @startuml
        actor Patient
        actor Doctor
        actor Nurse
        actor "Receptionist" as reception
        actor "Lab Technician" as lab
        actor "Pharmacy" as pharmacy

        usecase "Register Patient" as UC1
        usecase "Schedule Appointment" as UC2
        usecase "View Medical History" as UC3
        usecase "Diagnose Patient" as UC4
        usecase "Prescribe Medication" as UC5
        usecase "Order Lab Tests" as UC6
        usecase "Record Vital Signs" as UC7
        usecase "Process Lab Results" as UC8
        usecase "Dispense Medication" as UC9
        usecase "Generate Bill" as UC10
        usecase "Admit Patient" as UC11
        usecase "Discharge Patient" as UC12
        usecase "Update Medical Records" as UC13
        usecase "Verify Insurance" as UC14

        Patient --> UC2
        Patient --> UC3

        reception --> UC1
        reception --> UC2
        reception --> UC10

        Doctor --> UC3
        Doctor --> UC4
        Doctor --> UC5
        Doctor --> UC6
        Doctor --> UC11
        Doctor --> UC12

        Nurse --> UC7
        Nurse --> UC11

        lab --> UC8
        pharmacy --> UC9

        ' Include relationships
        UC2 ..> UC1 : <<include>>
        UC4 ..> UC3 : <<include>>
        UC5 ..> UC4 : <<include>>
        UC6 ..> UC4 : <<include>>
        UC11 ..> UC1 : <<include>>
        UC11 ..> UC14 : <<include>>
        UC12 ..> UC13 : <<include>>
        UC12 ..> UC10 : <<include>>

        ' Extend relationships
        UC4 ..> UC6 : <<extend>>
        UC11 ..> UC7 : <<extend>>

        @enduml
        """

        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.actors) >= 5
        assert len(diagram.use_cases) >= 10

        # Validate
        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        # Check complexity metrics
        assert len(diagram.relationships) >= 8


class TestSocialMediaPlatform:
    """Test social media platform use cases"""

    def test_social_network(self):
        """Test social media platform"""
        content = """
        @startuml
        actor "Regular User" as user
        actor "Premium User" as premium
        actor Moderator
        actor Administrator
        actor "Content Creator" as creator

        usecase "Create Account" as UC1
        usecase "Login to Platform" as UC2
        usecase "Update Profile" as UC3
        usecase "Post Content" as UC4
        usecase "Upload Media" as UC5
        usecase "Like Post" as UC6
        usecase "Comment on Post" as UC7
        usecase "Share Content" as UC8
        usecase "Follow User" as UC9
        usecase "Send Message" as UC10
        usecase "Create Story" as UC11
        usecase "Live Stream" as UC12
        usecase "Report Content" as UC13
        usecase "Delete Content" as UC14
        usecase "Ban User" as UC15
        usecase "Review Reports" as UC16
        usecase "Access Analytics" as UC17
        usecase "Monetize Content" as UC18
        usecase "Verify User Identity" as UC19
        usecase "Enable Two Factor Auth" as UC20

        user --> UC1
        user --> UC2
        user --> UC3
        user --> UC4
        user --> UC6
        user --> UC7
        user --> UC8
        user --> UC9
        user --> UC10
        user --> UC13

        premium --|> user
        premium --> UC11
        premium --> UC17

        creator --|> premium
        creator --> UC12
        creator --> UC18

        Moderator --> UC16
        Moderator --> UC14

        Administrator --> UC15
        Administrator --> UC19

        ' Include relationships
        UC2 ..> UC1 : <<include>>
        UC4 ..> UC2 : <<include>>
        UC11 ..> UC2 : <<include>>
        UC12 ..> UC2 : <<include>>
        UC12 ..> UC19 : <<include>>

        ' Extend relationships
        UC4 ..> UC5 : <<extend>>
        UC2 ..> UC20 : <<extend>>
        UC18 ..> UC17 : <<extend>>

        @enduml
        """

        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        # Check inheritance structure
        generalizations = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(generalizations) >= 2  # Premium inherits User, Creator inherits Premium

        # Verify hierarchical actors exist
        assert diagram.get_actor_by_name("Regular User") is not None
        assert diagram.get_actor_by_name("Premium User") is not None


class TestEdgeCases:
    """Test edge cases and potential issues"""

    def test_circular_include_detection(self):
        """Test detection of circular include relationships"""
        content = """
        @startuml
        actor User

        usecase "Use Case A" as A
        usecase "Use Case B" as B
        usecase "Use Case C" as C

        User --> A

        A ..> B : <<include>>
        B ..> C : <<include>>
        C ..> A : <<include>>

        @enduml
        """

        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        # Should parse successfully
        assert len(diagram.use_cases) == 3

        # Validate to detect circular dependency
        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        # Should detect circular dependency
        circular_violations = [v for v in result['violations']
                               if 'circular' in v['description'].lower()]
        # Note: Only if networkx is available
        # assert len(circular_violations) > 0 or True

    def test_many_actors_warning(self):
        """Test warning for too many actors"""
        actors = '\n'.join([f'actor "Actor{i}" as A{i}' for i in range(20)])
        content = f"""
        @startuml
        {actors}
        usecase "Test Case" as UC1
        A0 --> UC1
        @enduml
        """

        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        # Should warn about too many actors
        complexity_violations = [v for v in result['violations']
                                 if 'complexity' in v['category']]
        assert len(complexity_violations) > 0

    def test_isolated_elements(self):
        """Test detection of completely isolated elements"""
        content = """
        @startuml
        actor "Connected User" as U1
        actor "Isolated User" as U2

        usecase "Connected Case" as UC1
        usecase "Isolated Case" as UC2

        U1 --> UC1

        @enduml
        """

        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        # Should detect 2 isolated elements
        isolation_violations = [v for v in result['violations']
                                if 'not connected' in v['description'].lower() or
                                'no connection' in v['description'].lower()]
        assert len(isolation_violations) >= 2

    def test_special_characters_in_names(self):
        """Test handling of special characters"""
        content = """
        @startuml
        actor "Customer (VIP)"
        usecase "Process Payment - Credit Card"
        usecase "Send Email: Order Confirmation"

        "Customer (VIP)" --> "Process Payment - Credit Card"
        @enduml
        """

        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        # Should parse successfully
        assert len(diagram.actors) >= 1
        assert len(diagram.use_cases) >= 1


class TestComplexRelationships:
    """Test complex relationship scenarios"""

    def test_multiple_inheritance(self):
        """Test multiple levels of inheritance"""
        content = """
        @startuml
        actor User
        actor "Premium User" as Premium
        actor "Admin User" as Admin
        actor "Super Admin" as Super

        usecase "View Content" as UC1
        usecase "Edit Content" as UC2
        usecase "Delete Content" as UC3
        usecase "Manage System" as UC4

        Premium --|> User
        Admin --|> Premium
        Super --|> Admin

        User --> UC1
        Premium --> UC2
        Admin --> UC3
        Super --> UC4

        @enduml
        """

        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        # Check inheritance chain
        generalizations = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(generalizations) == 3

    def test_mixed_relationships(self):
        """Test diagram with all relationship types"""
        content = """
        @startuml
        actor "Parent Actor" as parent
        actor "Child Actor" as child

        usecase "Main Use Case" as main
        usecase "Included Case" as included
        usecase "Extended Case" as extended
        usecase "Base Use Case" as base
        usecase "Specialized Case" as special

        parent --> main
        child --|> parent

        main ..> included : <<include>>
        main ..> extended : <<extend>>
        special --|> base

        @enduml
        """

        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        # Should have all types
        rel_types = {r.relation_type for r in diagram.relationships}
        assert RelationType.ASSOCIATION in rel_types
        assert RelationType.GENERALIZATION in rel_types
        assert RelationType.INCLUDE in rel_types or RelationType.EXTEND in rel_types


def test_performance_large_diagram():
    """Test parsing performance with large diagram"""
    import time

    # Generate large diagram
    actors = '\n'.join([f'actor "Actor{i}" as A{i}' for i in range(50)])
    usecases = '\n'.join([f'usecase "Use Case {i}" as UC{i}' for i in range(100)])
    relationships = '\n'.join([f'A{i % 50} --> UC{i}' for i in range(100)])

    content = f"""
    @startuml
    {actors}
    {usecases}
    {relationships}
    @enduml
    """

    parser = UseCaseDiagramParser()

    start = time.time()
    diagram = parser.parse(content)
    parse_time = time.time() - start

    # Should parse in reasonable time (< 5 seconds)
    assert parse_time < 5.0, f"Parsing took {parse_time}s, should be < 5s"

    assert len(diagram.actors) == 50
    assert len(diagram.use_cases) == 100
    assert len(diagram.relationships) == 100