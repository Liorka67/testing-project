#!/usr/bin/env python3
"""
Simple test to verify the benchmark leakage fix works.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.models import Chapter, TestScenario
from app.generation.scenario_generator import ScenarioGenerator

def test_validation_methods():
    """Test the new validation methods directly."""
    print("=" * 80)
    print("TESTING: Source Grounding Validation Methods")
    print("=" * 80)
    
    # Create a mock scenario generator (without AI connector)
    class MockScenarioGenerator(ScenarioGenerator):
        def __init__(self):
            # Initialize without AI connector
            pass
    
    generator = MockScenarioGenerator()
    
    # Test health document content
    health_content = """
    The health measurement system allows users to track their vital signs and health metrics.
    Key features include BMI calculation, blood pressure measurement, weight monitoring,
    pulse rate measurement, measurement history viewing, and health trend analysis.
    """
    
    # Test scenarios - some valid, some contaminated
    test_scenarios = [
        TestScenario(
            id="1",
            name="User calculates BMI using height and weight",
            chapter_id="test",
            source_document_id="test"
        ),
        TestScenario(
            id="2", 
            name="Blood pressure measurement recording",
            chapter_id="test",
            source_document_id="test"
        ),
        TestScenario(
            id="3",
            name="Business owner opens license request",  # This should be flagged as contaminated
            chapter_id="test",
            source_document_id="test"
        )
    ]
    
    print("Health document content:")
    print(health_content[:200] + "...")
    print()
    
    print("Test scenarios:")
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"{i}. {scenario.name}")
    print()
    
    # Test key term extraction
    print("Testing key term extraction...")
    chapter_terms = generator._extract_key_terms(health_content)
    print(f"Chapter terms: {chapter_terms[:10]}...")
    print()
    
    # Test source grounding validation
    print("Testing source grounding validation...")
    grounding_results = generator._validate_source_grounding(test_scenarios, health_content)
    
    print(f"Average grounding score: {grounding_results['average_grounding_score']:.2f}")
    print(f"Benchmark leakage detected: {grounding_results['benchmark_leakage_detected']}")
    print(f"Rejected scenarios: {len(grounding_results['rejected_scenarios'])}")
    print()
    
    # Test benchmark leakage detection
    print("Testing benchmark leakage detection...")
    leakage_results = generator._detect_benchmark_leakage(test_scenarios, health_content)
    
    print(f"Leakage detected: {leakage_results['leakage_detected']}")
    if leakage_results['contaminated_scenarios']:
        print("Contaminated scenarios:")
        for contaminated in leakage_results['contaminated_scenarios']:
            print(f"  - {contaminated['scenario_name']}")
            print(f"    Leaked terms: {contaminated['leaked_terms']}")
    print()
    
    # Analyze results
    health_scenarios = []
    contaminated_scenarios = []
    
    for validation in grounding_results['scenario_validations']:
        if validation['has_benchmark_leakage']:
            contaminated_scenarios.append(validation['scenario_name'])
        elif validation['grounding_score'] > 0:
            health_scenarios.append(validation['scenario_name'])
    
    print("🎯 Analysis Results:")
    print(f"   - Health-grounded scenarios: {len(health_scenarios)}")
    print(f"   - Contaminated scenarios: {len(contaminated_scenarios)}")
    
    if contaminated_scenarios:
        print(f"\n❌ CONTAMINATION DETECTED:")
        for scenario_name in contaminated_scenarios:
            print(f"   - {scenario_name}")
        print(f"\n🔧 FIX STATUS: The validation correctly detected contamination!")
        return True  # Validation is working
    else:
        print(f"\n✅ No contamination detected in validation")
        # Check if the municipality scenario was actually filtered out
        municipality_scenario_present = any("license" in s.name.lower() for s in test_scenarios)
        if municipality_scenario_present:
            print("⚠️ Municipality scenario was present but not detected as contamination")
            return False
        else:
            print("🔧 FIX STATUS: All scenarios are properly grounded")
            return True

def main():
    """Run the validation test."""
    print("Benchmark Leakage Fix - Validation Methods Test")
    print("Testing that validation methods correctly detect contamination")
    print()
    
    try:
        success = test_validation_methods()
        
        print("\n" + "=" * 80)
        if success:
            print("✅ TEST PASSED: Validation methods are working correctly")
            print("The fix can detect and filter out benchmark contamination")
        else:
            print("❌ TEST FAILED: Validation methods are not working properly")
        print("=" * 80)
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())