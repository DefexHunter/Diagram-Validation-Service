"""Complete manual test of use case diagram functionality"""
from app.core.validation_engine import ValidationEngine
from app.core.models import DiagramType
import json


def test_simple_diagram():
    """Test a simple use case diagram"""
    print("=" * 60)
    print("TEST 1: Simple Use Case Diagram")
    print("=" * 60)

    content = """
    @startuml
    actor Customer
    usecase "Login to System" as UC1
    Customer --> UC1
    @enduml
    """

    try:
        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        diagram = result['diagram']
        violations = result['violations']

        print(f"✅ Parsing successful!")
        print(f"   Actors: {len(diagram.actors)}")
        for actor in diagram.actors:
            print(f"     - {actor.name}")

        print(f"   Use Cases: {len(diagram.use_cases)}")
        for uc in diagram.use_cases:
            print(f"     - {uc.name}")

        print(f"   Relationships: {len(diagram.relationships)}")
        for rel in diagram.relationships:
            print(f"     - {rel.source} → {rel.target} ({rel.relation_type.value})")

        print(f"\n   Violations: {len(violations)}")
        for v in violations[:5]:  # Show first 5
            print(f"     [{v['severity']}] {v['element']}: {v.get('message', v.get('description'))}")

    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


def test_complex_diagram():
    """Test a more complex diagram with include/extend"""
    print("\n" + "=" * 60)
    print("TEST 2: Complex Use Case Diagram")
    print("=" * 60)

    content = """
    @startuml
    actor Customer
    actor Administrator

    usecase "Browse Products" as UC1
    usecase "Place Order" as UC2
    usecase "Make Payment" as UC3
    usecase "Apply Discount" as UC4
    usecase "Manage Inventory" as UC5
    usecase "Authenticate User" as UC6

    Customer --> UC1
    Customer --> UC2
    Administrator --> UC5

    UC2 ..> UC3 : <<include>>
    UC2 ..> UC4 : <<extend>>
    UC2 ..> UC6 : <<include>>
    UC5 ..> UC6 : <<include>>
    @enduml
    """

    try:
        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        diagram = result['diagram']
        violations = result['violations']

        print(f"✅ Parsing successful!")
        print(f"   Actors: {len(diagram.actors)}")
        print(f"   Use Cases: {len(diagram.use_cases)}")
        print(f"   Relationships: {len(diagram.relationships)}")

        # Count relationship types
        from collections import Counter
        rel_types = Counter(r.relation_type.value for r in diagram.relationships)
        print(f"\n   Relationship breakdown:")
        for rel_type, count in rel_types.items():
            print(f"     - {rel_type}: {count}")

        print(f"\n   Violations: {len(violations)}")
        if violations:
            for v in violations:
                print(f"     [{v['severity']}] {v['element']}: {v.get('message', v.get('description'))}")
        else:
            print("     No violations found!")

        # Test serialization
        diagram_dict = diagram.to_dict()
        print(f"\n   Serialization successful: {list(diagram_dict.keys())}")

    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


def test_bad_diagram():
    """Test a diagram with intentional issues"""
    print("\n" + "=" * 60)
    print("TEST 3: Diagram with Issues (Testing Validators)")
    print("=" * 60)

    content = """
    @startuml
    actor A
    actor CUSTOMER
    actor UnusedActor

    usecase "x" as UC1
    usecase "Handle Something" as UC2

    A --> UC1
    CUSTOMER --> UC2
    @enduml
    """

    try:
        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        violations = result['violations']

        print(f"✅ Validation complete!")
        print(f"   Found {len(violations)} violations (expected):")

        # Group by severity
        from collections import defaultdict
        by_severity = defaultdict(list)
        for v in violations:
            by_severity[v['severity']].append(v)

        for severity in ['high', 'medium', 'low']:
            if severity in by_severity:
                print(f"\n   {severity.upper()} ({len(by_severity[severity])}):")
                for v in by_severity[severity]:
                    print(f"     - {v['element']}: {v.get('message', v.get('description'))}")

    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


def test_library_system():
    """Test a realistic library system use case diagram"""
    print("\n" + "=" * 60)
    print("TEST 4: Library Management System (Realistic Example)")
    print("=" * 60)

    content = """
    @startuml
    actor "Library Member" as member
    actor "Librarian" as librarian
    actor "System Admin" as admin

    usecase "Search Books" as UC1
    usecase "Borrow Book" as UC2
    usecase "Return Book" as UC3
    usecase "Reserve Book" as UC4
    usecase "Pay Fine" as UC5
    usecase "Manage Catalog" as UC6
    usecase "Generate Reports" as UC7
    usecase "Verify Membership" as UC8

    member --> UC1
    member --> UC2
    member --> UC3
    member --> UC4
    member --> UC5

    librarian --> UC2
    librarian --> UC3
    librarian --> UC6

    admin --> UC7

    UC2 ..> UC8 : <<include>>
    UC4 ..> UC8 : <<include>>
    @enduml
    """

    try:
        engine = ValidationEngine()
        result = engine.validate(content, 'usecase')

        diagram = result['diagram']
        violations = result['violations']

        print(f"✅ Parsing successful!")
        print(f"\n   📊 Statistics:")
        print(f"     Actors: {len(diagram.actors)}")
        print(f"     Use Cases: {len(diagram.use_cases)}")
        print(f"     Relationships: {len(diagram.relationships)}")
        print(f"     Violations: {len(violations)}")

        # Calculate metrics
        total_actors = len(diagram.actors)
        total_usecases = len(diagram.use_cases)
        total_relationships = len(diagram.relationships)

        complexity_score = (
                total_actors * 1.0 +
                total_usecases * 2.0 +
                total_relationships * 0.5
        )

        print(f"\n   📈 Metrics:")
        print(f"     Complexity Score: {complexity_score:.2f}")
        print(f"     Avg Use Cases per Actor: {total_usecases / total_actors:.2f}")
        print(f"     Avg Relationships per Use Case: {total_relationships / total_usecases:.2f}")

        if violations:
            print(f"\n   ⚠️  Violations found:")
            for v in violations[:10]:
                print(f"     [{v['severity']}] {v.get('message', v.get('description'))}")

    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_simple_diagram()
    test_complex_diagram()
    test_bad_diagram()
    test_library_system()

    print("\n" + "=" * 60)
    print("ALL MANUAL TESTS COMPLETE")
    print("=" * 60)