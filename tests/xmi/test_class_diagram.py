# tests/xmi/test_class_diagram.py

import pytest
from app.parsers.xmi.class_diagram_parser import XMIClassDiagramParser
from app.core.validation_engine import ValidationEngine
from app.schemas.class_diagram_schema import Visibility, RelationshipType


class TestBasicXMIParsing:
    """Test basic XMI parsing capabilities"""

    def test_simple_class_parsing(self):
        """Test parsing simple class from XMI"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Class" xmi:id="class1" name="User">
                    <ownedAttribute xmi:id="attr1" name="name" visibility="private">
                        <type href="pathmap://UML_LIBRARIES/UMLPrimitiveTypes.library.uml#String"/>
                    </ownedAttribute>
                    <ownedOperation xmi:id="op1" name="login" visibility="public">
                        <ownedParameter xmi:id="param1" name="return" direction="return">
                            <type href="pathmap://UML_LIBRARIES/UMLPrimitiveTypes.library.uml#Boolean"/>
                        </ownedParameter>
                    </ownedOperation>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert diagram is not None
        assert len(diagram.classes) == 1

        user_class = diagram.classes[0]
        assert user_class.name == "User"
        assert len(user_class.attributes) == 1
        assert user_class.attributes[0].name == "name"
        assert user_class.attributes[0].visibility == Visibility.PRIVATE

        assert len(user_class.methods) == 1
        assert user_class.methods[0].name == "login"
        assert user_class.methods[0].visibility == Visibility.PUBLIC

    def test_multiple_classes(self):
        """Test parsing multiple classes"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Class" xmi:id="class1" name="Animal"/>
                <packagedElement xmi:type="uml:Class" xmi:id="class2" name="Dog"/>
                <packagedElement xmi:type="uml:Class" xmi:id="class3" name="Cat"/>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 3
        class_names = [c.name for c in diagram.classes]
        assert "Animal" in class_names
        assert "Dog" in class_names
        assert "Cat" in class_names

    def test_class_with_multiple_attributes(self):
        """Test parsing class with multiple attributes"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Class" xmi:id="class1" name="BankAccount">
                    <ownedAttribute xmi:id="attr1" name="owner" visibility="public"/>
                    <ownedAttribute xmi:id="attr2" name="balance" visibility="private"/>
                    <ownedAttribute xmi:id="attr3" name="accountNumber" visibility="protected"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        bank_account = diagram.classes[0]
        assert bank_account.name == "BankAccount"
        assert len(bank_account.attributes) == 3

        # Check visibility
        assert bank_account.attributes[0].visibility == Visibility.PUBLIC
        assert bank_account.attributes[1].visibility == Visibility.PRIVATE
        assert bank_account.attributes[2].visibility == Visibility.PROTECTED

    def test_class_with_methods(self):
        """Test parsing class with methods"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Class" xmi:id="class1" name="BankAccount">
                    <ownedOperation xmi:id="op1" name="deposit" visibility="public">
                        <ownedParameter xmi:id="param1" name="amount" direction="in"/>
                        <ownedParameter xmi:id="return1" name="return" direction="return"/>
                    </ownedOperation>
                    <ownedOperation xmi:id="op2" name="withdraw" visibility="public">
                        <ownedParameter xmi:id="param2" name="amount" direction="in"/>
                    </ownedOperation>
                    <ownedOperation xmi:id="op3" name="getBalance" visibility="public"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        bank_account = diagram.classes[0]
        assert len(bank_account.methods) == 3
        method_names = [m.name for m in bank_account.methods]
        assert "deposit" in method_names
        assert "withdraw" in method_names
        assert "getBalance" in method_names





class TestXMIRelationships:
    """Test relationship parsing from XMI"""

    def test_inheritance_relationship(self):
        """Test parsing inheritance from XMI"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Class" xmi:id="class1" name="Animal"/>
                <packagedElement xmi:type="uml:Class" xmi:id="class2" name="Dog">
                    <generalization xmi:id="gen1" general="class1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 2
        assert len(diagram.relationships) == 1

        rel = diagram.relationships[0]
        assert rel.source == "Dog"
        assert rel.target == "Animal"
        assert rel.type == RelationshipType.INHERITANCE

    def test_multiple_inheritance(self):
        """Test multiple inheritance relationships"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Class" xmi:id="animal" name="Animal"/>
                <packagedElement xmi:type="uml:Class" xmi:id="dog" name="Dog">
                    <generalization xmi:id="gen1" general="animal"/>
                </packagedElement>
                <packagedElement xmi:type="uml:Class" xmi:id="cat" name="Cat">
                    <generalization xmi:id="gen2" general="animal"/>
                </packagedElement>
                <packagedElement xmi:type="uml:Class" xmi:id="fish" name="Fish">
                    <generalization xmi:id="gen3" general="animal"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 4
        assert len(diagram.relationships) == 3

        inheritance_rels = [r for r in diagram.relationships if r.type == RelationshipType.INHERITANCE]
        assert len(inheritance_rels) == 3
        assert all(r.target == "Animal" for r in inheritance_rels)

    def test_interface_parsing(self):
        """Test parsing interface from XMI"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Interface" xmi:id="interface1" name="Drawable">
                    <ownedOperation xmi:id="op1" name="draw" visibility="public" isAbstract="true"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 1

        interface = diagram.classes[0]
        assert interface.name == "Drawable"
        assert interface.is_interface == True
        assert len(interface.methods) == 1
        assert interface.methods[0].is_abstract == True

    def test_abstract_class(self):
        """Test parsing abstract class"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Class" xmi:id="class1" name="Shape" isAbstract="true">
                    <ownedOperation xmi:id="op1" name="draw" visibility="public" isAbstract="true"/>
                    <ownedOperation xmi:id="op2" name="getArea" visibility="public" isAbstract="true"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        shape_class = diagram.classes[0]
        assert shape_class.name == "Shape"
        assert shape_class.is_abstract == True
        assert all(m.is_abstract for m in shape_class.methods)


