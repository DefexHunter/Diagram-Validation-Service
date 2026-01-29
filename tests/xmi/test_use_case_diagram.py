"""
XMI Use Case Diagram Parser Tests
Tests for parsing XMI-formatted UML Use Case Diagrams
"""
import pytest
from app.parsers.xmi.use_case_diagram_parser import XMIUseCaseDiagramParser
from app.schemas.use_case_diagram_schema import (
    UseCaseDiagram, Actor, UseCase, UseCaseRelationship,
    ActorType, RelationType, SystemBoundary
)
from app.validators.use_case_diagram_validators.actor_validator import ActorValidator
from app.validators.use_case_diagram_validators.use_case_validator import UseCaseValidator
from app.validators.use_case_diagram_validators.relationship_validator import RelationshipValidator
from app.core.validation_engine import ValidationEngine


class TestXMIUseCaseDiagramParser:
    """Basic XMI Use Case Diagram Parser tests"""

    @pytest.fixture
    def parser(self):
        """Create parser instance for tests"""
        return XMIUseCaseDiagramParser()

    def test_simple_use_case(self, parser):
        """Test parsing a simple use case diagram"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Simple Use Case">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="User"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Login"/>
            <packagedElement xmi:type="uml:Association" xmi:id="assoc1">
                <memberEnd xmi:idref="end1"/>
                <memberEnd xmi:idref="end2"/>
                <ownedEnd xmi:id="end1" type="actor1"/>
                <ownedEnd xmi:id="end2" type="uc1"/>
            </packagedElement>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert isinstance(diagram, UseCaseDiagram)
        assert len(diagram.actors) == 1
        assert len(diagram.use_cases) == 1
        assert len(diagram.relationships) == 1

        assert diagram.actors[0].name == "User"
        assert diagram.use_cases[0].name == "Login"
        assert diagram.relationships[0].relation_type == RelationType.ASSOCIATION

    def test_multiple_actors_and_use_cases(self, parser):
        """Test multiple actors and use cases"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Multiple Elements">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Customer"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Admin"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Browse Products"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Manage Inventory"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Checkout"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert len(diagram.actors) == 2
        assert len(diagram.use_cases) == 3

    def test_include_relationship(self, parser):
        """Test include relationships"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Include Relationship">
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Login"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Validate Credentials"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Log Audit"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc1" 
                             addition="uc2" includingCase="uc1"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc2" 
                             addition="uc3" includingCase="uc1"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        include_rels = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        assert len(include_rels) == 2

    def test_extend_relationship(self, parser):
        """Test extend relationships"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Extend Relationship">
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Checkout"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Apply Discount"/>
            <packagedElement xmi:type="uml:Extend" xmi:id="ext1" 
                             extension="uc2" extendedCase="uc1"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        extend_rels = [r for r in diagram.relationships if r.relation_type == RelationType.EXTEND]
        assert len(extend_rels) == 1

    def test_generalization_relationship(self, parser):
        """Test generalization/inheritance relationships"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Generalization">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="User"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Admin">
                <generalization xmi:id="gen1" general="actor1"/>
            </packagedElement>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor3" name="Guest">
                <generalization xmi:id="gen2" general="actor1"/>
            </packagedElement>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) == 2

    def test_system_boundary(self, parser):
        """Test system boundary (package)"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="System Boundary">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Customer"/>
            <packagedElement xmi:type="uml:Package" xmi:id="pkg1" name="Online Shopping System">
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Login"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Browse Products"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Checkout"/>
            </packagedElement>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert len(diagram.system_boundaries) == 1
        boundary = diagram.system_boundaries[0]
        assert boundary.name == "Online Shopping System"
        assert len(boundary.use_cases) == 3

    def test_system_actor_stereotype(self, parser):
        """Test system actors with stereotypes"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="System Actor">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Customer"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Payment Gateway" stereotype="system"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Process Payment"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        payment_gateway = diagram.get_actor_by_name("Payment Gateway")
        assert payment_gateway is not None
        # The parser should detect system stereotype
        assert payment_gateway.actor_type == ActorType.SYSTEM or payment_gateway.stereotype == "system"

    def test_empty_diagram(self, parser):
        """Test parsing an empty diagram"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Empty Diagram">
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert isinstance(diagram, UseCaseDiagram)
        assert len(diagram.actors) == 0
        assert len(diagram.use_cases) == 0

    def test_supports_diagram_type(self, parser):
        """Test supports_diagram_type method"""
        assert parser.supports_diagram_type('usecase') is True
        assert parser.supports_diagram_type('use-case') is True
        assert parser.supports_diagram_type('use_case') is True
        assert parser.supports_diagram_type('USECASE') is True
        assert parser.supports_diagram_type('class') is False
        assert parser.supports_diagram_type('sequence') is False


