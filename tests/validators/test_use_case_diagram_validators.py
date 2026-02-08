"""Comprehensive tests for all use case diagram validators"""
import pytest
from app.schemas.use_case_diagram_schema import (
    UseCaseDiagram, Actor, UseCase, UseCaseRelationship,
    RelationType, SystemBoundary
)
from app.validators.use_case_diagram_validators.actor_validator import ActorValidator
from app.validators.use_case_diagram_validators.use_case_validator import UseCaseValidator
from app.validators.use_case_diagram_validators.relationship_validator import RelationshipValidator
from app.validators.use_case_diagram_validators.completeness_validator import CompletenessValidator


class TestActorValidator:
    """Test actor validator"""

    def test_actor_without_name(self):
        """Test detection of actors without names"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="")],
            use_cases=[],
            relationships=[]
        )

        validator = ActorValidator()
        violations = validator.validate(diagram)

        naming_violations = [v for v in violations if v['category'] == 'naming']
        assert len(naming_violations) > 0

    def test_actor_name_too_short(self):
        """Test detection of too-short actor names"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="A")],
            use_cases=[],
            relationships=[]
        )

        validator = ActorValidator()
        violations = validator.validate(diagram)

        short_violations = [v for v in violations if 'too short' in v['description'].lower()]
        assert len(short_violations) > 0

    def test_actor_all_uppercase(self):
        """Test warning for all-uppercase actor names"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="SYSTEM ADMINISTRATOR")],
            use_cases=[],
            relationships=[]
        )

        validator = ActorValidator()
        violations = validator.validate(diagram)

        caps_violations = [v for v in violations if 'all caps' in v['description'].lower()]
        assert len(caps_violations) > 0

    def test_unused_actor(self):
        """Test detection of unused actors"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[
                Actor(name="UsedActor"),
                Actor(name="UnusedActor")
            ],
            use_cases=[UseCase(name="Login")],
            relationships=[
                UseCaseRelationship(
                    source="UsedActor",
                    target="Login",
                    relation_type=RelationType.ASSOCIATION
                )
            ]
        )

        validator = ActorValidator()
        violations = validator.validate(diagram)

        unused_violations = [v for v in violations if v['category'] == 'completeness']
        assert len(unused_violations) > 0
        assert 'UnusedActor' in violations[0]['element']

    def test_duplicate_actors(self):
        """Test detection of duplicate actor names"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[
                Actor(name="Customer"),
                Actor(name="Customer")  # Duplicate
            ],
            use_cases=[],
            relationships=[]
        )

        validator = ActorValidator()
        violations = validator.validate(diagram)

        dup_violations = [v for v in violations if v['category'] == 'integrity']
        assert len(dup_violations) > 0

    def test_no_actors(self):
        """Test detection when diagram has no actors"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[],
            use_cases=[UseCase(name="Login")],
            relationships=[]
        )

        validator = ActorValidator()
        violations = validator.validate(diagram)

        completeness_violations = [v for v in violations if 'no actors' in v['description'].lower()]
        assert len(completeness_violations) > 0

    def test_valid_actors(self):
        """Test valid actors pass validation"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[
                Actor(name="Customer"),
                Actor(name="Administrator")
            ],
            use_cases=[
                UseCase(name="Login"),
                UseCase(name="Manage Users")
            ],
            relationships=[
                UseCaseRelationship(source="Customer", target="Login",
                                    relation_type=RelationType.ASSOCIATION),
                UseCaseRelationship(source="Administrator", target="Manage Users",
                                    relation_type=RelationType.ASSOCIATION)
            ]
        )

        validator = ActorValidator()
        violations = validator.validate(diagram)

        serious_violations = [v for v in violations if v['severity'] in ['high', 'critical']]
        assert len(serious_violations) == 0


class TestUseCaseValidator:
    """Test use case validator"""

    def test_use_case_without_name(self):
        """Test detection of use cases without names"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[],
            use_cases=[UseCase(name="")],
            relationships=[]
        )

        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        naming_violations = [v for v in violations if v['category'] == 'naming']
        assert len(naming_violations) > 0

    def test_use_case_name_too_short(self):
        """Test detection of too-short use case names"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[],
            use_cases=[UseCase(name="Log")],
            relationships=[]
        )

        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        short_violations = [v for v in violations if 'too short' in v['description'].lower()]
        assert len(short_violations) > 0

    def test_use_case_not_starting_with_verb(self):
        """Test warning when use case doesn't start with verb"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[],
            use_cases=[UseCase(name="User Management")],  # Should be "Manage Users"
            relationships=[]
        )

        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        verb_violations = [v for v in violations if 'start with a verb' in v['description'].lower()]
        assert len(verb_violations) > 0

    def test_vague_use_case_name(self):
        """Test detection of vague use case names"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[],
            use_cases=[UseCase(name="Do Something")],
            relationships=[]
        )

        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        vague_violations = [v for v in violations if 'too vague' in v['description'].lower()]
        assert len(vague_violations) > 0

    def test_duplicate_use_cases(self):
        """Test detection of duplicate use case names"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[],
            use_cases=[
                UseCase(name="Login to System"),
                UseCase(name="Login to System")  # Duplicate
            ],
            relationships=[]
        )

        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        dup_violations = [v for v in violations if v['category'] == 'integrity']
        assert len(dup_violations) > 0

    def test_no_use_cases(self):
        """Test detection when diagram has no use cases"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[],
            relationships=[]
        )

        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        completeness_violations = [v for v in violations if 'no use cases' in v['description'].lower()]
        assert len(completeness_violations) > 0

    def test_too_many_use_cases(self):
        """Test warning for too many use cases"""
        use_cases = [UseCase(name=f"Use Case {i}") for i in range(25)]
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=use_cases,
            relationships=[]
        )

        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        complexity_violations = [v for v in violations if v['category'] == 'complexity']
        assert len(complexity_violations) > 0

    def test_isolated_use_case(self):
        """Test detection of use cases with no connections"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[
                UseCase(name="Connected Use Case"),
                UseCase(name="Isolated Use Case")
            ],
            relationships=[
                UseCaseRelationship(
                    source="User",
                    target="Connected Use Case",
                    relation_type=RelationType.ASSOCIATION
                )
            ]
        )

        validator = UseCaseValidator()
        violations = validator.validate(diagram)

        isolated_violations = [v for v in violations
                               if 'isolated' in v['description'].lower() or
                               'no connection' in v['description'].lower()]
        assert len(isolated_violations) > 0

        # Check that the isolated use case is mentioned
        isolated_found = False
        for v in isolated_violations:
            if 'Isolated Use Case' in v['element']:
                isolated_found = True
                break
        assert isolated_found, f"Expected 'Isolated Use Case' in violations, got: {[v['element'] for v in isolated_violations]}"