class TestComplexXMIDiagrams:
    """Test complex real-world XMI diagrams"""

    def test_ecommerce_order_system(self):
        """Test e-commerce order management system"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="EcommerceSystem">
                <!-- Controllers -->
                <packagedElement xmi:type="uml:Class" xmi:id="orderController" name="OrderController">
                    <ownedAttribute xmi:id="attr1" name="orderService" visibility="private"/>
                    <ownedAttribute xmi:id="attr2" name="paymentService" visibility="private"/>
                    <ownedOperation xmi:id="op1" name="createOrder" visibility="public"/>
                    <ownedOperation xmi:id="op2" name="getOrderStatus" visibility="public"/>
                    <ownedOperation xmi:id="op3" name="cancelOrder" visibility="public"/>
                </packagedElement>

                <!-- Services -->
                <packagedElement xmi:type="uml:Class" xmi:id="orderService" name="OrderService">
                    <ownedAttribute xmi:id="attr3" name="orderRepository" visibility="private"/>
                    <ownedAttribute xmi:id="attr4" name="inventoryService" visibility="private"/>
                    <ownedOperation xmi:id="op4" name="processOrder" visibility="public"/>
                    <ownedOperation xmi:id="op5" name="validateOrder" visibility="public"/>
                    <ownedOperation xmi:id="op6" name="calculateTotal" visibility="public"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="paymentService" name="PaymentService">
                    <ownedAttribute xmi:id="attr5" name="paymentGateway" visibility="private"/>
                    <ownedOperation xmi:id="op7" name="processPayment" visibility="public"/>
                    <ownedOperation xmi:id="op8" name="refundPayment" visibility="public"/>
                </packagedElement>

                <!-- Domain -->
                <packagedElement xmi:type="uml:Class" xmi:id="order" name="Order">
                    <ownedAttribute xmi:id="attr6" name="orderId" visibility="private"/>
                    <ownedAttribute xmi:id="attr7" name="customer" visibility="private"/>
                    <ownedAttribute xmi:id="attr8" name="items" visibility="private"/>
                    <ownedAttribute xmi:id="attr9" name="totalAmount" visibility="private"/>
                    <ownedOperation xmi:id="op9" name="addItem" visibility="public"/>
                    <ownedOperation xmi:id="op10" name="removeItem" visibility="public"/>
                    <ownedOperation xmi:id="op11" name="calculateTotal" visibility="public"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="customer" name="Customer">
                    <ownedAttribute xmi:id="attr10" name="customerId" visibility="private"/>
                    <ownedAttribute xmi:id="attr11" name="email" visibility="private"/>
                    <ownedAttribute xmi:id="attr12" name="name" visibility="private"/>
                    <ownedOperation xmi:id="op12" name="addAddress" visibility="public"/>
                </packagedElement>

                <!-- Repository -->
                <packagedElement xmi:type="uml:Class" xmi:id="orderRepo" name="OrderRepository">
                    <ownedOperation xmi:id="op13" name="save" visibility="public"/>
                    <ownedOperation xmi:id="op14" name="findById" visibility="public"/>
                    <ownedOperation xmi:id="op15" name="update" visibility="public"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 6
        class_names = [c.name for c in diagram.classes]
        assert "OrderController" in class_names
        assert "OrderService" in class_names
        assert "Order" in class_names

    def test_banking_system_with_inheritance(self):
        """Test banking system with account hierarchy"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="BankingSystem">
                <!-- Base class -->
                <packagedElement xmi:type="uml:Class" xmi:id="account" name="Account" isAbstract="true">
                    <ownedAttribute xmi:id="attr1" name="accountNumber" visibility="protected"/>
                    <ownedAttribute xmi:id="attr2" name="balance" visibility="protected"/>
                    <ownedAttribute xmi:id="attr3" name="owner" visibility="protected"/>
                    <ownedOperation xmi:id="op1" name="deposit" visibility="public"/>
                    <ownedOperation xmi:id="op2" name="withdraw" visibility="public" isAbstract="true"/>
                    <ownedOperation xmi:id="op3" name="getBalance" visibility="public"/>
                </packagedElement>

                <!-- Derived classes -->
                <packagedElement xmi:type="uml:Class" xmi:id="savings" name="SavingsAccount">
                    <ownedAttribute xmi:id="attr4" name="interestRate" visibility="private"/>
                    <ownedOperation xmi:id="op4" name="withdraw" visibility="public"/>
                    <ownedOperation xmi:id="op5" name="calculateInterest" visibility="public"/>
                    <generalization xmi:id="gen1" general="account"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="checking" name="CheckingAccount">
                    <ownedAttribute xmi:id="attr5" name="overdraftLimit" visibility="private"/>
                    <ownedOperation xmi:id="op6" name="withdraw" visibility="public"/>
                    <ownedOperation xmi:id="op7" name="writeCheck" visibility="public"/>
                    <generalization xmi:id="gen2" general="account"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="business" name="BusinessAccount">
                    <ownedAttribute xmi:id="attr6" name="transactionFee" visibility="private"/>
                    <ownedOperation xmi:id="op8" name="withdraw" visibility="public"/>
                    <ownedOperation xmi:id="op9" name="generateStatement" visibility="public"/>
                    <generalization xmi:id="gen3" general="account"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 4
        assert len(diagram.relationships) == 3

        # Check abstract base class
        account = next(c for c in diagram.classes if c.name == "Account")
        assert account.is_abstract == True

        # Check inheritance
        inheritance_rels = [r for r in diagram.relationships if r.type == RelationshipType.INHERITANCE]
        assert len(inheritance_rels) == 3
        assert all(r.target == "Account" for r in inheritance_rels)

    def test_deeply_nested_inheritance(self):
        """Test deep inheritance hierarchies (5 levels)"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="DeepHierarchy">
                <packagedElement xmi:type="uml:Class" xmi:id="level1" name="Level1"/>
                <packagedElement xmi:type="uml:Class" xmi:id="level2" name="Level2">
                    <generalization xmi:id="gen1" general="level1"/>
                </packagedElement>
                <packagedElement xmi:type="uml:Class" xmi:id="level3" name="Level3">
                    <generalization xmi:id="gen2" general="level2"/>
                </packagedElement>
                <packagedElement xmi:type="uml:Class" xmi:id="level4" name="Level4">
                    <generalization xmi:id="gen3" general="level3"/>
                </packagedElement>
                <packagedElement xmi:type="uml:Class" xmi:id="level5" name="Level5">
                    <generalization xmi:id="gen4" general="level4"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 5
        inheritances = [r for r in diagram.relationships if r.type == RelationshipType.INHERITANCE]
        assert len(inheritances) == 4


class TestProductionValidation:
    """Test validation works correctly on production-like XMI diagrams"""

    def test_validation_with_xmi(self):
        """Test full validation pipeline with XMI input"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Class" xmi:id="class1" name="GodClass">
                    <ownedAttribute xmi:id="attr1" name="field1" visibility="public"/>
                    <ownedAttribute xmi:id="attr2" name="field2" visibility="public"/>
                    <ownedAttribute xmi:id="attr3" name="field3" visibility="public"/>
                    <ownedAttribute xmi:id="attr4" name="field4" visibility="public"/>
                    <ownedAttribute xmi:id="attr5" name="field5" visibility="public"/>
                    <ownedAttribute xmi:id="attr6" name="field6" visibility="public"/>
                    <ownedAttribute xmi:id="attr7" name="field7" visibility="public"/>
                    <ownedAttribute xmi:id="attr8" name="field8" visibility="public"/>
                    <ownedOperation xmi:id="op1" name="method1" visibility="public"/>
                    <ownedOperation xmi:id="op2" name="method2" visibility="public"/>
                    <ownedOperation xmi:id="op3" name="method3" visibility="public"/>
                    <ownedOperation xmi:id="op4" name="method4" visibility="public"/>
                    <ownedOperation xmi:id="op5" name="method5" visibility="public"/>
                    <ownedOperation xmi:id="op6" name="method6" visibility="public"/>
                    <ownedOperation xmi:id="op7" name="method7" visibility="public"/>
                    <ownedOperation xmi:id="op8" name="method8" visibility="public"/>
                    <ownedOperation xmi:id="op9" name="method9" visibility="public"/>
                    <ownedOperation xmi:id="op10" name="method10" visibility="public"/>
                    <ownedOperation xmi:id="op11" name="method11" visibility="public"/>
                    <ownedOperation xmi:id="op12" name="method12" visibility="public"/>
                    <ownedOperation xmi:id="op13" name="method13" visibility="public"/>
                    <ownedOperation xmi:id="op14" name="method14" visibility="public"/>
                    <ownedOperation xmi:id="op15" name="method15" visibility="public"/>
                    <ownedOperation xmi:id="op16" name="method16" visibility="public"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='class', format='xmi')

        assert 'violations' in result
        violations = result['violations']

        # Should detect violations (God Class has 8 fields + 16 methods = 24 members)
        # Threshold is 15 methods
        assert len(violations) > 0, f"Expected violations but got {len(violations)}"

    def test_detect_circular_dependencies(self):
        """Test detection of circular dependencies"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="CircularDeps">
                <packagedElement xmi:type="uml:Class" xmi:id="serviceA" name="ServiceA">
                    <ownedAttribute xmi:id="attr1" name="serviceB" visibility="private" type="serviceB"/>
                    <ownedOperation xmi:id="op1" name="doSomething" visibility="public"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="serviceB" name="ServiceB">
                    <ownedAttribute xmi:id="attr2" name="serviceC" visibility="private" type="serviceC"/>
                    <ownedOperation xmi:id="op2" name="doSomething" visibility="public"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="serviceC" name="ServiceC">
                    <ownedAttribute xmi:id="attr3" name="serviceA" visibility="private" type="serviceA"/>
                    <ownedOperation xmi:id="op3" name="doSomething" visibility="public"/>
                </packagedElement>

                <!-- Associations representing circular dependency -->
                <packagedElement xmi:type="uml:Association" xmi:id="assoc1">
                    <memberEnd xmi:id="end1" type="serviceB"/>
                    <memberEnd xmi:id="end2" type="serviceA"/>
                </packagedElement>
                <packagedElement xmi:type="uml:Association" xmi:id="assoc2">
                    <memberEnd xmi:id="end3" type="serviceC"/>
                    <memberEnd xmi:id="end4" type="serviceB"/>
                </packagedElement>
                <packagedElement xmi:type="uml:Association" xmi:id="assoc3">
                    <memberEnd xmi:id="end5" type="serviceA"/>
                    <memberEnd xmi:id="end6" type="serviceC"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='class', format='xmi')

        violations = result['violations']
        circular_violations = [v for v in violations if 'circular' in v.get('type', '').lower() or
                               'cycle' in v.get('type', '').lower()]
        assert len(circular_violations) > 0

    def test_proper_layered_architecture(self):
        """Test well-designed layered architecture passes validation"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="LayeredArch">
                <!-- Controller Layer -->
                <packagedElement xmi:type="uml:Class" xmi:id="controller" name="UserController">
                    <ownedAttribute xmi:id="attr1" name="userService" visibility="private"/>
                    <ownedOperation xmi:id="op1" name="createUser" visibility="public"/>
                    <ownedOperation xmi:id="op2" name="getUser" visibility="public"/>
                </packagedElement>

                <!-- Service Layer -->
                <packagedElement xmi:type="uml:Class" xmi:id="service" name="UserService">
                    <ownedAttribute xmi:id="attr2" name="userRepository" visibility="private"/>
                    <ownedOperation xmi:id="op3" name="createUser" visibility="public"/>
                    <ownedOperation xmi:id="op4" name="findById" visibility="public"/>
                </packagedElement>

                <!-- Repository Layer -->
                <packagedElement xmi:type="uml:Class" xmi:id="repository" name="UserRepository">
                    <ownedOperation xmi:id="op5" name="save" visibility="public"/>
                    <ownedOperation xmi:id="op6" name="findById" visibility="public"/>
                </packagedElement>

                <!-- Domain -->
                <packagedElement xmi:type="uml:Class" xmi:id="user" name="User">
                    <ownedAttribute xmi:id="attr3" name="id" visibility="private"/>
                    <ownedAttribute xmi:id="attr4" name="name" visibility="private"/>
                    <ownedAttribute xmi:id="attr5" name="email" visibility="private"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='class', format='xmi')

        # Well-designed architecture should have fewer violations
        violations = result['violations']
        critical_violations = [v for v in violations if v.get('severity') == 'critical']
        assert len(critical_violations) == 0

    def test_naming_convention_violations(self):
        """Test validation detects naming violations"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Class" xmi:id="class1" name="myClass">
                    <ownedAttribute xmi:id="attr1" name="MyAttribute" visibility="public"/>
                    <ownedOperation xmi:id="op1" name="DO_SOMETHING" visibility="public"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='class', format='xmi')

        violations = result['violations']

        # Should detect naming convention violations
        naming_violations = [v for v in violations if 'naming' in v.get('type', '').lower()]
        assert len(naming_violations) > 0


class TestEdgeCases:
    """Test edge cases and special scenarios"""

    def test_class_with_many_members(self):
        """Test class with many attributes and methods"""
        attributes = '\n'.join([
            f'<ownedAttribute xmi:id="attr{i}" name="field{i}" visibility="public"/>'
            for i in range(1, 14)
        ])
        methods = '\n'.join([
            f'<ownedOperation xmi:id="op{i}" name="method{i}" visibility="public"/>'
            for i in range(1, 17)
        ])

        xmi_content = f"""<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TestModel">
                <packagedElement xmi:type="uml:Class" xmi:id="class1" name="DataClass">
                    {attributes}
                    {methods}
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        data_class = diagram.classes[0]
        assert len(data_class.attributes) >= 10
        assert len(data_class.methods) >= 15

    def test_mixed_relationship_types(self):
        """Test all relationship types in one diagram"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="MixedRelationships">
                <packagedElement xmi:type="uml:Class" xmi:id="a" name="A"/>
                <packagedElement xmi:type="uml:Class" xmi:id="b" name="B">
                    <generalization xmi:id="gen1" general="a"/>
                </packagedElement>
                <packagedElement xmi:type="uml:Class" xmi:id="c" name="C"/>
                <packagedElement xmi:type="uml:Class" xmi:id="d" name="D"/>

                <!-- Composition -->
                <packagedElement xmi:type="uml:Association" xmi:id="assoc1">
                    <memberEnd xmi:id="end1" type="c" aggregation="composite"/>
                    <memberEnd xmi:id="end2" type="d"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        rel_types = [r.type for r in diagram.relationships]
        assert RelationshipType.INHERITANCE in rel_types
        assert RelationshipType.COMPOSITION in rel_types

    def test_empty_model(self):
        """Test parsing empty model"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="EmptyModel"/>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 0
        assert len(diagram.relationships) == 0


