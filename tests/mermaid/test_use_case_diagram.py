# tests/test_mermaid_use_case_parser.py

import pytest
from app.parsers.mermaid.use_case_diagram_parser import MermaidUseCaseDiagramParser
from app.schemas.use_case_diagram_schema import (
    UseCaseDiagram, Actor, UseCase, UseCaseRelationship,
    ActorType, RelationType, SystemBoundary
)


class TestMermaidUseCaseDiagramParser:
    """Test suite for Mermaid Use Case Diagram Parser"""

    @pytest.fixture
    def parser(self):
        """Create parser instance for tests"""
        return MermaidUseCaseDiagramParser()

    def test_simple_use_case(self, parser):
        """Test parsing a simple use case diagram"""
        content = """
        useCaseDiagram
            actor User
            usecase Login
            User --> Login
        """

        diagram = parser.parse(content)

        assert isinstance(diagram, UseCaseDiagram)
        assert len(diagram.actors) == 1
        assert len(diagram.use_cases) == 1
        assert len(diagram.relationships) == 1

        assert diagram.actors[0].name == "User"
        assert diagram.use_cases[0].name == "Login"
        assert diagram.relationships[0].relation_type == RelationType.ASSOCIATION

    def test_multiple_actors_and_use_cases(self, parser):
        """Test multiple actors and use cases"""
        content = """
        useCaseDiagram
            actor Customer
            actor Admin
            usecase BrowseProducts
            usecase ManageInventory
            usecase Checkout

            Customer --> BrowseProducts
            Customer --> Checkout
            Admin --> ManageInventory
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 2
        assert len(diagram.use_cases) == 3
        assert len(diagram.relationships) == 3

    def test_quoted_names(self, parser):
        """Test use cases and actors with quoted names"""
        content = """
        useCaseDiagram
            actor "Online Customer"
            usecase "Browse Product Catalog"
            usecase "Add to Cart"

            "Online Customer" --> "Browse Product Catalog"
            "Online Customer" --> "Add to Cart"
        """

        diagram = parser.parse(content)

        assert diagram.actors[0].name == "Online Customer"
        assert diagram.use_cases[0].name == "Browse Product Catalog"
        assert diagram.use_cases[1].name == "Add to Cart"

    def test_include_relationship(self, parser):
        """Test include relationships"""
        content = """
        useCaseDiagram
            usecase Login
            usecase ValidateCredentials
            usecase LogAudit

            Login ..> ValidateCredentials : <<include>>
            Login ..> LogAudit : <<include>>
        """

        diagram = parser.parse(content)

        include_rels = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        assert len(include_rels) == 2

    def test_extend_relationship(self, parser):
        """Test extend relationships"""
        content = """
        useCaseDiagram
            usecase Checkout
            usecase ApplyDiscount

            ApplyDiscount ..> Checkout : <<extend>>
        """

        diagram = parser.parse(content)

        extend_rels = [r for r in diagram.relationships if r.relation_type == RelationType.EXTEND]
        assert len(extend_rels) == 1

    def test_generalization_relationship(self, parser):
        """Test generalization/inheritance relationships"""
        content = """
        useCaseDiagram
            actor User
            actor Admin
            actor Guest

            Admin --|> User
            Guest --|> User
        """

        diagram = parser.parse(content)

        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) == 2

    def test_system_boundary(self, parser):
        """Test system boundary"""
        content = """
        useCaseDiagram
            actor Customer

            boundary "Online Shopping System"
                usecase Login
                usecase BrowseProducts
                usecase Checkout
            end

            Customer --> Login
            Customer --> BrowseProducts
        """

        diagram = parser.parse(content)

        assert len(diagram.system_boundaries) == 1
        boundary = diagram.system_boundaries[0]
        assert boundary.name == "Online Shopping System"
        assert len(boundary.use_cases) == 3

    def test_system_actor_stereotype(self, parser):
        """Test system actors with stereotypes"""
        content = """
        useCaseDiagram
            actor Customer
            actor PaymentGateway <<system>>
            usecase ProcessPayment

            Customer --> ProcessPayment
            ProcessPayment --> PaymentGateway
        """

        diagram = parser.parse(content)

        payment_gateway = next(a for a in diagram.actors if a.name == "PaymentGateway")
        assert payment_gateway.actor_type == ActorType.SYSTEM

    def test_ecommerce_use_case(self, parser):
        """Test complete e-commerce use case diagram"""
        content = """
        useCaseDiagram
            actor Customer
            actor Admin
            actor PaymentSystem <<system>>
            actor ShippingSystem <<system>>

            boundary "E-Commerce Platform"
                usecase Register
                usecase Login
                usecase BrowseProducts
                usecase SearchProducts
                usecase AddToCart
                usecase Checkout
                usecase ProcessPayment
                usecase TrackOrder
                usecase ManageInventory
                usecase ManageOrders
            end

            %% Customer interactions
            Customer --> Register
            Customer --> Login
            Customer --> BrowseProducts
            Customer --> SearchProducts
            Customer --> AddToCart
            Customer --> Checkout
            Customer --> TrackOrder

            %% Admin interactions
            Admin --> Login
            Admin --> ManageInventory
            Admin --> ManageOrders

            %% Include relationships
            Checkout ..> ProcessPayment : <<include>>
            Register ..> Login : <<include>>

            %% System interactions
            ProcessPayment --> PaymentSystem
            TrackOrder --> ShippingSystem
        """

        diagram = parser.parse(content)

        # Verify structure
        assert len(diagram.actors) == 4
        assert len(diagram.use_cases) == 10
        assert len(diagram.system_boundaries) == 1

        # Verify actors
        customer = diagram.get_actor_by_name("Customer")
        assert customer is not None
        assert customer.actor_type == ActorType.HUMAN

        payment_system = diagram.get_actor_by_name("PaymentSystem")
        assert payment_system is not None
        assert payment_system.actor_type == ActorType.SYSTEM

    def test_banking_use_case(self, parser):
        """Test banking system use case diagram"""
        content = """
        useCaseDiagram
            actor Customer
            actor BankEmployee
            actor ATM <<system>>
            actor CoreBankingSystem <<system>>

            boundary "Banking System"
                usecase Login
                usecase CheckBalance
                usecase WithdrawCash
                usecase DepositCash
                usecase TransferMoney
                usecase OpenAccount
                usecase CloseAccount
                usecase ValidateIdentity
                usecase UpdateBalance
            end

            Customer --> Login
            Customer --> CheckBalance
            Customer --> WithdrawCash
            Customer --> DepositCash
            Customer --> TransferMoney

            BankEmployee --> OpenAccount
            BankEmployee --> CloseAccount

            WithdrawCash ..> ValidateIdentity : <<include>>
            WithdrawCash ..> UpdateBalance : <<include>>
            DepositCash ..> UpdateBalance : <<include>>
            TransferMoney ..> UpdateBalance : <<include>>

            UpdateBalance --> CoreBankingSystem
            CheckBalance --> CoreBankingSystem

            ATM --> WithdrawCash
            ATM --> CheckBalance
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 4
        assert len(diagram.use_cases) == 9

        # Verify include relationships
        include_rels = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        assert len(include_rels) >= 4

    def test_hospital_management_use_case(self, parser):
        """Test hospital management system"""
        content = """
        useCaseDiagram
            actor Patient
            actor Doctor
            actor Nurse
            actor Receptionist
            actor LabSystem <<system>>
            actor PharmacySystem <<system>>

            boundary "Hospital Management System"
                usecase RegisterPatient
                usecase BookAppointment
                usecase CheckIn
                usecase Diagnose
                usecase PrescribeMedicine
                usecase OrderLabTest
                usecase ViewLabResults
                usecase AdmitPatient
                usecase DischargePatient
                usecase UpdateMedicalRecord
            end

            Patient --> BookAppointment
            Patient --> CheckIn

            Receptionist --> RegisterPatient
            Receptionist --> BookAppointment
            Receptionist --> CheckIn

            Doctor --> Diagnose
            Doctor --> PrescribeMedicine
            Doctor --> OrderLabTest
            Doctor --> ViewLabResults
            Doctor --> AdmitPatient
            Doctor --> DischargePatient

            Nurse --> UpdateMedicalRecord
            Nurse --> AdmitPatient

            Diagnose ..> UpdateMedicalRecord : <<include>>
            PrescribeMedicine --> PharmacySystem
            OrderLabTest --> LabSystem
            ViewLabResults --> LabSystem
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 6
        assert len(diagram.use_cases) == 10

        # Verify system actors
        system_actors = [a for a in diagram.actors if a.actor_type == ActorType.SYSTEM]
        assert len(system_actors) == 2

    def test_library_management_use_case(self, parser):
        """Test library management system"""
        content = """
        useCaseDiagram
            actor Member
            actor Librarian
            actor Guest

            boundary "Library System"
                usecase Register
                usecase Login
                usecase SearchBooks
                usecase BorrowBook
                usecase ReturnBook
                usecase ReserveBook
                usecase RenewBook
                usecase PayFine
                usecase AddBook
                usecase RemoveBook
                usecase GenerateReport
            end

            Guest --> Register
            Guest --> SearchBooks

            Member --|> Guest
            Member --> Login
            Member --> BorrowBook
            Member --> ReturnBook
            Member --> ReserveBook
            Member --> RenewBook

            Librarian --> Login
            Librarian --> AddBook
            Librarian --> RemoveBook
            Librarian --> GenerateReport

            BorrowBook ..> Login : <<include>>
            ReturnBook ..> PayFine : <<extend>>
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 3

        # Verify generalization
        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) >= 1

    def test_empty_diagram(self, parser):
        """Test parsing an empty diagram"""
        content = """
        useCaseDiagram
        """

        diagram = parser.parse(content)

        assert isinstance(diagram, UseCaseDiagram)
        assert len(diagram.actors) == 0
        assert len(diagram.use_cases) == 0

    def test_supports_diagram_type(self, parser):
        """Test supports_diagram_type method"""
        assert parser.supports_diagram_type('usecase') is True
        assert parser.supports_diagram_type('use-case') is True
        assert parser.supports_diagram_type('use_case') is True
        assert parser.supports_diagram_type('USECASE') is True
        assert parser.supports_diagram_type('class') is False
        assert parser.supports_diagram_type('sequence') is False

    def test_diagram_serialization(self, parser):
        """Test that parsed diagram can be serialized to dict"""
        content = """
        useCaseDiagram
            actor User
            usecase Login
            usecase Logout
            User --> Login
            User --> Logout
        """

        diagram = parser.parse(content)
        diagram_dict = diagram.to_dict()

        assert 'name' in diagram_dict
        assert 'diagram_type' in diagram_dict
        assert 'actors' in diagram_dict
        assert 'use_cases' in diagram_dict
        assert 'relationships' in diagram_dict
        assert diagram_dict['diagram_type'] == 'usecase'

    def test_utility_methods(self, parser):
        """Test diagram utility methods"""
        content = """
        useCaseDiagram
            actor Customer
            usecase Login
            usecase Checkout
            Customer --> Login
            Login ..> Checkout : <<include>>
        """

        diagram = parser.parse(content)

        # Test get_actor_by_name
        customer = diagram.get_actor_by_name("Customer")
        assert customer is not None
        assert customer.name == "Customer"

        # Test get_usecase_by_name
        login = diagram.get_usecase_by_name("Login")
        assert login is not None
        assert login.name == "Login"

        # Test get_relationships_for_usecase
        login_rels = diagram.get_relationships_for_usecase("Login")
        assert len(login_rels) >= 1


