from abc import ABC, abstractmethod
from typing import List, Dict
from app.schemas.base_schema import BaseDiagram


class AbstractValidator(ABC):
    """Base class for all validators"""

    def __init__(self):
        self.violations = []
        self.violation_id = 0

    def reset(self):
        self.violations = []
        self.violation_id = 0

    @abstractmethod
    def validate(self, diagram: BaseDiagram) -> List[Dict]:
        """Run validation and return violations"""
        pass

    def _next_id(self):
        self.violation_id += 1
        return self.violation_id

    def _add_violation(self, severity: str, category: str,
                       element: str, description: str,
                       suggestion: str = None):
        self.violations.append({
            'id': self._next_id(),
            'severity': severity,
            'category': category,
            'element': element,
            'description': description,
            'suggestion': suggestion
        })