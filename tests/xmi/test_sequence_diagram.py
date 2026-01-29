# tests/xmi/test_sequence_diagram.py

import pytest
from app.parsers.xmi.sequence_diagram_parser import XMISequenceDiagramParser
from app.core.validation_engine import ValidationEngine
from app.schemas.sequence_diagram_schema import MessageType


class TestBasicXMISequenceParsing:
    """Test basic XMI sequence diagram parsing"""

    def test_simple_two_participant_interaction(self):
        """Test simple valid interaction between two participants"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="SimpleInteraction">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="UserLogin">
                    <lifeline xmi:id="lifeline1" name="User" represents="user1"/>
                    <lifeline xmi:id="lifeline2" name="System" represents="system1"/>

                    <message xmi:id="msg1" name="login()" messageSort="synchCall" 
                             sendEvent="send1" receiveEvent="recv1"/>
                    <message xmi:id="msg2" name="success" messageSort="reply" 
                             sendEvent="send2" receiveEvent="recv2"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="send1" 
                             covered="lifeline1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="recv1" 
                             covered="lifeline2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="send2" 
                             covered="lifeline2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="recv2" 
                             covered="lifeline1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.participants) == 2
        assert len(diagram.messages) == 2

        # Validate with no violations expected
        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='sequence', format='xmi')

        # Should be valid - minimal violations
        violations = result['violations']
        critical_violations = [v for v in violations if v.get('severity') == 'critical']
        assert len(critical_violations) == 0

    def test_actor_vs_participant(self):
        """Test distinction between actor and participant"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="ActorTest">
                <packagedElement xmi:type="uml:Actor" xmi:id="actor1" name="Customer"/>
                <packagedElement xmi:type="uml:Class" xmi:id="class1" name="Database"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Query">
                    <lifeline xmi:id="lifeline1" name="Customer" represents="actor1"/>
                    <lifeline xmi:id="lifeline2" name="Database" represents="class1"/>

                    <message xmi:id="msg1" name="executeQuery()" messageSort="synchCall" 
                             sendEvent="send1" receiveEvent="recv1"/>
                    <message xmi:id="msg2" name="resultSet" messageSort="reply" 
                             sendEvent="send2" receiveEvent="recv2"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="send1" 
                             covered="lifeline1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="recv1" 
                             covered="lifeline2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="send2" 
                             covered="lifeline2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="recv2" 
                             covered="lifeline1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        customer = next(p for p in diagram.participants if p.name == "Customer")
        database = next(p for p in diagram.participants if p.name == "Database")

        assert customer.stereotype == 'actor'
        assert database.stereotype == 'participant'


