"""
Unit tests for use case diagram functionality
"""
import pytest
from app.schemas.use_case_diagram_schema import (
    UseCaseDiagram, Actor, UseCase, UseCaseRelationship,
    ActorType, RelationType, SystemBoundary
)
from app.parsers.use_case_diagram_parser import UseCaseDiagramParser
from app.core.validation_engine import ValidationEngine


class TestUseCaseSchema:
    """Test use case diagram schema and data models"""

    def test_actor_creation(self):
        """Test creating an actor"""
        actor = Actor(name="Customer", actor_type=ActorType.HUMAN)
        assert actor.name == "Customer"
        assert actor.actor_type == ActorType.HUMAN

    def test_usecase_creation(self):
        """Test creating a use case"""
        uc = UseCase(name="Login to System")
        assert uc.name == "Login to System"
        assert uc.description is None

    def test_relationship_creation(self):
        """Test creating a relationship"""
        rel = UseCaseRelationship(
            source="Customer",
            target="Login",
            relation_type=RelationType.ASSOCIATION
        )
        assert rel.source == "Customer"
        assert rel.target == "Login"
        assert rel.relation_type == RelationType.ASSOCIATION

    def test_diagram_creation(self):
        """Test creating a complete diagram"""
        customer = Actor(name="Customer")
        login = UseCase(name="Login")
        rel = UseCaseRelationship(
            source="Customer",
            target="Login",
            relation_type=RelationType.ASSOCIATION
        )

        diagram = UseCaseDiagram(
            name="test_diagram",
            actors=[customer],
            use_cases=[login],
            relationships=[rel]
        )

        assert diagram.name == "test_diagram"
        assert len(diagram.actors) == 1
        assert len(diagram.use_cases) == 1
        assert len(diagram.relationships) == 1

    def test_get_actor_by_name(self):
        """Test finding actor by name"""
        customer = Actor(name="Customer")
        admin = Actor(name="Admin")
        diagram = UseCaseDiagram(
            name="test",
            actors=[customer, admin]
        )

        found = diagram.get_actor_by_name("Customer")
        assert found is not None
        assert found.name == "Customer"

        not_found = diagram.get_actor_by_name("Unknown")
        assert not_found is None

    def test_get_usecase_by_name(self):
        """Test finding use case by name"""
        login = UseCase(name="Login")
        logout = UseCase(name="Logout")
        diagram = UseCaseDiagram(
            name="test",
            use_cases=[login, logout]
        )

        found = diagram.get_usecase_by_name("Login")
        assert found is not None
        assert found.name == "Login"

    def test_diagram_serialization(self):
        """Test diagram to_dict serialization"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[UseCase(name="Login")]
        )

        result = diagram.to_dict()
        assert result['name'] == "test"
        assert 'actors' in result
        assert 'use_cases' in result
        assert len(result['actors']) == 1
        assert result['actors'][0]['name'] == "User"


class TestUseCaseParser:
    """Test use case diagram parser"""

    def test_parse_simple_actor(self):
        """Test parsing a simple actor definition"""
        content = """
        @startuml
        actor Customer
        @enduml
        """
        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.actors) == 1
        assert diagram.actors[0].name == "Customer"

    def test_parse_simple_usecase(self):
        """Test parsing a simple use case definition"""
        content = """
        @startuml
        usecase "Login to System" as UC1
        @enduml
        """
        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.use_cases) >= 1
        # Check if any use case contains "Login"
        use_case_names = [uc.name for uc in diagram.use_cases]
        assert any("Login" in name for name in use_case_names)

    def test_parse_association(self):
        """Test parsing actor-usecase association"""
        content = """
        @startuml
        actor Customer
        usecase "Login" as UC1
        Customer --> UC1
        @enduml
        """
        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.actors) >= 1
        assert len(diagram.use_cases) >= 1
        assert len(diagram.relationships) >= 1

    def test_parse_include_relationship(self):
        """Test parsing <<include>> relationship"""
        content = """
        @startuml
        usecase "Place Order" as UC1
        usecase "Validate Payment" as UC2
        UC1 ..> UC2 : <<include>>
        @enduml
        """
        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.use_cases) >= 2
        assert len(diagram.relationships) >= 1

    def test_parse_extend_relationship(self):
        """Test parsing <<extend>> relationship"""
        content = """
        @startuml
        usecase "Place Order" as UC1
        usecase "Apply Discount" as UC3
        UC1 ..> UC3 : <<extend>>
        @enduml
        """
        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.use_cases) >= 2

    def test_parse_multiple_actors(self):
        """Test parsing multiple actors"""
        content = """
        @startuml
        actor Customer
        actor Admin
        actor Guest
        @enduml
        """
        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.actors) == 3
        actor_names = {a.name for a in diagram.actors}
        assert "Customer" in actor_names
        assert "Admin" in actor_names
        assert "Guest" in actor_names

    def test_parse_complex_diagram(self):
        """Test parsing a more complex diagram"""
        content = """
        @startuml
        actor Customer
        actor Admin

        usecase "Login" as UC1
        usecase "View Products" as UC2
        usecase "Place Order" as UC3
        usecase "Authenticate" as UC4

        Customer --> UC1
        Customer --> UC2
        Customer --> UC3
        Admin --> UC1

        UC1 ..> UC4 : <<include>>
        @enduml
        """
        parser = UseCaseDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.actors) >= 2
        assert len(diagram.use_cases) >= 4
        assert len(diagram.relationships) >= 4


class TestUseCaseValidators:
    """Test use case diagram validators"""

    def test_actor_validator_unused_actor(self):
        """Test detection of unused actors"""
        from app.validators.use_case_diagram_validators.actor_validator import ActorValidator

        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="UnusedActor")],
            use_cases=[UseCase(name="Login")],
            relationships=[]
        )

        validator = ActorValidator()
        violations = validator.validate(diagram)

        # Should detect unused actor
        assert len(violations) > 0
        assert any("UnusedActor" in v['element'] for v in violations)

    def test_actor_validator_short_name(self):
        """Test detection of too-short actor names"""
        from app.validators.use_case_diagram_validators.actor_validator import ActorValidator

        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="A")],  # Too short
            use_cases=[],
            relationships=[]
        )

        validator = ActorValidator()
        violations = validator.validate(diagram)

        assert len(violations) > 0
        assert any("too short" in v['description'].lower() for v in violations)

    # Line 266-282, replace with this:
    def test_actor_validator_duplicate(self):
        """Test detection of duplicate actors"""
        from app.validators.use_case_diagram_validators.actor_validator import ActorValidator

        # Create diagram directly (don't use parser which filters duplicates)
        actor1 = Actor(name="Customer")
        actor2 = Actor(name="Customer")  # Duplicate

        diagram = UseCaseDiagram(
            name="test",
            actors=[actor1, actor2]  # Both added
        )

        validator = ActorValidator()
        violations = validator.validate(diagram)

        assert len(violations) > 0
        # Look for duplicate violation
        dup_violations = [v for v in violations if
                          "duplicate" in v['description'].lower() or "defined multiple times" in v[
                              'description'].lower()]
        assert len(dup_violations) > 0

    def test_usecase_validator_short_name(self):
        """Test detection of too-short use case names"""
        from app.validators.use_case_diagram_validators.use_case_validator import UseCaseValidator

        diagram = UseCaseDiagram(
            name="test",
            use_cases=[UseCase(name="bad")]  # Too short
        )

        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        assert len(violations) > 0

    def test_usecase_validator_isolated(self):
        """Test detection of isolated use cases"""
        from app.validators.use_case_diagram_validators.use_case_validator import UseCaseValidator

        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[UseCase(name="Isolated Use Case")],
            relationships=[]  # No connections
        )

        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        assert len(violations) > 0
        assert any("isolated" in v['description'].lower() or "no connection" in v['description'].lower()
                   for v in violations)

    def test_relationship_validator_invalid_include(self):
        """Test detection of invalid <<include>> relationships"""
        from app.validators.use_case_diagram_validators.relationship_validator import RelationshipValidator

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


class TestUseCaseIntegration:
    """Integration tests for complete validation pipeline"""

    def test_full_validation_pipeline(self):
        """Test complete validation from parsing to scoring"""
        content = """
        @startuml
        actor Customer
        usecase "Login"
        Customer --> "Login"
        @enduml
        """

        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        assert result is not None
        assert 'diagram' in result
        assert 'violations' in result
        assert isinstance(result['violations'], list)

    def test_validation_with_violations(self):
        """Test validation detects issues"""
        content = """
        @startuml
        actor A
        usecase "x"
        @enduml
        """

        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        # Should detect short names
        assert len(result['violations']) > 0

    def test_validation_good_diagram(self):
        """Test validation of a well-formed diagram"""
        content = """
        @startuml
        actor Customer
        actor Administrator

        usecase "Login to System" as UC1
        usecase "View Products" as UC2
        usecase "Manage Users" as UC3

        Customer --> UC1
        Customer --> UC2
        Administrator --> UC3
        @enduml
        """

        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        assert result is not None
        assert 'diagram' in result
        # May have some violations but should parse successfully
        assert len(result['diagram'].actors) >= 2
        assert len(result['diagram'].use_cases) >= 3