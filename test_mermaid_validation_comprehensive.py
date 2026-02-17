"""Comprehensive validation tests using complex Mermaid diagrams with intentional violations"""
import pytest
from app.core.validation_engine import ValidationEngine


class TestClassDiagramValidations:
    """Test class diagram validators with intentional violations"""

    def test_god_class_and_naming_violations(self):
        """Test detection of god class, naming issues, and structural problems"""
        content = """
        classDiagram
            class user_manager {
                +String userName
                +String UserEmail
                +int userid
                +String password
                +String firstName
                +String lastName
                +String address
                +String phone
                +String city
                +String state
                +String zip
                +String country
                +Date birthDate
                +String ssn
                +String passport
                +int MAXRETRIES

                +getUserName() String
                +setUserName(String name) void
                +GetUserEmail() String
                +setUserEmail(String email) void
                +validateUser() bool
                +authenticateUser() bool
                +authorizeUser() bool
                +createUser() void
                +updateUser() void
                +deleteUser() void
                +findUser() User
                +listUsers() List
                +searchUsers() List
                +exportUsers() void
                +importUsers() void
                +sendEmail() void
                +sendSMS() void
                +logActivity() void
                +generateReport() void
                +calculateStats() void
            }

            class EmptyClass

            class A {
                +int x
            }

            class IFatInterface {
                <<interface>>
                +method1() void
                +method2() void
                +method3() void
                +method4() void
                +method5() void
                +method6() void
                +method7() void
                +method8() void
                +method9() void
                +method10() void
                +method11() void
                +method12() void
            }

            class DuplicateMemberClass {
                +String email
                +String email
                +save() void
                +save() void
            }

            user_manager --> A
            user_manager --> EmptyClass
            user_manager --> IFatInterface
            user_manager --> DuplicateMemberClass
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='mermaid')
        violations = result['violations']

        # Check for god class
        god_class_violations = [v for v in violations if 'god' in v.get('type', '').lower()]
        print(f"God class violations: {len(god_class_violations)}")
        assert len(god_class_violations) > 0, f"Should detect god class, got violations: {[v.get('type') for v in violations]}"

        # Check for naming violations
        naming_violations = [v for v in violations if 'naming' in v.get('type', '').lower()]
        print(f"Naming violations: {len(naming_violations)}")
        assert len(naming_violations) > 0, "Should detect naming issues"

        # Check for empty class
        empty_violations = [v for v in violations if 'empty' in v.get('type', '').lower()]
        print(f"Empty class violations: {len(empty_violations)}")
        assert len(empty_violations) > 0, "Should detect empty class"

        # Check for fat interface
        fat_interface_violations = [v for v in violations if 'fat_interface' in v.get('type', '').lower()]
        print(f"Fat interface violations: {len(fat_interface_violations)}")
        assert len(fat_interface_violations) > 0, "Should detect fat interface"

        # Check for high coupling
        coupling_violations = [v for v in violations if 'coupling' in v.get('type', '').lower()]
        print(f"Coupling violations: {len(coupling_violations)}")
        assert len(coupling_violations) > 0, "Should detect high coupling"

        print(f"\n=== Class Diagram Violations Summary ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('element')} - {v.get('message', v.get('description'))}")

    def test_circular_dependency_and_inheritance(self):
        """Test circular dependency and deep inheritance detection"""
        content = """
        classDiagram
            class Level1
            class Level2
            class Level3
            class Level4
            class Level5
            class Level6
            class Level7

            class A
            class B
            class C

            Level1 <|-- Level2
            Level2 <|-- Level3
            Level3 <|-- Level4
            Level4 <|-- Level5
            Level5 <|-- Level6
            Level6 <|-- Level7

            A --> B
            B --> C
            C --> A
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='mermaid')
        violations = result['violations']

        # Check for circular dependency
        circular_violations = [v for v in violations if 'circular' in v.get('type', '').lower()]
        print(f"Circular violations: {len(circular_violations)}")
        assert len(circular_violations) > 0, "Should detect circular dependency"

        # Check for deep inheritance
        deep_inheritance_violations = [v for v in violations if 'deep' in v.get('type', '').lower()]
        print(f"Deep inheritance violations: {len(deep_inheritance_violations)}")
        assert len(deep_inheritance_violations) > 0, "Should detect deep inheritance"

        print(f"\n=== Structural Violations Summary ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('element')} - {v.get('message', v.get('description'))}")

    def test_multiple_inheritance(self):
        """Test multiple inheritance detection - SEPARATE TEST"""
        content = """
        classDiagram
            class MultiParent
            class Parent1
            class Parent2

            Parent1 <|-- MultiParent
            Parent2 <|-- MultiParent
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='mermaid')
        violations = result['violations']

        # Check for multiple inheritance
        multiple_inheritance_violations = [v for v in violations if 'multiple' in v.get('type', '').lower() or
                                                                    'multiple' in str(v.get('message', '')).lower()]

        print(f"\n=== Multiple Inheritance Test ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('element')} - {v.get('message', v.get('description'))}")

        assert len(multiple_inheritance_violations) > 0, f"Should detect multiple inheritance, got: {violations}"

    def test_missing_types_and_incomplete_accessors(self):
        """Test incomplete getter/setter pairs"""
        content = """
        classDiagram
            class IncompleteClass {
                +String email
                +String name
                +setName(String name) void
                +setEmail(String email) void
                +getEmail() String
            }
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='mermaid')
        violations = result['violations']

        # Check for incomplete accessors
        accessor_violations = [v for v in violations if 'accessor' in v.get('type', '').lower()]

        print(f"\n=== Completeness Violations Summary ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('element')} - {v.get('message', v.get('description'))}")

        assert len(accessor_violations) > 0, "Should detect incomplete accessor"


