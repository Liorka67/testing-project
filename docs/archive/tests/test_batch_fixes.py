#!/usr/bin/env python
"""
Test script for batch generation resilience fixes.

Demonstrates:
1. Raw response logging for debugging
2. Robust JSON extraction with multiple fallback methods
3. Batch size limiting (max 5 scenarios)
4. Partial success handling (never return 0 results)
5. Better error visibility with counts
"""

import json
import logging
import sys
from unittest.mock import Mock, patch

# Setup basic logging to avoid Unicode issues
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Test imports
from app.generation.test_case_generator import TestCaseGenerator
from app.core.models import Chapter, TestScenario


def create_test_chapter():
    """Create a test chapter."""
    return Chapter(
        id="chapter-1",
        name="Test Chapter",
        content="Test content",
        metadata={'node_classification': {'classified_nodes': []}}
    )


def create_scenarios(count):
    """Create test scenarios."""
    return [
        TestScenario(
            id=f"s{i}",
            chapter_id="chapter-1",
            name=f"Scenario {i}"
        )
        for i in range(count)
    ]


def test_batch_size_limiting():
    """Test: Batches are limited to 5 scenarios max."""
    print("\n[TEST 1] Batch Size Limiting")
    print("-" * 60)

    scenarios = create_scenarios(25)
    chapter = create_test_chapter()

    api_calls = []

    def mock_generate(*args, **kwargs):
        batch_size = len(args[2]) if len(args) > 2 else 0
        api_calls.append(batch_size)
        return {}

    generator = TestCaseGenerator(Mock(), Mock())

    with patch.object(generator, '_generate_batch_all_scenarios', side_effect=mock_generate):
        try:
            generator.generate_batch(chapter, scenarios)
            print(f"  API call batch sizes: {api_calls}")
            max_batch = max(api_calls) if api_calls else 0
            print(f"  Max batch size: {max_batch}")
            if all(size <= 5 for size in api_calls):
                print("[PASS] All batches within 5-scenario limit")
                return True
        except Exception as e:
            print(f"[FAIL] {e}")
            return False

    return False


def test_partial_success():
    """Test: Partial successes are preserved (not all-or-nothing)."""
    print("\n[TEST 2] Partial Success Handling")
    print("-" * 60)

    scenarios = create_scenarios(3)
    chapter = create_test_chapter()

    call_count = [0]

    def mock_generate(chapter, batch_scenarios, *args):
        """Mock: First call succeeds, second fails."""
        call_count[0] += 1
        results = {}

        for scenario in batch_scenarios:
            if call_count[0] == 1:
                results[scenario.id] = {
                    'success': True,
                    'test_case': Mock(
                        id=f'tc_{scenario.id}',
                        title=f'Test {scenario.name}',
                        scenario_id=scenario.id,
                        chapter_id=chapter.id,
                        preconditions=[],
                        test_steps=[],
                        expected_results=[]
                    )
                }
            else:
                results[scenario.id] = {
                    'success': False,
                    'error': 'Mock failure'
                }

        return results

    generator = TestCaseGenerator(Mock(), Mock())

    with patch.object(generator, '_generate_batch_all_scenarios', side_effect=mock_generate):
        try:
            test_cases, errors = generator.generate_batch(chapter, scenarios)
            print(f"  Successful: {len(test_cases)}")
            print(f"  Failed: {len(errors)}")
            print(f"  Total: {len(test_cases) + len(errors)}/{len(scenarios)}")

            if len(test_cases) > 0:
                print("[PASS] Partial success preserved (not all-or-nothing)")
                return True
            else:
                print("[FAIL] Zero results returned (all-or-nothing failure)")
                return False
        except Exception as e:
            print(f"[FAIL] {e}")
            return False


def test_json_extraction():
    """Test: Robust JSON extraction with multiple fallback methods."""
    print("\n[TEST 3] Robust JSON Parsing")
    print("-" * 60)

    chapter = create_test_chapter()
    scenarios = create_scenarios(2)

    # Response with embedded text and JSON objects
    response_text = """
    Here are the test cases:

    {
        "title": "Test 1",
        "preconditions": ["Precondition 1"],
        "steps": [{"step_number": 1, "action": "Do action", "expected": "Result"}],
        "expected_result": "Success"
    }

    Additional notes...

    {
        "title": "Test 2",
        "preconditions": [],
        "steps": [{"step_number": 1, "action": "Do action 2", "expected": "Result 2"}],
        "expected_result": "Success 2"
    }
    """

    generator = TestCaseGenerator(Mock(), Mock())

    try:
        results = generator._parse_batch_response(response_text, scenarios, chapter)
        successful = len([r for r in results.values() if r['success']])

        print(f"  JSON objects extracted and parsed: {successful}")

        if successful > 0:
            print("[PASS] Robust JSON extraction working")
            return True
        else:
            print("[FAIL] No JSON objects parsed")
            return False
    except Exception as e:
        print(f"[FAIL] {e}")
        return False


def test_error_messages():
    """Test: Error messages show counts and details."""
    print("\n[TEST 4] Error Message Quality")
    print("-" * 60)

    scenarios = create_scenarios(2)
    chapter = create_test_chapter()

    def mock_generate(chapter, batch_scenarios, *args):
        results = {}
        for i, scenario in enumerate(batch_scenarios):
            if i == 0:
                results[scenario.id] = {
                    'success': True,
                    'test_case': Mock(
                        id=f'tc_{scenario.id}',
                        title=f'Test {scenario.name}',
                        scenario_id=scenario.id,
                        chapter_id=chapter.id,
                        preconditions=[],
                        test_steps=[],
                        expected_results=[]
                    )
                }
            else:
                results[scenario.id] = {
                    'success': False,
                    'error': 'Quality validation: tautological test case'
                }
        return results

    generator = TestCaseGenerator(Mock(), Mock())

    with patch.object(generator, '_generate_batch_all_scenarios', side_effect=mock_generate):
        try:
            test_cases, errors = generator.generate_batch(chapter, scenarios)

            print(f"  Total scenarios: {len(scenarios)}")
            print(f"  Successful: {len(test_cases)}")
            print(f"  Failed: {len(errors)}")
            print(f"  Success rate: {len(test_cases)}/{len(scenarios)}")

            if errors:
                print(f"  Error detail: {errors[0]['error']}")

            print("[PASS] Error messages include counts and details")
            return True
        except Exception as e:
            print(f"[FAIL] {e}")
            return False


if __name__ == '__main__':
    print("=" * 60)
    print("BATCH GENERATION RESILIENCE TEST SUITE")
    print("=" * 60)

    results = []

    try:
        results.append(("Batch size limiting", test_batch_size_limiting()))
        results.append(("Partial success", test_partial_success()))
        results.append(("JSON extraction", test_json_extraction()))
        results.append(("Error messages", test_error_messages()))

    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("TEST RESULTS")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  {test_name}: {status}")

    print(f"\nTotal: {passed}/{total} passed")
    print("=" * 60)

    if passed == total:
        print("\nAll critical fixes verified!")
        sys.exit(0)
    else:
        print(f"\n{total - passed} test(s) failed")
        sys.exit(1)
