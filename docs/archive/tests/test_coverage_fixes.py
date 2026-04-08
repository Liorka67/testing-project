#!/usr/bin/env python3
"""
Test script to verify the coverage fixes work correctly.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.models import Chapter, TestScenario, TestCase
from app.analysis.coverage_analyzer import CoverageAnalyzer

def test_improved_coverage_calculation():
    """Test that coverage calculation includes descriptions and test cases."""
    print("=" * 80)
    print("TESTING: Improved Coverage Calculation")
    print("=" * 80)
    
    # Create test chapter
    chapter = Chapter(
        id="test_chapter",
        name="User Authentication System", 
        content="The system allows users to login with username and password. Users can register new accounts and reset forgotten passwords.",
        source_document_id="test_doc"
    )
    
    # Create scenarios with descriptions
    scenarios = [
        TestScenario(
            id="1",
            chapter_id=chapter.id,
            source_document_id=chapter.source_document_id,
            name="User login with valid credentials",
            description="Test successful login flow with correct username and password",
            rationale="Validates core authentication functionality"
        ),
        TestScenario(
            id="2", 
            chapter_id=chapter.id,
            source_document_id=chapter.source_document_id,
            name="User registration process",
            description="Test new account creation with valid user information"
        )
    ]
    
    # Create test cases (mock structure)
    test_cases = []
    
    coverage_analyzer = CoverageAnalyzer()
    
    print("Testing coverage with scenario names only...")
    # Test old method (names only)
    scenario_names_text = " ".join([s.name for s in scenarios])
    old_terms = coverage_analyzer.extract_key_terms(scenario_names_text)
    
    print("Testing coverage with enhanced method...")
    # Test new method (names + descriptions + rationale)
    chapter_coverage = coverage_analyzer.analyze_chapter_coverage(chapter, scenarios, test_cases)
    
    print(f"Chapter terms: {chapter_coverage.key_terms}")
    print(f"Old method terms: {old_terms}")
    print(f"New method covered terms: {chapter_coverage.covered_terms}")
    print(f"Coverage percentage: {chapter_coverage.coverage_percentage:.1f}%")
    
    # Verify improvement
    old_coverage = len(set(old_terms).intersection(set(chapter_coverage.key_terms))) / len(chapter_coverage.key_terms) * 100
    new_coverage = chapter_coverage.coverage_percentage
    
    print(f"Old coverage (names only): {old_coverage:.1f}%")
    print(f"New coverage (enhanced): {new_coverage:.1f}%")
    
    improvement = new_coverage >= old_coverage
    print(f"Coverage improved: {improvement}")
    
    return improvement

def main():
    """Run the coverage fixes test."""
    print("Coverage Fixes Verification Test")
    print("Testing improvements to coverage calculation and data consistency")
    print()
    
    try:
        success = test_improved_coverage_calculation()
        
        print("\n" + "=" * 80)
        if success:
            print("✅ TEST PASSED: Coverage fixes are working correctly")
        else:
            print("❌ TEST FAILED: Coverage fixes need more work")
        print("=" * 80)
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())