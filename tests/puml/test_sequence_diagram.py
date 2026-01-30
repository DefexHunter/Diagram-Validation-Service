from app.schemas.sequence_diagram_schema import (
    SequenceDiagram, Participant, Message, MessageType
)
from app.validators.sequence_diagram_validators.message_validator import MessageValidator
from app.validators.sequence_diagram_validators.lifeline_validator import LifelineValidator
from app.parsers.puml.sequence_diagram_parser import SequenceDiagramParser

def test_simple_sequence_diagram():
    """Test parsing a simple sequence diagram"""
    content = """
    @startuml
    participant User
    participant System

    User -> System: login()
    System --> User: success
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.participants) == 2
    assert len(diagram.messages) == 2
    assert diagram.messages[0].label == "login()"
    assert diagram.messages[1].message_type == MessageType.RETURN


def test_actor_definition():
    """Test actor vs participant"""
    content = """
    @startuml
    actor User
    participant Database

    User -> Database: query
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.participants) == 2
    assert diagram.participants[0].stereotype == 'actor'
    assert diagram.participants[1].stereotype == 'participant'


def test_message_types():
    """Test different message arrow types"""
    content = """
    @startuml
    participant A
    participant B

    A -> B: sync message
    A ->> B: async message
    A --> B: return message
    A ->* B: create message
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.messages) == 4
    assert diagram.messages[0].message_type == MessageType.SYNC
    assert diagram.messages[1].message_type == MessageType.ASYNC
    assert diagram.messages[2].message_type == MessageType.RETURN
    assert diagram.messages[3].message_type == MessageType.CREATE


def test_notes():
    """Test note parsing"""
    content = """
    @startuml
    participant A

    note left A: This is a note
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.notes) == 1
    assert diagram.notes[0].position == 'left'
    assert diagram.notes[0].participant == 'A'


def test_complex_ecommerce_flow():
    """Test parsing complex e-commerce order flow with multiple participants"""
    content = """
    @startuml
    actor Customer
    participant WebUI
    participant OrderService
    participant InventoryService
    participant PaymentGateway
    participant ShippingService
    participant NotificationService
    participant Database

    Customer -> WebUI:  Browse products
    WebUI -> InventoryService: getProductDetails(productId)
    InventoryService -> Database: SELECT * FROM products
    Database --> InventoryService: product data
    InventoryService --> WebUI: product details
    WebUI --> Customer: display product info

    Customer -> WebUI: addToCart(productId, quantity)
    WebUI -> InventoryService: checkStock(productId, quantity)
    InventoryService -> Database: SELECT stock FROM inventory
    Database --> InventoryService:  stock level
    InventoryService --> WebUI: stock available
    WebUI --> Customer: item added to cart

    note right of PaymentGateway: Payment processed via Stripe
    note left of NotificationService:  Async notification
    note over OrderService: Order orchestration complete
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.participants) == 8
    assert len(diagram.messages) > 10
    assert len(diagram.notes) == 3

    # Check for actor stereotype
    customer = [p for p in diagram.participants if p.name == "Customer"]
    assert len(customer) == 1
    assert customer[0].stereotype == 'actor'


def test_async_message_type():
    """Test parsing async messages (->>)"""
    content = """
    @startuml
    participant WebService
    participant MessageQueue
    participant WorkerService

    WebService -> MessageQueue: enqueue(job)
    MessageQueue ->> WorkerService: async process job
    WorkerService --> MessageQueue: ack
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    # Find the async message
    async_messages = [m for m in diagram.messages if m.message_type == MessageType.ASYNC]
    assert len(async_messages) >= 1


