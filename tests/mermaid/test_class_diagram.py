# tests/mermaid/test_class_diagram.py

import pytest
import time
from app.parsers.mermaid.mermaid_class_diagram_parser import MermaidClassDiagramParser
from app.core.validation_engine import ValidationEngine
from app.schemas.class_diagram_schema import RelationshipType


class TestRealWorldEcommerce:
    """Test E-commerce system with complex architecture"""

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

    def test_ecommerce_full_system(self):
        """Test complete e-commerce platform with multiple layers"""
        content = """
        classDiagram
            class OrderController {
                -OrderService orderService
                -PaymentService paymentService
                +createOrder(OrderRequest request) OrderResponse
                +getOrderStatus(String orderId) OrderStatus
                +cancelOrder(String orderId) bool
            }

            class ProductController {
                -ProductService productService
                -InventoryService inventoryService
                +getProduct(String productId) Product
                +searchProducts(SearchCriteria criteria) List
                +updateProduct(String productId, ProductDTO dto) Product
            }

            class OrderService {
                -OrderRepository orderRepo
                -InventoryService inventoryService
                -PaymentService paymentService
                -NotificationService notificationService
                +processOrder(Order order) OrderResult
                +validateOrder(Order order) ValidationResult
                +calculateTotal(Order order) Money
            }

            class PaymentService {
                -PaymentGateway gateway
                -TransactionRepository transactionRepo
                +processPayment(Payment payment) PaymentResult
                +refundPayment(String transactionId) RefundResult
                +validatePaymentMethod(PaymentMethod method) bool
            }

            class InventoryService {
                -InventoryRepository inventoryRepo
                -WarehouseService warehouseService
                +checkStock(String productId, int quantity) bool
                +reserveStock(String productId, int quantity) Reservation
                +releaseStock(String reservationId) bool
            }

            class Order {
                -String orderId
                -Customer customer
                -List items
                -Money totalAmount
                -OrderStatus status
                -DateTime createdAt
                +addItem(OrderItem item) void
                +removeItem(String itemId) void
                +calculateTotal() Money
                +validate() bool
            }

            class OrderItem {
                -String itemId
                -Product product
                -int quantity
                -Money unitPrice
                -Money subtotal
                +calculateSubtotal() Money
            }

            class Product {
                -String productId
                -String name
                -String description
                -Money price
                -Category category
                -int stockQuantity
                +updatePrice(Money newPrice) void
                +isAvailable() bool
            }

            class Customer {
                -String customerId
                -String email
                -String name
                -List addresses
                -List paymentMethods
                +addAddress(Address address) void
                +getDefaultPaymentMethod() PaymentMethod
            }

            class OrderRepository {
                +save(Order order) Order
                +findById(String orderId) Order
                +findByCustomerId(String customerId) List
                +update(Order order) Order
            }

            class ProductRepository {
                +save(Product product) Product
                +findById(String productId) Product
                +findByCategory(Category category) List
                +search(SearchCriteria criteria) List
            }

            OrderController --> OrderService
            OrderController --> PaymentService
            ProductController --> ProductService
            ProductController --> InventoryService
            OrderService --> OrderRepository
            OrderService --> InventoryService
            OrderService --> PaymentService
            PaymentService --> TransactionRepository
            InventoryService --> InventoryRepository
            Order *-- OrderItem
            Order --> Customer
            OrderItem --> Product
            Customer *-- Address
            Customer *-- PaymentMethod
            OrderRepository ..> Order
            ProductRepository ..> Product
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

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
        classDiagram
            class OrderProcessor {
                +processOrder() void
                +validatePayment() void
                +checkInventory() void
                +calculateShipping() void
                +applyDiscount() void
                +sendEmail() void
                +updateDatabase() void
                +logTransaction() void
                +notifyWarehouse() void
                +generateInvoice() void
                +updateMetrics() void
                +sendSMS() void
            }
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='mermaid')

        violations = result['violations']

        # Should detect god class / too many responsibilities
        assert len(violations) > 0


class TestRealWorldBanking:
    """Test banking system with security and compliance patterns"""

    def test_banking_system_architecture(self):
        """Test banking system with proper separation of concerns"""
        content = """
        classDiagram
            class AuthenticationService {
                -TokenManager tokenManager
                -UserRepository userRepository
                -AuditLogger auditLogger
                +authenticate(Credentials credentials) AuthToken
                +validateToken(String token) bool
                +logout(String token) void
                +changePassword(String userId, String newPassword) bool
            }

            class Account {
                -String accountNumber
                -String accountType
                -Money balance
                -Customer owner
                -AccountStatus status
                -DateTime createdDate
                +deposit(Money amount) Transaction
                +withdraw(Money amount) Transaction
                +getBalance() Money
                +freeze() void
                +unfreeze() void
            }

            class Customer {
                -String customerId
                -String fullName
                -String email
                +updateContactInfo(ContactInfo info) void
                +getAccounts() List
            }

            AuthenticationService --> UserRepository
            AuthenticationService --> AuditLogger
            Account --> Customer
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        # Verify critical security classes
        class_names = [c.name for c in diagram.classes]
        assert 'AuthenticationService' in class_names
        assert 'Account' in class_names
        assert 'Customer' in class_names

        # Verify Account has proper encapsulation
        account = next(c for c in diagram.classes if c.name == 'Account')
        assert len(account.attributes) >= 5
        assert len(account.methods) >= 3


