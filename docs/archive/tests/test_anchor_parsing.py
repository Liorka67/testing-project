"""
Test the anchor-based scenario_id parsing.

This demonstrates how the new parser extracts scenarios
by splitting on "scenario_id" anchor, not JSON structure.
"""
import json

def parse_by_scenario_id_anchor(response: str) -> list:
    """
    Parse by scenario_id anchor, not JSON structure.

    This method:
    1. Treats response as raw text
    2. Splits by "scenario_id" anchor to find object boundaries
    3. Extracts complete JSON object from each chunk
    4. Parses each independently
    """
    # Split by scenario_id anchor
    chunks = response.split('"scenario_id"')
    print(f"Found {len(chunks)} chunks (including prefix)")

    if len(chunks) < 2:
        print("No scenario_id anchors found")
        return None

    objects = []

    # Process each chunk (skip first one, it's before any scenario_id)
    for i, chunk in enumerate(chunks[1:], start=1):
        # Reconstruct object starting with "scenario_id"
        obj_str = '{"scenario_id"' + chunk

        # Find the closing brace - work backwards from end
        end_idx = obj_str.rfind("}")
        if end_idx == -1:
            print(f"Chunk {i}: No closing brace, skipping")
            continue

        # Extract just the JSON object
        obj_str = obj_str[:end_idx + 1]

        # Try to parse it
        try:
            parsed_obj = json.loads(obj_str)
            objects.append(parsed_obj)
            print(f"Chunk {i}: [OK] Parsed - {parsed_obj.get('name', 'N/A')}")
        except json.JSONDecodeError as e:
            print(f"Chunk {i}: [FAIL] Failed to parse JSON: {e}")
            print(f"  Attempted: {obj_str[:80]}...")
            continue

    print(f"Successfully parsed {len(objects)} objects\n")
    return objects


# Test Case 1: Multiple objects wrapped in code block (common Claude output)
test1 = """
```json
{"scenario_id": "func_1", "name": "Happy path login", "type": "functional"}
{"scenario_id": "func_2", "name": "Successful user registration", "type": "functional"}
{"scenario_id": "func_3", "name": "Data processing success", "type": "functional"}
```
"""

print("=" * 80)
print("TEST 1: Multiple objects in code block")
print("=" * 80)
result1 = parse_by_scenario_id_anchor(test1)
for obj in result1:
    print(f"  - {obj['name']}")

# Test Case 2: Objects with nested fields (complex case)
test2 = """
```json
{"scenario_id": "edge_1", "name": "Empty input handling", "details": {"field": "value"}, "type": "edge_case"}
{"scenario_id": "edge_2", "name": "Boundary value test", "config": {"max": 100}, "type": "edge_case"}
```
"""

print("\n" + "=" * 80)
print("TEST 2: Objects with nested fields")
print("=" * 80)
result2 = parse_by_scenario_id_anchor(test2)
for obj in result2:
    print(f"  - {obj['name']}")

# Test Case 3: Mixed formatting (text + JSON)
test3 = """
Here are your test scenarios:

{"scenario_id": "neg_1", "name": "Invalid input error", "type": "negative"}

And another one:

{"scenario_id": "neg_2", "name": "System failure handling", "type": "negative"}

{"scenario_id": "neg_3", "name": "Validation error", "type": "negative"}
"""

print("\n" + "=" * 80)
print("TEST 3: Mixed formatting with text")
print("=" * 80)
result3 = parse_by_scenario_id_anchor(test3)
for obj in result3:
    print(f"  - {obj['name']}")

# Test Case 4: Single object response
test4 = '{"scenario_id": "ui_1", "name": "Login button click", "type": "ui"}'

print("\n" + "=" * 80)
print("TEST 4: Single object (no array wrapping)")
print("=" * 80)
result4 = parse_by_scenario_id_anchor(test4)
if result4:
    for obj in result4:
        print(f"  - {obj['name']}")

print("\n" + "=" * 80)
print("KEY INSIGHT: This parser extracts ALL scenarios regardless of:")
print("  [YES] Whether response is array or individual objects")
print("  [YES] Whether objects are in code blocks or plain text")
print("  [YES] Whether objects have nested fields")
print("  [YES] Formatting inconsistencies")
print("\nIt ONLY depends on: presence of 'scenario_id' anchor")
print("=" * 80)