class TestMermaidUseCaseDiagramParserComplex:
    """Complex real-world test scenarios for production readiness"""

    @pytest.fixture
    def parser(self):
        """Create parser instance for tests"""
        return MermaidUseCaseDiagramParser()

    def test_airline_reservation_system(self, parser):
        """Test airline reservation and booking system"""
        content = """
        useCaseDiagram
            actor Passenger
            actor TravelAgent
            actor Airline
            actor PaymentGateway <<system>>
            actor GDS <<system>>

            boundary "Airline Reservation System"
                usecase SearchFlights
                usecase SelectFlight
                usecase BookFlight
                usecase SelectSeats
                usecase AddBaggage
                usecase ProcessPayment
                usecase IssueTicket
                usecase CheckIn
                usecase CancelBooking
                usecase ModifyBooking
                usecase ManageInventory
                usecase UpdatePricing
            end

            %% Passenger interactions
            Passenger --> SearchFlights
            Passenger --> SelectFlight
            Passenger --> BookFlight
            Passenger --> SelectSeats
            Passenger --> CheckIn
            Passenger --> CancelBooking

            %% Travel Agent interactions
            TravelAgent --> SearchFlights
            TravelAgent --> BookFlight
            TravelAgent --> ModifyBooking
            TravelAgent --> CancelBooking

            %% Airline interactions
            Airline --> ManageInventory
            Airline --> UpdatePricing

            %% Include relationships
            BookFlight ..> SelectFlight : <<include>>
            BookFlight ..> ProcessPayment : <<include>>
            BookFlight ..> IssueTicket : <<include>>

            %% Extend relationships
            BookFlight ..> SelectSeats : <<extend>>
            BookFlight ..> AddBaggage : <<extend>>

            %% System interactions
            ProcessPayment --> PaymentGateway
            SearchFlights --> GDS
        """

        diagram = parser.parse(content)

        # Verify structure
        assert len(diagram.actors) == 5
        assert len(diagram.use_cases) == 12
        assert len(diagram.system_boundaries) == 1

        # Verify system actors
        system_actors = [a for a in diagram.actors if a.actor_type == ActorType.SYSTEM]
        assert len(system_actors) == 2

        # Verify include relationships
        include_rels = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        assert len(include_rels) >= 3

        # Verify extend relationships
        extend_rels = [r for r in diagram.relationships if r.relation_type == RelationType.EXTEND]
        assert len(extend_rels) >= 2

    def test_social_media_platform(self, parser):
        """Test social media platform use cases"""
        content = """
        useCaseDiagram
            actor User
            actor ContentCreator
            actor Moderator
            actor Administrator
            actor AnalyticsEngine <<system>>
            actor CDN <<system>>

            boundary "Social Media Platform"
                usecase Register
                usecase Login
                usecase CreatePost
                usecase UploadMedia
                usecase SharePost
                usecase LikePost
                usecase CommentOnPost
                usecase FollowUser
                usecase SendMessage
                usecase ReportContent
                usecase ModerateContent
                usecase BanUser
                usecase ViewAnalytics
                usecase ManageAds
            end

            %% User hierarchy
            ContentCreator --|> User
            Moderator --|> User

            %% User interactions
            User --> Register
            User --> Login
            User --> CreatePost
            User --> SharePost
            User --> LikePost
            User --> CommentOnPost
            User --> FollowUser
            User --> SendMessage
            User --> ReportContent

            %% Content Creator specific
            ContentCreator --> UploadMedia
            ContentCreator --> ViewAnalytics

            %% Moderator interactions
            Moderator --> ModerateContent
            Moderator --> BanUser

            %% Administrator interactions
            Administrator --> ManageAds

            %% Include relationships
            CreatePost ..> UploadMedia : <<include>>
            CreatePost ..> Login : <<include>>
            SharePost ..> Login : <<include>>

            %% System interactions
            UploadMedia --> CDN
            ViewAnalytics --> AnalyticsEngine
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 6
        assert len(diagram.use_cases) == 14

        # Verify generalization (inheritance)
        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) >= 2

    def test_hotel_management_system(self, parser):
        """Test hotel booking and management system"""
        content = """
        useCaseDiagram
            actor Guest
            actor RegisteredCustomer
            actor Receptionist
            actor Housekeeper
            actor Manager
            actor PaymentSystem <<system>>
            actor ChannelManager <<system>>

            boundary "Hotel Management System"
                usecase SearchRooms
                usecase CheckAvailability
                usecase BookRoom
                usecase ModifyReservation
                usecase CancelReservation
                usecase CheckIn
                usecase CheckOut
                usecase ProcessPayment
                usecase AssignRoom
                usecase UpdateRoomStatus
                usecase CleanRoom
                usecase GenerateReport
                usecase ManageInventory
                usecase SetPricing
            end

            %% Customer hierarchy
            RegisteredCustomer --|> Guest

            %% Guest interactions
            Guest --> SearchRooms
            Guest --> CheckAvailability
            Guest --> BookRoom

            %% Registered Customer interactions
            RegisteredCustomer --> ModifyReservation
            RegisteredCustomer --> CancelReservation

            %% Receptionist interactions
            Receptionist --> CheckIn
            Receptionist --> CheckOut
            Receptionist --> AssignRoom
            Receptionist --> ProcessPayment

            %% Housekeeper interactions
            Housekeeper --> UpdateRoomStatus
            Housekeeper --> CleanRoom

            %% Manager interactions
            Manager --> GenerateReport
            Manager --> ManageInventory
            Manager --> SetPricing

            %% Include relationships
            BookRoom ..> CheckAvailability : <<include>>
            BookRoom ..> ProcessPayment : <<include>>
            CheckIn ..> AssignRoom : <<include>>
            CheckOut ..> ProcessPayment : <<include>>

            %% System interactions
            ProcessPayment --> PaymentSystem
            SearchRooms --> ChannelManager
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 14

        # Verify customer hierarchy
        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) >= 1

    def test_online_learning_platform(self, parser):
        """Test e-learning platform with multiple user types"""
        content = """
        useCaseDiagram
            actor Student
            actor Instructor
            actor Administrator
            actor ContentReviewer
            actor PaymentGateway <<system>>
            actor VideoStreamingService <<system>>
            actor CertificationAuthority <<system>>

            boundary "Online Learning Platform"
                usecase Register
                usecase Login
                usecase BrowseCourses
                usecase EnrollCourse
                usecase WatchLecture
                usecase TakeQuiz
                usecase SubmitAssignment
                usecase ReceiveGrade
                usecase EarnCertificate
                usecase CreateCourse
                usecase UploadContent
                usecase GradeAssignment
                usecase ManageCurriculum
                usecase ReviewContent
                usecase ApproveContent
                usecase ProcessRefund
                usecase GenerateAnalytics
            end

            %% Student interactions
            Student --> Register
            Student --> Login
            Student --> BrowseCourses
            Student --> EnrollCourse
            Student --> WatchLecture
            Student --> TakeQuiz
            Student --> SubmitAssignment
            Student --> ReceiveGrade
            Student --> EarnCertificate

            %% Instructor interactions
            Instructor --> CreateCourse
            Instructor --> UploadContent
            Instructor --> GradeAssignment
            Instructor --> ManageCurriculum

            %% Content Reviewer interactions
            ContentReviewer --> ReviewContent
            ContentReviewer --> ApproveContent

            %% Administrator interactions
            Administrator --> ProcessRefund
            Administrator --> GenerateAnalytics

            %% Include relationships
            EnrollCourse ..> Login : <<include>>
            CreateCourse ..> UploadContent : <<include>>
            CreateCourse ..> ReviewContent : <<include>>

            %% Extend relationships
            ReceiveGrade ..> EarnCertificate : <<extend>>

            %% System interactions
            EnrollCourse --> PaymentGateway
            WatchLecture --> VideoStreamingService
            EarnCertificate --> CertificationAuthority
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 17
        assert len(diagram.system_boundaries) == 1

        # Verify system integrations
        system_actors = [a for a in diagram.actors if a.actor_type == ActorType.SYSTEM]
        assert len(system_actors) == 3

    def test_telecom_customer_service(self, parser):
        """Test telecommunications customer service system"""
        content = """
        useCaseDiagram
            actor Customer
            actor PremiumCustomer
            actor ServiceAgent
            actor TechnicalSupport
            actor BillingSystem <<system>>
            actor NetworkManagement <<system>>
            actor CRM <<system>>

            boundary "Telecom Customer Service"
                usecase ViewAccount
                usecase PayBill
                usecase ViewUsage
                usecase UpgradePlan
                usecase DowngradePlan
                usecase ReportIssue
                usecase TrackTicket
                usecase RequestCallback
                usecase ChatSupport
                usecase TroubleshootIssue
                usecase ScheduleTechnician
                usecase ProcessRefund
                usecase ActivateService
                usecase DeactivateService
                usecase TransferService
            end

            %% Customer hierarchy
            PremiumCustomer --|> Customer

            %% Customer interactions
            Customer --> ViewAccount
            Customer --> PayBill
            Customer --> ViewUsage
            Customer --> ReportIssue
            Customer --> TrackTicket
            Customer --> ChatSupport

            %% Premium Customer specific
            PremiumCustomer --> RequestCallback
            PremiumCustomer --> UpgradePlan

            %% Service Agent interactions
            ServiceAgent --> UpgradePlan
            ServiceAgent --> DowngradePlan
            ServiceAgent --> ProcessRefund
            ServiceAgent --> ActivateService
            ServiceAgent --> DeactivateService
            ServiceAgent --> TransferService

            %% Technical Support interactions
            TechnicalSupport --> TroubleshootIssue
            TechnicalSupport --> ScheduleTechnician

            %% Include relationships
            ReportIssue ..> TrackTicket : <<include>>
            UpgradePlan ..> ViewAccount : <<include>>
            DowngradePlan ..> ViewAccount : <<include>>

            %% Extend relationships
            TroubleshootIssue ..> ScheduleTechnician : <<extend>>

            %% System interactions
            PayBill --> BillingSystem
            ViewUsage --> NetworkManagement
            ViewAccount --> CRM
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 15

        # Verify customer hierarchy
        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) >= 1

    def test_food_delivery_platform(self, parser):
        """Test food delivery app use cases"""
        content = """
        useCaseDiagram
            actor Customer
            actor Restaurant
            actor DeliveryDriver
            actor PlatformAdmin
            actor PaymentGateway <<system>>
            actor MapService <<system>>
            actor NotificationService <<system>>

            boundary "Food Delivery Platform"
                usecase Register
                usecase Login
                usecase BrowseRestaurants
                usecase SearchFood
                usecase ViewMenu
                usecase AddToCart
                usecase PlaceOrder
                usecase TrackOrder
                usecase RateOrder
                usecase ProcessPayment
                usecase ManageMenu
                usecase AcceptOrder
                usecase PrepareOrder
                usecase PickupOrder
                usecase DeliverOrder
                usecase UpdateLocation
                usecase HandleDispute
                usecase GenerateRevenue
            end

            %% Customer interactions
            Customer --> Register
            Customer --> Login
            Customer --> BrowseRestaurants
            Customer --> SearchFood
            Customer --> ViewMenu
            Customer --> AddToCart
            Customer --> PlaceOrder
            Customer --> TrackOrder
            Customer --> RateOrder

            %% Restaurant interactions
            Restaurant --> ManageMenu
            Restaurant --> AcceptOrder
            Restaurant --> PrepareOrder

            %% Delivery Driver interactions
            DeliveryDriver --> PickupOrder
            DeliveryDriver --> DeliverOrder
            DeliveryDriver --> UpdateLocation

            %% Admin interactions
            PlatformAdmin --> HandleDispute
            PlatformAdmin --> GenerateRevenue

            %% Include relationships
            PlaceOrder ..> AddToCart : <<include>>
            PlaceOrder ..> ProcessPayment : <<include>>
            DeliverOrder ..> UpdateLocation : <<include>>

            %% Extend relationships
            DeliverOrder ..> RateOrder : <<extend>>

            %% System interactions
            ProcessPayment --> PaymentGateway
            TrackOrder --> MapService
            AcceptOrder --> NotificationService
            PickupOrder --> NotificationService
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 18

        # Verify all actors are created
        actor_names = [a.name for a in diagram.actors]
        assert "Customer" in actor_names
        assert "Restaurant" in actor_names
        assert "DeliveryDriver" in actor_names

    def test_real_estate_platform(self, parser):
        """Test real estate listing and management platform"""
        content = """
        useCaseDiagram
            actor Buyer
            actor Seller
            actor Agent
            actor PropertyManager
            actor Appraiser
            actor MortgageSystem <<system>>
            actor MLS <<system>>

            boundary "Real Estate Platform"
                usecase Register
                usecase Login
                usecase SearchProperties
                usecase FilterProperties
                usecase ViewProperty
                usecase ScheduleViewing
                usecase MakeOffer
                usecase ListProperty
                usecase UploadPhotos
                usecase SetPrice
                usecase ManageListing
                usecase ReviewOffer
                usecase AcceptOffer
                usecase NegotiatePrice
                usecase RequestAppraisal
                usecase GetAppraisal
                usecase ApplyMortgage
                usecase GenerateContract
            end

            %% Buyer interactions
            Buyer --> SearchProperties
            Buyer --> FilterProperties
            Buyer --> ViewProperty
            Buyer --> ScheduleViewing
            Buyer --> MakeOffer
            Buyer --> ApplyMortgage

            %% Seller interactions
            Seller --> ListProperty
            Seller --> UploadPhotos
            Seller --> SetPrice
            Seller --> ManageListing
            Seller --> ReviewOffer
            Seller --> AcceptOffer

            %% Agent interactions
            Agent --> ListProperty
            Agent --> ScheduleViewing
            Agent --> NegotiatePrice
            Agent --> GenerateContract

            %% Property Manager interactions
            PropertyManager --> ManageListing
            PropertyManager --> ScheduleViewing

            %% Appraiser interactions
            Appraiser --> GetAppraisal

            %% Include relationships
            ListProperty ..> UploadPhotos : <<include>>
            SearchProperties ..> FilterProperties : <<include>>
            MakeOffer ..> RequestAppraisal : <<include>>

            %% Extend relationships
            ReviewOffer ..> NegotiatePrice : <<extend>>
            AcceptOffer ..> GenerateContract : <<extend>>

            %% System interactions
            SearchProperties --> MLS
            ApplyMortgage --> MortgageSystem
            GetAppraisal --> MLS
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 18

        # Verify include relationships
        include_rels = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        assert len(include_rels) >= 3

    def test_fitness_tracking_app(self, parser):
        """Test fitness and health tracking application"""
        content = """
        useCaseDiagram
            actor User
            actor PremiumUser
            actor Trainer
            actor Nutritionist
            actor HealthDataAPI <<system>>
            actor WearableDevice <<system>>

            boundary "Fitness Tracking App"
                usecase Register
                usecase Login
                usecase LogWorkout
                usecase TrackSteps
                usecase MonitorHeartRate
                usecase SetGoals
                usecase ViewProgress
                usecase LogMeals
                usecase TrackCalories
                usecase GetWorkoutPlan
                usecase GetMealPlan
                usecase JoinChallenge
                usecase ShareProgress
                usecase CreateWorkoutPlan
                usecase CreateMealPlan
                usecase MonitorClient
                usecase ProvideFeedback
            end

            %% User hierarchy
            PremiumUser --|> User

            %% User interactions
            User --> Register
            User --> Login
            User --> LogWorkout
            User --> TrackSteps
            User --> SetGoals
            User --> ViewProgress
            User --> LogMeals
            User --> ShareProgress

            %% Premium User interactions
            PremiumUser --> MonitorHeartRate
            PremiumUser --> GetWorkoutPlan
            PremiumUser --> GetMealPlan
            PremiumUser --> JoinChallenge

            %% Trainer interactions
            Trainer --> CreateWorkoutPlan
            Trainer --> MonitorClient
            Trainer --> ProvideFeedback

            %% Nutritionist interactions
            Nutritionist --> CreateMealPlan
            Nutritionist --> MonitorClient

            %% Include relationships
            LogWorkout ..> TrackSteps : <<include>>
            GetWorkoutPlan ..> CreateWorkoutPlan : <<include>>
            GetMealPlan ..> CreateMealPlan : <<include>>

            %% System interactions
            MonitorHeartRate --> WearableDevice
            TrackSteps --> WearableDevice
            ViewProgress --> HealthDataAPI
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 6
        assert len(diagram.use_cases) == 17

        # Verify user hierarchy
        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) >= 1

    def test_government_permit_system(self, parser):
        """Test government permit application and approval system"""
        content = """
        useCaseDiagram
            actor Citizen
            actor Business
            actor Clerk
            actor Inspector
            actor Supervisor
            actor Approver
            actor PaymentGateway <<system>>
            actor DocumentVerification <<system>>

            boundary "Permit Management System"
                usecase Register
                usecase Login
                usecase SubmitApplication
                usecase UploadDocuments
                usecase PayFee
                usecase TrackApplication
                usecase ReceivePermit
                usecase ReviewApplication
                usecase RequestMoreInfo
                usecase VerifyDocuments
                usecase ScheduleInspection
                usecase ConductInspection
                usecase SubmitReport
                usecase ApprovePermit
                usecase RejectPermit
                usecase IssuePermit
            end

            %% Applicant hierarchy
            Business --|> Citizen

            %% Citizen interactions
            Citizen --> Register
            Citizen --> Login
            Citizen --> SubmitApplication
            Citizen --> UploadDocuments
            Citizen --> PayFee
            Citizen --> TrackApplication
            Citizen --> ReceivePermit

            %% Clerk interactions
            Clerk --> ReviewApplication
            Clerk --> RequestMoreInfo
            Clerk --> VerifyDocuments

            %% Inspector interactions
            Inspector --> ScheduleInspection
            Inspector --> ConductInspection
            Inspector --> SubmitReport

            %% Approver interactions
            Approver --> ApprovePermit
            Approver --> RejectPermit
            Approver --> IssuePermit

            %% Supervisor interactions
            Supervisor --> ReviewApplication
            Supervisor --> ApprovePermit

            %% Include relationships
            SubmitApplication ..> UploadDocuments : <<include>>
            SubmitApplication ..> PayFee : <<include>>
            ApprovePermit ..> IssuePermit : <<include>>

            %% Extend relationships
            ReviewApplication ..> RequestMoreInfo : <<extend>>
            ReviewApplication ..> ScheduleInspection : <<extend>>

            %% System interactions
            PayFee --> PaymentGateway
            VerifyDocuments --> DocumentVerification
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 8
        assert len(diagram.use_cases) == 16

        # Verify business hierarchy
        gen_rels = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
        assert len(gen_rels) >= 1

    def test_insurance_claims_processing(self, parser):
        """Test insurance claims processing system"""
        content = """
        useCaseDiagram
            actor Policyholder
            actor Claimant
            actor ClaimsAdjuster
            actor Investigator
            actor MedicalReviewer
            actor PaymentSystem <<system>>
            actor FraudDetection <<system>>

            boundary "Insurance Claims System"
                usecase FilesClaim
                usecase UploadEvidence
                usecase SubmitMedicalRecords
                usecase TrackClaimStatus
                usecase ReviewClaim
                usecase RequestDocuments
                usecase AssessDamage
                usecase CalculatePayout
                usecase InvestigateClaim
                usecase DetectFraud
                usecase ReviewMedicalClaim
                usecase ApproveClaim
                usecase DenyClaim
                usecase ProcessPayment
                usecase NotifyClaimant
            end

            %% Claimant hierarchy
            Claimant --|> Policyholder

            %% Policyholder interactions
            Policyholder --> FilesClaim
            Policyholder --> TrackClaimStatus

            %% Claimant interactions
            Claimant --> UploadEvidence
            Claimant --> SubmitMedicalRecords

            %% Claims Adjuster interactions
            ClaimsAdjuster --> ReviewClaim
            ClaimsAdjuster --> RequestDocuments
            ClaimsAdjuster --> AssessDamage
            ClaimsAdjuster --> CalculatePayout
            ClaimsAdjuster --> ApproveClaim
            ClaimsAdjuster --> DenyClaim

            %% Investigator interactions
            Investigator --> InvestigateClaim
            Investigator --> DetectFraud

            %% Medical Reviewer interactions
            MedicalReviewer --> ReviewMedicalClaim

            %% Include relationships
            FilesClaim ..> UploadEvidence : <<include>>
            ReviewClaim ..> DetectFraud : <<include>>
            ApproveClaim ..> ProcessPayment : <<include>>
            ApproveClaim ..> NotifyClaimant : <<include>>

            %% Extend relationships
            ReviewClaim ..> InvestigateClaim : <<extend>>
            ReviewClaim ..> ReviewMedicalClaim : <<extend>>

            %% System interactions
            DetectFraud --> FraudDetection
            ProcessPayment --> PaymentSystem
        """

        diagram = parser.parse(content)

        assert len(diagram.actors) == 7
        assert len(diagram.use_cases) == 15

        # Verify relationships
        include_rels = [r for r in diagram.relationships if r.relation_type == RelationType.INCLUDE]
        extend_rels = [r for r in diagram.relationships if r.relation_type == RelationType.EXTEND]
        assert len(include_rels) >= 4
        assert len(extend_rels) >= 2

    def test_diagram_serialization_complex(self, parser):
        """Test serialization of complex diagram"""
        content = """
        useCaseDiagram
            actor User
            actor Admin
            usecase Login
            usecase Manage

            Admin --|> User
            User --> Login
            Admin --> Manage
            Manage ..> Login : <<include>>
        """

        diagram = parser.parse(content)
        diagram_dict = diagram.to_dict()

        assert 'name' in diagram_dict
        assert 'actors' in diagram_dict
        assert 'use_cases' in diagram_dict
        assert 'relationships' in diagram_dict
        assert len(diagram_dict['relationships']) >= 3