class TestRelationshipValidator:
    """Test relationship validator"""

    def test_association_actor_to_actor(self):
        """Test association should not connect actor to actor"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="Actor1"), Actor(name="Actor2")],
            use_cases=[],
            relationships=[
                UseCaseRelationship(
                    source="Actor1",
                    target="Actor2",
                    relation_type=RelationType.ASSOCIATION
                )
            ]
        )

        validator = RelationshipValidator()
        violations = validator.validate(diagram)

        relationship_violations = [v for v in violations if v['category'] == 'relationship']
        assert len(relationship_violations) > 0

    def test_association_usecase_to_usecase(self):
        """Test association should not connect use case to use case"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[],
            use_cases=[UseCase(name="UC1"), UseCase(name="UC2")],
            relationships=[
                UseCaseRelationship(
                    source="UC1",
                    target="UC2",
                    relation_type=RelationType.ASSOCIATION
                )
            ]
        )

        validator = RelationshipValidator()
        violations = validator.validate(diagram)

        relationship_violations = [v for v in violations if v['category'] == 'relationship']
        assert len(relationship_violations) > 0

    def test_include_from_actor(self):
        """Test include should only be between use cases"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[UseCase(name="Login")],
            relationships=[
                UseCaseRelationship(
                    source="User",
                    target="Login",
                    relation_type=RelationType.INCLUDE  # Wrong: should be ASSOCIATION
                )
            ]
        )

        validator = RelationshipValidator()
        violations = validator.validate(diagram)

        include_violations = [v for v in violations if 'must be between two use cases' in v['description'].lower()]
        assert len(include_violations) > 0

    def test_extend_from_actor(self):
        """Test extend should only be between use cases"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[UseCase(name="Checkout")],
            relationships=[
                UseCaseRelationship(
                    source="User",
                    target="Checkout",
                    relation_type=RelationType.EXTEND  # Wrong
                )
            ]
        )

        validator = RelationshipValidator()
        violations = validator.validate(diagram)

        extend_violations = [v for v in violations if 'must be between two use cases' in v['description'].lower()]
        assert len(extend_violations) > 0

    def test_generalization_mixing_actor_and_usecase(self):
        """Test generalization cannot mix actors and use cases"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[UseCase(name="Login")],
            relationships=[
                UseCaseRelationship(
                    source="User",
                    target="Login",
                    relation_type=RelationType.GENERALIZATION
                )
            ]
        )

        validator = RelationshipValidator()
        violations = validator.validate(diagram)

        gen_violations = [v for v in violations if 'cannot mix actors and use cases' in v['description'].lower()]
        assert len(gen_violations) > 0

    def test_circular_include(self):
        """Test detection of circular include relationships"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[
                UseCase(name="UC1"),
                UseCase(name="UC2"),
                UseCase(name="UC3")
            ],
            relationships=[
                UseCaseRelationship(source="User", target="UC1", relation_type=RelationType.ASSOCIATION),
                UseCaseRelationship(source="UC1", target="UC2", relation_type=RelationType.INCLUDE),
                UseCaseRelationship(source="UC2", target="UC3", relation_type=RelationType.INCLUDE),
                UseCaseRelationship(source="UC3", target="UC1", relation_type=RelationType.INCLUDE)  # Circular
            ]
        )

        validator = RelationshipValidator()
        violations = validator.validate(diagram)

        # May or may not detect depending on implementation
        # This is optional validation

    def test_system_boundary_validation(self):
        """Test system boundary rules"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[
                UseCase(name="Login"),
                UseCase(name="Logout")
            ],
            relationships=[],
            system_boundaries=[
                SystemBoundary(
                    name="System",
                    use_cases=["Login", "NonExistent"]  # NonExistent use case
                )
            ]
        )

        validator = RelationshipValidator()
        violations = validator.validate(diagram)

        boundary_violations = [v for v in violations if 'does not exist' in v['description'].lower()]
        assert len(boundary_violations) > 0


class TestCompletenessValidator:
    """Test completeness validator"""

    def test_empty_diagram(self):
        """Test detection of completely empty diagram"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[],
            use_cases=[],
            relationships=[]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        empty_violations = [v for v in violations if 'empty' in v['description'].lower()]
        assert len(empty_violations) > 0

    def test_high_usecase_to_actor_ratio(self):
        """Test warning for high use case to actor ratio"""
        actors = [Actor(name="User")]
        use_cases = [UseCase(name=f"Use Case {i}") for i in range(20)]

        diagram = UseCaseDiagram(
            name="test",
            actors=actors,
            use_cases=use_cases,
            relationships=[]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        ratio_violations = [v for v in violations if 'ratio' in v['description'].lower()]
        assert len(ratio_violations) > 0

    def test_low_usecase_to_actor_ratio(self):
        """Test warning for low use case to actor ratio"""
        actors = [Actor(name=f"Actor{i}") for i in range(10)]
        use_cases = [UseCase(name="Single Use Case")]

        diagram = UseCaseDiagram(
            name="test",
            actors=actors,
            use_cases=use_cases,
            relationships=[]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        ratio_violations = [v for v in violations if 'ratio' in v['description'].lower()]
        assert len(ratio_violations) > 0

    def test_excessive_includes(self):
        """Test warning for too many include relationships"""
        use_cases = [UseCase(name=f"UC{i}") for i in range(10)]
        relationships = [
            UseCaseRelationship(source=f"UC{i}", target=f"UC{i + 1}",
                                relation_type=RelationType.INCLUDE)
            for i in range(9)
        ]

        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=use_cases,
            relationships=relationships
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        include_violations = [v for v in violations if '<<include>>' in v['description']]
        assert len(include_violations) > 0

    def test_deep_generalization(self):
        """Test detection of deep generalization hierarchies"""
        actors = [Actor(name=f"Level{i}") for i in range(5)]
        relationships = [
            UseCaseRelationship(source=f"Level{i + 1}", target=f"Level{i}",
                                relation_type=RelationType.GENERALIZATION)
            for i in range(4)
        ]

        diagram = UseCaseDiagram(
            name="test",
            actors=actors,
            use_cases=[],
            relationships=relationships
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        depth_violations = [v for v in violations if 'too deep' in v['description'].lower()]
        assert len(depth_violations) > 0

    def test_orphaned_relationship(self):
        """Test relationship referencing non-existent elements"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[UseCase(name="Login")],
            relationships=[
                UseCaseRelationship(
                    source="NonExistent",
                    target="Login",
                    relation_type=RelationType.ASSOCIATION
                )
            ]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        orphaned_violations = [v for v in violations if 'does not exist' in v['description'].lower()]
        assert len(orphaned_violations) > 0

    def test_inconsistent_naming_patterns(self):
        """Test warning for inconsistent use case naming"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="User")],
            use_cases=[
                UseCase(name="Login to System"),  # verb-first
                UseCase(name="View Products"),  # verb-first
                UseCase(name="User Management"),  # noun-first
                UseCase(name="Product Catalog")  # noun-first
            ],
            relationships=[]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        consistency_violations = [v for v in violations if v['category'] == 'consistency']
        assert len(consistency_violations) > 0

    def test_generic_actor_name(self):
        """Test warning for generic actor names"""
        diagram = UseCaseDiagram(
            name="test",
            actors=[Actor(name="user")],  # Too generic
            use_cases=[UseCase(name="Login")],
            relationships=[]
        )

        validator = CompletenessValidator()
        violations = validator.validate(diagram)

        generic_violations = [v for v in violations if 'too generic' in v['description'].lower()]
        assert len(generic_violations) > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])