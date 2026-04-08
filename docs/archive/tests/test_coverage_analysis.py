#!/usr/bin/env python3
"""
Test script to verify the coverage analysis functionality works correctly.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.models import Chapter, TestScenario, TestCase
from app.analysis.coverage_analyzer import CoverageAnalyzer

def test_coverage_analysis():
    """Test the coverage analysis functionality."""
    print("=" * 80)
    print("TESTING: Coverage Analysis")
    print("=" * 80)
    
    # Create test chapter
    health_chapter = Chapter(
        id="test_health_chapter",
        name="BMI Calculation System",
        content="""
        The BMI calculation system allows users to calculate and track their Body Mass Index.
        
        Users can:
        1. Enter their height in centimeters or feet/inches
        2. Enter their weight in kilograms or pounds
        3. Calculate BMI using the formula: weight(kg) / height(m)²
        4. View BMI category (underweight, normal, overweight, obese)
        5. Save BMI history for tracking
        6. Set BMI goals and track progress
        
        System validations:
        - Height must be between 50-300 cm
        - Weight must be between 20-500 kg
        - BMI calculation must be accurate to 1 decimal place
        
        Error conditions:
        - Invalid height or weight values
        - Network connectivity issues
        - Database storage failures
        """,
        source_document_id="test_health_doc"
    )
    
    # Create test scenarios
    scenarios = [
        TestScenario(
            id="1",
            chapter_id=health_chapter.id,
            source_document_id=health_chapter.source_document_id,
            name="User enters height and weight to calculate BMI",
            priority="HIGH",
            risk_score=12.0,
            impact_score=4.0,
            likelihood_score=3.0,
            rationale="Tests core BMI calculation functionality"
        ),
        TestScenario(
            id="2",
            chapter_id=health_chapter.id,
            source_document_id=health_chapter.source_document_id,
            name="System validates height range between 50-300 cm",
            priority="MEDIUM",
            risk_score=9.0,
            impact_score=3.0,
            likelihood_score=3.0,
            rationale="Tests height validation rules"
        ),
        TestScenario(
            id="3",
            chapter_id=health_chapter.id,
            source_document_id=health_chapter.source_document_id,
            name="User saves BMI history for tracking progress",
            priority="MEDIUM",
            risk_score=8.0,
            impact_score=2.0,
            likelihood_score=4.0,
            rationale="Tests BMI history tracking feature"
        )
    ]
    
    print(f"Chapter: {health_chapter.name}")
    print(f"Content length: {len(health_chapter.content)} characters")
    print(f"Test scenarios: {len(scenarios)}")
    print()
    
    # Test coverage analysis
    coverage_analyzer = CoverageAnalyzer()
    
    print("Testing chapter coverage analysis...")
    chapter_coverage = coverage_analyzer.analyze_chapter_coverage(health_chapter, scenarios, [])
    
    print(f"Coverage Results:")
    print(f"  - Coverage Percentage: {chapter_coverage.coverage_percentage:.1f}%")
    print(f"  - Coverage Quality: {chapter_coverage.coverage_quality}")
    print(f"  - Key Terms: {len(chapter_coverage.key_terms)}")
    print(f"  - Covered Terms: {len(chapter_coverage.covered_terms)}")
    print(f"  - Uncovered Terms: {len(chapter_coverage.uncovered_terms)}")
    print()
    
    print("Key Terms (sample):")
    print(f"  {', '.join(chapter_coverage.key_terms[:10])}")
    print()
    
    print("Covered Terms (sample):")
    print(f"  {', '.join(chapter_coverage.covered_terms[:8])}")
    print()
    
    print("Uncovered Terms (sample):")
    print(f"  {', '.join(chapter_coverage.uncovered_terms[:8])}")
    print()
    
    print("Coverage Suggestions:")
    for suggestion in chapter_coverage.suggestions:
        print(f"  • {suggestion}")
    print()
    
    # Test project coverage analysis
    print("Testing project coverage analysis...")
    
    chapters = [health_chapter]
    all_scenarios = {health_chapter.id: scenarios}
    all_test_cases = {}
    
    project_coverage = coverage_analyzer.analyze_project_coverage(chapters, all_scenarios, all_test_cases)
    
    print(f"Project Coverage Results:")
    print(f"  - Total Chapters: {project_coverage.total_chapters}")
    print(f"  - Total Scenarios: {project_coverage.total_scenarios}")
    print(f"  - Total Test Cases: {project_coverage.total_test_cases}")
    print(f"  - Chapters with Scenarios: {project_coverage.chapters_with_scenarios}")
    print(f"  - Overall Coverage: {project_coverage.overall_coverage_percentage:.1f}%")
    print(f"  - Coverage Quality: {project_coverage.coverage_quality}")
    print()
    
    print("Project Suggestions:")
    for suggestion in project_coverage.suggestions:
        print(f"  • {suggestion}")
    print()
    
    # Verify coverage calculation makes sense
    success = True
    
    if chapter_coverage.coverage_percentage < 0 or chapter_coverage.coverage_percentage > 100:
        print("❌ Coverage percentage out of valid range")
        success = False
    
    if len(chapter_coverage.key_terms) == 0:
        print("❌ No key terms extracted")
        success = False
    
    if chapter_coverage.coverage_quality not in ["Poor", "Fair", "Good", "Excellent"]:
        print("❌ Invalid coverage quality")
        success = False
    
    if project_coverage.total_scenarios != len(scenarios):
        print("❌ Project scenario count mismatch")
        success = False
    
    return success

def main():
    """Run the coverage analysis test."""
    print("Coverage Analysis Test")
    print("Testing chapter and project coverage calculation")
    print()
    
    try:
        success = test_coverage_analysis()
        
        print("\n" + "=" * 80)
        if success:
            print("✅ TEST PASSED: Coverage analysis is working correctly")
            print("The system can calculate coverage metrics and provide insights")
        else:
            print("❌ TEST FAILED: Coverage analysis has issues")
        print("=" * 80)
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())