class TestMicroservicesArchitecture:
    """Test microservices architecture patterns"""

    def test_complete_microservice_ecosystem(self):
        """Test full microservices architecture with API Gateway, services, and databases"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="MicroservicesEcosystem">
                <!-- API Gateway -->
                <packagedElement xmi:type="uml:Class" xmi:id="gateway" name="APIGateway">
                    <ownedAttribute xmi:id="g1" name="routingConfig" visibility="private"/>
                    <ownedAttribute xmi:id="g2" name="authService" visibility="private"/>
                    <ownedAttribute xmi:id="g3" name="rateLimiter" visibility="private"/>
                    <ownedOperation xmi:id="g4" name="routeRequest" visibility="public"/>
                    <ownedOperation xmi:id="g5" name="authenticate" visibility="public"/>
                    <ownedOperation xmi:id="g6" name="applyRateLimit" visibility="public"/>
                </packagedElement>

                <!-- User Service -->
                <packagedElement xmi:type="uml:Class" xmi:id="userSvc" name="UserService">
                    <ownedAttribute xmi:id="u1" name="userRepository" visibility="private"/>
                    <ownedAttribute xmi:id="u2" name="eventPublisher" visibility="private"/>
                    <ownedAttribute xmi:id="u3" name="cacheManager" visibility="private"/>
                    <ownedOperation xmi:id="u4" name="registerUser" visibility="public"/>
                    <ownedOperation xmi:id="u5" name="updateProfile" visibility="public"/>
                    <ownedOperation xmi:id="u6" name="deleteUser" visibility="public"/>
                    <ownedOperation xmi:id="u7" name="getUserById" visibility="public"/>
                    <ownedOperation xmi:id="u8" name="publishUserEvent" visibility="private"/>
                </packagedElement>

                <!-- Order Service -->
                <packagedElement xmi:type="uml:Class" xmi:id="orderSvc" name="OrderService">
                    <ownedAttribute xmi:id="o1" name="orderRepository" visibility="private"/>
                    <ownedAttribute xmi:id="o2" name="inventoryClient" visibility="private"/>
                    <ownedAttribute xmi:id="o3" name="paymentClient" visibility="private"/>
                    <ownedAttribute xmi:id="o4" name="eventPublisher" visibility="private"/>
                    <ownedOperation xmi:id="o5" name="createOrder" visibility="public"/>
                    <ownedOperation xmi:id="o6" name="cancelOrder" visibility="public"/>
                    <ownedOperation xmi:id="o7" name="getOrderStatus" visibility="public"/>
                    <ownedOperation xmi:id="o8" name="processPayment" visibility="private"/>
                    <ownedOperation xmi:id="o9" name="reserveInventory" visibility="private"/>
                    <ownedOperation xmi:id="o10" name="handleSagaCompensation" visibility="private"/>
                </packagedElement>

                <!-- Payment Service -->
                <packagedElement xmi:type="uml:Class" xmi:id="paymentSvc" name="PaymentService">
                    <ownedAttribute xmi:id="p1" name="paymentRepository" visibility="private"/>
                    <ownedAttribute xmi:id="p2" name="stripeGateway" visibility="private"/>
                    <ownedAttribute xmi:id="p3" name="paypalGateway" visibility="private"/>
                    <ownedOperation xmi:id="p4" name="processPayment" visibility="public"/>
                    <ownedOperation xmi:id="p5" name="refundPayment" visibility="public"/>
                    <ownedOperation xmi:id="p6" name="verifyPaymentMethod" visibility="public"/>
                    <ownedOperation xmi:id="p7" name="handleWebhook" visibility="public"/>
                </packagedElement>

                <!-- Inventory Service -->
                <packagedElement xmi:type="uml:Class" xmi:id="inventorySvc" name="InventoryService">
                    <ownedAttribute xmi:id="i1" name="inventoryRepository" visibility="private"/>
                    <ownedAttribute xmi:id="i2" name="warehouseSystem" visibility="private"/>
                    <ownedOperation xmi:id="i3" name="checkStock" visibility="public"/>
                    <ownedOperation xmi:id="i4" name="reserveStock" visibility="public"/>
                    <ownedOperation xmi:id="i5" name="releaseReservation" visibility="public"/>
                    <ownedOperation xmi:id="i6" name="updateStock" visibility="public"/>
                </packagedElement>

                <!-- Event Bus -->
                <packagedElement xmi:type="uml:Class" xmi:id="eventBus" name="EventBus">
                    <ownedOperation xmi:id="e1" name="publish" visibility="public"/>
                    <ownedOperation xmi:id="e2" name="subscribe" visibility="public"/>
                    <ownedOperation xmi:id="e3" name="unsubscribe" visibility="public"/>
                </packagedElement>

                <!-- Service Discovery -->
                <packagedElement xmi:type="uml:Class" xmi:id="discovery" name="ServiceDiscovery">
                    <ownedOperation xmi:id="d1" name="registerService" visibility="public"/>
                    <ownedOperation xmi:id="d2" name="discoverService" visibility="public"/>
                    <ownedOperation xmi:id="d3" name="healthCheck" visibility="public"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 7

        # Validate microservices have proper methods
        order_service = next(c for c in diagram.classes if c.name == "OrderService")
        assert len(order_service.methods) >= 6
        assert any(m.name == "handleSagaCompensation" for m in order_service.methods)


class TestDesignPatterns:
    """Test implementation of design patterns"""

    def test_observer_pattern(self):
        """Test Observer pattern implementation"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="ObserverPattern">
                <!-- Subject Interface -->
                <packagedElement xmi:type="uml:Interface" xmi:id="subject" name="Subject">
                    <ownedOperation xmi:id="s1" name="attach" visibility="public" isAbstract="true"/>
                    <ownedOperation xmi:id="s2" name="detach" visibility="public" isAbstract="true"/>
                    <ownedOperation xmi:id="s3" name="notifyObservers" visibility="public" isAbstract="true"/>
                </packagedElement>

                <!-- Observer Interface -->
                <packagedElement xmi:type="uml:Interface" xmi:id="observer" name="Observer">
                    <ownedOperation xmi:id="o1" name="update" visibility="public" isAbstract="true"/>
                </packagedElement>

                <!-- Concrete Subject -->
                <packagedElement xmi:type="uml:Class" xmi:id="weatherStation" name="WeatherStation">
                    <ownedAttribute xmi:id="w1" name="temperature" visibility="private"/>
                    <ownedAttribute xmi:id="w2" name="humidity" visibility="private"/>
                    <ownedAttribute xmi:id="w3" name="observers" visibility="private"/>
                    <ownedOperation xmi:id="w4" name="attach" visibility="public"/>
                    <ownedOperation xmi:id="w5" name="detach" visibility="public"/>
                    <ownedOperation xmi:id="w6" name="notifyObservers" visibility="public"/>
                    <ownedOperation xmi:id="w7" name="setMeasurements" visibility="public"/>
                </packagedElement>

                <!-- Concrete Observers -->
                <packagedElement xmi:type="uml:Class" xmi:id="phoneDisplay" name="PhoneDisplay">
                    <ownedOperation xmi:id="p1" name="update" visibility="public"/>
                    <ownedOperation xmi:id="p2" name="display" visibility="public"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="webDisplay" name="WebDisplay">
                    <ownedOperation xmi:id="wd1" name="update" visibility="public"/>
                    <ownedOperation xmi:id="wd2" name="display" visibility="public"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 5
        interfaces = [c for c in diagram.classes if c.is_interface]
        assert len(interfaces) == 2

    def test_factory_pattern(self):
        """Test Factory pattern with multiple product types"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="FactoryPattern">
                <!-- Product Interface -->
                <packagedElement xmi:type="uml:Interface" xmi:id="vehicle" name="Vehicle">
                    <ownedOperation xmi:id="v1" name="start" visibility="public" isAbstract="true"/>
                    <ownedOperation xmi:id="v2" name="stop" visibility="public" isAbstract="true"/>
                    <ownedOperation xmi:id="v3" name="getType" visibility="public" isAbstract="true"/>
                </packagedElement>

                <!-- Concrete Products -->
                <packagedElement xmi:type="uml:Class" xmi:id="car" name="Car">
                    <ownedAttribute xmi:id="c1" name="engineType" visibility="private"/>
                    <ownedOperation xmi:id="c2" name="start" visibility="public"/>
                    <ownedOperation xmi:id="c3" name="stop" visibility="public"/>
                    <ownedOperation xmi:id="c4" name="getType" visibility="public"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="motorcycle" name="Motorcycle">
                    <ownedAttribute xmi:id="m1" name="engineType" visibility="private"/>
                    <ownedOperation xmi:id="m2" name="start" visibility="public"/>
                    <ownedOperation xmi:id="m3" name="stop" visibility="public"/>
                    <ownedOperation xmi:id="m4" name="getType" visibility="public"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="truck" name="Truck">
                    <ownedAttribute xmi:id="t1" name="engineType" visibility="private"/>
                    <ownedAttribute xmi:id="t2" name="cargoCapacity" visibility="private"/>
                    <ownedOperation xmi:id="t3" name="start" visibility="public"/>
                    <ownedOperation xmi:id="t4" name="stop" visibility="public"/>
                    <ownedOperation xmi:id="t5" name="getType" visibility="public"/>
                </packagedElement>

                <!-- Factory -->
                <packagedElement xmi:type="uml:Class" xmi:id="factory" name="VehicleFactory">
                    <ownedOperation xmi:id="f1" name="createVehicle" visibility="public"/>
                    <ownedOperation xmi:id="f2" name="registerVehicleType" visibility="private"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 5
        factory = next(c for c in diagram.classes if c.name == "VehicleFactory")
        assert len(factory.methods) == 2


class TestEnterpriseIntegrationPatterns:
    """Test enterprise integration patterns"""

    def test_message_driven_architecture(self):
        """Test message queue and event-driven architecture"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="MessageDrivenArch">
                <!-- Message Broker -->
                <packagedElement xmi:type="uml:Class" xmi:id="broker" name="MessageBroker">
                    <ownedAttribute xmi:id="b1" name="queues" visibility="private"/>
                    <ownedAttribute xmi:id="b2" name="exchanges" visibility="private"/>
                    <ownedAttribute xmi:id="b3" name="bindings" visibility="private"/>
                    <ownedOperation xmi:id="b4" name="publish" visibility="public"/>
                    <ownedOperation xmi:id="b5" name="subscribe" visibility="public"/>
                    <ownedOperation xmi:id="b6" name="acknowledge" visibility="public"/>
                    <ownedOperation xmi:id="b7" name="createQueue" visibility="public"/>
                    <ownedOperation xmi:id="b8" name="createExchange" visibility="public"/>
                </packagedElement>

                <!-- Message Producer -->
                <packagedElement xmi:type="uml:Class" xmi:id="producer" name="OrderEventProducer">
                    <ownedAttribute xmi:id="p1" name="broker" visibility="private"/>
                    <ownedAttribute xmi:id="p2" name="serializer" visibility="private"/>
                    <ownedOperation xmi:id="p3" name="publishOrderCreated" visibility="public"/>
                    <ownedOperation xmi:id="p4" name="publishOrderCancelled" visibility="public"/>
                    <ownedOperation xmi:id="p5" name="publishOrderShipped" visibility="public"/>
                </packagedElement>

                <!-- Message Consumer -->
                <packagedElement xmi:type="uml:Class" xmi:id="consumer" name="InventoryEventConsumer">
                    <ownedAttribute xmi:id="c1" name="broker" visibility="private"/>
                    <ownedAttribute xmi:id="c2" name="deserializer" visibility="private"/>
                    <ownedAttribute xmi:id="c3" name="retryPolicy" visibility="private"/>
                    <ownedOperation xmi:id="c4" name="onOrderCreated" visibility="public"/>
                    <ownedOperation xmi:id="c5" name="onOrderCancelled" visibility="public"/>
                    <ownedOperation xmi:id="c6" name="handleDeadLetter" visibility="private"/>
                    <ownedOperation xmi:id="c7" name="retry" visibility="private"/>
                </packagedElement>

                <!-- Message -->
                <packagedElement xmi:type="uml:Class" xmi:id="message" name="Message">
                    <ownedAttribute xmi:id="m1" name="id" visibility="private"/>
                    <ownedAttribute xmi:id="m2" name="timestamp" visibility="private"/>
                    <ownedAttribute xmi:id="m3" name="payload" visibility="private"/>
                    <ownedAttribute xmi:id="m4" name="headers" visibility="private"/>
                    <ownedAttribute xmi:id="m5" name="correlationId" visibility="private"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 4
        broker = next(c for c in diagram.classes if c.name == "MessageBroker")
        assert len(broker.methods) >= 5

    def test_saga_pattern_choreography(self):
        """Test Saga pattern for distributed transactions"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="SagaPattern">
                <!-- Saga Orchestrator -->
                <packagedElement xmi:type="uml:Class" xmi:id="orchestrator" name="OrderSagaOrchestrator">
                    <ownedAttribute xmi:id="o1" name="sagaState" visibility="private"/>
                    <ownedAttribute xmi:id="o2" name="compensationStack" visibility="private"/>
                    <ownedOperation xmi:id="o3" name="startSaga" visibility="public"/>
                    <ownedOperation xmi:id="o4" name="executeStep" visibility="private"/>
                    <ownedOperation xmi:id="o5" name="compensate" visibility="private"/>
                    <ownedOperation xmi:id="o6" name="onSuccess" visibility="private"/>
                    <ownedOperation xmi:id="o7" name="onFailure" visibility="private"/>
                </packagedElement>

                <!-- Saga Participants -->
                <packagedElement xmi:type="uml:Class" xmi:id="payment" name="PaymentSagaParticipant">
                    <ownedOperation xmi:id="p1" name="reservePayment" visibility="public"/>
                    <ownedOperation xmi:id="p2" name="confirmPayment" visibility="public"/>
                    <ownedOperation xmi:id="p3" name="cancelPayment" visibility="public"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="inventory" name="InventorySagaParticipant">
                    <ownedOperation xmi:id="i1" name="reserveInventory" visibility="public"/>
                    <ownedOperation xmi:id="i2" name="confirmReservation" visibility="public"/>
                    <ownedOperation xmi:id="i3" name="releaseReservation" visibility="public"/>
                </packagedElement>

                <packagedElement xmi:type="uml:Class" xmi:id="shipping" name="ShippingSagaParticipant">
                    <ownedOperation xmi:id="s1" name="scheduleShipment" visibility="public"/>
                    <ownedOperation xmi:id="s2" name="confirmShipment" visibility="public"/>
                    <ownedOperation xmi:id="s3" name="cancelShipment" visibility="public"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 4
        orchestrator = next(c for c in diagram.classes if c.name == "OrderSagaOrchestrator")
        assert any(m.name == "compensate" for m in orchestrator.methods)


class TestSecurityArchitecture:
    """Test security and authentication patterns"""

    def test_oauth2_authentication_flow(self):
        """Test OAuth2 authentication architecture"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="OAuth2System">
                <!-- Authorization Server -->
                <packagedElement xmi:type="uml:Class" xmi:id="authServer" name="AuthorizationServer">
                    <ownedAttribute xmi:id="as1" name="clientRegistry" visibility="private"/>
                    <ownedAttribute xmi:id="as2" name="tokenStore" visibility="private"/>
                    <ownedAttribute xmi:id="as3" name="userStore" visibility="private"/>
                    <ownedOperation xmi:id="as4" name="authorize" visibility="public"/>
                    <ownedOperation xmi:id="as5" name="issueToken" visibility="public"/>
                    <ownedOperation xmi:id="as6" name="refreshToken" visibility="public"/>
                    <ownedOperation xmi:id="as7" name="revokeToken" visibility="public"/>
                    <ownedOperation xmi:id="as8" name="validateClient" visibility="private"/>
                    <ownedOperation xmi:id="as9" name="validateScope" visibility="private"/>
                </packagedElement>

                <!-- Resource Server -->
                <packagedElement xmi:type="uml:Class" xmi:id="resourceServer" name="ResourceServer">
                    <ownedAttribute xmi:id="rs1" name="tokenValidator" visibility="private"/>
                    <ownedAttribute xmi:id="rs2" name="scopeValidator" visibility="private"/>
                    <ownedOperation xmi:id="rs3" name="validateAccessToken" visibility="public"/>
                    <ownedOperation xmi:id="rs4" name="checkPermissions" visibility="public"/>
                    <ownedOperation xmi:id="rs5" name="serveResource" visibility="public"/>
                </packagedElement>

                <!-- OAuth2 Client -->
                <packagedElement xmi:type="uml:Class" xmi:id="client" name="OAuth2Client">
                    <ownedAttribute xmi:id="c1" name="clientId" visibility="private"/>
                    <ownedAttribute xmi:id="c2" name="clientSecret" visibility="private"/>
                    <ownedAttribute xmi:id="c3" name="redirectUri" visibility="private"/>
                    <ownedAttribute xmi:id="c4" name="scopes" visibility="private"/>
                    <ownedOperation xmi:id="c5" name="requestAuthorization" visibility="public"/>
                    <ownedOperation xmi:id="c6" name="exchangeCodeForToken" visibility="public"/>
                    <ownedOperation xmi:id="c7" name="refreshAccessToken" visibility="public"/>
                </packagedElement>

                <!-- Token -->
                <packagedElement xmi:type="uml:Class" xmi:id="token" name="AccessToken">
                    <ownedAttribute xmi:id="t1" name="tokenValue" visibility="private"/>
                    <ownedAttribute xmi:id="t2" name="expiresAt" visibility="private"/>
                    <ownedAttribute xmi:id="t3" name="scopes" visibility="private"/>
                    <ownedAttribute xmi:id="t4" name="userId" visibility="private"/>
                    <ownedAttribute xmi:id="t5" name="clientId" visibility="private"/>
                    <ownedOperation xmi:id="t6" name="isExpired" visibility="public"/>
                    <ownedOperation xmi:id="t7" name="hasScope" visibility="public"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 4

        # Check AuthorizationServer has correct number of methods
        auth_server = next(c for c in diagram.classes if c.name == "AuthorizationServer")
        assert len(
            auth_server.methods) == 6, f"Expected 6 methods, got {len(auth_server.methods)}: {[m.name for m in auth_server.methods]}"

        # Validate key methods exist
        method_names = [m.name for m in auth_server.methods]
        assert "authorize" in method_names
        assert "issueToken" in method_names
        assert "refreshToken" in method_names
        assert "revokeToken" in method_names

        # Check other classes
        resource_server = next(c for c in diagram.classes if c.name == "ResourceServer")
        assert len(resource_server.methods) == 3

        oauth_client = next(c for c in diagram.classes if c.name == "OAuth2Client")
        assert len(oauth_client.methods) == 3

        token = next(c for c in diagram.classes if c.name == "AccessToken")
        assert len(token.methods) == 2

    def test_rbac_authorization_system(self):
        """Test Role-Based Access Control (RBAC) system"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="RBACSystem">
                <!-- User -->
                <packagedElement xmi:type="uml:Class" xmi:id="user" name="User">
                    <ownedAttribute xmi:id="u1" name="userId" visibility="private"/>
                    <ownedAttribute xmi:id="u2" name="username" visibility="private"/>
                    <ownedAttribute xmi:id="u3" name="roles" visibility="private"/>
                    <ownedOperation xmi:id="u4" name="assignRole" visibility="public"/>
                    <ownedOperation xmi:id="u5" name="removeRole" visibility="public"/>
                    <ownedOperation xmi:id="u6" name="hasPermission" visibility="public"/>
                </packagedElement>

                <!-- Role -->
                <packagedElement xmi:type="uml:Class" xmi:id="role" name="Role">
                    <ownedAttribute xmi:id="r1" name="roleId" visibility="private"/>
                    <ownedAttribute xmi:id="r2" name="roleName" visibility="private"/>
                    <ownedAttribute xmi:id="r3" name="permissions" visibility="private"/>
                    <ownedOperation xmi:id="r4" name="grantPermission" visibility="public"/>
                    <ownedOperation xmi:id="r5" name="revokePermission" visibility="public"/>
                    <ownedOperation xmi:id="r6" name="hasPermission" visibility="public"/>
                </packagedElement>

                <!-- Permission -->
                <packagedElement xmi:type="uml:Class" xmi:id="permission" name="Permission">
                    <ownedAttribute xmi:id="p1" name="permissionId" visibility="private"/>
                    <ownedAttribute xmi:id="p2" name="resource" visibility="private"/>
                    <ownedAttribute xmi:id="p3" name="action" visibility="private"/>
                    <ownedOperation xmi:id="p4" name="matches" visibility="public"/>
                </packagedElement>

                <!-- Authorization Service -->
                <packagedElement xmi:type="uml:Class" xmi:id="authz" name="AuthorizationService">
                    <ownedAttribute xmi:id="az1" name="policyEngine" visibility="private"/>
                    <ownedAttribute xmi:id="az2" name="roleRepository" visibility="private"/>
                    <ownedOperation xmi:id="az3" name="authorize" visibility="public"/>
                    <ownedOperation xmi:id="az4" name="checkPermission" visibility="public"/>
                    <ownedOperation xmi:id="az5" name="evaluatePolicy" visibility="private"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 4

        # Validate RBAC components
        user = next(c for c in diagram.classes if c.name == "User")
        assert any(m.name == "hasPermission" for m in user.methods)

        role = next(c for c in diagram.classes if c.name == "Role")
        assert len(role.attributes) == 3
        assert len(role.methods) == 3

    def test_jwt_token_service(self):
        """Test JWT token generation and validation"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="JWTSystem">
                <!-- JWT Service -->
                <packagedElement xmi:type="uml:Class" xmi:id="jwtService" name="JWTService">
                    <ownedAttribute xmi:id="js1" name="secretKey" visibility="private"/>
                    <ownedAttribute xmi:id="js2" name="algorithm" visibility="private"/>
                    <ownedAttribute xmi:id="js3" name="issuer" visibility="private"/>
                    <ownedOperation xmi:id="js4" name="generateToken" visibility="public"/>
                    <ownedOperation xmi:id="js5" name="validateToken" visibility="public"/>
                    <ownedOperation xmi:id="js6" name="refreshToken" visibility="public"/>
                    <ownedOperation xmi:id="js7" name="revokeToken" visibility="public"/>
                    <ownedOperation xmi:id="js8" name="extractClaims" visibility="public"/>
                    <ownedOperation xmi:id="js9" name="isTokenExpired" visibility="private"/>
                </packagedElement>

                <!-- Token Blacklist -->
                <packagedElement xmi:type="uml:Class" xmi:id="blacklist" name="TokenBlacklist">
                    <ownedAttribute xmi:id="bl1" name="blacklistedTokens" visibility="private"/>
                    <ownedOperation xmi:id="bl2" name="addToken" visibility="public"/>
                    <ownedOperation xmi:id="bl3" name="isBlacklisted" visibility="public"/>
                    <ownedOperation xmi:id="bl4" name="cleanup" visibility="public"/>
                </packagedElement>

                <!-- Claims -->
                <packagedElement xmi:type="uml:Class" xmi:id="claims" name="TokenClaims">
                    <ownedAttribute xmi:id="tc1" name="subject" visibility="private"/>
                    <ownedAttribute xmi:id="tc2" name="issuer" visibility="private"/>
                    <ownedAttribute xmi:id="tc3" name="audience" visibility="private"/>
                    <ownedAttribute xmi:id="tc4" name="expiresAt" visibility="private"/>
                    <ownedAttribute xmi:id="tc5" name="issuedAt" visibility="private"/>
                    <ownedAttribute xmi:id="tc6" name="customClaims" visibility="private"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 3

        jwt_service = next(c for c in diagram.classes if c.name == "JWTService")
        assert len(jwt_service.methods) >= 5

        method_names = [m.name for m in jwt_service.methods]
        assert "generateToken" in method_names
        assert "validateToken" in method_names
        assert "extractClaims" in method_names


