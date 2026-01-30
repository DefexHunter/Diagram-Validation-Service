from app.schemas.class_diagram_schema import Diagram, Class, Attribute, Method, Visibility
from typing import List, Dict
import re


class NamingValidator:
    """Validates naming conventions for classes, attributes, and methods"""

    def __init__(self):
        self.violations = []
        self.violation_id = 0

    def reset(self):
        """Clear accumulated violations"""
        self.violations = []
        self.violation_id = 0

    def validate(self, diagram: Diagram) -> List[Dict]:
        """Run all naming validations"""
        self.reset()  # Clear state at start of validation

        for cls in diagram.classes:
            self._validate_class_name(cls)

            for attr in cls.attributes:
                self._validate_attribute_name(cls, attr)

            for method in cls.methods:
                self._validate_method_name(cls, method)

        return self.violations

    def _next_id(self):
        self.violation_id += 1
        return self.violation_id

    def _validate_class_name(self, cls: Class):
        """Validate class naming conventions"""
        name = cls.name

        # Check PascalCase
        if not name[0].isupper():
            self.violations.append({
                'id': self._next_id(),
                'type': 'naming_violation_class',
                'severity': 'medium',
                'element': name,
                'message': f'Class name "{name}" should follow PascalCase (e.g., UserManager)',
                'recommendation': 'Rename class to start with uppercase and use PascalCase',
                'line_number': None
            })

        # Check for underscores (should use PascalCase, not snake_case)
        if '_' in name:
            self.violations.append({
                'id': self._next_id(),
                'type': 'naming_violation_class',
                'severity': 'medium',
                'element': name,
                'message': f'Class name "{name}" should not contain underscores',
                'recommendation': 'Use PascalCase instead of snake_case (e.g., UserManager not User_Manager)',
                'line_number': None
            })

        # Check for too short names (single letter, unless generic like T, E)
        if len(name) == 1 and name not in ['T', 'E', 'K', 'V']:
            self.violations.append({
                'id': self._next_id(),
                'type': 'naming_violation_class',
                'severity': 'low',
                'element': name,
                'message': f'Class name "{name}" is too short',
                'recommendation': 'Use descriptive names for classes',
                'line_number': None
            })

    def _validate_attribute_name(self, cls: Class, attr: Attribute):
        """Validate attribute naming conventions"""
        name = attr.name

        # Check if it's a constant (all uppercase)
        if name.isupper() and len(name) > 1:
            # Constants should be UPPER_SNAKE_CASE
            if not re.match(r'^[A-Z][A-Z0-9_]*$', name):
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'naming_violation_constant',
                    'severity': 'low',
                    'element': f'{cls.name}.{name}',
                    'message': f'Constant "{name}" should follow UPPER_SNAKE_CASE',
                    'recommendation': 'Use UPPER_SNAKE_CASE for constants (e.g., MAX_SIZE)',
                    'line_number': None
                })
            # Check specifically for missing underscores in multi-word constants
            elif len(name) > 4 and '_' not in name:
                # Likely a multi-word constant without underscores
                self.violations.append({
                    'id': self._next_id(),
                    'type': 'naming_violation_constant',
                    'severity': 'low',
                    'element': f'{cls.name}.{name}',
                    'message': f'Constant "{name}" appears to be multi-word but lacks underscores',
                    'recommendation': 'Use UPPER_SNAKE_CASE for constants (e.g., MAX_SIZE not MAXSIZE)',
                    'line_number': None
                })
            return

        # Check camelCase for attributes
        if name[0].isupper():
            self.violations.append({
                'id': self._next_id(),
                'type': 'naming_violation_attribute',
                'severity': 'low',
                'element': f'{cls.name}.{name}',
                'message': f'Attribute "{name}" should follow camelCase',
                'recommendation': 'Use camelCase for attributes (e.g., userName, not UserName)',
                'line_number': None
            })

        # Check for underscores (should use camelCase, not snake_case)
        if '_' in name and not name.isupper():
            self.violations.append({
                'id': self._next_id(),
                'type': 'naming_convention_suggestion',
                'severity': 'low',
                'element': f'{cls.name}.{name}',
                'message': f'Attribute "{name}" uses snake_case, consider camelCase',
                'recommendation': 'Consider using camelCase for consistency (e.g., userName instead of user_name)',
                'line_number': None
            })

    def _validate_method_name(self, cls: Class, method: Method):
        """Validate method naming conventions"""
        name = method.name

        # Check camelCase
        if name[0].isupper():
            self.violations.append({
                'id': self._next_id(),
                'type': 'naming_violation_method',
                'severity': 'low',
                'element': f'{cls.name}.{name}()',
                'message': f'Method "{name}" should follow camelCase',
                'recommendation': 'Use camelCase starting with lowercase (e.g., getUserName)',
                'line_number': None
            })

        # Check if method name starts with a verb
        COMMON_VERBS = {'get', 'set', 'is', 'has', 'can', 'should', 'create',
                        'update', 'delete', 'remove', 'add', 'calculate', 'compute',
                        'validate', 'check', 'find', 'search', 'load', 'save',
                        'login', 'logout', 'register', 'authenticate', 'connect',
                        'disconnect', 'send', 'receive', 'process', 'execute',
                        'start', 'stop', 'run', 'initialize', 'configure', 'build',
                        'open', 'close', 'read', 'write', 'parse', 'render', 'draw',
                        'breathe', 'feed', 'bark', 'walk', 'move', 'jump', 'fly',
                        'swim', 'eat', 'sleep', 'play', 'resize', 'rotate', 'scale',
                        'speak', 'talk', 'listen', 'watch', 'see', 'hear', 'feel'}

        # Split on camelCase boundaries first, then lowercase
        words = re.split(r'(?=[A-Z])', name)
        first_word = words[0].lower() if words else name.lower()

        if first_word not in COMMON_VERBS and not name.startswith('_'):
            self.violations.append({
                'id': self._next_id(),
                'type': 'naming_convention_suggestion',
                'severity': 'low',
                'element': f'{cls.name}.{name}()',
                'message': f'Method "{name}" should ideally start with a verb',
                'recommendation': 'Consider renaming to start with action verb (get, set, create, etc.)',
                'line_number': None
            })