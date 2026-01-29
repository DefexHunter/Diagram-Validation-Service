# tests/puml/test_plantuml_production_ready.py

import pytest
from app.parsers.puml.class_diagram_parser import ClassDiagramParser
from app.core.validation_engine import ValidationEngine
from app.schemas.class_diagram_schema import RelationshipType


class TestRealWorldEcommerce:
    """Test E-commerce system with complex architecture"""

    def test_ecommerce_full_system(self):
        """Test complete e-commerce platform with multiple layers"""
        content = """
        @startuml
        ' Controllers Layer
        class OrderController {
            -OrderService orderService
            -PaymentService paymentService
            +createOrder(OrderRequest request) : OrderResponse
            +getOrderStatus(String orderId) : OrderStatus
            +cancelOrder(String orderId) : bool
        }

        class ProductController {
            -ProductService productService
            -InventoryService inventoryService
            +getProduct(String productId) : Product
            +searchProducts(SearchCriteria criteria) : List
            +updateProduct(String productId, ProductDTO dto) : Product
        }

        ' Service Layer
        class OrderService {
            -OrderRepository orderRepo
            -InventoryService inventoryService
            -PaymentService paymentService
            -NotificationService notificationService
            +processOrder(Order order) : OrderResult
            +validateOrder(Order order) : ValidationResult
            +calculateTotal(Order order) : Money
        }

        class PaymentService {
            -PaymentGateway gateway
            -TransactionRepository transactionRepo
            +processPayment(Payment payment) : PaymentResult
            +refundPayment(String transactionId) : RefundResult
            +validatePaymentMethod(PaymentMethod method) : bool
        }

        class InventoryService {
            -InventoryRepository inventoryRepo
            -WarehouseService warehouseService
            +checkStock(String productId, int quantity) : bool
            +reserveStock(String productId, int quantity) : Reservation
            +releaseStock(String reservationId) : bool
        }

        ' Domain Layer
        class Order {
            -String orderId
            -Customer customer
            -List items
            -Money totalAmount
            -OrderStatus status
            -DateTime createdAt
            +addItem(OrderItem item) : void
            +removeItem(String itemId) : void
            +calculateTotal() : Money
            +validate() : bool
        }

        class OrderItem {
            -String itemId
            -Product product
            -int quantity
            -Money unitPrice
            -Money subtotal
            +calculateSubtotal() : Money
        }

        class Product {
            -String productId
            -String name
            -String description
            -Money price
            -Category category
            -int stockQuantity
            +updatePrice(Money newPrice) : void
            +isAvailable() : bool
        }

        class Customer {
            -String customerId
            -String email
            -String name
            -List addresses
            -List paymentMethods
            +addAddress(Address address) : void
            +getDefaultPaymentMethod() : PaymentMethod
        }

        ' Repository Layer
        class OrderRepository {
            +save(Order order) : Order
            +findById(String orderId) : Order
            +findByCustomerId(String customerId) : List
            +update(Order order) : Order
        }

        class ProductRepository {
            +save(Product product) : Product
            +findById(String productId) : Product
            +findByCategory(Category category) : List
            +search(SearchCriteria criteria) : List
        }

        ' Relationships - Controllers to Services
        OrderController --> OrderService
        OrderController --> PaymentService
        ProductController --> ProductService
        ProductController --> InventoryService

        ' Relationships - Services to Repositories
        OrderService --> OrderRepository
        OrderService --> InventoryService
        OrderService --> PaymentService
        PaymentService --> TransactionRepository
        InventoryService --> InventoryRepository

        ' Relationships - Domain Aggregates
        Order *-- OrderItem
        Order --> Customer
        OrderItem --> Product
        Customer *-- Address
        Customer *-- PaymentMethod

        ' Repository Relationships
        OrderRepository ..> Order
        ProductRepository ..> Product
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        # DEBUG: Print all found classes
        print(f"\nFound {len(diagram.classes)} classes:")
        for cls in diagram.classes:
            print(f"  - {cls.name}")

        # Verify structure
        assert len(diagram.classes) >= 12, f"Expected at least 12 classes, got {len(diagram.classes)}"
        assert len(diagram.relationships) >= 15, f"Expected at least 15 relationships, got {len(diagram.relationships)}"

        # Verify key classes exist
        class_names = [c.name for c in diagram.classes]
        assert 'OrderController' in class_names
        assert 'OrderService' in class_names
        assert 'Order' in class_names
        assert 'OrderRepository' in class_names

        # Verify OrderService has multiple methods
        order_service = next(c for c in diagram.classes if c.name == 'OrderService')
        assert len(order_service.methods) >= 3

        # Verify relationships
        compositions = [r for r in diagram.relationships if r.type == RelationshipType.COMPOSITION]
        assert len(compositions) >= 3, f"Expected at least 3 compositions, got {len(compositions)}"

        dependencies = [r for r in diagram.relationships if r.type == RelationshipType.DEPENDENCY]
        assert len(dependencies) >= 2, f"Expected at least 2 dependencies, got {len(dependencies)}"

    def test_ecommerce_validation(self):
        """Test validation detects issues in e-commerce system"""
        content = """
        @startuml
        class OrderProcessor {
            +processOrder() : void
            +validatePayment() : void
            +checkInventory() : void
            +calculateShipping() : void
            +applyDiscount() : void
            +sendEmail() : void
            +updateDatabase() : void
            +logTransaction() : void
            +notifyWarehouse() : void
            +generateInvoice() : void
            +updateMetrics() : void
            +sendSMS() : void
        }
        @enduml
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='plantuml')

        violations = result['violations']

        # Should detect god class / too many responsibilities
        assert len(violations) > 0