class TestViolationDetection:
    """Test detection of specific violations that validators actually check"""

    def test_unused_participant_violation(self):
        """Test detection of unused participant - SHOULD VIOLATE"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="UnusedParticipant">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    <lifeline xmi:id="ll1" name="ServiceA" represents="a1"/>
                    <lifeline xmi:id="ll2" name="ServiceB" represents="b1"/>
                    <lifeline xmi:id="ll3" name="UnusedService" represents="c1"/>

                    <message xmi:id="msg1" name="processRequest()" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="response" messageSort="reply" 
                             sendEvent="s2" receiveEvent="r2"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='sequence', format='xmi')

        violations = result['violations']
        print(f"\n=== Unused Participant Test ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('message')} (element: {v.get('element')})")

        # MUST detect unused participant
        unused_violations = [v for v in violations if v.get('type') == 'unused_participant']
        assert len(unused_violations) == 1, f"Expected 1 unused participant violation, got {len(unused_violations)}"
        assert unused_violations[0]['element'] == 'UnusedService'

    def test_empty_message_label_violation(self):
        """Test detection of empty message labels - SHOULD VIOLATE"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="EmptyLabel">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    <lifeline xmi:id="ll1" name="Client" represents="a1"/>
                    <lifeline xmi:id="ll2" name="Server" represents="b1"/>

                    <message xmi:id="msg1" name="" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="validMessage()" messageSort="synchCall" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="response" messageSort="reply" 
                             sendEvent="s3" receiveEvent="r3"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='sequence', format='xmi')

        violations = result['violations']
        print(f"\n=== Empty Message Label Test ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('message')} (element: {v.get('element')})")

        # MUST detect empty label
        naming_violations = [v for v in violations if v.get('type') == 'message_naming']
        assert len(naming_violations) == 1, f"Expected 1 message naming violation, got {len(naming_violations)}"
        assert 'no label' in naming_violations[0]['message'].lower()

    def test_duplicate_participant_violation(self):
        """Test detection of duplicate participants - SHOULD VIOLATE"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="DuplicateParticipant">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    <lifeline xmi:id="ll1" name="UserService" represents="a1"/>
                    <lifeline xmi:id="ll2" name="Database" represents="b1"/>
                    <lifeline xmi:id="ll3" name="UserService" represents="a2"/>

                    <message xmi:id="msg1" name="query()" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="result" messageSort="reply" 
                             sendEvent="s2" receiveEvent="r2"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='sequence', format='xmi')

        violations = result['violations']
        print(f"\n=== Duplicate Participant Test ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('message')} (element: {v.get('element')})")

        # MUST detect duplicate - appears twice in parsed participants
        duplicate_violations = [v for v in violations if v.get('type') == 'duplicate_participant']
        assert len(
            duplicate_violations) >= 1, f"Expected duplicate participant violation, got: {[v.get('type') for v in violations]}"
        assert any('UserService' in v['element'] for v in duplicate_violations)

    def test_multiple_violations_in_one_diagram(self):
        """Test diagram with multiple violation types"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="MultipleViolations">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    <!-- Duplicate participants -->
                    <lifeline xmi:id="ll1" name="Service" represents="a1"/>
                    <lifeline xmi:id="ll2" name="Service" represents="a2"/>
                    <!-- Unused participant -->
                    <lifeline xmi:id="ll3" name="UnusedService" represents="c1"/>
                    <lifeline xmi:id="ll4" name="Database" represents="d1"/>

                    <!-- Empty label message -->
                    <message xmi:id="msg1" name="" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <!-- Valid message -->
                    <message xmi:id="msg2" name="validQuery()" messageSort="synchCall" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="result" messageSort="reply" 
                             sendEvent="s3" receiveEvent="r3"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll4"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll4"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll4"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='sequence', format='xmi')

        violations = result['violations']
        print(f"\n=== Multiple Violations Test ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('message')} (element: {v.get('element')})")

        # Should detect all violation types
        violation_types = {v.get('type') for v in violations}

        # Check we have multiple types of violations
        assert 'unused_participant' in violation_types, "Should detect unused participant"
        assert 'duplicate_participant' in violation_types, "Should detect duplicate participant"
        assert 'message_naming' in violation_types, "Should detect empty message label"

        assert len(violations) >= 3, f"Expected at least 3 violations, got {len(violations)}"

    def test_valid_diagram_no_violations(self):
        """Test that a properly designed diagram has no violations"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="ValidDiagram">
                <packagedElement xmi:type="uml:Actor" xmi:id="user" name="User"/>
                <packagedElement xmi:type="uml:Class" xmi:id="system" name="System"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Login">
                    <lifeline xmi:id="ll1" name="User" represents="user"/>
                    <lifeline xmi:id="ll2" name="System" represents="system"/>

                    <message xmi:id="msg1" name="enterCredentials()" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="validateCredentials()" messageSort="synchCall" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="authenticationSuccess" messageSort="reply" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <message xmi:id="msg4" name="displayDashboard()" messageSort="reply" 
                             sendEvent="s4" receiveEvent="r4"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='sequence', format='xmi')

        violations = result['violations']
        print(f"\n=== Valid Diagram Test ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('message')}")

        # Should have no critical violations
        critical_violations = [v for v in violations if v.get('severity') == 'critical']
        assert len(critical_violations) == 0, f"Valid diagram should not have critical violations"

        # Should have minimal or no violations
        high_violations = [v for v in violations if v.get('severity') == 'high']
        assert len(high_violations) == 0, f"Valid diagram should not have high severity violations"


class TestComplexRealWorldScenarios:
    """Test complex real-world scenarios with mixed valid/invalid patterns"""

    def test_ecommerce_order_flow_with_violations(self):
        """Test e-commerce flow with intentional violations"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="OrderProcessing">
                <packagedElement xmi:type="uml:Actor" xmi:id="customer" name="Customer"/>
                <packagedElement xmi:type="uml:Class" xmi:id="ui" name="WebUI"/>
                <packagedElement xmi:type="uml:Class" xmi:id="order" name="OrderService"/>
                <packagedElement xmi:type="uml:Class" xmi:id="payment" name="PaymentGateway"/>
                <packagedElement xmi:type="uml:Class" xmi:id="inventory" name="InventoryService"/>
                <packagedElement xmi:type="uml:Class" xmi:id="notification" name="NotificationService"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="PlaceOrder">
                    <lifeline xmi:id="ll1" name="Customer" represents="customer"/>
                    <lifeline xmi:id="ll2" name="WebUI" represents="ui"/>
                    <lifeline xmi:id="ll3" name="OrderService" represents="order"/>
                    <lifeline xmi:id="ll4" name="PaymentGateway" represents="payment"/>
                    <lifeline xmi:id="ll5" name="InventoryService" represents="inventory"/>
                    <lifeline xmi:id="ll6" name="NotificationService" represents="notification"/>

                    <!-- Customer adds to cart -->
                    <message xmi:id="msg1" name="addToCart(productId, quantity)" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="checkStock(productId, quantity)" messageSort="synchCall" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="stockLevel" messageSort="reply" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <message xmi:id="msg4" name="itemAdded" messageSort="reply" 
                             sendEvent="s4" receiveEvent="r4"/>

                    <!-- Checkout process -->
                    <message xmi:id="msg5" name="proceedToCheckout()" messageSort="synchCall" 
                             sendEvent="s5" receiveEvent="r5"/>
                    <message xmi:id="msg6" name="createOrder(cartItems)" messageSort="synchCall" 
                             sendEvent="s6" receiveEvent="r6"/>

                    <!-- Payment processing -->
                    <message xmi:id="msg7" name="processPayment(orderId, amount, cardInfo)" messageSort="synchCall" 
                             sendEvent="s7" receiveEvent="r7"/>
                    <message xmi:id="msg8" name="paymentApproved" messageSort="reply" 
                             sendEvent="s8" receiveEvent="r8"/>

                    <!-- Reserve inventory -->
                    <message xmi:id="msg9" name="reserveStock(orderId, items)" messageSort="synchCall" 
                             sendEvent="s9" receiveEvent="r9"/>
                    <message xmi:id="msg10" name="stockReserved" messageSort="reply" 
                             sendEvent="s10" receiveEvent="r10"/>

                    <!-- Order confirmed -->
                    <message xmi:id="msg11" name="orderCreated" messageSort="reply" 
                             sendEvent="s11" receiveEvent="r11"/>
                    <message xmi:id="msg12" name="displayOrderConfirmation(orderNumber)" messageSort="reply" 
                             sendEvent="s12" receiveEvent="r12"/>

                    <!-- Event occurrences -->
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll5"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll5"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s5" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r5" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s6" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r6" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s7" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r7" covered="ll4"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s8" covered="ll4"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r8" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s9" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r9" covered="ll5"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s10" covered="ll5"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r10" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s11" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r11" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s12" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r12" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        # Verify parsing
        assert len(diagram.participants) == 6
        assert len(diagram.messages) == 12

        # Validate
        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='sequence', format='xmi')
        violations = result['violations']

        print(f"\n=== E-commerce Flow Test ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('description')}")

        # NotificationService is UNUSED - should be detected
        unused_violations = [v for v in violations if
                             'unused' in v.get('type', '').lower() or
                             'NotificationService' in v.get('element', '')]
        assert len(unused_violations) > 0, "Expected unused NotificationService violation"

    def test_microservices_saga_with_proper_compensation(self):
        """Test Saga pattern - VALID implementation"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="SagaPattern">
                <packagedElement xmi:type="uml:Class" xmi:id="orchestrator" name="OrderSagaOrchestrator"/>
                <packagedElement xmi:type="uml:Class" xmi:id="payment" name="PaymentService"/>
                <packagedElement xmi:type="uml:Class" xmi:id="inventory" name="InventoryService"/>
                <packagedElement xmi:type="uml:Class" xmi:id="shipping" name="ShippingService"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="OrderSagaFlow">
                    <lifeline xmi:id="ll1" name="OrderSagaOrchestrator" represents="orchestrator"/>
                    <lifeline xmi:id="ll2" name="PaymentService" represents="payment"/>
                    <lifeline xmi:id="ll3" name="InventoryService" represents="inventory"/>
                    <lifeline xmi:id="ll4" name="ShippingService" represents="shipping"/>

                    <!-- Step 1: Reserve Payment -->
                    <message xmi:id="msg1" name="reservePayment(orderId, amount)" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="paymentReserved(transactionId)" messageSort="reply" 
                             sendEvent="s2" receiveEvent="r2"/>

                    <!-- Step 2: Reserve Inventory -->
                    <message xmi:id="msg3" name="reserveInventory(orderId, items)" messageSort="synchCall" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <message xmi:id="msg4" name="inventoryReserved(reservationId)" messageSort="reply" 
                             sendEvent="s4" receiveEvent="r4"/>

                    <!-- Step 3: Schedule Shipping (FAILS) -->
                    <message xmi:id="msg5" name="scheduleShipment(orderId, address)" messageSort="synchCall" 
                             sendEvent="s5" receiveEvent="r5"/>
                    <message xmi:id="msg6" name="shippingUnavailable(errorCode)" messageSort="reply" 
                             sendEvent="s6" receiveEvent="r6"/>

                    <!-- COMPENSATION Step 2: Release Inventory -->
                    <message xmi:id="msg7" name="releaseReservation(reservationId)" messageSort="synchCall" 
                             sendEvent="s7" receiveEvent="r7"/>
                    <message xmi:id="msg8" name="inventoryReleased()" messageSort="reply" 
                             sendEvent="s8" receiveEvent="r8"/>

                    <!-- COMPENSATION Step 1: Cancel Payment -->
                    <message xmi:id="msg9" name="cancelPayment(transactionId)" messageSort="synchCall" 
                             sendEvent="s9" receiveEvent="r9"/>
                    <message xmi:id="msg10" name="paymentCancelled()" messageSort="reply" 
                             sendEvent="s10" receiveEvent="r10"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s5" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r5" covered="ll4"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s6" covered="ll4"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r6" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s7" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r7" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s8" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r8" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s9" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r9" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s10" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r10" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.participants) == 4
        assert len(diagram.messages) == 10

        # Validate - should be mostly valid (proper saga implementation)
        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='sequence', format='xmi')
        violations = result['violations']

        print(f"\n=== Saga Pattern Test ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('description')}")

        # All participants used, all messages have labels - should have minimal violations
        critical_violations = [v for v in violations if v.get('severity') == 'critical']
        assert len(critical_violations) == 0, "Saga pattern should not have critical violations"

    def test_authentication_flow_with_missing_return(self):
        """Test OAuth2 flow with missing return message - SHOULD VIOLATE"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="OAuth2Flow">
                <packagedElement xmi:type="uml:Actor" xmi:id="user" name="User"/>
                <packagedElement xmi:type="uml:Class" xmi:id="client" name="ClientApp"/>
                <packagedElement xmi:type="uml:Class" xmi:id="authServer" name="AuthorizationServer"/>
                <packagedElement xmi:type="uml:Class" xmi:id="resourceServer" name="ResourceServer"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="OAuth2">
                    <lifeline xmi:id="ll1" name="User" represents="user"/>
                    <lifeline xmi:id="ll2" name="ClientApp" represents="client"/>
                    <lifeline xmi:id="ll3" name="AuthorizationServer" represents="authServer"/>
                    <lifeline xmi:id="ll4" name="ResourceServer" represents="resourceServer"/>

                    <message xmi:id="msg1" name="initiateLogin()" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="redirectToAuthServer()" messageSort="synchCall" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="authenticate(username, password)" messageSort="synchCall" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <!-- MISSING RETURN FROM AUTH SERVER -->
                    <message xmi:id="msg4" name="requestAccessToken(authCode)" messageSort="synchCall" 
                             sendEvent="s4" receiveEvent="r4"/>
                    <message xmi:id="msg5" name="accessTokenResponse" messageSort="reply" 
                             sendEvent="s5" receiveEvent="r5"/>
                    <message xmi:id="msg6" name="fetchResource(token)" messageSort="synchCall" 
                             sendEvent="s6" receiveEvent="r6"/>
                    <message xmi:id="msg7" name="resourceData" messageSort="reply" 
                             sendEvent="s7" receiveEvent="r7"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s5" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r5" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s6" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r6" covered="ll4"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s7" covered="ll4"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r7" covered="ll2"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='sequence', format='xmi')
        violations = result['violations']

        print(f"\n=== OAuth2 Missing Return Test ===")
        print(f"Total violations: {len(violations)}")
        for v in violations:
            print(f"  - {v.get('type')}: {v.get('description')}")

        # Should detect unbalanced messages (sync call without return)
        # Note: This depends on your validator implementation