def test_payment_failure_scenario():
    """Test error handling scenario with stock reservation rollback"""
    content = """
    @startuml
    actor Customer
    participant OrderService
    participant PaymentGateway
    participant InventoryService

    Customer -> OrderService:  placeOrder(items)
    OrderService -> InventoryService: reserveStock(items)
    InventoryService --> OrderService: reserved

    OrderService -> PaymentGateway: processPayment(amount)
    PaymentGateway --> OrderService: payment failed

    OrderService -> InventoryService:  releaseReservation()
    InventoryService --> OrderService: released

    OrderService --> Customer: order failed - payment declined
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.participants) == 4
    assert len(diagram.messages) == 8

    # Verify the failure flow is captured
    message_labels = [m.label for m in diagram.messages]
    assert any('failed' in label.lower() for label in message_labels)


def test_microservices_authentication():
    """Test microservices authentication pattern"""
    content = """
    @startuml
    actor User
    participant APIGateway
    participant AuthService
    participant UserService
    participant Database

    User -> APIGateway: POST /api/login
    APIGateway -> AuthService: authenticate(credentials)
    AuthService -> Database: SELECT * FROM users
    Database --> AuthService: user record
    AuthService --> APIGateway: JWT token
    APIGateway --> User: 200 OK {token}

    User -> APIGateway: GET /api/profile (with token)
    APIGateway -> AuthService: validateToken(token)
    AuthService --> APIGateway: valid
    APIGateway -> UserService: getUserProfile(userId)
    UserService -> Database: SELECT * FROM profiles
    Database --> UserService: profile data
    UserService --> APIGateway: profile
    APIGateway --> User: 200 OK {profile}
    @enduml
    """

    parser = SequenceDiagramParser()
    diagram = parser.parse(content)

    assert len(diagram.participants) == 5

    # Check for HTTP-style messages
    message_labels = [m.label for m in diagram.messages]
    assert any('POST' in label or 'GET' in label for label in message_labels)

def test_message_validator_empty_label():
    """Test that messages without labels are caught"""
    diagram = SequenceDiagram(
        name="test",
        participants=[
            Participant(name="A"),
            Participant(name="B")
        ],
        messages=[
            Message(from_participant="A", to_participant="B", label="")
        ]
    )

    validator = MessageValidator()
    violations = validator.validate(diagram)

    assert len(violations) > 0
    assert any(v['type'] == 'message_naming' for v in violations)


def test_message_validator_undefined_participant():
    """Test message validator detects undefined participants"""
    from app.validators.sequence_diagram_validators.message_validator import MessageValidator
    from app.schemas.sequence_diagram_schema import SequenceDiagram, Participant, Message, MessageType

    diagram = SequenceDiagram(
        name="test",
        participants=[Participant(name="Client")],
        messages=[
            Message(
                sequence_number=1,
                from_participant="Client",
                to_participant="UndefinedServer",  # Not in participants
                label="request",
                message_type=MessageType.SYNC
            )
        ]
    )

    validator = MessageValidator()
    violations = validator.validate(diagram)

    # The actual validator returns 'message_integrity' type
    integrity_violations = [v for v in violations if v.get('type') == 'message_integrity']

    assert len(
        integrity_violations) > 0, f"Expected message_integrity violations for undefined participant, got: {violations}"

    # Verify it's about the undefined participant
    assert any('UndefinedServer' in v.get('element', '') for v in integrity_violations), \
        f"Expected violation about UndefinedServer, got: {integrity_violations}"

def test_lifeline_validator_unused_participant():
    """Test unused participant detection"""
    diagram = SequenceDiagram(
        name="test",
        participants=[
            Participant(name="A"),
            Participant(name="B"),
            Participant(name="C")  # Unused
        ],
        messages=[
            Message(from_participant="A", to_participant="B", label="test")
        ]
    )

    validator = LifelineValidator()
    violations = validator.validate(diagram)

    assert len(violations) > 0
    assert any(v['type'] == 'unused_participant' for v in violations)


def test_lifeline_validator_duplicate_participant():
    """Test duplicate participant detection"""
    diagram = SequenceDiagram(
        name="test",
        participants=[
            Participant(name="A"),
            Participant(name="A")  # Duplicate
        ],
        messages=[]
    )

    validator = LifelineValidator()
    violations = validator.validate(diagram)

    assert len(violations) > 0
    assert any(v['type'] == 'duplicate_participant' for v in violations)


def test_complex_diagram_with_violations():
    """Test complex diagram with multiple validation issues"""
    diagram = SequenceDiagram(
        name="complex_with_violations",
        participants=[
            Participant(name="A"),
            Participant(name="B"),
            Participant(name="C"),
            Participant(name="D"),  # Unused
            Participant(name="A"),  # Duplicate
        ],
        messages=[
            Message(from_participant="A", to_participant="B", label="test1"),
            Message(from_participant="B", to_participant="E", label="test2"),  # Undefined participant
            Message(from_participant="A", to_participant="C", label=""),  # Empty label
        ]
    )

    # Test message validator
    message_validator = MessageValidator()
    message_violations = message_validator.validate(diagram)

    assert len(message_violations) >= 2  # Empty label + undefined participant

    # Test lifeline validator
    lifeline_validator = LifelineValidator()
    lifeline_violations = lifeline_validator.validate(diagram)

    assert len(lifeline_violations) >= 2  # Unused participant + duplicate


def test_self_messages():
    """Test messages from a participant to itself"""
    diagram = SequenceDiagram(
        name="self_message",
        participants=[
            Participant(name="Service")
        ],
        messages=[
            Message(from_participant="Service", to_participant="Service", label="internal process")
        ]
    )

    validator = MessageValidator()
    violations = validator.validate(diagram)

    # Self-messages should be valid
    assert all(v['type'] != 'message_integrity' for v in violations)


def test_return_message_pairing():
    """Test that return messages should pair with request messages"""
    diagram = SequenceDiagram(
        name="return_pairing",
        participants=[
            Participant(name="A"),
            Participant(name="B")
        ],
        messages=[
            Message(from_participant="A", to_participant="B", label="request", message_type=MessageType.SYNC),
            Message(from_participant="B", to_participant="A", label="response", message_type=MessageType.RETURN)
        ]
    )

    validator = MessageValidator()
    violations = validator.validate(diagram)

    # Properly paired messages should not create violations
    # Adjust based on your validator's return message pairing logic
    assert len(violations) == 0