"""Debug special characters test"""
from app.parsers.use_case_diagram_parser import UseCaseDiagramParser

content = """
@startuml
actor "Customer (VIP)"
usecase "Process Payment - Credit Card"
usecase "Send Email: Order Confirmation"

"Customer (VIP)" --> "Process Payment - Credit Card"
@enduml
"""

parser = UseCaseDiagramParser()

# Add debug
original_preprocess = parser._preprocess

def debug_preprocess(content):
    result, alias_map = original_preprocess(content)
    print("=== PREPROCESSED ===")
    for i, line in enumerate(result.split('\n'), 1):
        print(f"{i:3}: {repr(line)}")
    print("=== END ===\n")
    return result, alias_map

parser._preprocess = debug_preprocess

try:
    diagram = parser.parse(content)
    print(f"✅ Actors: {len(diagram.actors)}")
    for a in diagram.actors:
        print(f"   - {a.name}")
    print(f"✅ Use Cases: {len(diagram.use_cases)}")
    for uc in diagram.use_cases:
        print(f"   - {uc.name}")
    print(f"✅ Relationships: {len(diagram.relationships)}")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()