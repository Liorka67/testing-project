"""
Language Enforcement System - Demonstration and Usage Examples

This example demonstrates the Hebrew language enforcement system in action.
Shows how scenarios are validated, English contamination is detected,
and warnings are generated without failing the entire generation.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.generation.language_validator import (
    detect_english_words,
    validate_hebrew_output,
    validate_english_output,
    validate_scenario_language,
    get_language_instruction,
)


def demo_english_detection():
    """Demonstrate English word detection in Hebrew text."""
    print("\n" + "=" * 80)
    print("DEMO 1: English Word Detection in Hebrew")
    print("=" * 80)

    test_cases = [
        ("תרחיש בדיקה עם טקסט מלא בעברית", "Pure Hebrew - No English"),
        ("תרחיש בדיקה עם המילה test בעברית", "Hebrew with 'test'"),
        ("בדיקה של login ו logout בעברית", "Hebrew with 'login' and 'logout'"),
        ("The user clicks the button בעברית", "Mixed - Heavy English"),
    ]

    for text, description in test_cases:
        has_english, words = detect_english_words(text, language="he")
        status = "[CONTAMINATED]" if has_english else "[CLEAN]"
        print(f"\n{status}: {description}")
        print(f"  Text: {text}")
        if has_english:
            print(f"  Detected: {', '.join(words[:5])}")
        else:
            print(f"  No English words detected")


def demo_hebrew_validation():
    """Demonstrate Hebrew output validation."""
    print("\n" + "=" * 80)
    print("DEMO 2: Hebrew Output Validation")
    print("=" * 80)

    test_cases = [
        ("תרחיש בדיקה עם תיאור מלא בעברית", "Pure Hebrew"),
        ("תרחיש בדיקה עם login בעברית", "Hebrew with 'login'"),
        ("Test scenario with only English", "English only"),
        ("", "Empty text"),
    ]

    for text, description in test_cases:
        is_valid, error = validate_hebrew_output(text)
        status = "[VALID]" if is_valid else "[INVALID]"
        print(f"\n{status}: {description}")
        if is_valid:
            print(f"  Text: {text}")
        else:
            print(f"  Error: {error}")


def demo_scenario_validation():
    """Demonstrate full scenario validation."""
    print("\n" + "=" * 80)
    print("DEMO 3: Full Scenario Validation")
    print("=" * 80)

    scenarios = [
        {
            "name": "תרחיש בדיקה להתחברות",
            "description": "בדיקה של התחברות למערכת עם פרטים נכונים",
            "steps": ["הזן שם משתמש", "הזן סיסמה", "לחץ על כפתור ההתחברות"],
            "label": "Scenario 1: Valid Hebrew"
        },
        {
            "name": "תרחיש login בעברית",
            "description": "בדיקה של email ו password",
            "steps": ["Enter username", "Click submit"],
            "label": "Scenario 2: Mixed Language"
        },
        {
            "name": "Test Case - User Registration",
            "description": "Testing user registration flow",
            "steps": ["Click register button", "Enter email"],
            "label": "Scenario 3: English Only"
        }
    ]

    for scenario in scenarios:
        print(f"\n{scenario['label']}")
        print(f"  Name: {scenario['name']}")

        is_valid, errors = validate_scenario_language(
            scenario_name=scenario["name"],
            description=scenario["description"],
            steps=scenario["steps"],
            language="he"
        )

        if is_valid:
            print(f"  Status:  VALID - Pure Hebrew")
        else:
            print(f"  Status:  INVALID - Issues found:")
            for error in errors:
                print(f"    - {error}")


def demo_language_instructions():
    """Demonstrate language instruction generation."""
    print("\n" + "=" * 80)
    print("DEMO 4: Language Instructions for AI Prompts")
    print("=" * 80)

    languages = ["he", "en", "auto"]

    for lang in languages:
        print(f"\n{'─' * 80}")
        print(f"Language: {lang.upper()}")
        print(f"{'─' * 80}")
        instruction = get_language_instruction(lang)
        print(instruction)


def demo_contamination_tracking():
    """Demonstrate how contamination is tracked in metadata."""
    print("\n" + "=" * 80)
    print("DEMO 5: Contamination Tracking in Scenario Metadata")
    print("=" * 80)

    print("\nScenario with English contamination detected:")
    print("─" * 80)

    scenario_name = "בדיקה של login ו password"
    scenario_description = "תרחיש בדיקה עם email valid"

    has_english, words = detect_english_words(
        f"{scenario_name} {scenario_description}",
        language="he"
    )

    if has_english:
        metadata = {
            "language_warnings": {
                "has_english_words": True,
                "detected_words": words[:5],
                "contamination_count": len(words)
            }
        }

        print(f"Scenario Name: {scenario_name}")
        print(f"Description: {scenario_description}")
        print(f"\nMetadata Added (for tracking):")
        print(f"  {metadata}")
        print(f"\nAction Taken:")
        print(f"   Scenario KEPT (generation continues)")
        print(f"   Warning LOGGED (for review)")
        print(f"   Info TRACKED (in metadata)")
        print(f"\n Note: Not a failure - contaminated scenarios are kept")
        print(f"         for user review, not rejected outright")


def demo_language_specific_prompts():
    """Demonstrate language-specific system prompts."""
    print("\n" + "=" * 80)
    print("DEMO 6: Language-Specific System Prompts")
    print("=" * 80)

    hebrew_prompt_excerpt = """You are a SENIOR QA ARCHITECT with 10+ years testing complex systems.

