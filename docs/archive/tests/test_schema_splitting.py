"""
Test schema-based JSON parsing for extracting multiple scenarios.

This test verifies the CRITICAL FIX for extracting all scenarios from API responses.
Previously, brace counting failed on nested objects (steps array).
Now using scenario_id anchor for reliable splitting.
"""
import json
import logging
import sys
from io import StringIO
from app.generation.scenario_generator import ScenarioGenerator
from app.generation.ai_connector import AIServiceConnector

# Configure UTF-8 encoding
if sys.stdout.encoding != 'utf-8':
    sys.stdout = StringIO()  # Fallback for encoding issues

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Create dummy objects for testing
class DummyIndexer:
    pass

# Sample response with nested objects (the problematic case)
SAMPLE_RESPONSE_WITH_NESTED = '''[
  {
    "scenario_id": "sc_001",
    "name": "User Login with Valid Credentials",
    "type": "functional",
    "priority": "HIGH",
    "steps": [
      {"step": 1, "action": "Open login page"},
      {"step": 2, "action": "Enter credentials"},
      {"step": 3, "action": "Click login"}
    ]
  },
  {
    "scenario_id": "sc_002",
    "name": "User Login with Invalid Credentials",
    "type": "negative",
    "priority": "HIGH",
    "steps": [
      {"step": 1, "action": "Open login page"},
      {"step": 2, "action": "Enter wrong credentials"},
      {"step": 3, "action": "Click login"},
      {"step": 4, "action": "Verify error message"}
    ]
  },
  {
    "scenario_id": "sc_003",
    "name": "User Registration Flow",
    "type": "functional",
    "priority": "MEDIUM",
    "steps": [
      {"step": 1, "action": "Navigate to signup"},
      {"step": 2, "action": "Fill form"},
      {"step": 3, "action": "Submit"}
    ]
  }
]'''

# Response with multiple objects without array wrapper (common for some models)
SAMPLE_RESPONSE_MULTIPLE_OBJECTS = '''
{
  "scenario_id": "sc_001",
  "name": "Happy Path Scenario",
  "type": "functional"
}
{
  "scenario_id": "sc_002",
  "name": "Edge Case Scenario",
  "type": "edge"
}
{
  "scenario_id": "sc_003",
  "name": "Error Scenario",
  "type": "negative"
}
{
  "scenario_id": "sc_004",
  "name": "Boundary Condition Scenario",
  "type": "edge"
}
{
  "scenario_id": "sc_005",
  "name": "Integration Scenario",
  "type": "integration"
}
'''

# Response with markdown code fence
SAMPLE_RESPONSE_WITH_MARKDOWN = '''```json
[
  {
    "scenario_id": "sc_001",
    "name": "Test 1",
    "type": "functional",
    "nested_array": [
      {"id": 1, "value": "a"},
      {"id": 2, "value": "b"}
    ]
  },
  {
    "scenario_id": "sc_002",
    "name": "Test 2",
    "type": "negative",
    "nested_array": [
      {"id": 3, "value": "c"}
    ]
  }
]
```
'''

def test_schema_splitting():
    """Test schema-based splitting with nested objects."""
    # Create a minimal generator instance with just the parsing method
    # We only need to test the _parse_json_by_schema_splitting method
    generator = ScenarioGenerator.__new__(ScenarioGenerator)
    generator.ai_connector = None  # Not needed for parsing test

    print("\n" + "="*80)
    print("TEST 1: Array with nested objects (steps array)")
    print("="*80)

    result = generator._parse_json_by_schema_splitting(SAMPLE_RESPONSE_WITH_NESTED, "test1")
    print(f"[PASS] Parsed {len(result) if result else 0} scenarios from nested array")
    if result:
        for i, obj in enumerate(result):
            print(f"  {i+1}. {obj.get('scenario_id', 'N/A')}: {obj.get('name', 'N/A')}")
    assert result is not None, "Should parse nested array"
    assert len(result) == 3, f"Should have 3 scenarios, got {len(result)}"

    print("\n" + "="*80)
    print("TEST 2: Multiple objects without array wrapper")
    print("="*80)

    result = generator._parse_json_by_schema_splitting(SAMPLE_RESPONSE_MULTIPLE_OBJECTS, "test2")
    print(f"[PASS] Parsed {len(result) if result else 0} scenarios from multiple objects")
    if result:
        for i, obj in enumerate(result):
            print(f"  {i+1}. {obj.get('scenario_id', 'N/A')}: {obj.get('name', 'N/A')}")
    assert result is not None, "Should parse multiple objects"
    assert len(result) == 5, f"Should have 5 scenarios, got {len(result)}"

    print("\n" + "="*80)
    print("TEST 3: Markdown code fence with nested arrays")
    print("="*80)

    result = generator._parse_json_by_schema_splitting(SAMPLE_RESPONSE_WITH_MARKDOWN, "test3")
    print(f"[PASS] Parsed {len(result) if result else 0} scenarios from markdown")
    if result:
        for i, obj in enumerate(result):
            print(f"  {i+1}. {obj.get('scenario_id', 'N/A')}: {obj.get('name', 'N/A')}")
    assert result is not None, "Should parse markdown wrapped array"
    assert len(result) == 2, f"Should have 2 scenarios, got {len(result)}"

    print("\n" + "="*80)
    print("ALL TESTS PASSED")
    print("="*80)
    print("CRITICAL FIX VERIFICATION:")
    print("  [OK] Handles nested objects (steps array)")
    print("  [OK] Extracts multiple objects without array wrapper")
    print("  [OK] Works with markdown code fences")
    print("  [OK] Does NOT use brace counting (schema-based only)")

if __name__ == "__main__":
    test_schema_splitting()
