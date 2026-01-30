# tests/mermaid/test_mermaid_sequence_production_ready.py

import pytest
from app.parsers.mermaid.sequence_diagram_parser import MermaidSequenceDiagramParser
from app.core.validation_engine import ValidationEngine
from app.schemas.sequence_diagram_schema import MessageType

class TestArrowTypes:
    """Test all arrow type variations"""

    def test_all_sync_arrows(self):
        """Test synchronous arrow types"""
        content = """
        sequenceDiagram
            participant A
            participant B

            A->B: Sync arrow
            A->>B: Sync double arrow
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.messages) == 2
        assert all(m.message_type == MessageType.SYNC for m in diagram.messages)

    def test_all_return_arrows(self):
        """Test return/response arrow types"""
        content = """
        sequenceDiagram
            participant A
            participant B

            A->>B: Request
            B-->A: Dashed response
            A->>B: Another request
            B-->>A: Double dashed response
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        return_messages = [m for m in diagram.messages if m.message_type == MessageType.RETURN]
        assert len(return_messages) == 2

    def test_destroy_arrows(self):
        """Test destroy message types"""
        content = """
        sequenceDiagram
            participant A
            participant B

            A-xB: Destroy
            A--xB: Destroy with dashed
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        destroy_messages = [m for m in diagram.messages if m.message_type == MessageType.DESTROY]
        assert len(destroy_messages) == 2

    def test_activation_arrows(self):
        """Test arrows with activation modifiers"""
        content = """
        sequenceDiagram
            participant A
            participant B

            A->>+B: Activate on send
            B-->>-A: Deactivate on return
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.messages) == 2


class TestParticipantVariations:
    """Test participant declarations and types"""

    def test_actor_vs_participant(self):
        """Test difference between actor and participant"""
        content = """
        sequenceDiagram
            actor User
            participant System
            participant Database

            User->>System: Login
            System->>Database: Query
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        user = next(p for p in diagram.participants if p.name == 'User')
        system = next(p for p in diagram.participants if p.name == 'System')

        assert user.stereotype == 'actor'
        assert system.stereotype == 'participant'

    def test_participant_with_alias(self):
        """Test participant with display name alias"""
        content = """
        sequenceDiagram
            participant A as Alice Smith
            participant B as Bob Jones

            A->>B: Hello Bob
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) == 2
        alice = next(p for p in diagram.participants if p.name == 'A')
        assert alice.alias is not None

    def test_implicit_participants(self):
        """Test auto-creation of participants from messages"""
        content = """
        sequenceDiagram
            Alice->>Bob: Hello
            Bob->>Charlie: Forward
            Charlie-->>Alice: Response
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) == 3
        participant_names = [p.name for p in diagram.participants]
        assert 'Alice' in participant_names
        assert 'Bob' in participant_names
        assert 'Charlie' in participant_names


class TestActivationBoxes:
    """Test activation box handling"""

    def test_explicit_activation_deactivation(self):
        """Test explicit activate/deactivate statements"""
        content = """
        sequenceDiagram
            participant A
            participant B

            A->>B: Call
            activate B
            B->>B: Process
            deactivate B
            B-->>A: Result
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.activations) >= 1
        assert diagram.activations[0].participant == 'B'

    def test_nested_activations(self):
        """Test nested activation boxes"""
        content = """
        sequenceDiagram
            participant A
            participant B
            participant C

            A->>B: Call B
            activate B
            B->>C: Call C
            activate C
            C-->>B: Return to B
            deactivate C
            B-->>A: Return to A
            deactivate B
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.activations) == 2


class TestNotes:
    """Test note variations"""

    def test_note_positions(self):
        """Test different note positions"""
        content = """
        sequenceDiagram
            participant A
            participant B

            Note right of A: Note on right
            Note left of B: Note on left
            Note over A: Note over participant
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.notes) == 3

    def test_note_spanning_participants(self):
        """Test note spanning multiple participants"""
        content = """
        sequenceDiagram
            participant A
            participant B
            participant C

            Note over A,C: This spans from A to C
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.notes) == 1
        assert diagram.notes[0].position == 'over'


class TestSelfMessages:
    """Test self-referencing messages"""

    def test_self_message(self):
        """Test message from participant to itself"""
        content = """
        sequenceDiagram
            participant Server

            Server->>Server: Process internally
            Server->>Server: Validate
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        self_messages = [m for m in diagram.messages
                         if m.from_participant == m.to_participant]
        assert len(self_messages) == 2