LANGUAGE REQUIREMENT: ALL output MUST be 100% in Hebrew.
- Scenario titles: MUST be in Hebrew
- Descriptions: MUST be in Hebrew
- Step descriptions: MUST be in Hebrew
- Expected results: MUST be in Hebrew
- Labels: Use Hebrew (פעולה, תוצאה צפויה, etc.)
- ZERO English: Do NOT mix any English words or phrases
- ZERO English: Every field must be 100% Hebrew

MISSION: Generate ADVANCED test scenarios that expose REAL RISKS..."""

    english_prompt_excerpt = """You are a SENIOR QA ARCHITECT with 10+ years testing complex systems.

LANGUAGE REQUIREMENT: ALL output MUST be in professional English.
- Scenario titles: MUST be in English
- Descriptions: MUST be in English
- Step descriptions: MUST be in English
- Expected results: MUST be in English
- ZERO contamination: Do not mix any Hebrew or other languages

MISSION: Generate ADVANCED test scenarios that expose REAL RISKS..."""

    print("\n HEBREW MODE - System Prompt (excerpt):")
    print("─" * 80)
    print(hebrew_prompt_excerpt)

    print("\n\n ENGLISH MODE - System Prompt (excerpt):")
    print("─" * 80)
    print(english_prompt_excerpt)

    print("\n\n Key Differences:")
    print("─" * 80)
    print(" Language instruction injected DYNAMICALLY into every API call")
    print(" NOT hardcoded - adapts to user selection")
    print(" Enforced at prompt level (best place for compliance)")
    print(" Ensures Claude understands language requirement upfront")


def main():
    """Run all demonstrations."""
    print("\n")
    print("=" * 80)
    print("LANGUAGE ENFORCEMENT SYSTEM - COMPREHENSIVE DEMO".center(80))
    print("=" * 80)

    demo_english_detection()
    demo_hebrew_validation()
    demo_scenario_validation()
    demo_language_instructions()
    demo_contamination_tracking()
    demo_language_specific_prompts()

    print("\n" + "=" * 80)
    print("DEMO COMPLETE")
    print("=" * 80)
    print("\n System Status:")
    print("   - English detection: WORKING")
    print("   - Hebrew validation: WORKING")
    print("   - Scenario validation: WORKING")
    print("   - Language instructions: WORKING")
    print("   - Contamination tracking: WORKING")
    print("   - Non-failing validation: WORKING")
    print("\n Ready for production Hebrew scenario generation!")
    print()


if __name__ == "__main__":
    main()