class TestXMIUseCaseComplexScenarios:
    """Complex real-world XMI use case diagram tests"""

    @pytest.fixture
    def parser(self):
        return XMIUseCaseDiagramParser()

    def test_airline_reservation_system(self, parser):
        """Test airline reservation and booking system"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Airline Reservation System">
            <!-- Actors -->
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Passenger"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Travel Agent"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor3" name="Airline"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor4" name="Payment Gateway" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor5" name="GDS" stereotype="system"/>
            
            <!-- System Boundary -->
            <packagedElement xmi:type="uml:Package" xmi:id="pkg1" name="Airline Reservation System">
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Search Flights"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Select Flight"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Book Flight"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc4" name="Select Seats"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc5" name="Add Baggage"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc6" name="Process Payment"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc7" name="Issue Ticket"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc8" name="Check In"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc9" name="Cancel Booking"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc10" name="Modify Booking"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc11" name="Manage Inventory"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc12" name="Update Pricing"/>
            </packagedElement>
            
            <!-- Include relationships -->
            <packagedElement xmi:type="uml:Include" xmi:id="inc1" addition="uc2" includingCase="uc3"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc2" addition="uc6" includingCase="uc3"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc3" addition="uc7" includingCase="uc3"/>
            
            <!-- Extend relationships -->
            <packagedElement xmi:type="uml:Extend" xmi:id="ext1" extension="uc4" extendedCase="uc3"/>
            <packagedElement xmi:type="uml:Extend" xmi:id="ext2" extension="uc5" extendedCase="uc3"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        # Verify structure
        assert len(diagram.actors) == 5
        assert len(diagram.use_cases) == 12
        assert len(diagram.system_boundaries) == 1

        # Verify system actors
        system_actors = [a for a in diagram.actors if a.actor_type == ActorType.SYSTEM]
        assert len(system_actors) == 2

        # Verify include relationships
        include_rels = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        assert len(include_rels) >= 3

        # Verify extend relationships
        extend_rels = [r for r in diagram.relationships if r.relation_type == RelationType.EXTEND]
        assert len(extend_rels) >= 2

    def test_food_delivery_platform(self, parser):
        """Test food delivery app use cases"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Food Delivery Platform">
            <!-- Actors -->
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Customer"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Restaurant"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor3" name="Delivery Driver"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor4" name="Platform Admin"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor5" name="Payment Gateway" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor6" name="Map Service" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor7" name="Notification Service" stereotype="system"/>
            
            <!-- System Boundary -->
            <packagedElement xmi:type="uml:Package" xmi:id="pkg1" name="Food Delivery Platform">
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Register"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Login"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Browse Restaurants"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc4" name="Search Food"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc5" name="View Menu"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc6" name="Add to Cart"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc7" name="Place Order"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc8" name="Track Order"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc9" name="Rate Order"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc10" name="Process Payment"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc11" name="Manage Menu"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc12" name="Accept Order"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc13" name="Prepare Order"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc14" name="Pickup Order"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc15" name="Deliver Order"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc16" name="Update Location"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc17" name="Handle Dispute"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc18" name="Generate Revenue Report"/>
            </packagedElement>
            
            <!-- Include relationships -->
            <packagedElement xmi:type="uml:Include" xmi:id="inc1" addition="uc6" includingCase="uc7"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc2" addition="uc10" includingCase="uc7"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc3" addition="uc16" includingCase="uc15"/>
            
            <!-- Extend relationships -->
            <packagedElement xmi:type="uml:Extend" xmi:id="ext1" extension="uc9" extendedCase="uc15"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 18

        # Verify all actors are created
        actor_names = [a.name for a in diagram.actors]
        assert "Customer" in actor_names
        assert "Restaurant" in actor_names
        assert "Delivery Driver" in actor_names

    def test_online_learning_platform(self, parser):
        """Test e-learning platform with multiple user types"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Online Learning Platform">
            <!-- Actors -->
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Student"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Instructor"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor3" name="Administrator"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor4" name="Content Reviewer"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor5" name="Payment Gateway" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor6" name="Video Streaming Service" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor7" name="Certification Authority" stereotype="system"/>
            
            <!-- System Boundary -->
            <packagedElement xmi:type="uml:Package" xmi:id="pkg1" name="Online Learning Platform">
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Register"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Login"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Browse Courses"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc4" name="Enroll Course"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc5" name="Watch Lecture"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc6" name="Take Quiz"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc7" name="Submit Assignment"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc8" name="Receive Grade"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc9" name="Earn Certificate"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc10" name="Create Course"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc11" name="Upload Content"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc12" name="Grade Assignment"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc13" name="Manage Curriculum"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc14" name="Review Content"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc15" name="Approve Content"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc16" name="Process Refund"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc17" name="Generate Analytics"/>
            </packagedElement>
            
            <!-- Include relationships -->
            <packagedElement xmi:type="uml:Include" xmi:id="inc1" addition="uc2" includingCase="uc4"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc2" addition="uc11" includingCase="uc10"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc3" addition="uc14" includingCase="uc10"/>
            
            <!-- Extend relationships -->
            <packagedElement xmi:type="uml:Extend" xmi:id="ext1" extension="uc9" extendedCase="uc8"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 17
        assert len(diagram.system_boundaries) == 1

        # Verify system integrations
        system_actors = [a for a in diagram.actors if a.actor_type == ActorType.SYSTEM]
        assert len(system_actors) == 3

    def test_telecom_customer_service(self, parser):
        """Test telecommunications customer service system"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Telecom Customer Service">
            <!-- Actors with hierarchy -->
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Customer"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Premium Customer">
                <generalization xmi:id="gen1" general="actor1"/>
            </packagedElement>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor3" name="Service Agent"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor4" name="Technical Support"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor5" name="Billing System" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor6" name="Network Management" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor7" name="CRM" stereotype="system"/>
            
            <!-- Use Cases -->
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="View Account"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Pay Bill"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="View Usage"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc4" name="Upgrade Plan"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc5" name="Downgrade Plan"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc6" name="Report Issue"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc7" name="Track Ticket"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc8" name="Request Callback"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc9" name="Chat Support"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc10" name="Troubleshoot Issue"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc11" name="Schedule Technician"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc12" name="Process Refund"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc13" name="Activate Service"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc14" name="Deactivate Service"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc15" name="Transfer Service"/>
            
            <!-- Include relationships -->
            <packagedElement xmi:type="uml:Include" xmi:id="inc1" addition="uc7" includingCase="uc6"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc2" addition="uc1" includingCase="uc4"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc3" addition="uc1" includingCase="uc5"/>
            
            <!-- Extend relationships -->
            <packagedElement xmi:type="uml:Extend" xmi:id="ext1" extension="uc11" extendedCase="uc10"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 15

        # Verify customer hierarchy
        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) >= 1

    def test_real_estate_platform(self, parser):
        """Test real estate listing and management platform"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Real Estate Platform">
            <!-- Actors -->
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Buyer"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Seller"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor3" name="Agent"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor4" name="Property Manager"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor5" name="Appraiser"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor6" name="Mortgage System" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor7" name="MLS" stereotype="system"/>
            
            <!-- System Boundary -->
            <packagedElement xmi:type="uml:Package" xmi:id="pkg1" name="Real Estate Platform">
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Register"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Login"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Search Properties"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc4" name="Filter Properties"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc5" name="View Property"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc6" name="Schedule Viewing"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc7" name="Make Offer"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc8" name="List Property"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc9" name="Upload Photos"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc10" name="Set Price"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc11" name="Manage Listing"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc12" name="Review Offer"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc13" name="Accept Offer"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc14" name="Negotiate Price"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc15" name="Request Appraisal"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc16" name="Get Appraisal"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc17" name="Apply Mortgage"/>
                <packagedElement xmi:type="uml:UseCase" xmi:id="uc18" name="Generate Contract"/>
            </packagedElement>
            
            <!-- Include relationships -->
            <packagedElement xmi:type="uml:Include" xmi:id="inc1" addition="uc9" includingCase="uc8"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc2" addition="uc4" includingCase="uc3"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc3" addition="uc15" includingCase="uc7"/>
            
            <!-- Extend relationships -->
            <packagedElement xmi:type="uml:Extend" xmi:id="ext1" extension="uc14" extendedCase="uc12"/>
            <packagedElement xmi:type="uml:Extend" xmi:id="ext2" extension="uc18" extendedCase="uc13"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 18

        # Verify include relationships
        include_rels = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        assert len(include_rels) >= 3

    def test_fitness_tracking_app(self, parser):
        """Test fitness and health tracking application"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Fitness Tracking App">
            <!-- Actors with hierarchy -->
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="User"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Premium User">
                <generalization xmi:id="gen1" general="actor1"/>
            </packagedElement>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor3" name="Trainer"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor4" name="Nutritionist"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor5" name="Health Data API" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor6" name="Wearable Device" stereotype="system"/>
            
            <!-- Use Cases -->
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Register"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Login"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Log Workout"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc4" name="Track Steps"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc5" name="Monitor Heart Rate"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc6" name="Set Goals"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc7" name="View Progress"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc8" name="Log Meals"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc9" name="Track Calories"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc10" name="Get Workout Plan"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc11" name="Get Meal Plan"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc12" name="Join Challenge"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc13" name="Share Progress"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc14" name="Create Workout Plan"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc15" name="Create Meal Plan"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc16" name="Monitor Client"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc17" name="Provide Feedback"/>
            
            <!-- Include relationships -->
            <packagedElement xmi:type="uml:Include" xmi:id="inc1" addition="uc4" includingCase="uc3"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc2" addition="uc14" includingCase="uc10"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc3" addition="uc15" includingCase="uc11"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert len(diagram.actors) == 6
        assert len(diagram.use_cases) == 17

        # Verify user hierarchy
        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) >= 1

    def test_government_permit_system(self, parser):
        """Test government permit application and approval system"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Permit Management System">
            <!-- Actors with hierarchy -->
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Citizen"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Business">
                <generalization xmi:id="gen1" general="actor1"/>
            </packagedElement>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor3" name="Clerk"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor4" name="Inspector"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor5" name="Supervisor"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor6" name="Approver"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor7" name="Payment Gateway" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor8" name="Document Verification" stereotype="system"/>
            
            <!-- Use Cases -->
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Register"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Login"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Submit Application"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc4" name="Upload Documents"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc5" name="Pay Fee"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc6" name="Track Application"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc7" name="Receive Permit"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc8" name="Review Application"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc9" name="Request More Info"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc10" name="Verify Documents"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc11" name="Schedule Inspection"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc12" name="Conduct Inspection"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc13" name="Submit Report"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc14" name="Approve Permit"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc15" name="Reject Permit"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc16" name="Issue Permit"/>
            
            <!-- Include relationships -->
            <packagedElement xmi:type="uml:Include" xmi:id="inc1" addition="uc4" includingCase="uc3"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc2" addition="uc5" includingCase="uc3"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc3" addition="uc16" includingCase="uc14"/>
            
            <!-- Extend relationships -->
            <packagedElement xmi:type="uml:Extend" xmi:id="ext1" extension="uc9" extendedCase="uc8"/>
            <packagedElement xmi:type="uml:Extend" xmi:id="ext2" extension="uc11" extendedCase="uc8"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert len(diagram.actors) == 8
        assert len(diagram.use_cases) == 16

        # Verify business hierarchy
        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) >= 1

    def test_insurance_claims_processing(self, parser):
        """Test insurance claims processing system"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Insurance Claims System">
            <!-- Actors with hierarchy -->
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Policyholder"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Claimant">
                <generalization xmi:id="gen1" general="actor1"/>
            </packagedElement>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor3" name="Claims Adjuster"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor4" name="Investigator"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor5" name="Medical Reviewer"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor6" name="Payment System" stereotype="system"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor7" name="Fraud Detection" stereotype="system"/>
            
            <!-- Use Cases -->
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="File Claim"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Upload Evidence"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Submit Medical Records"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc4" name="Track Claim Status"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc5" name="Review Claim"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc6" name="Request Documents"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc7" name="Assess Damage"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc8" name="Calculate Payout"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc9" name="Investigate Claim"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc10" name="Detect Fraud"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc11" name="Review Medical Claim"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc12" name="Approve Claim"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc13" name="Deny Claim"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc14" name="Process Payment"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc15" name="Notify Claimant"/>
            
            <!-- Include relationships -->
            <packagedElement xmi:type="uml:Include" xmi:id="inc1" addition="uc2" includingCase="uc1"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc2" addition="uc10" includingCase="uc5"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc3" addition="uc14" includingCase="uc12"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc4" addition="uc15" includingCase="uc12"/>
            
            <!-- Extend relationships -->
            <packagedElement xmi:type="uml:Extend" xmi:id="ext1" extension="uc9" extendedCase="uc5"/>
            <packagedElement xmi:type="uml:Extend" xmi:id="ext2" extension="uc11" extendedCase="uc5"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 15

        # Verify relationships
        include_rels = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        extend_rels = [r for r in diagram.relationships if r.relation_type == RelationType.EXTEND]
        assert len(include_rels) >= 4
        assert len(extend_rels) >= 2


