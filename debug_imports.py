"""Debug validator imports"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.getcwd())

print("Testing imports...")

try:
    from app.validators.use_case_diagram_validators import ActorValidator
    print("✅ ActorValidator imported successfully")
except Exception as e:
    print(f"❌ ActorValidator import failed: {e}")
    import traceback
    traceback.print_exc()

try:
    from app.validators.use_case_diagram_validators import UseCaseValidator
    print("✅ UseCaseValidator imported successfully")
except Exception as e:
    print(f"❌ UseCaseValidator import failed: {e}")
    import traceback
    traceback.print_exc()

try:
    from app.validators.use_case_diagram_validators import RelationshipValidator
    print("✅ RelationshipValidator imported successfully")
except Exception as e:
    print(f"❌ RelationshipValidator import failed: {e}")
    import traceback
    traceback.print_exc()

print("\nTesting instantiation...")

try:
    from app.validators.use_case_diagram_validators.actor_validator import ActorValidator
    validator = ActorValidator()
    print(f"✅ ActorValidator instance created: {validator}")
except Exception as e:
    print(f"❌ ActorValidator instantiation failed: {e}")
    import traceback
    traceback.print_exc()