#!/usr/bin/env python
"""
Test dynamic fallback generation - verify NO generic templates are used.
"""
import sys
from app.generation.fallback_generator import FallbackTestCaseGenerator
from app.generation.emergency_generator import EmergencyTestCaseGenerator
from app.generation.test_case_generator import TestCaseGenerator
from app.core.models import Chapter, TestScenario

# Generic phrases that MUST NEVER appear
FORBIDDEN_PHRASES = [
    "user performs the required",
    "user performs the",
    "user verifies",
    "user verifies the results",
    "results match",
    "process completed",
    "process completes successfully",
    "operation successful",
    "operation executed",
    "action completed",
    "הדף נטען בהצלחה",  # Hebrew: page loaded successfully
    "הפעולה מתבצעת",    # Hebrew: action is being performed
    "התוצאות מוצגות",   # Hebrew: results are displayed
    "הצליח",             # Hebrew: succeeded/successful
    "בוצע בהצלחה",       # Hebrew: performed successfully
]

def check_for_generic_phrases(test_case) -> list:
    """Check if test case contains any forbidden generic phrases."""
    violations = []

    for step in test_case.test_steps:
        action_lower = step.action.lower()
        expected_lower = step.expected_result.lower()

        for phrase in FORBIDDEN_PHRASES:
            phrase_lower = phrase.lower()
            if phrase_lower in action_lower:
                violations.append(f"Step {step.step_number} ACTION contains '{phrase}'")
            if phrase_lower in expected_lower:
                violations.append(f"Step {step.step_number} EXPECTED contains '{phrase}'")

    return violations

def test_fallback_generator():
    """Test FallbackTestCaseGenerator produces dynamic content."""
    print("\n" + "="*80)
    print("TEST: FallbackTestCaseGenerator (fallback_generator.py)")
    print("="*80)

    gen = FallbackTestCaseGenerator(language="english")

    # Test scenario
    chapter = Chapter(
        id="ch1",
        name="Test Chapter",
        content="Sample content",
        source_document_id="doc1"
    )

    scenario = TestScenario(
        id="sc1",
        name="Invalid shift time validation",
        category="NEGATIVE"
    )

    # Generate minimal fallback
    test_case = gen.generate_minimal(
        chapter_id="ch1",
        scenario_id="sc1",
        scenario_name="Invalid shift time validation",
        language="english"
    )

    violations = check_for_generic_phrases(test_case)
    if violations:
        print("[FAIL] Found generic phrases")
        for v in violations:
            print(f"   - {v}")
        return False

    print("[PASS] No generic phrases found")
    print(f"Generated test case: '{test_case.title}'")
    for step in test_case.test_steps:
        print(f"  Step {step.step_number}:")
        print(f"    Action: {step.action[:70]}...")
        print(f"    Expected: {step.expected_result[:70]}...")
    return True

def test_emergency_generator():
    """Test EmergencyTestCaseGenerator produces dynamic content."""
    print("\n" + "="*80)
    print("TEST: EmergencyTestCaseGenerator (emergency_generator.py)")
    print("="*80)

    from app.generation.ai_connector import AIServiceConnector
    try:
        ai_connector = AIServiceConnector()
    except Exception as e:
        # If consent issue, create a mock connector
        from unittest.mock import MagicMock
        ai_connector = MagicMock()
        ai_connector.generate_completion = MagicMock(return_value="Step: Test")

    gen = EmergencyTestCaseGenerator(ai_connector, language_mode="english")

    chapter = Chapter(
        id="ch1",
        name="Test Chapter",
        content="Sample content",
        source_document_id="doc1"
    )

    scenario = TestScenario(
        id="sc1",
        name="Shift management error handling",
        category="NEGATIVE"
    )

    # Test _create_fallback_test_case
    test_case = gen._create_fallback_test_case(scenario, chapter, language="english")

    violations = check_for_generic_phrases(test_case)
    if violations:
        print("[FAIL] Found generic phrases in _create_fallback_test_case")
        for v in violations:
            print(f"   - {v}")
        return False

    # Test _create_fallback_test_case_simple
    test_case2 = gen._create_fallback_test_case_simple(
        "Employee validation",
        chapter,
        language="english"
    )

    violations2 = check_for_generic_phrases(test_case2)
    if violations2:
        print("[FAIL] Found generic phrases in _create_fallback_test_case_simple")
        for v in violations2:
            print(f"   - {v}")
        return False

    print("[PASS] No generic phrases found in EmergencyTestCaseGenerator")
    print(f"Generated test cases:")
    for tc in [test_case, test_case2]:
        print(f"  - '{tc.title}'")
        for step in tc.test_steps[:1]:  # Show first step
            print(f"    Step {step.step_number}: {step.action[:60]}...")
    return True

def test_scenario_keyword_extraction():
    """Test that keyword extraction works correctly."""
    print("\n" + "="*80)
    print("TEST: Scenario Keyword Extraction")
    print("="*80)

    gen = FallbackTestCaseGenerator()

    test_cases = [
        ("Invalid shift time validation", ["invalid", "shift", "time"]),
        ("Employee data update", ["employee", "data", "update"]),
        ("Test system restart", ["system", "restart"]),
    ]

    all_passed = True
    for scenario_name, expected_keywords in test_cases:
        keywords = gen._extract_keywords(scenario_name)
        print(f"Scenario: '{scenario_name}'")
        print(f"  Keywords: {keywords}")

        # Check that main keyword is in the expected list
        if keywords and keywords[0].lower() in [k.lower() for k in expected_keywords]:
            print(f"  [OK] Main keyword '{keywords[0]}' is relevant")
        else:
            print(f"  [FAIL] Keywords don't match expected {expected_keywords}")
            all_passed = False

    return all_passed

def test_hebrew_fallback():
    """Test Hebrew language fallback."""
    print("\n" + "="*80)
    print("TEST: Hebrew Language Fallback")
    print("="*80)

    gen = FallbackTestCaseGenerator(language="hebrew")

    chapter = Chapter(
        id="ch1",
        name="פרק בדיקה",
        content="תוכן לדוגמה",
        source_document_id="doc1"
    )

    scenario = TestScenario(
        id="sc1",
        name="תיקיית הדפסה",
        category="FUNCTIONAL"
    )

    test_case = gen.generate_minimal(
        chapter_id="ch1",
        scenario_id="sc1",
        scenario_name="תיקיית הדפסה",
        language="hebrew"
    )

    violations = check_for_generic_phrases(test_case)
    if violations:
        print("[FAIL] Found generic phrases in Hebrew")
        for v in violations:
            print(f"   - {v}")
        return False

    print("[PASS] No generic phrases in Hebrew")
    print(f"Generated test case with {len(test_case.test_steps)} steps")
    print("  [Hebrew test case generated successfully]")
    return True

if __name__ == "__main__":
    results = []

    results.append(("FallbackTestCaseGenerator", test_fallback_generator()))
    results.append(("EmergencyTestCaseGenerator", test_emergency_generator()))
    results.append(("Scenario Keyword Extraction", test_scenario_keyword_extraction()))
    results.append(("Hebrew Language Fallback", test_hebrew_fallback()))

    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    for test_name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{status}: {test_name}")

    all_passed = all(passed for _, passed in results)
    sys.exit(0 if all_passed else 1)