class TestComplexScenarios:
    """Test complex real-world scenarios"""

    def test_mixed_message_types(self):
        """Test diagram with all message types mixed"""
        content = """
        sequenceDiagram
            participant Client
            participant Server
            participant DB

            Client->>Server: HTTP Request
            activate Server
            Server->>DB: Query
            activate DB
            DB-->>Server: Result
            deactivate DB
            Server-->>Client: HTTP Response
            deactivate Server
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        sync_msgs = [m for m in diagram.messages if m.message_type == MessageType.SYNC]
        return_msgs = [m for m in diagram.messages if m.message_type == MessageType.RETURN]

        assert len(sync_msgs) > 0
        assert len(return_msgs) > 0
        assert len(diagram.activations) == 2

    def test_long_participant_names(self):
        """Test participants with long names"""
        content = """
        sequenceDiagram
            participant PaymentProcessingService
            participant FraudDetectionEngine
            participant DatabaseConnectionPool

            PaymentProcessingService->>FraudDetectionEngine: Check transaction
            FraudDetectionEngine->>DatabaseConnectionPool: Query history
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) == 3

    def test_special_chars_in_messages(self):
        """Test messages with special characters"""
        content = """
        sequenceDiagram
            participant API
            participant DB

            API->>DB: SELECT * FROM users WHERE id = 123
            DB-->>API: {"status": 200, "data": [...]}
            API->>DB: UPDATE users SET name = 'O''Brien'
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.messages) == 3
        assert any("SELECT" in m.label for m in diagram.messages)
        assert any("UPDATE" in m.label for m in diagram.messages)


class TestSequenceNumbers:
    """Test message sequencing"""

    def test_sequence_order(self):
        """Test that messages maintain correct sequence order"""
        content = """
        sequenceDiagram
            participant A
            participant B
            participant C

            A->>B: First
            B->>C: Second
            C->>A: Third
            A->>B: Fourth
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert diagram.messages[0].sequence_number == 1
        assert diagram.messages[1].sequence_number == 2
        assert diagram.messages[2].sequence_number == 3
        assert diagram.messages[3].sequence_number == 4


class TestLoopAndAltStructures:
    """Test loop and alternative structures"""

    def test_loop_statement(self):
        """Test loop block is parsed gracefully"""
        content = """
        sequenceDiagram
            participant Client
            participant Server

            loop Every 5 seconds
                Client->>Server: Ping
                Server-->>Client: Pong
            end
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        # Parser should handle loop gracefully
        assert len(diagram.messages) >= 2


class TestValidationIntegration:
    """Test integration with validation engine"""

    def test_unused_participant_detection(self):
        """Test that validation detects unused participants"""
        content = """
        sequenceDiagram
            participant A
            participant B
            participant UnusedParticipant

            A->>B: Message
            B-->>A: Response
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='sequence', format='mermaid')

        violations = result['violations']
        unused_violations = [v for v in violations if 'unused' in v.get('type', '').lower()]
        assert len(unused_violations) > 0

    def test_proper_request_response_pattern(self):
        """Test well-formed request-response passes validation"""
        content = """
        sequenceDiagram
            participant Client
            participant Server

            Client->>Server: Request
            activate Server
            Server-->>Client: Response
            deactivate Server
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='sequence', format='mermaid')

        violations = result['violations']
        critical_violations = [v for v in violations if v.get('severity') == 'critical']
        assert len(critical_violations) == 0


class TestErrorHandling:
    """Test parser error handling"""

    def test_invalid_syntax_raises_error(self):
        """Test that invalid syntax raises appropriate error"""
        content = """
        sequenceDiagram
            participant A
            A->>: Missing recipient
        """

        parser = MermaidSequenceDiagramParser()

        with pytest.raises(ValueError, match="Failed to parse"):
            diagram = parser.parse(content)

    def test_empty_diagram(self):
        """Test handling of empty diagram"""
        content = """
        sequenceDiagram
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) == 0
        assert len(diagram.messages) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])


