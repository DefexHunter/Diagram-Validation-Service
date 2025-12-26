import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl
from typing import Dict


class FuzzyRiskClassifier:
    """
    Fuzzy logic system to convert defect scores and complexity into risk levels
    Uses scikit-fuzzy for proof-of-concept (Phase 1)
    """

    def __init__(self):
        self._setup_fuzzy_system()

    def _setup_fuzzy_system(self):
        """Initialize fuzzy variables and rules"""

        # Define fuzzy input variables
        self.defect_score = ctrl.Antecedent(np.arange(0, 101, 1), 'defect_score')
        self.complexity = ctrl.Antecedent(np.arange(0, 101, 1), 'complexity')

        # Define fuzzy output variable
        self.risk = ctrl.Consequent(np.arange(0, 101, 1), 'risk')

        # Define membership functions for defect_score
        self.defect_score['low'] = fuzz.trimf(self.defect_score.universe, [0, 0, 15])
        self.defect_score['medium'] = fuzz.trimf(self.defect_score.universe, [10, 25, 40])
        self.defect_score['high'] = fuzz.trimf(self.defect_score.universe, [35, 100, 100])

        # Define membership functions for complexity
        self.complexity['low'] = fuzz.trimf(self.complexity.universe, [0, 0, 20])
        self.complexity['medium'] = fuzz.trimf(self.complexity.universe, [15, 35, 55])
        self.complexity['high'] = fuzz.trimf(self.complexity.universe, [50, 100, 100])

        # Define membership functions for risk (output)
        self.risk['low'] = fuzz.trimf(self.risk.universe, [0, 0, 35])
        self.risk['medium'] = fuzz.trimf(self.risk.universe, [25, 50, 75])
        self.risk['high'] = fuzz.trimf(self.risk.universe, [65, 100, 100])

        # Define fuzzy rules
        self.rules = [
            ctrl.Rule(self.defect_score['low'] & self.complexity['low'], self.risk['low']),
            ctrl.Rule(self.defect_score['low'] & self.complexity['medium'], self.risk['low']),
            ctrl.Rule(self.defect_score['low'] & self.complexity['high'], self.risk['medium']),

            ctrl.Rule(self.defect_score['medium'] & self.complexity['low'], self.risk['low']),
            ctrl.Rule(self.defect_score['medium'] & self.complexity['medium'], self.risk['medium']),
            ctrl.Rule(self.defect_score['medium'] & self.complexity['high'], self.risk['high']),

            ctrl.Rule(self.defect_score['high'] & self.complexity['low'], self.risk['medium']),
            ctrl.Rule(self.defect_score['high'] & self.complexity['medium'], self.risk['high']),
            ctrl.Rule(self.defect_score['high'] & self.complexity['high'], self.risk['high']),
        ]

        # Create control system
        self.risk_ctrl = ctrl.ControlSystem(self.rules)
        self.risk_simulator = ctrl.ControlSystemSimulation(self.risk_ctrl)

    def classify_risk(self, defect_score: float, complexity_score: float) -> Dict:
        """
        Classify risk level using fuzzy logic

        Args:
            defect_score:  Total defect score (0-100+)
            complexity_score:  Diagram complexity score (0-100+)

        Returns:
            {
                'risk_level': 'HIGH' | 'MEDIUM' | 'LOW',
                'risk_score': float (0-100),
                'confidence': float (0-1),
                'reasoning': str
            }
        """

        # Normalize inputs to 0-100 range if needed
        defect_score_normalized = min(defect_score, 100)
        complexity_score_normalized = min(complexity_score, 100)

        # Compute fuzzy inference
        self.risk_simulator.input['defect_score'] = defect_score_normalized
        self.risk_simulator.input['complexity'] = complexity_score_normalized

        try:
            self.risk_simulator.compute()
            risk_value = self.risk_simulator.output['risk']
        except Exception as e:
            # Fallback if fuzzy computation fails
            risk_value = (defect_score_normalized + complexity_score_normalized) / 2

        # Determine risk level
        if risk_value < 35:
            risk_level = 'LOW'
            confidence = 0.85
        elif risk_value < 65:
            risk_level = 'MEDIUM'
            confidence = 0.80
        else:
            risk_level = 'HIGH'
            confidence = 0.90

        # Generate reasoning
        reasoning = self._generate_reasoning(
            defect_score_normalized,
            complexity_score_normalized,
            risk_level
        )

        return {
            'risk_level': risk_level,
            'risk_score': round(risk_value, 2),
            'confidence': confidence,
            'reasoning': reasoning
        }

    def _generate_reasoning(self, defect_score: float, complexity: float, risk_level: str) -> str:
        """Generate human-readable explanation of risk assessment"""

        # Determine defect level
        if defect_score < 15:
            defect_level = "low defect score"
        elif defect_score < 35:
            defect_level = "moderate defect score"
        else:
            defect_level = "high defect score"

        # Determine complexity level
        if complexity < 20:
            complexity_level = "low complexity"
        elif complexity < 50:
            complexity_level = "moderate complexity"
        else:
            complexity_level = "high complexity"

        reasoning = (
            f"Risk classified as {risk_level} based on {defect_level} ({defect_score:.1f}) "
            f"and {complexity_level} ({complexity:.1f}). "
        )

        if risk_level == 'HIGH':
            reasoning += "Immediate attention required. Review violations and refactor design."
        elif risk_level == 'MEDIUM':
            reasoning += "Moderate risk detected. Consider addressing major violations."
        else:
            reasoning += "Diagram quality is acceptable. Minor improvements recommended."

        return reasoning

    def get_membership_values(self, defect_score: float, complexity: float) -> Dict:
        """
        Get fuzzy membership values for debugging/transparency

        Returns membership degrees for each fuzzy set
        """
        defect_score = min(defect_score, 100)
        complexity = min(complexity, 100)

        memberships = {
            'defect_score': {
                'low': fuzz.interp_membership(self.defect_score.universe,
                                              self.defect_score['low'].mf,
                                              defect_score),
                'medium': fuzz.interp_membership(self.defect_score.universe,
                                                 self.defect_score['medium'].mf,
                                                 defect_score),
                'high': fuzz.interp_membership(self.defect_score.universe,
                                               self.defect_score['high'].mf,
                                               defect_score)
            },
            'complexity': {
                'low': fuzz.interp_membership(self.complexity.universe,
                                              self.complexity['low'].mf,
                                              complexity),
                'medium': fuzz.interp_membership(self.complexity.universe,
                                                 self.complexity['medium'].mf,
                                                 complexity),
                'high': fuzz.interp_membership(self.complexity.universe,
                                               self.complexity['high'].mf,
                                               complexity)
            }
        }

        return memberships