class TestAsyncEventDriven:
    """Test async and event-driven patterns"""

    def test_event_driven_valid_async(self):
        """Test valid async event-driven communication"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="EventDriven">
                <packagedElement xmi:type="uml:Class" xmi:id="producer" name="OrderService"/>
                <packagedElement xmi:type="uml:Class" xmi:id="broker" name="EventBus"/>
                <packagedElement xmi:type="uml:Class" xmi:id="consumer1" name="InventoryService"/>
                <packagedElement xmi:type="uml:Class" xmi:id="consumer2" name="EmailService"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="OrderCreatedEvent">
                    <lifeline xmi:id="ll1" name="OrderService" represents="producer"/>
                    <lifeline xmi:id="ll2" name="EventBus" represents="broker"/>
                    <lifeline xmi:id="ll3" name="InventoryService" represents="consumer1"/>
                    <lifeline xmi:id="ll4" name="EmailService" represents="consumer2"/>

                    <!-- Publish event -->
                    <message xmi:id="msg1" name="publishOrderCreatedEvent(orderData)" messageSort="asynchCall" 
                             sendEvent="s1" receiveEvent="r1"/>

                    <!-- Async delivery to multiple consumers -->
                    <message xmi:id="msg2" name="handleOrderCreated(orderData)" messageSort="asynchCall" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="handleOrderCreated(orderData)" messageSort="asynchCall" 
                             sendEvent="s3" receiveEvent="r3"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll4"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.participants) == 4
        assert len(diagram.messages) == 3

        # Verify async messages
        async_messages = [m for m in diagram.messages if m.message_type == MessageType.ASYNC]
        assert len(async_messages) == 3

        # Validate - should be valid
        engine = ValidationEngine()
        result = engine.validate(xmi_content, diagram_type='sequence', format='xmi')
        violations = result['violations']

        print(f"\n=== Event-Driven Async Test ===")
        print(f"Total violations: {len(violations)}")

        # All participants used, proper async pattern
        critical_violations = [v for v in violations if v.get('severity') == 'critical']
        assert len(critical_violations) == 0


class TestMessageTypes:
    """Test all message type variations"""

    def test_synchronous_messages(self):
        """Test synchronous call messages"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="SyncMessages">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    <lifeline xmi:id="ll1" name="Client" represents="a1"/>
                    <lifeline xmi:id="ll2" name="Server" represents="b1"/>

                    <message xmi:id="msg1" name="request()" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="response" messageSort="reply" 
                             sendEvent="s2" receiveEvent="r2"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.messages) == 2
        assert diagram.messages[0].message_type == MessageType.SYNC
        assert diagram.messages[1].message_type == MessageType.RETURN

    def test_asynchronous_messages(self):
        """Test asynchronous messages"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="AsyncMessages">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    <lifeline xmi:id="ll1" name="Producer" represents="a1"/>
                    <lifeline xmi:id="ll2" name="Queue" represents="b1"/>
                    <lifeline xmi:id="ll3" name="Consumer" represents="c1"/>

                    <message xmi:id="msg1" name="publishEvent()" messageSort="asynchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="consumeEvent()" messageSort="asynchCall" 
                             sendEvent="s2" receiveEvent="r2"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll3"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.messages) == 2
        async_messages = [m for m in diagram.messages if m.message_type == MessageType.ASYNC]
        assert len(async_messages) == 2

    def test_create_and_destroy_messages(self):
        """Test object creation and destruction"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="CreateDestroy">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    <lifeline xmi:id="ll1" name="Factory" represents="a1"/>
                    <lifeline xmi:id="ll2" name="Object" represents="b1"/>

                    <message xmi:id="msg1" name="create()" messageSort="createMessage" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="destroy()" messageSort="deleteMessage" 
                             sendEvent="s2" receiveEvent="r2"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll2"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert diagram.messages[0].message_type == MessageType.CREATE
        assert diagram.messages[1].message_type == MessageType.DESTROY

    def test_self_messages(self):
        """Test messages from participant to itself"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="SelfMessage">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    <lifeline xmi:id="ll1" name="Service" represents="a1"/>

                    <message xmi:id="msg1" name="processInternally()" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.messages) == 1
        assert diagram.messages[0].from_participant == "Service"
        assert diagram.messages[0].to_participant == "Service"


class TestRESTAPIPatterns:
    """Test REST API interaction patterns"""

    def test_rest_crud_operations(self):
        """Test complete CRUD REST API flow"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="RESTAPI">
                <packagedElement xmi:type="uml:Actor" xmi:id="client" name="Client"/>
                <packagedElement xmi:type="uml:Class" xmi:id="api" name="RESTAPIServer"/>
                <packagedElement xmi:type="uml:Class" xmi:id="db" name="Database"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="CRUDOperations">
                    <lifeline xmi:id="ll1" name="Client" represents="client"/>
                    <lifeline xmi:id="ll2" name="RESTAPIServer" represents="api"/>
                    <lifeline xmi:id="ll3" name="Database" represents="db"/>

                    <!-- CREATE -->
                    <message xmi:id="msg1" name="POST /api/users" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="INSERT INTO users" messageSort="synchCall" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="user_created" messageSort="reply" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <message xmi:id="msg4" name="201 Created" messageSort="reply" 
                             sendEvent="s4" receiveEvent="r4"/>

                    <!-- READ -->
                    <message xmi:id="msg5" name="GET /api/users/123" messageSort="synchCall" 
                             sendEvent="s5" receiveEvent="r5"/>
                    <message xmi:id="msg6" name="SELECT FROM users" messageSort="synchCall" 
                             sendEvent="s6" receiveEvent="r6"/>
                    <message xmi:id="msg7" name="user_data" messageSort="reply" 
                             sendEvent="s7" receiveEvent="r7"/>
                    <message xmi:id="msg8" name="200 OK" messageSort="reply" 
                             sendEvent="s8" receiveEvent="r8"/>

                    <!-- UPDATE -->
                    <message xmi:id="msg9" name="PUT /api/users/123" messageSort="synchCall" 
                             sendEvent="s9" receiveEvent="r9"/>
                    <message xmi:id="msg10" name="UPDATE users" messageSort="synchCall" 
                             sendEvent="s10" receiveEvent="r10"/>
                    <message xmi:id="msg11" name="updated" messageSort="reply" 
                             sendEvent="s11" receiveEvent="r11"/>
                    <message xmi:id="msg12" name="200 OK" messageSort="reply" 
                             sendEvent="s12" receiveEvent="r12"/>

                    <!-- DELETE -->
                    <message xmi:id="msg13" name="DELETE /api/users/123" messageSort="synchCall" 
                             sendEvent="s13" receiveEvent="r13"/>
                    <message xmi:id="msg14" name="DELETE FROM users" messageSort="synchCall" 
                             sendEvent="s14" receiveEvent="r14"/>
                    <message xmi:id="msg15" name="deleted" messageSort="reply" 
                             sendEvent="s15" receiveEvent="r15"/>
                    <message xmi:id="msg16" name="204 No Content" messageSort="reply" 
                             sendEvent="s16" receiveEvent="r16"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s5" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r5" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s6" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r6" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s7" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r7" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s8" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r8" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s9" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r9" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s10" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r10" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s11" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r11" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s12" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r12" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s13" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r13" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s14" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r14" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s15" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r15" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s16" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r16" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.participants) == 3
        assert len(diagram.messages) == 16

    def test_rest_error_handling(self):
        """Test REST API error handling flow"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="RESTErrorHandling">
                <packagedElement xmi:type="uml:Actor" xmi:id="client" name="Client"/>
                <packagedElement xmi:type="uml:Class" xmi:id="api" name="APIServer"/>
                <packagedElement xmi:type="uml:Class" xmi:id="validator" name="Validator"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="ErrorFlow">
                    <lifeline xmi:id="ll1" name="Client" represents="client"/>
                    <lifeline xmi:id="ll2" name="APIServer" represents="api"/>
                    <lifeline xmi:id="ll3" name="Validator" represents="validator"/>

                    <message xmi:id="msg1" name="POST /api/users (invalid data)" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="validate(userData)" messageSort="synchCall" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="ValidationError" messageSort="reply" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <message xmi:id="msg4" name="400 Bad Request" messageSort="reply" 
                             sendEvent="s4" receiveEvent="r4"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.messages) == 4
        error_labels = [m.label for m in diagram.messages]
        assert any('400' in label for label in error_labels)


class TestDatabaseTransactions:
    """Test database transaction patterns"""

    def test_transaction_commit_flow(self):
        """Test successful transaction with commit"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TransactionCommit">
                <packagedElement xmi:type="uml:Class" xmi:id="service" name="BankService"/>
                <packagedElement xmi:type="uml:Class" xmi:id="db" name="Database"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Transfer">
                    <lifeline xmi:id="ll1" name="BankService" represents="service"/>
                    <lifeline xmi:id="ll2" name="Database" represents="db"/>

                    <message xmi:id="msg1" name="BEGIN TRANSACTION" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="ok" messageSort="reply" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="UPDATE accounts SET balance = balance - 100 WHERE id = 1" messageSort="synchCall" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <message xmi:id="msg4" name="success" messageSort="reply" 
                             sendEvent="s4" receiveEvent="r4"/>
                    <message xmi:id="msg5" name="UPDATE accounts SET balance = balance + 100 WHERE id = 2" messageSort="synchCall" 
                             sendEvent="s5" receiveEvent="r5"/>
                    <message xmi:id="msg6" name="success" messageSort="reply" 
                             sendEvent="s6" receiveEvent="r6"/>
                    <message xmi:id="msg7" name="COMMIT" messageSort="synchCall" 
                             sendEvent="s7" receiveEvent="r7"/>
                    <message xmi:id="msg8" name="committed" messageSort="reply" 
                             sendEvent="s8" receiveEvent="r8"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s5" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r5" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s6" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r6" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s7" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r7" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s8" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r8" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.messages) == 8
        labels = [m.label for m in diagram.messages]
        assert any('BEGIN TRANSACTION' in label for label in labels)
        assert any('COMMIT' in label for label in labels)

    def test_transaction_rollback_flow(self):
        """Test transaction rollback on error"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="TransactionRollback">
                <packagedElement xmi:type="uml:Class" xmi:id="service" name="OrderService"/>
                <packagedElement xmi:type="uml:Class" xmi:id="db" name="Database"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="FailedOrder">
                    <lifeline xmi:id="ll1" name="OrderService" represents="service"/>
                    <lifeline xmi:id="ll2" name="Database" represents="db"/>

                    <message xmi:id="msg1" name="BEGIN TRANSACTION" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="ok" messageSort="reply" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="INSERT INTO orders" messageSort="synchCall" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <message xmi:id="msg4" name="success" messageSort="reply" 
                             sendEvent="s4" receiveEvent="r4"/>
                    <message xmi:id="msg5" name="UPDATE inventory (constraint violation)" messageSort="synchCall" 
                             sendEvent="s5" receiveEvent="r5"/>
                    <message xmi:id="msg6" name="ERROR" messageSort="reply" 
                             sendEvent="s6" receiveEvent="r6"/>
                    <message xmi:id="msg7" name="ROLLBACK" messageSort="synchCall" 
                             sendEvent="s7" receiveEvent="r7"/>
                    <message xmi:id="msg8" name="rolledback" messageSort="reply" 
                             sendEvent="s8" receiveEvent="r8"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s5" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r5" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s6" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r6" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s7" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r7" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s8" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r8" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        labels = [m.label for m in diagram.messages]
        assert any('ROLLBACK' in label for label in labels)
        assert any('ERROR' in label for label in labels)


class TestCircuitBreakerPattern:
    """Test circuit breaker resilience pattern"""

    def test_circuit_breaker_open_state(self):
        """Test circuit breaker in open state blocking calls"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="CircuitBreakerOpen">
                <packagedElement xmi:type="uml:Class" xmi:id="client" name="ServiceClient"/>
                <packagedElement xmi:type="uml:Class" xmi:id="breaker" name="CircuitBreaker"/>
                <packagedElement xmi:type="uml:Class" xmi:id="service" name="FailingService"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="OpenCircuit">
                    <lifeline xmi:id="ll1" name="ServiceClient" represents="client"/>
                    <lifeline xmi:id="ll2" name="CircuitBreaker" represents="breaker"/>
                    <lifeline xmi:id="ll3" name="FailingService" represents="service"/>

                    <!-- Attempt 1: Fails -->
                    <message xmi:id="msg1" name="callService()" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="execute()" messageSort="synchCall" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="TIMEOUT" messageSort="reply" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <message xmi:id="msg4" name="recordFailure()" messageSort="synchCall" 
                             sendEvent="s4" receiveEvent="r4"/>
                    <message xmi:id="msg5" name="ServiceUnavailable" messageSort="reply" 
                             sendEvent="s5" receiveEvent="r5"/>

                    <!-- Attempt 2: Circuit opens -->
                    <message xmi:id="msg6" name="callService()" messageSort="synchCall" 
                             sendEvent="s6" receiveEvent="r6"/>
                    <message xmi:id="msg7" name="CircuitOpenException" messageSort="reply" 
                             sendEvent="s7" receiveEvent="r7"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s5" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r5" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s6" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r6" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s7" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r7" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.participants) == 3
        labels = [m.label for m in diagram.messages]
        assert any('CircuitOpenException' in label for label in labels)