class TestRealWorldBanking:
    """Test banking system with security and compliance patterns"""

    def test_banking_system_architecture(self):
        """Test banking system with proper separation of concerns"""
        content = """
        @startuml
        ' Security Layer
        class AuthenticationService {
            -TokenManager tokenManager
            -UserRepository userRepository
            -AuditLogger auditLogger
            +authenticate(Credentials credentials) : AuthToken
            +validateToken(String token) : bool
            +logout(String token) : void
            +changePassword(String userId, String newPassword) : bool
        }

        class AuthorizationService {
            -RoleRepository roleRepository
            -PermissionChecker permissionChecker
            +checkPermission(String userId, String permission) : bool
            +getRoles(String userId) : List
            +hasRole(String userId, String role) : bool
        }

        ' Core Banking
        class Account {
            -String accountNumber
            -String accountType
            -Money balance
            -Customer owner
            -AccountStatus status
            -DateTime createdDate
            +deposit(Money amount) : Transaction
            +withdraw(Money amount) : Transaction
            +getBalance() : Money
            +freeze() : void
            +unfreeze() : void
        }

        class Transaction {
            -String transactionId
            -Account sourceAccount
            -Account destinationAccount
            -Money amount
            -TransactionType type
            -TransactionStatus status
            -DateTime timestamp
            +execute() : bool
            +rollback() : bool
            +validate() : bool
        }

        class TransactionService {
            -TransactionRepository transactionRepo
            -AccountRepository accountRepo
            -FraudDetectionService fraudService
            -NotificationService notificationService
            +transfer(String fromAccount, String toAccount, Money amount) : TransactionResult
            +validateTransaction(Transaction transaction) : ValidationResult
            +getTransactionHistory(String accountId) : List
        }

        class FraudDetectionService {
            -RuleEngine ruleEngine
            -MLModel fraudModel
            -BlacklistRepository blacklistRepo
            +checkTransaction(Transaction transaction) : FraudScore
            +flagSuspicious(String transactionId) : void
            +analyzePattern(String accountId) : RiskLevel
        }

        class Customer {
            -String customerId
            -String fullName
            -String ssn
            -String email
            -String phoneNumber
            -CustomerType type
            -KYCStatus kycStatus
            +updateContactInfo(ContactInfo info) : void
            +getAccounts() : List
        }

        ' Compliance & Audit
        class AuditLogger {
            -AuditRepository auditRepo
            +logAction(String userId, String action, String details) : void
            +logTransaction(Transaction transaction) : void
            +logSecurityEvent(SecurityEvent event) : void
            +generateAuditReport(DateTime start, DateTime end) : Report
        }

        class ComplianceService {
            -RegulationEngine regulationEngine
            -ReportingService reportingService
            +checkCompliance(Transaction transaction) : ComplianceResult
            +generateRegulatoryReport(ReportType type) : Report
            +checkAML(Customer customer) : AMLResult
        }

        ' Relationships
        AuthenticationService --> UserRepository
        AuthenticationService --> AuditLogger
        AuthorizationService --> RoleRepository

        Account --> Customer
        Account *-- Transaction

        TransactionService --> TransactionRepository
        TransactionService --> AccountRepository
        TransactionService --> FraudDetectionService
        TransactionService --> NotificationService

        FraudDetectionService --> RuleEngine
        FraudDetectionService --> BlacklistRepository

        ComplianceService --> RegulationEngine
        ComplianceService --> ReportingService

        AuditLogger --> AuditRepository
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        # Verify critical security classes
        class_names = [c.name for c in diagram.classes]
        assert 'AuthenticationService' in class_names
        assert 'AuthorizationService' in class_names
        assert 'FraudDetectionService' in class_names
        assert 'AuditLogger' in class_names
        assert 'ComplianceService' in class_names

        # Verify Account has proper encapsulation
        account = next(c for c in diagram.classes if c.name == 'Account')
        assert len(account.attributes) >= 5
        assert len(account.methods) >= 3


class TestRealWorldMicroservices:
    """Test microservices architecture patterns"""

    def test_microservices_with_events(self):
        """Test event-driven microservices architecture"""
        content = """
        @startuml
        ' API Gateway
        class APIGateway {
            -RateLimiter rateLimiter
            -AuthFilter authFilter
            -Router router
            +route(Request request) : Response
            +authenticate(Request request) : bool
            +rateLimit(String clientId) : bool
        }

        ' User Service
        class UserService {
            -UserRepository userRepo
            -EventPublisher eventPublisher
            +createUser(UserDTO dto) : User
            +updateUser(String userId, UserDTO dto) : User
            +getUser(String userId) : User
            +deleteUser(String userId) : void
        }

        class UserRepository {
            +save(User user) : User
            +findById(String userId) : User
            +findByEmail(String email) : User
        }

        ' Order Service
        class OrderService {
            -OrderRepository orderRepo
            -EventPublisher eventPublisher
            -UserServiceClient userClient
            +createOrder(OrderDTO dto) : Order
            +getOrder(String orderId) : Order
            +updateOrderStatus(String orderId, OrderStatus status) : void
        }

        class OrderRepository {
            +save(Order order) : Order
            +findById(String orderId) : Order
            +findByUserId(String userId) : List
        }

        ' Payment Service
        class PaymentService {
            -PaymentRepository paymentRepo
            -PaymentGateway gateway
            -EventPublisher eventPublisher
            +processPayment(PaymentDTO dto) : Payment
            +refund(String paymentId) : Refund
            +getPaymentStatus(String paymentId) : PaymentStatus
        }

        ' Event Bus
        class EventPublisher {
            -MessageBroker broker
            +publish(Event event) : void
            +publishBatch(List events) : void
        }

        class EventConsumer {
            -MessageBroker broker
            -EventHandler handler
            +subscribe(String topic) : void
            +consume(Event event) : void
        }

        class MessageBroker {
            +send(String topic, Message message) : void
            +receive(String topic) : Message
            +createQueue(String queueName) : Queue
        }

        ' Service Clients
        class UserServiceClient {
            -RestTemplate restTemplate
            -CircuitBreaker circuitBreaker
            +getUser(String userId) : User
            +validateUser(String userId) : bool
        }

        class OrderServiceClient {
            -RestTemplate restTemplate
            -CircuitBreaker circuitBreaker
            +getOrder(String orderId) : Order
        }

        ' Circuit Breaker Pattern
        class CircuitBreaker {
            -CircuitState state
            -FailureThreshold threshold
            +execute(Callable action) : Result
            +recordSuccess() : void
            +recordFailure() : void
            +getState() : CircuitState
        }

        ' Relationships
        APIGateway --> UserService
        APIGateway --> OrderService
        APIGateway --> PaymentService

        UserService --> UserRepository
        UserService --> EventPublisher

        OrderService --> OrderRepository
        OrderService --> EventPublisher
        OrderService --> UserServiceClient

        PaymentService --> PaymentRepository
        PaymentService --> EventPublisher

        EventPublisher --> MessageBroker
        EventConsumer --> MessageBroker

        UserServiceClient --> CircuitBreaker
        OrderServiceClient --> CircuitBreaker
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        # Verify microservices structure
        class_names = [c.name for c in diagram.classes]
        assert 'APIGateway' in class_names
        assert 'UserService' in class_names
        assert 'OrderService' in class_names
        assert 'PaymentService' in class_names
        assert 'EventPublisher' in class_names
        assert 'CircuitBreaker' in class_names

        # Verify event-driven patterns
        assert 'MessageBroker' in class_names
        assert 'EventConsumer' in class_names