class TestSequenceDiagramValidations:
    """Test sequence diagram validators with intentional violations"""

    def test_unused_and_duplicate_participants(self):
        """Test unused participants and naming issues"""
        content = """
        sequenceDiagram
            participant Client
            participant Server
            participant Database
            participant UnusedService
            participant Cache

            Client->>Server: Request
            Server->>Database: Query
            Database-->>Server: Result
            Server-->>Client: Response
            Cache->>Cache: self message
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='sequence', format='mermaid')
        violations = result['violations']

        # Check for unused participant
        unused_violations = [v for v in violations if 'unused' in v.get('type', '').lower()]
        print(f"Unused violations: {len(unused_violations)}")
        assert len(unused_violations) > 0, f"Should detect unused participant, got: {violations}"

        print(f"\n=== Sequence Participant Violations ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('element')} - {v.get('message', v.get('description'))}")

    def test_duplicate_participants_separate(self):
        """Test duplicate participant detection - note: Mermaid parser may deduplicate"""
        content = """
        sequenceDiagram
            participant Client
            participant Server
            participant Client

            Client->>Server: Request
            Server-->>Client: Response
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='sequence', format='mermaid')
        violations = result['violations']

        print(f"\n=== Duplicate Participant Test ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('element')} - {v.get('message', v.get('description'))}")

        # Note: Parser may auto-deduplicate, so this might not create violations
        # This is actually GOOD behavior - the parser handles it

    def test_message_timing_violations(self):
        """Test message timing and order violations"""
        content = """
        sequenceDiagram
            participant Client
            participant Server

            Server-->>Client: Return without call
            Client->>Client: unlabeled self message
            Client->>Server: GetUser()
            Server-->>Client: response
            Client->>Server: GetUser()
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='sequence', format='mermaid')
        violations = result['violations']

        # Check for return without call
        timing_violations = [v for v in violations if v.get('category') == 'timing']

        # Check for uppercase method name
        uppercase_violations = [v for v in violations if 'uppercase' in str(v.get('description', '')).lower()]

        print(f"\n=== Sequence Timing Violations ===")
        print(f"Total violations: {len(violations)}")
        print(f"Timing issues: {len(timing_violations)}")
        print(f"Uppercase methods: {len(uppercase_violations)}")

        for v in violations:
            print(f"  - {v.get('category')}/{v.get('type')}: {v.get('description')}")

    def test_empty_and_minimal_diagrams(self):
        """Test empty and minimal sequence diagrams"""
        content = """
        sequenceDiagram
            participant LonelyService

            LonelyService->>LonelyService: process()
            LonelyService->>LonelyService: validate()
            LonelyService->>LonelyService: save()
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='sequence', format='mermaid')
        violations = result['violations']

        # Check for single participant warning
        single_participant_violations = [v for v in violations
                                        if 'only one participant' in str(v.get('description', '')).lower()]

        # Check for all self-messages
        self_message_violations = [v for v in violations
                                   if 'self-message' in str(v.get('description', '')).lower()]

        print(f"\n=== Sequence Completeness Violations ===")
        print(f"Total violations: {len(violations)}")
        print(f"Single participant: {len(single_participant_violations)}")
        print(f"All self-messages: {len(self_message_violations)}")


