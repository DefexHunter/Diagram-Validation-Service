"""Debug the test case"""
from app.parsers.use_case_diagram_parser import UseCaseDiagramParser
from app.schemas.use_case_diagram_schema import RelationType

content = """
@startuml
actor User
actor "Premium User" as Premium
actor "Admin User" as Admin
actor "Super Admin" as Super

usecase "View Content" as UC1
usecase "Edit Content" as UC2
usecase "Delete Content" as UC3
usecase "Manage System" as UC4

Premium --|> User
Admin --|> Premium
Super --|> Admin

User --> UC1
Premium --> UC2
Admin --> UC3
Super --> UC4

@enduml
"""

parser = UseCaseDiagramParser()

# Add debug to parser
import app.parsers.use_case_diagram_parser as parser_module
original_preprocess = parser._preprocess

def debug_preprocess(content):
    result, alias_map = original_preprocess(content)
    print("=== ALIAS MAP ===")
    for k, v in alias_map.items():
        print(f"  {k} -> {v}")
    print("\n=== PREPROCESSED ===")
    for i, line in enumerate(result.split('\n'), 1):
        print(f"{i:3}: {line}")
    print("=== END ===\n")
    return result, alias_map

parser._preprocess = debug_preprocess

diagram = parser.parse(content)

print(f"Actors: {len(diagram.actors)}")
for a in diagram.actors:
    print(f"  - {a.name}")

print(f"\nUse Cases: {len(diagram.use_cases)}")
for uc in diagram.use_cases:
    print(f"  - {uc.name}")

print(f"\nRelationships: {len(diagram.relationships)}")
for r in diagram.relationships:
    print(f"  - {r.source} {r.relation_type.value} {r.target}")

generalizations = [r for r in diagram.relationships if r.relation_type == RelationType.GENERALIZATION]
print(f"\nGeneralizations: {len(generalizations)}")