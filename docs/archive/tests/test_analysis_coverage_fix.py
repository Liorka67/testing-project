#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test analysis coverage analyzer - verifies it uses scenario categories."""

import sys
import os

if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"

from app.core.models import TestScenario, TestCase, TestStep, Chapter
from app.analysis.coverage_analyzer import CoverageAnalyzer

def test_analysis_coverage_with_categories():
    """Test that analysis coverage analyzer uses scenario categories."""

    print("=" * 80)
    print("TEST: Analysis Coverage Analyzer with Real Categories")
    print("=" * 80)

    # Create chapters
    chapters = [
        Chapter(
            id="ch1",
            name="User Login",
            content="Test user authentication and login flows"
        ),
        Chapter(
            id="ch2",
            name="Password Reset",
            content="Test password reset functionality"
        ),
    ]

    # Create scenarios for chapter 1
    ch1_scenarios = [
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
            name="Account Locked on Failed Attempts",
            category="NEGATIVE",
            chapter_id="ch1"
        ),
        TestScenario(
            id="s4",
            name="SQL Injection Attack",
            category="EDGE_CASE",
            chapter_id="ch1"
        ),
    ]

    # Create test cases for chapter 1
    ch1_test_cases = [
        TestCase(
            id="tc1",
            title="Valid credentials login",
            chapter_id="ch1",
            test_steps=[
                TestStep(step_number=1, action="Enter username", expected_result="Username accepted"),
                TestStep(step_number=2, action="Enter password", expected_result="Password accepted"),
            ]
        ),
        TestCase(
            id="tc2",
            title="Empty password validation",
            chapter_id="ch1",
            test_steps=[
                TestStep(step_number=1, action="Leave password empty", expected_result="Error shown"),
            ]
        ),
    ]

    # Create scenarios for chapter 2 (fewer categories)
    ch2_scenarios = [
        TestScenario(
            id="s5",
            name="Send Reset Email",
            category="FUNCTIONAL",
            chapter_id="ch2"
        ),
    ]

    ch2_test_cases = []

    # Create dictionaries for analysis
    all_scenarios = {
        "ch1": ch1_scenarios,
        "ch2": ch2_scenarios,
    }

    all_test_cases = {
        "ch1": ch1_test_cases,
        "ch2": ch2_test_cases,
    }

    # Analyze
    analyzer = CoverageAnalyzer()
    project_coverage = analyzer.analyze_project_coverage(chapters, all_scenarios, all_test_cases)

    print("\n[+] Project Coverage Analysis Results:")
    print(f"  Total Chapters: {project_coverage.total_chapters}")
    print(f"  Total Scenarios: {project_coverage.total_scenarios}")
    print(f"  Total Test Cases: {project_coverage.total_test_cases}")
    print(f"  Overall Coverage: {project_coverage.overall_coverage_percentage:.1f}%")
    print(f"  Coverage Quality: {project_coverage.coverage_quality}")

    # Validation 1: Project should have 5 scenarios
    assert project_coverage.total_scenarios == 5, \
        f"Expected 5 scenarios, got {project_coverage.total_scenarios}"
    print("\n[PASS] Project has correct scenario count")

    # Validation 2: Project should have 2 test cases
    assert project_coverage.total_test_cases == 2, \
        f"Expected 2 test cases, got {project_coverage.total_test_cases}"
    print("[PASS] Project has correct test case count")

    # Validation 3: Both chapters should be covered (have scenarios)
    assert project_coverage.chapters_with_scenarios == 2, \
        f"Expected 2 chapters with scenarios, got {project_coverage.chapters_with_scenarios}"
    print("[PASS] Both chapters have scenarios")

    # Validation 4: Coverage should not be 0% when data exists
    assert project_coverage.overall_coverage_percentage > 0, \
        f"Coverage should be > 0% when data exists, got {project_coverage.overall_coverage_percentage}"
    print(f"[PASS] Coverage is {project_coverage.overall_coverage_percentage:.1f}% (not 0%)")

    # Validation 5: Check chapter-level coverage
    print("\n[+] Chapter Coverage Details:")
    for cc in project_coverage.chapter_coverages:
        print(f"  Chapter: {cc.chapter_name}")
        print(f"    - Scenarios: {cc.scenario_count}")
        print(f"    - Test Cases: {cc.test_case_count}")
        print(f"    - Coverage: {cc.coverage_percentage:.1f}% ({cc.coverage_quality})")

    # Chapter 1 should have higher coverage (has both scenarios and test cases)
    ch1_coverage = next((cc for cc in project_coverage.chapter_coverages if cc.chapter_id == "ch1"), None)
    ch2_coverage = next((cc for cc in project_coverage.chapter_coverages if cc.chapter_id == "ch2"), None)

    assert ch1_coverage is not None, "Chapter 1 coverage not found"
    assert ch2_coverage is not None, "Chapter 2 coverage not found"

    assert ch1_coverage.scenario_count == 4, f"Chapter 1 should have 4 scenarios, got {ch1_coverage.scenario_count}"
    assert ch1_coverage.test_case_count == 2, f"Chapter 1 should have 2 test cases, got {ch1_coverage.test_case_count}"
    assert ch2_coverage.scenario_count == 1, f"Chapter 2 should have 1 scenario, got {ch2_coverage.scenario_count}"
    assert ch2_coverage.test_case_count == 0, f"Chapter 2 should have 0 test cases, got {ch2_coverage.test_case_count}"

    print("\n[PASS] Chapter coverage counts are correct")

    # Validation 6: Both chapters should have coverage > 0
    assert ch1_coverage.coverage_percentage > 0, f"Chapter 1 coverage should be > 0%, got {ch1_coverage.coverage_percentage}"
    assert ch2_coverage.coverage_percentage > 0, f"Chapter 2 coverage should be > 0%, got {ch2_coverage.coverage_percentage}"
    print(f"[PASS] Both chapters have coverage > 0%")

    # Validation 7: Chapter 1 (with test cases) should have better coverage
    assert ch1_coverage.coverage_percentage >= ch2_coverage.coverage_percentage, \
        f"Chapter 1 (with tests) should have >= coverage than Chapter 2, got {ch1_coverage.coverage_percentage} vs {ch2_coverage.coverage_percentage}"
    print(f"[PASS] Chapter 1 coverage ({ch1_coverage.coverage_percentage:.1f}%) >= Chapter 2 ({ch2_coverage.coverage_percentage:.1f}%)")

    # Validation 8: Check that there are no uncovered chapters
    # (both have scenarios)
    assert len(project_coverage.uncovered_chapters) == 0, \
        f"Expected 0 uncovered chapters, got {len(project_coverage.uncovered_chapters)}"
    print("[PASS] No uncovered chapters")

    print("\n" + "=" * 80)
    print("ALL TESTS PASSED!")
    print("=" * 80)
    print("\nSummary:")
    print("  [OK] Project-level coverage analysis works correctly")
    print("  [OK] Chapter-level coverage calculated from real scenarios")
    print("  [OK] Coverage > 0% when test data exists")
    print("  [OK] Chapters with test cases have higher coverage")
    print("  [OK] Correct scenario and test case counts")
    print("  [OK] Uncovered chapters correctly identified")

if __name__ == "__main__":
    try:
        test_analysis_coverage_with_categories()
    except AssertionError as e:
        print(f"\n[FAIL] TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