class TestXMIUseCaseValidators:
    """Test validators with XMI use case diagrams"""

    @pytest.fixture
    def parser(self):
        return XMIUseCaseDiagramParser()

    def test_actor_validator_unused_actor(self, parser):
        """Test detection of unused actors"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Unused Actor Test">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Unused Actor"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Login"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)
        validator = ActorValidator()
        violations = validator.validate(diagram)

        # Should detect unused actor
        assert len(violations) > 0
        assert any("Unused Actor" in v['element'] for v in violations)

    def test_actor_validator_short_name(self, parser):
        """Test detection of too-short actor names"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Short Name Test">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="A"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)
        validator = ActorValidator()
        violations = validator.validate(diagram)

        assert len(violations) > 0
        assert any("too short" in v['description'].lower() for v in violations)

    def test_usecase_validator_short_name(self, parser):
        """Test detection of too-short use case names"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Short Use Case Name Test">
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="bad"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)
        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        assert len(violations) > 0

    def test_usecase_validator_isolated(self, parser):
        """Test detection of isolated use cases"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Isolated Use Case Test">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="User"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Isolated Use Case"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)
        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        assert len(violations) > 0
        assert any("isolated" in v['description'].lower() or "no connection" in v['description'].lower()
                   for v in violations)

    def test_relationship_validator_invalid_include(self, parser):
        """Test detection of invalid <<include>> relationships"""
        # Manually create diagram with invalid include
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[UseCase(name="Login")],
            relationships=[
                UseCaseRelationship(
                    source="User",  # Actor
                    target="Login",
                    relation_type=RelationType.INCLUDE  # Should be between use cases
                )
            ]
        )

        validator = RelationshipValidator()
        violations = validator.validate(diagram)

        # Should detect that include must be between use cases
        assert len(violations) > 0