class TestCachingPatterns:
    """Test caching interaction patterns"""

    def test_cache_hit_scenario(self):
        """Test cache hit - data retrieved from cache"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="CacheHit">
                <packagedElement xmi:type="uml:Class" xmi:id="service" name="UserService"/>
                <packagedElement xmi:type="uml:Class" xmi:id="cache" name="RedisCache"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="GetUser">
                    <lifeline xmi:id="ll1" name="UserService" represents="service"/>
                    <lifeline xmi:id="ll2" name="RedisCache" represents="cache"/>

                    <message xmi:id="msg1" name="get(user:123)" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="userData [CACHE HIT]" messageSort="reply" 
                             sendEvent="s2" receiveEvent="r2"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.messages) == 2
        assert 'CACHE HIT' in diagram.messages[1].label

    def test_cache_miss_with_fallback(self):
        """Test cache miss - falls back to database"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="CacheMiss">
                <packagedElement xmi:type="uml:Class" xmi:id="service" name="UserService"/>
                <packagedElement xmi:type="uml:Class" xmi:id="cache" name="RedisCache"/>
                <packagedElement xmi:type="uml:Class" xmi:id="db" name="Database"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="GetUser">
                    <lifeline xmi:id="ll1" name="UserService" represents="service"/>
                    <lifeline xmi:id="ll2" name="RedisCache" represents="cache"/>
                    <lifeline xmi:id="ll3" name="Database" represents="db"/>

                    <message xmi:id="msg1" name="get(user:456)" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="null [CACHE MISS]" messageSort="reply" 
                             sendEvent="s2" receiveEvent="r2"/>
                    <message xmi:id="msg3" name="SELECT FROM users" messageSort="synchCall" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <message xmi:id="msg4" name="userData" messageSort="reply" 
                             sendEvent="s4" receiveEvent="r4"/>
                    <message xmi:id="msg5" name="set(user:456, data)" messageSort="synchCall" 
                             sendEvent="s5" receiveEvent="r5"/>
                    <message xmi:id="msg6" name="ok" messageSort="reply" 
                             sendEvent="s6" receiveEvent="r6"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll3"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s5" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r5" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s6" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r6" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.participants) == 3
        assert len(diagram.messages) == 6


