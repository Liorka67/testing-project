#!/usr/bin/env python
"""Simple test for schema-based JSON parsing."""
import json
import sys
sys.path.insert(0, str(sys.path[0]))

from app.generation.scenario_generator import ScenarioGenerator

# Sample with nested objects
response_nested = '''[
  {
    "scenario_id": "sc_001",
    "name": "Test 1",
    "steps": [{"step": 1, "action": "Do something"}]
  },
  {
    "scenario_id": "sc_002",
    "name": "Test 2",
    "steps": [{"step": 1, "action": "Do something"}]
  },
  {
    "scenario_id": "sc_003",
    "name": "Test 3",
    "steps": [{"step": 1, "action": "Do something"}]
  }
]'''

# Sample with multiple objects (no array wrapper)
response_objects = '''{
  "scenario_id": "sc_001",
  "name": "Test 1"
}
{
  "scenario_id": "sc_002",
  "name": "Test 2"
}
{
  "scenario_id": "sc_003",
  "name": "Test 3"
}
{
  "scenario_id": "sc_004",
  "name": "Test 4"
}
{
  "scenario_id": "sc_005",
  "name": "Test 5"
}'''

generator = ScenarioGenerator.__new__(ScenarioGenerator)

print("TEST 1: Nested array")
result1 = generator._parse_json_by_schema_splitting(response_nested, "test1")
print(f"Result: {len(result1) if result1 else 0} scenarios parsed")
if result1:
    for obj in result1:
        print(f"  - {obj['scenario_id']}: {obj['name']}")
assert len(result1) == 3

print("\nTEST 2: Multiple objects")
result2 = generator._parse_json_by_schema_splitting(response_objects, "test2")
print(f"Result: {len(result2) if result2 else 0} scenarios parsed")
if result2:
    for obj in result2:
        print(f"  - {obj['scenario_id']}: {obj['name']}")
assert len(result2) == 5

print("\nTEST 3: Verifying scenario_id anchor works")
assert result2[0]['scenario_id'] == 'sc_001'
assert result2[4]['scenario_id'] == 'sc_005'
print("Schema-based splitting: PASSED")
