"""
Test markdown JSON cleaning functionality.

Verifies both pure JSON and markdown-wrapped JSON are parsed correctly.
"""
import json
import sys
from app.generation.json_recovery import JSONRecoverySystem

def test_markdown_removal():
    """Test various markdown wrapping scenarios."""
    recovery = JSONRecoverySystem()

    test_cases = [
        # (name, input, expected_output)
        (
            "Pure JSON object",
            '{"test": "value"}',
            {"test": "value"}
        ),
        (
            "Pure JSON array",
            '[{"id": 1}, {"id": 2}]',
            [{"id": 1}, {"id": 2}]
        ),
        (
            "Markdown code block with json",
            '```json\n{"test": "value"}\n```',
            {"test": "value"}
        ),
        (
            "Markdown code block without json",
            '```\n{"test": "value"}\n```',
            {"test": "value"}
        ),
        (
            "Backtick-wrapped JSON",
            '`{"test": "value"}`',
            {"test": "value"}
        ),
        (
            "JSON with json prefix",
            'json{"test": "value"}',
            {"test": "value"}
        ),
        (
            "Complex markdown with text",
            '```json\n[{"id": 1, "name": "test"}, {"id": 2, "name": "test2"}]\n```',
            [{"id": 1, "name": "test"}, {"id": 2, "name": "test2"}]
        ),
        (
            "Backtick with json prefix (malformed edge case)",
            '`json {"test": "value"}`',
            {"test": "value"}
        ),
        (
            "Nested JSON with markdown",
            '```json\n{"outer": {"inner": "value"}}\n```',
            {"outer": {"inner": "value"}}
        ),
    ]

    passed = 0
    failed = 0

    print("=" * 80)
    print("TESTING MARKDOWN JSON CLEANING")
    print("=" * 80)

    for name, input_json, expected in test_cases:
        print(f"\n[TEST] {name}")
        print(f"   Input: {input_json[:60]}{'...' if len(input_json) > 60 else ''}")

        try:
            # Test direct cleaning first
            cleaned = recovery._clean_markdown_from_json(input_json)
            print(f"   Cleaned: {cleaned[:60]}{'...' if len(cleaned) > 60 else ''}")

            # Parse cleaned version
            parsed = json.loads(cleaned)

            # Compare
            if parsed == expected:
                print(f"   [OK] PASS")
                passed += 1
            else:
                print(f"   [FAIL] Output mismatch")
                print(f"      Expected: {expected}")
                print(f"      Got: {parsed}")
                failed += 1
        except json.JSONDecodeError as e:
            print(f"   [FAIL] JSON parse error: {e}")
            print(f"      Cleaned: {cleaned}")
            failed += 1
        except Exception as e:
            print(f"   [FAIL] Unexpected error: {e}")
            failed += 1

    # Test recovery system integration
    print("\n" + "=" * 80)
    print("TESTING RECOVERY SYSTEM INTEGRATION")
    print("=" * 80)

    markdown_wrapped = '```json\n[{"scenario_id": 1}, {"scenario_id": 2}]\n```'
    print(f"\n[TEST] Testing recovery with: {markdown_wrapped[:50]}...")

    parsed_data, success, method = recovery.recover_json(markdown_wrapped, "test")

    if success and parsed_data == [{"scenario_id": 1}, {"scenario_id": 2}]:
        print(f"   [OK] Recovery succeeded via: {method}")
        passed += 1
    else:
        print(f"   [FAIL] Recovery failed: success={success}, method={method}")
        print(f"      Data: {parsed_data}")
        failed += 1

    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"[OK] Passed: {passed}")
    print(f"[FAIL] Failed: {failed}")
    print(f"[INFO] Total:  {passed + failed}")

    return failed == 0

if __name__ == "__main__":
    success = test_markdown_removal()
    sys.exit(0 if success else 1)