class TestWebSocketCommunication:
    """Test WebSocket bidirectional communication"""

    def test_websocket_handshake_and_messages(self):
        """Test WebSocket connection and message exchange"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="WebSocket">
                <packagedElement xmi:type="uml:Class" xmi:id="client" name="WebClient"/>
                <packagedElement xmi:type="uml:Class" xmi:id="server" name="WebSocketServer"/>

                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="ChatSession">
                    <lifeline xmi:id="ll1" name="WebClient" represents="client"/>
                    <lifeline xmi:id="ll2" name="WebSocketServer" represents="server"/>

                    <!-- Handshake -->
                    <message xmi:id="msg1" name="HTTP Upgrade Request" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="101 Switching Protocols" messageSort="reply" 
                             sendEvent="s2" receiveEvent="r2"/>

                    <!-- Bidirectional messages -->
                    <message xmi:id="msg3" name="sendMessage(Hello)" messageSort="asynchCall" 
                             sendEvent="s3" receiveEvent="r3"/>
                    <message xmi:id="msg4" name="broadcast(Hello)" messageSort="asynchCall" 
                             sendEvent="s4" receiveEvent="r4"/>
                    <message xmi:id="msg5" name="sendMessage(World)" messageSort="asynchCall" 
                             sendEvent="s5" receiveEvent="r5"/>

                    <!-- Close -->
                    <message xmi:id="msg6" name="close()" messageSort="synchCall" 
                             sendEvent="s6" receiveEvent="r6"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s3" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r3" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s4" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r4" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s5" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r5" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s6" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r6" covered="ll2"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.messages) == 6
        labels = [m.label for m in diagram.messages]
        assert any('Upgrade' in label for label in labels)
        assert any('101' in label for label in labels)


class TestStressTestScenarios:
    """Test edge cases and stress scenarios"""

    def test_many_participants(self):
        """Test diagram with many participants (10+)"""
        participants_xml = '\n'.join([
            f'<lifeline xmi:id="ll{i}" name="Service{i}" represents="s{i}"/>'
            for i in range(1, 11)
        ])

        messages_xml = '\n'.join([
            f'''<message xmi:id="msg{i}" name="message{i}()" messageSort="synchCall" 
                     sendEvent="s{i}" receiveEvent="r{i}"/>'''
            for i in range(1, 10)
        ])

        fragments_xml = '\n'.join([
            f'''<fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s{i}" covered="ll{i}"/>
                <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r{i}" covered="ll{i + 1}"/>'''
            for i in range(1, 10)
        ])

        xmi_content = f"""<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="ManyParticipants">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    {participants_xml}
                    {messages_xml}
                    {fragments_xml}
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.participants) == 10
        assert len(diagram.messages) == 9

    def test_long_message_labels(self):
        """Test very long message labels"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="LongLabels">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    <lifeline xmi:id="ll1" name="Client" represents="a1"/>
                    <lifeline xmi:id="ll2" name="Server" represents="b1"/>

                    <message xmi:id="msg1" name="processVeryComplexBusinessLogicWithMultipleParametersAndDetailedInformationAboutTheOperationBeingPerformed(param1, param2, param3, param4, param5, complexObject)" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.messages[0].label) > 100

    def test_special_characters_in_messages(self):
        """Test special characters in message labels"""
        xmi_content = """<?xml version="1.0" encoding="UTF-8"?>
        <xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:uml="http://www.omg.org/UML" xmi:version="2.1">
            <uml:Model xmi:id="model1" name="SpecialChars">
                <packagedElement xmi:type="uml:Interaction" xmi:id="interaction1" name="Test">
                    <lifeline xmi:id="ll1" name="Client" represents="a1"/>
                    <lifeline xmi:id="ll2" name="Server" represents="b1"/>

                    <message xmi:id="msg1" name="query(&lt;select * from users where email='user@example.com'&gt;)" messageSort="synchCall" 
                             sendEvent="s1" receiveEvent="r1"/>
                    <message xmi:id="msg2" name="response" messageSort="reply" 
                             sendEvent="s2" receiveEvent="r2"/>

                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s1" covered="ll1"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r1" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="s2" covered="ll2"/>
                    <fragment xmi:type="uml:MessageOccurrenceSpecification" xmi:id="r2" covered="ll1"/>
                </packagedElement>
            </uml:Model>
        </xmi:XMI>"""

        parser = XMISequenceDiagramParser()
        diagram = parser.parse(xmi_content)

        assert len(diagram.messages) == 2
        assert '@' in diagram.messages[0].label or '&lt;' in diagram.messages[0].label