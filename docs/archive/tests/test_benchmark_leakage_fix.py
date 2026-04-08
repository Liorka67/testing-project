#!/usr/bin/env python3
"""
Test script to verify the benchmark leakage fix works correctly.
This test demonstrates that health measurement documents no longer generate
municipality/licensing scenarios.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.models import Chapter, TestScenario
from app.generation.scenario_generator import ScenarioGenerator
from app.generation.ai_connector import AIServiceConnector
from app.core.config import Config

def test_health_document_no_municipality_leakage():
    """
    Test that a health measurement document generates health-related scenarios,
    not municipality/licensing scenarios.
    """
    print("=" * 80)
    print("TESTING: Health Document - No Municipality Leakage")
    print("=" * 80)
    
    # Create a health measurement chapter (similar to MedidotLeumit.pdf content)
    health_chapter = Chapter(
        id="test_health_chapter",
        name="Health Measurements System",
        content="""
        The health measurement system allows users to track their vital signs and health metrics.
        
        Key features include:
        - BMI calculation and tracking
        - Blood pressure measurement recording
        - Weight monitoring over time
        - Pulse rate measurement
        - Measurement history viewing
        - List of available measurement types
        - Health trend analysis
        - Vital signs dashboard
        - Medical data export
        - Health goal setting
        
        Users can:
        1. Enter their height and weight to calculate BMI
        2. Record blood pressure readings (systolic/diastolic)
        3. Log daily weight measurements
        4. Track pulse rate during exercise
        5. View measurement history graphs
        6. Set health improvement goals
        7. Export data for medical consultations
        
        The system provides alerts for:
        - High blood pressure readings
        - Abnormal BMI values
        - Irregular pulse patterns
        - Missing measurement entries
        """,
        source_document_id="test_health_doc"
    )
    
    print(f"Chapter: {health_chapter.name}")
    print(f"Content length: {len(health_chapter.content)} characters")
    print(f"Key health terms in content: BMI, blood pressure, weight, pulse, measurement")
    print()
    
    # Initialize scenario generator (without AI connector for this test)
    try:
        config = Config()
        # Mock AI connector for testing
        class MockAIConnector:
            def generate_completion(self, prompt):
                # Return a mock response that would previously contain municipality terms
                # but should now be filtered out by our validation
                return '''[
                    {
                        "name": "User calculates BMI using height and weight",
                        "source_nodes": ["BMI calculation"],
                        "source_transitions": ["Enter height and weight"],
                        "flow_type": "component",
                        "is_end_to_end": false
                    },
                    {
                        "name": "Blood pressure measurement recording",
                        "source_nodes": ["Blood pressure measurement"],
                        "source_transitions": ["Record reading"],
                        "flow_type": "component", 
                        "is_end_to_end": false
                    },
                    {
                        "name": "Business owner opens license request",
                        "source_nodes": ["License request"],
                        "source_transitions": ["Open request"],
                        "flow_type": "component",
                        "is_end_to_end": false
                    }
                ]'''
        
        scenario_gen = ScenarioGenerator(
            ai_connector=MockAIConnector(),
            knowledge_indexer=None,
            min_scenarios=3,
            language_mode="english"
        )
        
        # Generate scenarios
        print("Generating scenarios...")
        scenarios = scenario_gen.generate_scenarios(health_chapter, num_scenarios=3)
        
        print(f"\nGenerated {len(scenarios)} scenarios:")
        for i, scenario in enumerate(scenarios, 1):
            print(f"{i}. {scenario.name}")
        
        # Check validation results
        if hasattr(health_chapter, 'metadata') and 'validation_results' in health_chapter.metadata:
            validation = health_chapter.metadata['validation_results']
            grounding = validation['grounding_validation']
            leakage = validation['leakage_detection']
            
            print(f"\n📊 Validation Results:")
            print(f"   - Average grounding score: {grounding['average_grounding_score']:.2f}")
            print(f"   - Benchmark leakage detected: {grounding['benchmark_leakage_detected']}")
            print(f"   - Rejected scenarios: {len(grounding['rejected_scenarios'])}")
            
            if leakage['leakage_detected']:
                print(f"\n⚠️ Leakage Details:")
                for contaminated in leakage['contaminated_scenarios']:
                    print(f"   - {contaminated['scenario_name']}")
                    print(f"     Leaked terms: {contaminated['leaked_terms']}")
            
            # Test assertions
            municipality_terms = ['license', 'licensing', 'permit', 'business', 'owner', 'municipality']
            health_terms = ['bmi', 'blood', 'pressure', 'weight', 'pulse', 'measurement', 'health']
            
            contaminated_scenarios = []
            health_scenarios = []
            
            for scenario in scenarios:
                scenario_lower = scenario.name.lower()
                has_municipality = any(term in scenario_lower for term in municipality_terms)
                has_health = any(term in scenario_lower for term in health_terms)
                
                if has_municipality and not has_health:
                    contaminated_scenarios.append(scenario.name)
                elif has_health:
                    health_scenarios.append(scenario.name)
            
            print(f"\n🎯 Content Analysis:")
            print(f"   - Health-related scenarios: {len(health_scenarios)}")
            print(f"   - Municipality-contaminated scenarios: {len(contaminated_scenarios)}")
            
            if contaminated_scenarios:
                print(f"\n❌ CONTAMINATION DETECTED:")
                for scenario_name in contaminated_scenarios:
                    print(f"   - {scenario_name}")
                print(f"\n🔧 FIX STATUS: FAILED - Municipality terms still present in health document scenarios")
                return False
            else:
                print(f"\n✅ SUCCESS: No municipality contamination detected!")
                print(f"🔧 FIX STATUS: WORKING - Source grounding validation is effective")
                return True
        else:
            print("\n⚠️ No validation results found in chapter metadata")
            return False
            
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run the benchmark leakage test."""
    print("Benchmark Leakage Fix Verification Test")
    print("Testing that health documents no longer generate municipality scenarios")
    print()
    
    success = test_health_document_no_municipality_leakage()
    
    print("\n" + "=" * 80)
    if success:
        print("✅ TEST PASSED: Benchmark leakage fix is working correctly")
        print("Health documents now generate health-related scenarios only")
    else:
        print("❌ TEST FAILED: Benchmark leakage still occurring")
        print("Municipality terms are still contaminating health document scenarios")
    print("=" * 80)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())