class TestRealWorldEcommerce:
    """Test E-commerce order flow with sequence diagrams"""

    def test_complete_order_flow(self):
        """Test complete e-commerce order processing flow"""
        content = """
        sequenceDiagram
            participant Customer
            participant WebUI
            participant OrderService
            participant InventoryService
            participant PaymentService
            participant ShippingService
            participant NotificationService

            Customer->>WebUI: Browse products
            WebUI->>InventoryService: Check availability
            InventoryService-->>WebUI: Product available
            WebUI-->>Customer: Display product

            Customer->>WebUI: Add to cart
            Customer->>WebUI: Proceed to checkout

            WebUI->>OrderService: Create order
            activate OrderService
            OrderService->>InventoryService: Reserve stock
            InventoryService-->>OrderService: Stock reserved

            OrderService->>PaymentService: Process payment
            activate PaymentService
            PaymentService-->>OrderService: Payment successful
            deactivate PaymentService

            OrderService->>ShippingService: Schedule shipment
            ShippingService-->>OrderService: Shipment scheduled

            OrderService->>NotificationService: Send confirmation
            NotificationService-->>Customer: Order confirmation email
            deactivate OrderService

            OrderService-->>WebUI: Order complete
            WebUI-->>Customer: Show success page
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        # Verify participants
        assert len(diagram.participants) >= 7, f"Expected at least 7 participants, got {len(diagram.participants)}"

        participant_names = [p.name for p in diagram.participants]
        assert 'Customer' in participant_names
        assert 'OrderService' in participant_names
        assert 'PaymentService' in participant_names

        # Verify messages
        assert len(diagram.messages) >= 15, f"Expected at least 15 messages, got {len(diagram.messages)}"

        # Verify message types
        sync_messages = [m for m in diagram.messages if m.message_type == MessageType.SYNC]
        return_messages = [m for m in diagram.messages if m.message_type == MessageType.RETURN]

        assert len(sync_messages) > 0, "Should have synchronous messages"
        assert len(return_messages) > 0, "Should have return messages"

        # Verify activations
        assert len(diagram.activations) >= 2, "Should have activation boxes"

    def test_payment_flow_with_error_handling(self):
        """Test payment processing with error scenarios"""
        content = """
        sequenceDiagram
            participant User
            participant PaymentUI
            participant PaymentService
            participant PaymentGateway
            participant FraudDetection
            participant Database

            User->>PaymentUI: Enter payment details
            PaymentUI->>PaymentService: Submit payment

            PaymentService->>FraudDetection: Check for fraud
            FraudDetection-->>PaymentService: No fraud detected

            PaymentService->>PaymentGateway: Process payment
            PaymentGateway-->>PaymentService: Payment declined

            PaymentService->>Database: Log failed transaction
            PaymentService-->>PaymentUI: Payment failed
            PaymentUI-->>User: Show error message

            User->>PaymentUI: Retry with different card
            PaymentUI->>PaymentService: Submit payment retry
            PaymentService->>PaymentGateway: Process payment
            PaymentGateway-->>PaymentService: Payment successful
            PaymentService->>Database: Save transaction
            PaymentService-->>PaymentUI: Payment success
            PaymentUI-->>User: Show confirmation
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) >= 6
        assert len(diagram.messages) >= 14