class TestCQRSEventSourcing:
    """Test CQRS and Event Sourcing patterns"""

    def test_cqrs_architecture(self):
        """Test Command Query Responsibility Segregation"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="CQRSSystem">
                <!-- Command Side -->
                <packagedElement xmi:type="uml:Class" xmi:id="cmdHandler" name="OrderCommandHandler">
                    <ownedAttribute xmi:id="ch1" name="eventStore" visibility="private"/>
                    <ownedAttribute xmi:id="ch2" name="eventBus" visibility="private"/>
                    <ownedOperation xmi:id="ch3" name="handleCreateOrder" visibility="public"/>
                    <ownedOperation xmi:id="ch4" name="handleUpdateOrder" visibility="public"/>
                    <ownedOperation xmi:id="ch5" name="handleCancelOrder" visibility="public"/>
                    <ownedOperation xmi:id="ch6" name="applyEvent" visibility="private"/>
                    <ownedOperation xmi:id="ch7" name="publishEvent" visibility="private"/>
                </packagedElement>

                <!-- Query Side -->
                <packagedElement xmi:type="uml:Class" xmi:id="queryHandler" name="OrderQueryHandler">
                    <ownedAttribute xmi:id="qh1" name="readModel" visibility="private"/>
                    <ownedAttribute xmi:id="qh2" name="cacheManager" visibility="private"/>
                    <ownedOperation xmi:id="qh3" name="getOrderById" visibility="public"/>
                    <ownedOperation xmi:id="qh4" name="getOrdersByCustomer" visibility="public"/>
                    <ownedOperation xmi:id="qh5" name="getOrderStatistics" visibility="public"/>
                    <ownedOperation xmi:id="qh6" name="searchOrders" visibility="public"/>
                </packagedElement>

                <!-- Event Store -->
                <packagedElement xmi:type="uml:Class" xmi:id="eventStore" name="EventStore">
                    <ownedAttribute xmi:id="es1" name="events" visibility="private"/>
                    <ownedAttribute xmi:id="es2" name="snapshots" visibility="private"/>
                    <ownedOperation xmi:id="es3" name="appendEvent" visibility="public"/>
                    <ownedOperation xmi:id="es4" name="getEvents" visibility="public"/>
                    <ownedOperation xmi:id="es5" name="getEventsAfter" visibility="public"/>
                    <ownedOperation xmi:id="es6" name="saveSnapshot" visibility="public"/>
                    <ownedOperation xmi:id="es7" name="loadSnapshot" visibility="public"/>
                </packagedElement>

                <!-- Projector -->
                <packagedElement xmi:type="uml:Class" xmi:id="projector" name="OrderProjector">
                    <ownedAttribute xmi:id="pr1" name="readModelRepository" visibility="private"/>
                    <ownedOperation xmi:id="pr2" name="onOrderCreated" visibility="public"/>
                    <ownedOperation xmi:id="pr3" name="onOrderUpdated" visibility="public"/>
                    <ownedOperation xmi:id="pr4" name="onOrderCancelled" visibility="public"/>
                    <ownedOperation xmi:id="pr5" name="rebuildProjection" visibility="public"/>
                </packagedElement>

                <!-- Aggregate -->
                <packagedElement xmi:type="uml:Class" xmi:id="aggregate" name="OrderAggregate">
                    <ownedAttribute xmi:id="ag1" name="id" visibility="private"/>
                    <ownedAttribute xmi:id="ag2" name="version" visibility="private"/>
                    <ownedAttribute xmi:id="ag3" name="uncommittedEvents" visibility="private"/>
                    <ownedOperation xmi:id="ag4" name="create" visibility="public"/>
                    <ownedOperation xmi:id="ag5" name="update" visibility="public"/>
                    <ownedOperation xmi:id="ag6" name="cancel" visibility="public"/>
                    <ownedOperation xmi:id="ag7" name="loadFromHistory" visibility="public"/>
                    <ownedOperation xmi:id="ag8" name="getUncommittedEvents" visibility="public"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 5
        event_store = next(c for c in diagram.classes if c.name == "EventStore")
        assert len(event_store.methods) >= 5

        # Validate CQRS separation
        cmd_handler = next(c for c in diagram.classes if c.name == "OrderCommandHandler")
        query_handler = next(c for c in diagram.classes if c.name == "OrderQueryHandler")
        assert len(cmd_handler.methods) >= 4
        assert len(query_handler.methods) >= 4


class TestCloudNativePatterns:
    """Test cloud-native architecture patterns"""

    def test_circuit_breaker_pattern(self):
        """Test circuit breaker and resilience patterns"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="CircuitBreakerPattern">
                <!-- Circuit Breaker -->
                <packagedElement xmi:type="uml:Class" xmi:id="breaker" name="CircuitBreaker">
                    <ownedAttribute xmi:id="cb1" name="state" visibility="private"/>
                    <ownedAttribute xmi:id="cb2" name="failureThreshold" visibility="private"/>
                    <ownedAttribute xmi:id="cb3" name="successThreshold" visibility="private"/>
                    <ownedAttribute xmi:id="cb4" name="timeout" visibility="private"/>
                    <ownedAttribute xmi:id="cb5" name="failureCount" visibility="private"/>
                    <ownedAttribute xmi:id="cb6" name="successCount" visibility="private"/>
                    <ownedOperation xmi:id="cb7" name="execute" visibility="public"/>
                    <ownedOperation xmi:id="cb8" name="onSuccess" visibility="private"/>
                    <ownedOperation xmi:id="cb9" name="onFailure" visibility="private"/>
                    <ownedOperation xmi:id="cb10" name="tripBreaker" visibility="private"/>
                    <ownedOperation xmi:id="cb11" name="attemptReset" visibility="private"/>
                    <ownedOperation xmi:id="cb12" name="reset" visibility="private"/>
                </packagedElement>

                <!-- Retry Policy -->
                <packagedElement xmi:type="uml:Class" xmi:id="retry" name="RetryPolicy">
                    <ownedAttribute xmi:id="rp1" name="maxAttempts" visibility="private"/>
                    <ownedAttribute xmi:id="rp2" name="backoffStrategy" visibility="private"/>
                    <ownedAttribute xmi:id="rp3" name="retryableExceptions" visibility="private"/>
                    <ownedOperation xmi:id="rp4" name="execute" visibility="public"/>
                    <ownedOperation xmi:id="rp5" name="shouldRetry" visibility="private"/>
                    <ownedOperation xmi:id="rp6" name="calculateDelay" visibility="private"/>
                </packagedElement>

                <!-- Bulkhead -->
                <packagedElement xmi:type="uml:Class" xmi:id="bulkhead" name="Bulkhead">
                    <ownedAttribute xmi:id="bh1" name="maxConcurrentCalls" visibility="private"/>
                    <ownedAttribute xmi:id="bh2" name="maxWaitDuration" visibility="private"/>
                    <ownedAttribute xmi:id="bh3" name="semaphore" visibility="private"/>
                    <ownedOperation xmi:id="bh4" name="execute" visibility="public"/>
                    <ownedOperation xmi:id="bh5" name="tryAcquire" visibility="private"/>
                    <ownedOperation xmi:id="bh6" name="release" visibility="private"/>
                </packagedElement>

                <!-- Rate Limiter -->
                <packagedElement xmi:type="uml:Class" xmi:id="limiter" name="RateLimiter">
                    <ownedAttribute xmi:id="rl1" name="requestsPerSecond" visibility="private"/>
                    <ownedAttribute xmi:id="rl2" name="tokenBucket" visibility="private"/>
                    <ownedOperation xmi:id="rl3" name="tryAcquire" visibility="public"/>
                    <ownedOperation xmi:id="rl4" name="refillTokens" visibility="private"/>
                    <ownedOperation xmi:id="rl5" name="waitForPermission" visibility="public"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMIClassDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.classes) == 4
        circuit_breaker = next(c for c in diagram.classes if c.name == "CircuitBreaker")
        assert len(circuit_breaker.methods) >= 6
        assert len(circuit_breaker.attributes) >= 6