"""Integration tests for all validators"""
import pytest
from app.core.validation_engine import ValidationEngine


class TestSequenceValidatorIntegration:
    """Integration tests for sequence diagram validators"""

    def test_all_sequence_validators_run(self):
        """Test all sequence validators run without errors"""
        content = """
        sequenceDiagram
            participant Client
            participant Server
            participant Database

            Client->>Server: request()
            activate Server
            Server->>Database: query()
            Database-->>Server: data
            Server-->>Client: response
            deactivate Server
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='sequence', format='mermaid')

        assert 'violations' in result
        assert 'diagram' in result
        # All validators should run without crashing


class TestActivityValidatorIntegration:
    """Integration tests for activity diagram validators"""

    def test_all_activity_validators_run(self):
        """Test all activity validators run without errors"""
        content = """
        @startuml
        start
        :Initialize;
        if (Valid?) then (yes)
          :Process;
          :Complete;
        else (no)
          :Handle Error;
        endif
        stop
        @enduml
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='activity', format='plantuml')

        assert 'violations' in result
        assert 'diagram' in result


class TestClassValidatorIntegration:
    """Integration tests for class diagram validators"""

    def test_all_class_validators_run(self):
        """Test all class validators run without errors"""
        content = """
        @startuml
        class User {
          - id: int
          - name: string
          + getName(): string
          + setName(name: string): void
        }

        class Database {
          + connect(): void
          + query(sql: string): ResultSet
        }

        User --> Database
        @enduml
        """

        engine = ValidationEngine()
        result = engine.validate(content, diagram_type='class', format='plantuml')

        assert 'violations' in result
        assert 'diagram' in result