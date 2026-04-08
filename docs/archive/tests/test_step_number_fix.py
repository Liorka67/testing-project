#!/usr/bin/env python3
"""
Test to verify step_number is generated correctly without API dependency.
This test demonstrates the fix for the step_number parsing error.
"""

import json
from unittest.mock import Mock
from app.generation.test_case_generator import TestCaseGenerator

def test_step_number_generation():
    """
    Test that step_number is generated dynamically from enumeration,
    NOT from API response.
    """
    # Create mock dependencies
    mock_ai_connector = Mock()
    mock_template_manager = Mock()
    generator = TestCaseGenerator(mock_ai_connector, mock_template_manager)

    # Simulated API response WITHOUT step_number in steps
    api_response = {
        "title": "User Login Test",
        "preconditions": ["User has valid credentials"],
        "steps": [
            {"action": "Open login page", "expected": "Login form is displayed"},
            {"action": "Enter username", "expected": "Username is entered"},
            {"action": "Enter password", "expected": "Password is masked"},
            {"action": "Click login", "expected": "Dashboard is shown"}
        ],
        "expected_result": "User is logged in",
        "source_nodes": [],
        "source_transitions": []
    }

    # Parse the test case (this would previously fail without step_number)
    try:
        test_case = generator._parse_test_case_response(
            json.dumps(api_response),
            chapter_id="ch1",
            scenario_id="s1"
        )

        # Verify steps were created with correct numbering
        assert len(test_case.test_steps) == 4, f"Expected 4 steps, got {len(test_case.test_steps)}"

        for i, step in enumerate(test_case.test_steps, start=1):
            assert step.step_number == i, f"Step {i} has number {step.step_number}"
            assert step.action, f"Step {i} has no action"
            assert step.expected_result, f"Step {i} has no expected result"

        print("[PASS] Test passed: step_number is generated correctly")
        print(f"  Generated {len(test_case.test_steps)} steps with correct numbering:")
        for step in test_case.test_steps:
            print(f"    Step {step.step_number}: {step.action} -> {step.expected_result}")
        return True

    except Exception as e:
        print(f"[FAIL] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_step_number_with_missing_fields():
    """
    Test that parsing works even if some steps have empty expected results.
    (Those steps should be skipped)
    """
    # Create mock dependencies
    mock_ai_connector = Mock()
    mock_template_manager = Mock()
    generator = TestCaseGenerator(mock_ai_connector, mock_template_manager)

    # API response with some steps missing expected result
    api_response = {
        "title": "Form Submission Test",
        "preconditions": ["Form is open"],
        "steps": [
            {"action": "Fill first field", "expected": "Field is populated"},
            {"action": "This step has no expected result", "expected": ""},  # Will be skipped
            {"action": "Submit form", "expected": "Success message appears"}
        ],
        "expected_result": "Form submitted successfully",
        "source_nodes": [],
        "source_transitions": []
    }

    try:
        test_case = generator._parse_test_case_response(
            json.dumps(api_response),
            chapter_id="ch1",
            scenario_id="s1"
        )

        # Should have 2 steps (third one skipped due to empty expected result)
        assert len(test_case.test_steps) == 2, f"Expected 2 steps (1 skipped), got {len(test_case.test_steps)}"

        # Verify numbering is sequential
        assert test_case.test_steps[0].step_number == 1
        assert test_case.test_steps[1].step_number == 2

        print("[PASS] Test passed: skipped steps don't affect numbering")
        print(f"  Generated {len(test_case.test_steps)} valid steps:")
        for step in test_case.test_steps:
            print(f"    Step {step.step_number}: {step.action}")
        return True

    except Exception as e:
        print(f"[FAIL] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Testing step_number fix...\n")
    test1 = test_step_number_generation()
    print()
    test2 = test_step_number_with_missing_fields()
    print()

    if test1 and test2:
        print("[SUCCESS] All tests passed! step_number dependency removed.")
    else:
        print("[ERROR] Some tests failed.")