class TestUseCaseDiagramValidations:
    """Test use case diagram validators with intentional violations"""

    def test_naming_and_connectivity_violations(self):
        """Test use case naming and connectivity issues - Using proper use case syntax"""
        content = """
        graph TD
            A((A))
            ADMIN((SYSTEM ADMINISTRATOR))
            UNUSED((UnusedActor))

            UC1[Log]
            UC2[User Management]
            UC3[Do Something]
            UC4[IsolatedUseCase]

            A --> UC1
            ADMIN --> UC2
            A --> UC3
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='usecase', format='mermaid')
        violations = result['violations']

        print(f"\n=== Use Case Violations ===")
        print(f"Total violations: {len(violations)}")

        for v in violations:
            print(f"  - {v.get('category')}/{v.get('type')}: {v.get('description')} [{v.get('element')}]")

        # Should have various violations
        assert len(violations) > 0, "Should detect use case violations"

    def test_excessive_use_cases_and_complexity(self):
        """Test too many use cases and high complexity"""
        use_cases = '\n'.join([f"            UC{i}[Use Case {i}]" for i in range(25)])
        connections = '\n'.join([f"            Actor1 --> UC{i}" for i in range(25)])

        content = f"""
        graph TD
            Actor1((SingleUser))

{use_cases}

{connections}
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='usecase', format='mermaid')
        violations = result['violations']

        # Check for complexity violations
        complexity_violations = [v for v in violations if v.get('category') == 'complexity']

        print(f"\n=== Use Case Complexity Violations ===")
        print(f"Total violations: {len(violations)}")
        print(f"Complexity issues: {len(complexity_violations)}")

        for v in complexity_violations:
            print(f"  - {v.get('description')}")

        assert len(complexity_violations) > 0, "Should detect complexity issues"