class TestDesignPatterns:
    """Test common design patterns recognition"""

    def test_strategy_pattern(self):
        """Test Strategy design pattern"""
        content = """
        @startuml
        class PaymentProcessor {
            -PaymentStrategy strategy
            +setStrategy(PaymentStrategy strategy) : void
            +processPayment(Money amount) : PaymentResult
        }

        interface PaymentStrategy {
            +pay(Money amount) : PaymentResult
            +validate() : bool
        }

        class CreditCardStrategy {
            -String cardNumber
            -String cvv
            +pay(Money amount) : PaymentResult
            +validate() : bool
        }

        class PayPalStrategy {
            -String email
            -String apiKey
            +pay(Money amount) : PaymentResult
            +validate() : bool
        }

        class CryptoStrategy {
            -String walletAddress
            -String network
            +pay(Money amount) : PaymentResult
            +validate() : bool
        }

        PaymentProcessor --> PaymentStrategy
        PaymentStrategy <|-- CreditCardStrategy
        PaymentStrategy <|-- PayPalStrategy
        PaymentStrategy <|-- CryptoStrategy
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        # Verify inheritance hierarchy
        inheritances = [r for r in diagram.relationships if r.type == RelationshipType.INHERITANCE]
        assert len(inheritances) == 3, f"Expected 3 inheritance relationships, got {len(inheritances)}"

        # Verify interface
        strategy = next(c for c in diagram.classes if c.name == 'PaymentStrategy')
        assert strategy.is_interface == True
        assert len(strategy.methods) >= 2

    def test_factory_pattern(self):
        """Test Factory design pattern"""
        content = """
        @startuml
        class VehicleFactory {
            +createVehicle(String type) : Vehicle
            +createLuxuryVehicle(String type) : Vehicle
        }

        interface Vehicle {
            +start() : void
            +stop() : void
            +getType() : String
        }

        class Car {
            -String model
            -int doors
            +start() : void
            +stop() : void
            +getType() : String
        }

        class Truck {
            -int capacity
            -String truckType
            +start() : void
            +stop() : void
            +getType() : String
        }

        class Motorcycle {
            -bool hasSidecar
            +start() : void
            +stop() : void
            +getType() : String
        }

        VehicleFactory ..> Vehicle
        Vehicle <|-- Car
        Vehicle <|-- Truck
        Vehicle <|-- Motorcycle
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        class_names = [c.name for c in diagram.classes]
        assert 'VehicleFactory' in class_names
        assert 'Vehicle' in class_names

        inheritances = [r for r in diagram.relationships if r.type == RelationshipType.INHERITANCE]
        assert len(inheritances) == 3

    def test_observer_pattern(self):
        """Test Observer design pattern"""
        content = """
        @startuml
        class Subject {
            -List observers
            +attach(Observer observer) : void
            +detach(Observer observer) : void
            +notify() : void
        }

        interface Observer {
            +update(String message) : void
        }

        class EmailObserver {
            -String emailAddress
            +update(String message) : void
            +sendEmail(String message) : void
        }

        class SMSObserver {
            -String phoneNumber
            +update(String message) : void
            +sendSMS(String message) : void
        }

        class PushNotificationObserver {
            -String deviceToken
            +update(String message) : void
            +sendPush(String message) : void
        }

        Subject --> Observer
        Observer <|-- EmailObserver
        Observer <|-- SMSObserver
        Observer <|-- PushNotificationObserver
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        subject = next(c for c in diagram.classes if c.name == 'Subject')
        assert len(subject.methods) == 3

    def test_singleton_pattern(self):
        """Test Singleton design pattern"""
        content = """
        @startuml
        class DatabaseConnection {
            -DatabaseConnection instance
            -String connectionString
            -Connection connection
            -DatabaseConnection()
            +getInstance() : DatabaseConnection
            +connect() : void
            +disconnect() : void
            +executeQuery(String query) : ResultSet
        }
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        db_conn = diagram.classes[0]
        assert db_conn.name == 'DatabaseConnection'
        assert len(db_conn.methods) >= 4