class TestRealWorldAuthentication:
    """Test authentication and authorization flows"""

    def test_oauth2_login_flow(self):
        """Test OAuth2 authentication flow"""
        content = """
        sequenceDiagram
            actor User
            participant ClientApp
            participant AuthServer
            participant ResourceServer
            participant Database

            User->>ClientApp: Click Login
            ClientApp->>AuthServer: Authorization request
            AuthServer-->>User: Show login page

            User->>AuthServer: Enter credentials
            AuthServer->>Database: Verify credentials
            Database-->>AuthServer: Credentials valid

            AuthServer->>AuthServer: Generate token
            AuthServer-->>ClientApp: Authorization code

            ClientApp->>AuthServer: Exchange code for token
            AuthServer-->>ClientApp: Access token

            ClientApp->>ResourceServer: Request data with token
            ResourceServer->>AuthServer: Validate token
            AuthServer-->>ResourceServer: Token valid
            ResourceServer-->>ClientApp: Protected data
            ClientApp-->>User: Display data
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        # Verify actor vs participant
        user = next(p for p in diagram.participants if p.name == 'User')
        assert user.stereotype == 'actor'

        # Verify self-messages (AuthServer to itself)
        self_messages = [m for m in diagram.messages if m.from_participant == m.to_participant]
        assert len(self_messages) >= 1, "Should have self-message for token generation"

    def test_two_factor_authentication(self):
        """Test 2FA authentication flow"""
        content = """
        sequenceDiagram
            participant User
            participant LoginUI
            participant AuthService
            participant SMSService
            participant Database

            User->>LoginUI: Enter username/password
            LoginUI->>AuthService: Authenticate
            AuthService->>Database: Verify credentials
            Database-->>AuthService: Valid credentials

            AuthService->>SMSService: Send 2FA code
            SMSService-->>User: SMS with code

            User->>LoginUI: Enter 2FA code
            LoginUI->>AuthService: Verify 2FA code
            AuthService->>Database: Check code validity
            Database-->>AuthService: Code valid

            AuthService->>AuthService: Create session
            AuthService-->>LoginUI: Authentication success
            LoginUI-->>User: Redirect to dashboard
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) == 5
        assert any(m.to_participant == 'SMSService' for m in diagram.messages)


class TestRealWorldMicroservices:
    """Test microservices communication patterns"""

    def test_saga_pattern_distributed_transaction(self):
        """Test Saga pattern for distributed transactions"""
        content = """
        sequenceDiagram
            participant OrderService
            participant PaymentService
            participant InventoryService
            participant ShippingService
            participant EventBus

            Note over OrderService: Saga Orchestrator

            OrderService->>EventBus: OrderCreated event
            EventBus->>PaymentService: Process payment
            PaymentService-->>EventBus: PaymentProcessed

            EventBus->>InventoryService: Reserve inventory
            InventoryService-->>EventBus: InventoryReserved

            EventBus->>ShippingService: Schedule shipment
            ShippingService-->>EventBus: ShipmentScheduled

            EventBus-->>OrderService: All steps completed
            OrderService->>OrderService: Mark order complete

            Note over OrderService: Order successfully processed
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        # Verify notes
        assert len(diagram.notes) >= 2, f"Expected at least 2 notes, got {len(diagram.notes)}"

        # Verify EventBus is central coordinator
        event_bus_messages = [m for m in diagram.messages if
                              m.from_participant == 'EventBus' or m.to_participant == 'EventBus']
        assert len(event_bus_messages) >= 6

    def test_circuit_breaker_pattern(self):
        """Test circuit breaker failure handling"""
        content = """
        sequenceDiagram
            participant ServiceA
            participant CircuitBreaker
            participant ServiceB
            participant FallbackCache

            ServiceA->>CircuitBreaker: Call ServiceB
            CircuitBreaker->>ServiceB: Forward request
            ServiceB-->>CircuitBreaker: Timeout
            CircuitBreaker->>CircuitBreaker: Record failure

            ServiceA->>CircuitBreaker: Call ServiceB
            CircuitBreaker->>ServiceB: Forward request
            ServiceB-->>CircuitBreaker: Timeout
            CircuitBreaker->>CircuitBreaker: Circuit opens

            Note over CircuitBreaker: Circuit is OPEN

            ServiceA->>CircuitBreaker: Call ServiceB
            CircuitBreaker->>FallbackCache: Get cached data
            FallbackCache-->>CircuitBreaker: Cached response
            CircuitBreaker-->>ServiceA: Fallback response

            Note over ServiceA: Degraded mode active
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) == 4
        assert len(diagram.notes) >= 2


