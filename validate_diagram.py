"""
Quick test script to verify JSON responses are valid
Run this after starting the server to test the endpoint
"""
import requests
import json

BASE_URL = "http://localhost:8000"


def test_valid_plantuml():
    """Test with valid PlantUML class diagram"""
    print("Test 1: Valid PlantUML Class Diagram")
    payload = {
        "diagram_content": "@startuml\nclass User {\n  +name: String\n}\n@enduml"
    }

    response = requests.post(f"{BASE_URL}/api/diagram/validate-auto", json=payload)
    print(f"Status Code: {response.status_code}")

    try:
        data = response.json()
        print("✅ Valid JSON Response")
        print(json.dumps(data, indent=2, default=str))

        # Verify required fields
        assert "detection_successful" in data
        assert "detected_format" in data
        assert "detected_type" in data
        print("✅ All required fields present")

    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON: {e}")
        print(f"Raw response: {response.text}")

    print("\n" + "=" * 50 + "\n")


def test_manual_selection():
    """Test with manual format and type selection"""
    print("Test 2: Manual Format and Type")
    payload = {
        "diagram_content": "classDiagram\n  class User",
        "format": "mermaid",
        "diagram_type": "class"
    }

    response = requests.post(f"{BASE_URL}/api/diagram/validate-auto", json=payload)
    print(f"Status Code: {response.status_code}")

    try:
        data = response.json()
        print("✅ Valid JSON Response")
        print(json.dumps(data, indent=2, default=str))

        assert data.get("detection_method") == "manual"
        print("✅ Detection method is 'manual'")

    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON: {e}")
        print(f"Raw response: {response.text}")

    print("\n" + "=" * 50 + "\n")


def test_invalid_content():
    """Test with invalid diagram content"""
    print("Test 3: Invalid Content (should return error)")
    payload = {
        "diagram_content": "This is not a valid diagram"
    }

    response = requests.post(f"{BASE_URL}/api/diagram/validate-auto", json=payload)
    print(f"Status Code: {response.status_code}")

    try:
        data = response.json()
        print("✅ Valid JSON Response")
        print(json.dumps(data, indent=2, default=str))

        assert data.get("detection_successful") == False
        assert "error" in data
        assert "suggestion" in data
        print("✅ Error response is properly formatted")

    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON: {e}")
        print(f"Raw response: {response.text}")

    print("\n" + "=" * 50 + "\n")


def test_supported_endpoint():
    """Test the /supported endpoint"""
    print("Test 4: Get Supported Formats")

    response = requests.get(f"{BASE_URL}/api/diagram/supported")
    print(f"Status Code: {response.status_code}")

    try:
        data = response.json()
        print("✅ Valid JSON Response")
        print(json.dumps(data, indent=2))

        assert "formats" in data
        assert "types" in data
        assert "combinations" in data
        print("✅ Supported formats endpoint working")

    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON: {e}")
        print(f"Raw response: {response.text}")

    print("\n" + "=" * 50 + "\n")


if __name__ == "__main__":
    print("Starting JSON Response Validation Tests\n")
    print("=" * 50 + "\n")

    try:
        test_valid_plantuml()
        test_manual_selection()
        test_invalid_content()
        test_supported_endpoint()

        print("✅ All tests completed!")

    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server. Is it running on http://localhost:8000?")
        print("Start the server with: python app/main.py")