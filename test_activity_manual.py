"""
Manual test script for activity diagram validation
Run with: python test_activity_manual. py
"""

from app.core.validation_engine import ValidationEngine
from app.scoring.defect_scorer import DefectScorer
from app.scoring.fuzzy_risk_classifier import FuzzyRiskClassifier
from app.schemas.activity_diagram_schema import NodeType
import json


def test_example(name: str, content: str):
    """Test a single example"""
    print(f"\n{'=' * 80}")
    print(f"Testing: {name}")
    print(f"{'=' * 80}")

    try:
        engine = ValidationEngine()
        result = engine.validate(content, 'activity')

        diagram = result['diagram']
        violations = result['violations']

        # Print diagram info
        print(f"\n📊 Diagram Structure:")
        print(f"  - Total nodes: {len(diagram.nodes)}")
        print(f"  - Actions: {len([n for n in diagram.nodes if n.node_type == NodeType.ACTION])}")
        print(f"  - Decisions: {len([n for n in diagram.nodes if n.node_type == NodeType.DECISION])}")
        print(f"  - Forks: {len([n for n in diagram.nodes if n.node_type == NodeType.FORK])}")
        print(f"  - Joins: {len([n for n in diagram.nodes if n.node_type == NodeType.JOIN])}")
        print(f"  - Flows: {len(diagram.flows)}")

        # Print violations
        print(f"\n⚠️  Violations Found:  {len(violations)}")

        high = [v for v in violations if v['severity'] == 'high']
        medium = [v for v in violations if v['severity'] == 'medium']
        low = [v for v in violations if v['severity'] == 'low']

        print(f"  - High:  {len(high)}")
        print(f"  - Medium:  {len(medium)}")
        print(f"  - Low:  {len(low)}")

        if violations:
            print(f"\n📋 Violation Details:")
            for v in violations[: 5]:  # Show first 5
                print(f"  [{v['severity'].upper()}] {v['element']}")
                print(f"    → {v.get('description', v.get('message', 'No description'))}")
                if v.get('suggestion') or v.get('recommendation'):
                    print(f"    💡 {v.get('suggestion', v.get('recommendation'))}")

        # Calculate scores
        scorer = DefectScorer()
        score_data = scorer.calculate_score(violations)

        # Calculate complexity
        total_actions = len([n for n in diagram.nodes if n.node_type == NodeType.ACTION])
        total_decisions = len([n for n in diagram.nodes if n.node_type == NodeType.DECISION])
        total_forks = len([n for n in diagram.nodes if n.node_type == NodeType.FORK])
        complexity_score = (
                total_actions * 1.0 +
                total_decisions * 2.0 +
                total_forks * 1.5 +
                len(diagram.flows) * 0.5
        )

        # Fuzzy risk
        fuzzy = FuzzyRiskClassifier()
        risk = fuzzy.classify_risk(score_data['total_score'], complexity_score)

        print(f"\n📈 Scoring:")
        print(f"  - Defect Score: {score_data['total_score']}")
        print(f"  - Complexity Score: {complexity_score:.2f}")
        print(f"  - Risk Level: {risk['risk_level'].upper()}")
        print(f"  - Risk Score:  {risk['risk_score']:.2f}")
        print(f"  - Confidence: {risk['confidence']:.2f}")

        print(f"\n✅ Test passed!")
        return True

    except Exception as e:
        print(f"\n❌ Test failed with error:")
        print(f"  {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all manual tests"""

    examples = [
        ("Simple Order Processing", """
@startuml
start
: Receive Order;
:Validate Order;
if (Order Valid?) then (yes)
  :Process Payment;
  :Ship Order;
  :Send Confirmation;
else (no)
  :Reject Order;
  : Notify Customer;
endif
stop
@enduml
        """),

        ("Parallel Processing", """
@startuml
start
: Receive Request;
fork
  :Process Task A;
fork again
  :Process Task B;
fork again
  :Process Task C;
end fork
: Aggregate Results;
: Send Response;
stop
@enduml
        """),

        ("Bad Example - Dead End", """
@startuml
start
:Action A;
if (condition?) then (yes)
  :Action B;
else (no)
  :Action C;
endif
@enduml
        """),

        ("Bad Example - Unbalanced Fork", """
@startuml
start
:Initialize;
fork
  :Task 1;
fork again
  :Task 2;
fork again
  :Task 3;
end fork
:Task 4;
stop
@enduml
        """),

        ("Bad Example - Fork Without Join", """
    @startuml
    start
    :Initialize;
    fork
      :Task 1;
      :Task 2;
    fork again
      :Task 3;
      :Task 4;
    stop
    @enduml
    """),

        ("Bad Example - Unreachable Node", """
    @startuml
    start
    :Action A;
    :Action B;
    stop
    : Unreachable Action;
    @enduml
    """),

        ("Bad Example - Infinite Loop Risk", """
    @startuml
    start
    :Initialize;
    while (always true?)
      :Process;
    endwhile
    stop
    @enduml
    """),

        ("E-commerce Checkout Flow", """
    @startuml
    start
    :Add Items to Cart;
    if (Cart Empty?) then (yes)
      :Show Empty Cart Message;
      stop
    endif
    :Proceed to Checkout;
    :Enter Payment Info;
    if (Payment Valid?) then (yes)
      fork
        :Update Inventory;
      fork again
        :Send Confirmation Email;
      fork again
        :Generate Invoice;
      end fork
      :Show Success Page;
    else (no)
      :Show Error;
    endif
    stop
    @enduml
    """),
    ]

    print("🚀 Starting Activity Diagram Validation Tests")
    print(f"Running {len(examples)} test cases...")

    results = []
    for name, content in examples:
        success = test_example(name, content)
        results.append((name, success))

    # Summary
    print(f"\n{'=' * 80}")
    print("📊 TEST SUMMARY")
    print(f"{'=' * 80}")

    passed = sum(1 for _, success in results if success)
    failed = len(results) - passed

    print(f"\nTotal:  {len(results)} | Passed: {passed} | Failed: {failed}")

    for name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {status} - {name}")

    if failed == 0:
        print(f"\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {failed} test(s) failed")

    return failed == 0


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)