class TestDesignPatterns:
    """Test common design patterns recognition"""

    def test_strategy_pattern(self):
        """Test Strategy design pattern"""
        content = """
        classDiagram
            class PaymentProcessor {
                -PaymentStrategy strategy
                +setStrategy(PaymentStrategy strategy) void
                +processPayment(Money amount) PaymentResult
            }

            class PaymentStrategy {
                +pay(Money amount) PaymentResult
                +validate() bool
            }

            class CreditCardStrategy {
                -String cardNumber
                -String cvv
                +pay(Money amount) PaymentResult
                +validate() bool
            }

            class PayPalStrategy {
                -String email
                -String apiKey
                +pay(Money amount) PaymentResult
                +validate() bool
            }

            class CryptoStrategy {
                -String walletAddress
                -String network
                +pay(Money amount) PaymentResult
                +validate() bool
            }

            PaymentProcessor --> PaymentStrategy
            PaymentStrategy <|-- CreditCardStrategy
            PaymentStrategy <|-- PayPalStrategy
            PaymentStrategy <|-- CryptoStrategy
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        # Verify inheritance hierarchy
        inheritances = [r for r in diagram.relationships if r.type == RelationshipType.INHERITANCE]
        assert len(inheritances) == 3, f"Expected 3 inheritance relationships, got {len(inheritances)}"

        # Verify strategy interface
        strategy = next(c for c in diagram.classes if c.name == 'PaymentStrategy')
        assert len(strategy.methods) >= 2

    def test_factory_pattern(self):
        """Test Factory design pattern"""
        content = """
        classDiagram
            class VehicleFactory {
                +createVehicle(String type) Vehicle
                +createLuxuryVehicle(String type) Vehicle
            }

            class Vehicle {
                +start() void
                +stop() void
                +getType() String
            }

            class Car {
                -String model
                -int doors
                +start() void
                +stop() void
                +getType() String
            }

            class Truck {
                -int capacity
                -String truckType
                +start() void
                +stop() void
                +getType() String
            }

            class Motorcycle {
                -bool hasSidecar
                +start() void
                +stop() void
                +getType() String
            }

            VehicleFactory ..> Vehicle
            Vehicle <|-- Car
            Vehicle <|-- Truck
            Vehicle <|-- Motorcycle
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        class_names = [c.name for c in diagram.classes]
        assert 'VehicleFactory' in class_names
        assert 'Vehicle' in class_names

        inheritances = [r for r in diagram.relationships if r.type == RelationshipType.INHERITANCE]
        assert len(inheritances) == 3

    def test_observer_pattern(self):
        """Test Observer design pattern"""
        content = """
        classDiagram
            class Subject {
                -List observers
                +attach(Observer observer) void
                +detach(Observer observer) void
                +notify() void
            }

            class Observer {
                +update(String message) void
            }

            class EmailObserver {
                -String emailAddress
                +update(String message) void
                +sendEmail(String message) void
            }

            class SMSObserver {
                -String phoneNumber
                +update(String message) void
                +sendSMS(String message) void
            }

            class PushNotificationObserver {
                -String deviceToken
                +update(String message) void
                +sendPush(String message) void
            }

            Subject --> Observer
            Observer <|-- EmailObserver
            Observer <|-- SMSObserver
            Observer <|-- PushNotificationObserver
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        subject = next(c for c in diagram.classes if c.name == 'Subject')
        assert len(subject.methods) == 3


class TestEdgeCasesAndStress:
    """Test parser robustness with edge cases"""

    def test_very_long_class_names(self):
        """Test handling of very long identifiers"""
        content = """
        classDiagram
            class VeryLongClassNameThatRepresentsAComplexBusinessEntityInEnterpriseApplication {
                +veryLongMethodNameThatDoesComplexBusinessLogicOperation() void
            }
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)
        assert len(diagram.classes) == 1

    def test_many_relationships(self):
        """Test handling of many relationships"""
        content = """
        classDiagram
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
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)
        assert len(diagram.relationships) == 10

    def test_deeply_nested_inheritance(self):
        """Test deep inheritance hierarchies"""
        content = """
        classDiagram
            class Level1
            class Level2
            class Level3
            class Level4
            class Level5

            Level1 <|-- Level2
            Level2 <|-- Level3
            Level3 <|-- Level4
            Level4 <|-- Level5
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        inheritances = [r for r in diagram.relationships if r.type == RelationshipType.INHERITANCE]
        assert len(inheritances) == 4

    def test_mixed_relationship_types(self):
        """Test all relationship types in one diagram"""
        content = """
        classDiagram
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
        """

        parser = MermaidClassDiagramParser()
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
        classDiagram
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
                +method1() void
                +method2() void
                +method3() void
                +method4() void
                +method5() void
                +method6() void
                +method7() void
                +method8() void
            }
        """

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        data_class = diagram.classes[0]
        assert len(data_class.attributes) >= 10
        assert len(data_class.methods) >= 8


class TestProductionValidation:
    """Test validation works correctly on production-like diagrams"""

    def test_detect_circular_dependencies(self):
        """Test detection of circular dependencies"""
        content = """
        classDiagram
            class ServiceA {
                -ServiceB serviceB
                +doSomething() void
            }

            class ServiceB {
                -ServiceC serviceC
                +doSomething() void
            }

            class ServiceC {
                -ServiceA serviceA
                +doSomething() void
            }

            ServiceA --> ServiceB
            ServiceB --> ServiceC
            ServiceC --> ServiceA
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='mermaid')

        # Should detect circular dependency
        violations = result['violations']
        circular_violations = [v for v in violations if 'circular' in v.get('type', '').lower() or
                               'cycle' in v.get('type', '').lower()]
        assert len(circular_violations) > 0

    def test_proper_layered_architecture(self):
        """Test well-designed layered architecture passes validation"""
        content = """
        classDiagram
            class UserController {
                -UserService userService
                +createUser(UserDTO dto) User
                +getUser(String id) User
            }

            class UserService {
                -UserRepository userRepository
                +createUser(User user) User
                +findById(String id) User
            }

            class UserRepository {
                +save(User user) User
                +findById(String id) User
            }

            class User {
                -String id
                -String name
                -String email
            }

            UserController --> UserService
            UserService --> UserRepository
            UserRepository ..> User
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='mermaid')

        # Well-designed architecture should have fewer violations
        violations = result['violations']
        critical_violations = [v for v in violations if v.get('severity') == 'critical']
        assert len(critical_violations) == 0


class TestPerformance:
    """Test parser performance with large diagrams"""

    def test_large_diagram_parsing_speed(self):
        """Test parsing performance with 50+ classes"""
        # Generate large diagram
        classes = []
        relationships = []

        classes.append("classDiagram")

        # Create 50 classes with 5 methods each
        for i in range(50):
            classes.append(f"""
            class Service{i} {{
                +method1() void
                +method2() void
                +method3() void
                +method4() void
                +method5() void
            }}
            """)

        # Create relationships
        for i in range(49):
            relationships.append(f"Service{i} --> Service{i + 1}")

        content = '\n'.join(classes + relationships)

        parser = MermaidClassDiagramParser()

        start_time = time.time()
        diagram = parser.parse(content)
        end_time = time.time()

        parse_time = end_time - start_time

        assert len(diagram.classes) == 50
        assert len(diagram.relationships) == 49
        assert parse_time < 2.0, f"Parsing took {parse_time:.2f}s, should be < 2s"

    def test_validation_performance(self):
        """Test validation performance on large diagram"""
        content = """
        classDiagram
        """

        # Add 30 classes
        for i in range(30):
            content += f"""
            class Entity{i} {{
                +String field1
                +String field2
                +int value
                +method1() void
                +method2() void
            }}
            """

        # Add relationships
        for i in range(29):
            content += f"\nEntity{i} --> Entity{i + 1}"

        engine = ValidationEngine()

        start_time = time.time()
        result = engine.validate(content, diagram_type='class', format='mermaid')
        end_time = time.time()

        validation_time = end_time - start_time

        assert validation_time < 5.0, f"Validation took {validation_time:.2f}s, should be < 5s"

    def test_memory_efficiency(self):
        """Test memory doesn't explode with large diagrams"""
        import sys

        content = "classDiagram\n"

        # Create 100 simple classes
        for i in range(100):
            content += f"class C{i}\n"

        parser = MermaidClassDiagramParser()
        diagram = parser.parse(content)

        # Check diagram size is reasonable
        diagram_size = sys.getsizeof(diagram)
        assert diagram_size < 10_000_000, f"Diagram size {diagram_size} bytes is too large"


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])