class TestRealWorldBankingTransactions:
    """Test banking transaction flows"""

    def test_money_transfer_with_validation(self):
        """Test money transfer with fraud detection"""
        content = """
        sequenceDiagram
            participant User
            participant BankingApp
            participant TransferService
            participant FraudDetection
            participant AccountService
            participant AuditLog

            User->>BankingApp: Initiate transfer
            BankingApp->>TransferService: Transfer request

            TransferService->>FraudDetection: Check transaction
            activate FraudDetection
            FraudDetection->>FraudDetection: Analyze pattern
            FraudDetection-->>TransferService: Approved
            deactivate FraudDetection

            TransferService->>AccountService: Debit source account
            activate AccountService
            AccountService->>AccountService: Check balance
            AccountService->>AccountService: Lock funds
            AccountService-->>TransferService: Debit successful

            TransferService->>AccountService: Credit destination
            AccountService-->>TransferService: Credit successful
            deactivate AccountService

            TransferService->>AuditLog: Log transaction
            TransferService-->>BankingApp: Transfer complete
            BankingApp-->>User: Show confirmation
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        # Verify complex activation patterns
        assert len(diagram.activations) >= 2

        # Verify audit logging
        audit_messages = [m for m in diagram.messages if m.to_participant == 'AuditLog']
        assert len(audit_messages) >= 1


class TestDesignPatterns:
    """Test common interaction patterns in sequence diagrams"""

    def test_observer_pattern_notification(self):
        """Test Observer pattern with multiple subscribers"""
        content = """
        sequenceDiagram
            participant Subject
            participant Observer1
            participant Observer2
            participant Observer3

            Note over Subject: State change occurs

            Subject->>Observer1: notify()
            activate Observer1
            Observer1->>Observer1: update()
            deactivate Observer1

            Subject->>Observer2: notify()
            activate Observer2
            Observer2->>Observer2: update()
            deactivate Observer2

            Subject->>Observer3: notify()
            activate Observer3
            Observer3->>Observer3: update()
            deactivate Observer3

            Note over Observer1,Observer3: All observers updated
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) == 4

        # Check for note spanning multiple participants
        multi_participant_notes = [n for n in diagram.notes if n.position == 'over']
        assert len(multi_participant_notes) >= 1

    def test_request_response_pattern(self):
        """Test synchronous request-response"""
        content = """
        sequenceDiagram
            participant Client
            participant Server
            participant Database

            Client->>Server: GET /users
            activate Server
            Server->>Database: SELECT * FROM users
            activate Database
            Database-->>Server: Result set
            deactivate Database
            Server-->>Client: 200 OK
            deactivate Server
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) == 3
        assert len(diagram.activations) == 2


class TestEdgeCasesAndComplexity:
    """Test parser robustness with edge cases"""

    def test_many_participants(self):
        """Test handling many participants"""
        content = """
        sequenceDiagram
            participant P1
            participant P2
            participant P3
            participant P4
            participant P5
            participant P6
            participant P7
            participant P8
            participant P9
            participant P10

            P1->>P2: msg1
            P2->>P3: msg2
            P3->>P4: msg3
            P4->>P5: msg4
            P5->>P6: msg5
            P6->>P7: msg6
            P7->>P8: msg7
            P8->>P9: msg8
            P9->>P10: msg9
            P10-->>P1: response
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) == 10
        assert len(diagram.messages) == 10

    def test_nested_activations(self):
        """Test deeply nested activation boxes"""
        content = """
        sequenceDiagram
            participant A
            participant B
            participant C

            A->>B: Call B
            activate B
            B->>C: Call C
            activate C
            C->>C: Process
            C-->>B: Return
            deactivate C
            B-->>A: Return
            deactivate B
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.activations) >= 2

    def test_long_message_labels(self):
        """Test very long message labels"""
        content = """
        sequenceDiagram
            participant Client
            participant Server

            Client->>Server: This is a very long message label that contains detailed information about the request including parameters, authentication tokens, and metadata
            Server-->>Client: This is an equally long response message with comprehensive data payload information
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        long_messages = [m for m in diagram.messages if len(m.label) > 50]
        assert len(long_messages) == 2

    def test_special_characters_in_labels(self):
        """Test special characters in message labels"""
        content = """
        sequenceDiagram
            participant API
            participant DB

            API->>DB: SELECT * FROM users WHERE email = 'user@example.com'
            DB-->>API: {"status": "success", "data": []}
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.messages) == 2
        assert any('@' in m.label for m in diagram.messages)


class TestRealWorldAPIInteractions:
    """Test real-world API interaction patterns"""

    def test_rest_api_crud_operations(self):
        """Test REST API CRUD sequence"""
        content = """
        sequenceDiagram
            actor User
            participant Frontend
            participant APIGateway
            participant UserService
            participant Database

            Note over User,Database: CREATE operation

            User->>Frontend: Fill registration form
            Frontend->>APIGateway: POST /api/users
            APIGateway->>UserService: CreateUser
            UserService->>Database: INSERT INTO users
            Database-->>UserService: User created
            UserService-->>APIGateway: 201 Created
            APIGateway-->>Frontend: User object
            Frontend-->>User: Show success

            Note over User,Database: READ operation

            User->>Frontend: View profile
            Frontend->>APIGateway: GET /api/users/123
            APIGateway->>UserService: GetUser(123)
            UserService->>Database: SELECT FROM users
            Database-->>UserService: User data
            UserService-->>APIGateway: 200 OK
            APIGateway-->>Frontend: User object
            Frontend-->>User: Display profile
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.notes) >= 2
        assert any('CREATE' in n.content for n in diagram.notes)
        assert any('READ' in n.content for n in diagram.notes)

    def test_websocket_realtime_communication(self):
        """Test WebSocket bi-directional communication"""
        content = """
        sequenceDiagram
            participant Client
            participant WebSocketServer
            participant MessageBroker
            participant OtherClients

            Client->>WebSocketServer: Connect
            WebSocketServer-->>Client: Connection established

            loop Real-time updates
                Client->>WebSocketServer: Send message
                WebSocketServer->>MessageBroker: Publish
                MessageBroker->>OtherClients: Broadcast
                OtherClients-->>Client: Receive message
            end

            Client->>WebSocketServer: Disconnect
            WebSocketServer-->>Client: Connection closed
        """

        parser = MermaidSequenceDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.participants) == 4
        # Loop statement should be handled gracefully


class TestValidationIntegration:
    """Test validation engine integration with Mermaid sequence diagrams"""

    def test_validation_detects_issues(self):
        """Test validation works with Mermaid format"""
        content = """
        sequenceDiagram
            participant A
            participant B
            participant C
            participant UnusedParticipant

            A->>B: Message 1
            B->>C: Message 2
            C-->>A: Response
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='sequence', format='mermaid')

        violations = result['violations']

        # Should detect unused participant
        unused_violations = [v for v in violations if 'unused' in v.get('type', '').lower()]
        assert len(unused_violations) > 0

    def test_proper_sequence_passes_validation(self):
        """Test well-designed sequence has fewer violations"""
        content = """
        sequenceDiagram
            participant Client
            participant Server
            participant Database

            Client->>Server: Request data
            activate Server
            Server->>Database: Query
            activate Database
            Database-->>Server: Results
            deactivate Database
            Server-->>Client: Response
            deactivate Server
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='sequence', format='mermaid')

        violations = result['violations']
        critical_violations = [v for v in violations if v.get('severity') == 'critical']

        # Should have no critical violations
        assert len(critical_violations) == 0, f"Found critical violations: {critical_violations}"


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])