class TestEdgeCasesAndStress:
    """Test parser robustness with edge cases"""

    def test_abstract_classes(self):
        """Test abstract class handling"""
        content = """
        @startuml
        abstract class Animal {
            -String name
            -int age
            +getName() : String
            +makeSound() : void
        }

        class Dog {
            +makeSound() : void
            +bark() : void
        }

        class Cat {
            +makeSound() : void
            +meow() : void
        }

        Animal <|-- Dog
        Animal <|-- Cat
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        animal = next(c for c in diagram.classes if c.name == 'Animal')
        assert animal.is_abstract == True

    def test_many_relationships(self):
        """Test handling of many relationships"""
        content = """
        @startuml
        class Hub
        class Spoke1
        class Spoke2
        class Spoke3
        class Spoke4
        class Spoke5
        class Spoke6
        class Spoke7
        class Spoke8
        class Spoke9
        class Spoke10

        Hub --> Spoke1
        Hub --> Spoke2
        Hub --> Spoke3
        Hub --> Spoke4
        Hub --> Spoke5
        Hub --> Spoke6
        Hub --> Spoke7
        Hub --> Spoke8
        Hub --> Spoke9
        Hub --> Spoke10
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)
        assert len(diagram.relationships) == 10

    def test_deeply_nested_inheritance(self):
        """Test deep inheritance hierarchies"""
        content = """
        @startuml
        class Level1
        class Level2
        class Level3
        class Level4
        class Level5

        Level1 <|-- Level2
        Level2 <|-- Level3
        Level3 <|-- Level4
        Level4 <|-- Level5
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        inheritances = [r for r in diagram.relationships if r.type == RelationshipType.INHERITANCE]
        assert len(inheritances) == 4

    def test_mixed_relationship_types(self):
        """Test all relationship types in one diagram"""
        content = """
        @startuml
        class A
        class B
        class C
        class D
        class E
        class F
        class G

        A <|-- B
        C *-- D
        E o-- F
        G --> A
        B ..> C
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        rel_types = [r.type for r in diagram.relationships]
        assert RelationshipType.INHERITANCE in rel_types
        assert RelationshipType.COMPOSITION in rel_types
        assert RelationshipType.AGGREGATION in rel_types
        assert RelationshipType.ASSOCIATION in rel_types
        assert RelationshipType.DEPENDENCY in rel_types

    def test_class_with_many_members(self):
        """Test class with many attributes and methods"""
        content = """
        @startuml
        class DataClass {
            +String field1
            +String field2
            +String field3
            +String field4
            +String field5
            +int value1
            +int value2
            +int value3
            +int value4
            +int value5
            +bool flag1
            +bool flag2
            +bool flag3
            +method1() : void
            +method2() : void
            +method3() : void
            +method4() : void
            +method5() : void
            +method6() : void
            +method7() : void
            +method8() : void
        }
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        data_class = diagram.classes[0]
        assert len(data_class.attributes) >= 10
        assert len(data_class.methods) >= 8

    def test_bidirectional_relationships(self):
        """Test bidirectional associations"""
        content = """
        @startuml
        class Student {
            -String studentId
            -Course courses
            +enrollInCourse(Course course) : void
        }

        class Course {
            -String courseId
            -Student students
            +addStudent(Student student) : void
        }

        Student "0..*" -- "0..*" Course
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        assert len(diagram.classes) == 2
        assert len(diagram.relationships) >= 1