class TestXMIUseCaseIntegration:
    """Integration tests for complete validation pipeline"""

    @pytest.fixture
    def parser(self):
        return XMIUseCaseDiagramParser()

    def test_full_validation_pipeline(self):
        """Test complete validation from parsing to scoring"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Validation Test">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Customer"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Login"/>
            <packagedElement xmi:type="uml:Association" xmi:id="assoc1">
                <memberEnd xmi:idref="end1"/>
                <memberEnd xmi:idref="end2"/>
                <ownedEnd xmi:id="end1" type="actor1"/>
                <ownedEnd xmi:id="end2" type="uc1"/>
            </packagedElement>
        </uml:Model>
        """

        engine = ValidationEngine()
        result = engine.validate(xmi_content, 'usecase', format='xmi')

        assert result is not None
        assert 'diagram' in result
        assert 'violations' in result
        assert isinstance(result['violations'], list)

    def test_validation_good_diagram(self):
        """Test validation of a well-formed diagram"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Good Diagram">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Customer"/>
            <packagedElement xmi:type="uml:Actor" xmi:id="actor2" name="Administrator"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Login to System"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="View Products"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc3" name="Manage Users"/>
        </uml:Model>
        """

        engine = ValidationEngine()
        result = engine.validate(xmi_content, 'usecase', format='xmi')

        assert result is not None
        assert 'diagram' in result
        # May have some violations but should parse successfully
        assert len(result['diagram'].actors) >= 2
        assert len(result['diagram'].use_cases) >= 3

    def test_diagram_serialization(self, parser):
        """Test that parsed diagram can be serialized to dict"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Serialization Test">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="User"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Login"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Logout"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)
        diagram_dict = diagram.to_dict()

        assert 'name' in diagram_dict
        assert 'diagram_type' in diagram_dict
        assert 'actors' in diagram_dict
        assert 'use_cases' in diagram_dict
        assert 'relationships' in diagram_dict
        assert diagram_dict['diagram_type'] == 'usecase'

    def test_utility_methods(self, parser):
        """Test diagram utility methods"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1" xmlns:xmi="http://www.omg.org/XMI" 
                   xmlns:uml="http://www.eclipse.org/uml2/5.0.0/UML" 
                   xmi:id="model1" name="Utility Test">
            <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Customer"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc1" name="Login"/>
            <packagedElement xmi:type="uml:UseCase" xmi:id="uc2" name="Checkout"/>
            <packagedElement xmi:type="uml:Include" xmi:id="inc1" 
                             addition="uc2" includingCase="uc1"/>
        </uml:Model>
        """

        diagram = parser.parse(xmi_content)

        # Test get_actor_by_name
        customer = diagram.get_actor_by_name("Customer")
        assert customer is not None
        assert customer.name == "Customer"

        # Test get_usecase_by_name
        login = diagram.get_usecase_by_name("Login")
        assert login is not None
        assert login.name == "Login"

        # Test get_relationships_for_usecase
        login_rels = diagram.get_relationships_for_usecase("Login")
        assert len(login_rels) >= 1

    def test_error_handling_invalid_xml(self, parser):
        """Test error handling for invalid XML"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <uml:Model xmi:version="2.1"
            <packagedElement xmi:type="uml:Actor"
        """

        with pytest.raises(ValueError):
            parser.parse(xmi_content)