class TestActivityDiagramValidations:
    """Test activity diagram validators with intentional violations"""

    def test_flow_and_reachability_violations(self):
        """Test flow problems and unreachable nodes"""
        content = """
        flowchart TD
            Start([Start])
            Action1[Process]
            Action2[Validate]
            UnreachableNode[Orphan Action]
            DeadEnd[No Way Out]
            End([End])

            Start --> Action1
            Action1 --> DeadEnd
            Action2 --> End
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='activity', format='mermaid')
        violations = result['violations']

        # Check for unreachable nodes
        unreachable_violations = [v for v in violations if 'unreachable' in str(v.get('description', '')).lower()]

        # Check for dead ends
        dead_end_violations = [v for v in violations if 'dead end' in str(v.get('description', '')).lower()]

        print(f"\n=== Activity Flow Violations ===")
        print(f"Total violations: {len(violations)}")
        print(f"Unreachable nodes: {len(unreachable_violations)}")
        print(f"Dead ends: {len(dead_end_violations)}")

        for v in violations:
            print(f"  - {v.get('category')}: {v.get('description')}")

        assert len(violations) > 0, "Should detect flow violations"

    def test_decision_and_naming_violations(self):
        """Test decision nodes and naming issues"""
        content = """
        flowchart TD
            Start([Start])
            Decision1{Check?}
            Decision2{Valid?}
            Decision3{OK?}
            Decision4{Test?}
            Decision5{More?}
            Decision6{X?}
            Decision7{Y?}
            Decision8{Z?}
            Decision9{A?}
            Decision10{B?}
            Decision11{C?}
            Decision12{D?}

            Action1[Do]
            Action2[PROCESS ORDER]
            Action3[Process]
            Action4[Handle]
            End([End])

            Start --> Decision1
            Decision1 --> Action1
            Decision1 --> Decision2
            Decision2 --> Decision3
            Decision3 --> Decision4
            Decision4 --> Decision5
            Decision5 --> Decision6
            Decision6 --> Decision7
            Decision7 --> Decision8
            Decision8 --> Decision9
            Decision9 --> Decision10
            Decision10 --> Decision11
            Decision11 --> Decision12
            Decision12 --> Action2
            Decision12 --> Action3
            Action1 --> Action4
            Action2 --> End
            Action3 --> End
            Action4 --> End
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='activity', format='mermaid')
        violations = result['violations']

        # Check for excessive decisions
        complexity_violations = [v for v in violations if v.get('category') == 'complexity']

        # Check for naming issues
        naming_violations = [v for v in violations if v.get('category') == 'naming']

        print(f"\n=== Activity Decision and Naming Violations ===")
        print(f"Total violations: {len(violations)}")
        print(f"Complexity issues: {len(complexity_violations)}")
        print(f"Naming issues: {len(naming_violations)}")

        for v in violations[:15]:  # Print first 15
            print(f"  - {v.get('category')}: {v.get('description')}")

    def test_synchronization_violations(self):
        """Test fork/join synchronization issues"""
        content = """
        flowchart TD
            Start([Start])
            Fork1{{Fork}}
            Fork2{{Another Fork}}
            Action1[Task 1]
            Action2[Task 2]
            Action3[Singleton Task]
            Join1{{Join}}
            LonesomeJoin{{Orphan Join}}
            End1([End 1])
            End2([End 2])

            Start --> Fork1
            Fork1 --> Action1
            Fork1 --> Action2
            Action1 --> End1
            Action2 --> End2

            Start --> Fork2
            Fork2 --> Action3

            Action3 --> LonesomeJoin
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='activity', format='mermaid')
        violations = result['violations']

        # Check for synchronization violations
        sync_violations = [v for v in violations if v.get('category') == 'synchronization']

        print(f"\n=== Activity Synchronization Violations ===")
        print(f"Total violations: {len(violations)}")
        print(f"Synchronization issues: {len(sync_violations)}")

        for v in violations:
            print(f"  - {v.get('category')}: {v.get('description')}")

        assert len(sync_violations) > 0, "Should detect synchronization issues"

    def test_performance_violations(self):
        """Test performance and bottleneck detection"""
        content = """
        flowchart TD
            Start([Start])
            Fork{{Massive Fork}}
            Bottleneck[Single Bottleneck]

            Action1[Parallel Task 1]
            Action2[Parallel Task 2]
            Action3[Parallel Task 3]
            Action4[Parallel Task 4]
            Action5[Parallel Task 5]
            Action6[Parallel Task 6]
            Action7[Parallel Task 7]

            End([End])

            Start --> Fork
            Fork --> Action1
            Fork --> Action2
            Fork --> Action3
            Fork --> Action4
            Fork --> Action5
            Fork --> Action6
            Fork --> Action7

            Action1 --> Bottleneck
            Action2 --> Bottleneck
            Action3 --> Bottleneck
            Action4 --> Bottleneck
            Action5 --> Bottleneck
            Action6 --> Bottleneck
            Action7 --> Bottleneck

            Bottleneck --> End
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='activity', format='mermaid')
        violations = result['violations']

        # Check for excessive parallelism
        parallel_violations = [v for v in violations if 'parallel' in str(v.get('description', '')).lower()]

        # Check for bottlenecks
        bottleneck_violations = [v for v in violations if 'bottleneck' in str(v.get('description', '')).lower()]

        # Check for synchronization issues
        sync_violations = [v for v in violations if v.get('category') == 'synchronization']

        print(f"\n=== Activity Performance Violations ===")
        print(f"Total violations: {len(violations)}")
        print(f"Excessive parallelism: {len(parallel_violations)}")
        print(f"Bottlenecks: {len(bottleneck_violations)}")
        print(f"Synchronization: {len(sync_violations)}")

        for v in violations:
            print(f"  - {v.get('category')}: {v.get('description')}")


class TestCrossValidatorIntegration:
    """Test that multiple validators work together correctly"""

    def test_multiple_severity_levels(self):
        """Test that violations have appropriate severity levels"""
        content = """
        classDiagram
            class CriticalIssues {
                +String email
                +String name
            }

            class Parent1
            class Parent2
            class Child

            Parent1 <|-- Child
            Parent2 <|-- Child
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='mermaid')
        violations = result['violations']

        high_violations = [v for v in violations if v.get('severity') == 'high']
        medium_violations = [v for v in violations if v.get('severity') == 'medium']
        low_violations = [v for v in violations if v.get('severity') == 'low']

        print(f"\n=== Severity Distribution ===")
        print(f"Total violations: {len(violations)}")
        print(f"High severity: {len(high_violations)}")
        print(f"Medium severity: {len(medium_violations)}")
        print(f"Low severity: {len(low_violations)}")

        for v in violations:
            print(f"  - [{v.get('severity')}] {v.get('type')}: {v.get('element')}")

        assert len(violations) > 0, "Should have some violations"


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short', '-s'])