class TestProductionValidation:
    """Test validation works correctly on production-like diagrams"""

    def test_detect_circular_dependencies(self):
        """Test detection of circular dependencies"""
        content = """
        @startuml
        class ServiceA {
            -ServiceB serviceB
            +doSomething() : void
        }

        class ServiceB {
            -ServiceC serviceC
            +doSomething() : void
        }

        class ServiceC {
            -ServiceA serviceA
            +doSomething() : void
        }

        ServiceA --> ServiceB
        ServiceB --> ServiceC
        ServiceC --> ServiceA
        @enduml
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='plantuml')

        # Should detect circular dependency
        violations = result['violations']
        circular_violations = [v for v in violations if 'circular' in v.get('type', '').lower() or
                               'cycle' in v.get('type', '').lower()]
        assert len(circular_violations) > 0

    def test_proper_layered_architecture(self):
        """Test well-designed layered architecture passes validation"""
        content = """
        @startuml
        class UserController {
            -UserService userService
            +createUser(UserDTO dto) : User
            +getUser(String id) : User
        }

        class UserService {
            -UserRepository userRepository
            +createUser(User user) : User
            +findById(String id) : User
        }

        class UserRepository {
            +save(User user) : User
            +findById(String id) : User
        }

        class User {
            -String id
            -String name
            -String email
        }

        UserController --> UserService
        UserService --> UserRepository
        UserRepository ..> User
        @enduml
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='plantuml')

        # Well-designed architecture should have fewer violations
        violations = result['violations']
        critical_violations = [v for v in violations if v.get('severity') == 'critical']
        assert len(critical_violations) == 0

    def test_solid_principles_compliance(self):
        """Test diagram following SOLID principles"""
        content = """
        @startuml
        ' Single Responsibility Principle
        class UserValidator {
            +validateEmail(String email) : bool
            +validatePassword(String password) : bool
        }

        class UserRepository {
            +save(User user) : User
            +findById(String id) : User
        }

        ' Interface Segregation Principle
        interface Readable {
            +read() : Data
        }

        interface Writable {
            +write(Data data) : void
        }

        ' Dependency Inversion Principle
        class UserService {
            -UserRepository repository
            -UserValidator validator
            +createUser(UserDTO dto) : User
        }

        UserService --> UserRepository
        UserService --> UserValidator
        @enduml
        """

        parser = ClassDiagramParser()
        diagram = parser.parse(content)

        # Should have clean separation of concerns
        assert len(diagram.classes) >= 4


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])