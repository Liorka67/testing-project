#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test coverage calculation fix - verifies coverage uses real scenario categories."""

import sys
import os

# Set UTF-8 encoding for Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"

from datetime import datetime
from app.core.models import TestScenario, Chapter
from app.generation.coverage_analyzer import CoverageAnalyzer

def test_coverage_with_real_categories():
    """Test that coverage calculation uses real scenario categories."""

    print("=" * 80)
    print("TEST: Coverage Calculation with Real Scenario Categories")
    print("=" * 80)

    # Create a test chapter
    chapter = Chapter(
        id="ch1",
        name="User Authentication",
        content="Test user login and authentication flows"
    )

    # Create test scenarios with different categories
    scenarios = [
        TestScenario(
            id="s1",
            name="Successful Login",
            category="FUNCTIONAL",
            chapter_id="ch1"
        ),
        TestScenario(
            id="s2",
            name="Invalid Password Validation",
            category="BUSINESS_RULE",
            chapter_id="ch1"
        ),
        TestScenario(
            id="s3",
            name="Empty Username Error Handling",
            category="NEGATIVE",
            chapter_id="ch1"
        ),
        TestScenario(
            id="s4",
            name="SQL Injection Edge Case",
            category="EDGE_CASE",
            chapter_id="ch1"
        ),
    ]

    # Analyze coverage
    analyzer = CoverageAnalyzer()
    coverage = analyzer.analyze_coverage(scenarios, chapter)

    print("\n[+] Coverage Analysis Results:")
    print(f"  Total Scenarios: {coverage['total_scenarios']}")
    print(f"  Coverage Score: {coverage['coverage_score']:.1f}%")
    print(f"\n[+] Category Breakdown:")
    for cat, count in coverage['category_breakdown'].items():
        print(f"    {cat}: {count}")

    print(f"\n[+] Coverage by Type:")
    print(f"    Functional: {coverage['overall_coverage']['flows_percent']:.0f}%")
    print(f"    Validations: {coverage['overall_coverage']['validations_percent']:.0f}%")
    print(f"    Error Handling: {coverage['overall_coverage']['error_handling_percent']:.0f}%")
    print(f"    Edge Cases: {coverage['overall_coverage']['edge_cases_percent']:.0f}%")

    # Validation 1: With all 4 categories, coverage should be 100%
    assert coverage['coverage_score'] == 100.0, \
        f"Expected 100% coverage with all categories, got {coverage['coverage_score']}"
    print("\n[PASS] Coverage is 100% when all categories present")

    # Validation 2: Category breakdown should match input
    assert coverage['category_breakdown']['FUNCTIONAL'] == 1, "FUNCTIONAL count mismatch"
    assert coverage['category_breakdown']['BUSINESS_RULE'] == 1, "BUSINESS_RULE count mismatch"
    assert coverage['category_breakdown']['NEGATIVE'] == 1, "NEGATIVE count mismatch"
    assert coverage['category_breakdown']['EDGE_CASE'] == 1, "EDGE_CASE count mismatch"
    print("[PASS] Category counts match input scenarios")

    # Validation 3: All coverage types should be 100%
    assert coverage['overall_coverage']['flows_percent'] == 100.0, "Functional should be 100%"
    assert coverage['overall_coverage']['validations_percent'] == 100.0, "Validations should be 100%"
    assert coverage['overall_coverage']['error_handling_percent'] == 100.0, "Error Handling should be 100%"
    assert coverage['overall_coverage']['edge_cases_percent'] == 100.0, "Edge Cases should be 100%"
    print("[PASS] All coverage types are 100%")

    # Validation 4: No missing areas
    assert len(coverage['missing_areas']) == 0, f"Expected no missing areas, got {coverage['missing_areas']}"
    print("[PASS] No missing areas")

    print("\n" + "=" * 80)
    print("TEST CASE 2: Partial Coverage")
    print("=" * 80)

    # Create scenarios with only 2 categories
    partial_scenarios = [
        TestScenario(
            id="s1",
            name="Successful Login",
            category="FUNCTIONAL",
            chapter_id="ch1"
        ),
        TestScenario(
            id="s2",
            name="Multiple Functional Tests",
            category="FUNCTIONAL",
            chapter_id="ch1"
        ),
        TestScenario(
            id="s3",
            name="Invalid Input Validation",
            category="BUSINESS_RULE",
            chapter_id="ch1"
        ),
    ]

    coverage_partial = analyzer.analyze_coverage(partial_scenarios, chapter)

    print("\n[+] Partial Coverage Analysis Results:")
    print(f"  Total Scenarios: {coverage_partial['total_scenarios']}")
    print(f"  Coverage Score: {coverage_partial['coverage_score']:.1f}%")
    print(f"\n[+] Category Breakdown:")
    for cat, count in coverage_partial['category_breakdown'].items():
        print(f"    {cat}: {count}")

    # With 2 out of 4 categories, coverage should be 50%
    assert coverage_partial['coverage_score'] == 50.0, \
        f"Expected 50% coverage with 2 categories, got {coverage_partial['coverage_score']}"
    print("\n[PASS] Coverage is 50% when 2/4 categories present")

    # Missing areas should list error and edge case
    assert "Error/negative scenarios" in coverage_partial['missing_areas'], \
        "Should report missing error scenarios"
    assert "Edge case scenarios" in coverage_partial['missing_areas'], \
        "Should report missing edge case scenarios"
    print("[PASS] Missing areas correctly identified")

    print("\n" + "=" * 80)
    print("TEST CASE 3: Zero Coverage (No Scenarios)")
    print("=" * 80)

    coverage_empty = analyzer.analyze_coverage([], chapter)

    print(f"\n[+] Empty Coverage Analysis Results:")
    print(f"  Coverage Score: {coverage_empty['coverage_score']:.1f}%")

    assert coverage_empty['coverage_score'] == 0.0, \
        f"Expected 0% coverage with no scenarios, got {coverage_empty['coverage_score']}"
    print("[PASS] Coverage is 0% when no scenarios")

    print("\n" + "=" * 80)
    print("TEST CASE 4: Coverage Summary String")
    print("=" * 80)

    summary = analyzer.get_coverage_summary(coverage)
    print(f"\n[+] Coverage Summary:\n  {summary}")

    # Summary should contain all category counts
    assert "1F" in summary, "Summary should show FUNCTIONAL count"
    assert "1V" in summary, "Summary should show BUSINESS_RULE count"
    assert "1E" in summary, "Summary should show NEGATIVE count"
    assert "1EC" in summary, "Summary should show EDGE_CASE count"
    print("[PASS] Coverage summary contains all category information")

    print("\n" + "=" * 80)
    print("ALL TESTS PASSED!")
    print("=" * 80)
    print("\nSummary:")
    print("  [OK] Coverage calculation uses real scenario categories")
    print("  [OK] Coverage is 100% when all categories present")
    print("  [OK] Coverage is 0% when no scenarios")
    print("  [OK] Partial coverage is calculated correctly")
    print("  [OK] Missing areas are identified correctly")
    print("  [OK] Coverage summary includes category breakdown")

if __name__ == "__main__":
    try:
        test_coverage_with_real_categories()
    except AssertionError as e:
        print(f"\n[FAIL] TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
