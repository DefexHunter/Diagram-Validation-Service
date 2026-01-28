import pytest
from app.parsers.mermaid.mermaid_class_diagram_parser import MermaidClassDiagramParser
from app.core.validation_engine import ValidationEngine


class TestMermaidClassDiagram:
    """Test Mermaid class diagram parsing and validation"""

    def test_simple_class(self):
        """Test basic class definition"""
        content = """
        classDiagram
            class Animal
            class Dog
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.classes) == 2
        assert any(c.name == 'Animal' for c in diagram.classes)
        assert any(c.name == 'Dog' for c in diagram.classes)

    def test_class_with_attributes(self):
        """Test class with attributes"""
        content = """
        classDiagram
            class BankAccount {
                +String owner
                -int balance
                #String accountNumber
            }
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.classes) == 1
        bank_account = diagram.classes[0]
        assert bank_account.name == 'BankAccount'
        assert len(bank_account.attributes) == 3

    def test_class_with_methods(self):
        """Test class with methods"""
        content = """
        classDiagram
            class BankAccount {
                +deposit(int amount) void
                +withdraw(int amount) bool
                +getBalance() int
            }
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        bank_account = diagram.classes[0]
        assert len(bank_account.methods) == 3

    def test_inheritance_relationship(self):
        """Test inheritance relationships"""
        content = """
        classDiagram
            Animal <|-- Dog
            Animal <|-- Cat
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.relationships) == 2
        assert all(r.type.value == 'inheritance' for r in diagram.relationships)

    def test_composition_relationship(self):
        """Test composition relationships"""
        content = """
        classDiagram
            Car *-- Engine
            Car *-- Wheel
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.relationships) == 2
        assert all(r.type.value == 'composition' for r in diagram.relationships)

    def test_validation_with_mermaid_format(self):
        """Test end-to-end validation with Mermaid format"""
        content = """
        classDiagram
            class a {
                +x() void
            }
            class B {
                +doSomething() void
            }
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='mermaid')

        violations = result['violations']

        # Should detect naming violation (lowercase class name 'a')
        naming_violations = [v for v in violations if 'naming' in v.get('type', '').lower()]
        assert len(naming_violations) > 0

    def test_complex_diagram(self):
        """Test complex diagram with multiple features"""
        content = """
        classDiagram
            Animal <|-- Duck
            Animal <|-- Fish
            Animal <|-- Zebra
            Animal : +int age
            Animal : +String gender
            Animal : +isMammal() bool
            Animal : +mate() void

            class Duck {
                +String beakColor
                +swim() void
                +quack() void
            }

            class Fish {
                -int sizeInFeet
                -canEat() bool
            }

            class Zebra {
                +bool is_wild
                +run() void
            }
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.classes) == 4
        assert len(diagram.relationships) == 3

        # Find Animal class
        animal = next(c for c in diagram.classes if c.name == 'Animal')
        assert len(animal.attributes) == 2
        assert len(animal.methods) == 2


class TestMermaidValidationEngine:
    """Test validation engine with Mermaid format"""

    def test_validators_work_with_mermaid(self):
        """Ensure all validators work correctly with Mermaid-parsed diagrams"""
        content = """
        classDiagram
            class GodClass {
                +attr1 String
                +attr2 int
                +attr3 bool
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
                +method13() void
                +method14() void
                +method15() void
                +method16() void
            }
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='mermaid')

        violations = result['violations']

        # Should detect god class anti-pattern
        god_class_violations = [v for v in violations if 'god_class' in v.get('type', '')]
        assert len(god_class_violations) > 0