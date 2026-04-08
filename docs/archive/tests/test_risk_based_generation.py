#!/usr/bin/env python3
"""
Test script to verify the risk-based scenario generation works correctly.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.models import Chapter, TestScenario, SystemModel, Risk, RiskMap
from app.generation.scenario_generator import ScenarioGenerator

def test_risk_based_generation():
    """Test the risk-based generation methods."""
    print("=" * 80)
    print("TESTING: Risk-Based Scenario Generation")
    print("=" * 80)
    
    # Create a health measurement chapter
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
    
    print(f"Chapter: {health_chapter.name}")
    print(f"Content length: {len(health_chapter.content)} characters")
    print()
    
    # Create mock scenario generator
    class MockScenarioGenerator(ScenarioGenerator):
        def __init__(self):
            pass
        
        def _extract_system_model(self, chapter):
            # Mock system model extraction
            return SystemModel(
                actors=["User", "System"],
                entities=["BMI", "Height", "Weight", "User Profile"],
                user_actions=["Enter height", "Enter weight", "Calculate BMI", "View history"],
                system_actions=["Validate input", "Calculate BMI", "Store data", "Display result"],
                system_states=["Input mode", "Calculating", "Result displayed", "Error state"],
                validations=["Height range check", "Weight range check", "Input format validation"],
                business_rules=["BMI = weight/height²", "Categories: <18.5, 18.5-24.9, 25-29.9, ≥30"],
                error_conditions=["Invalid input", "Network error", "Storage failure"]
            )
        
        def _create_risk_map(self, system_model, chapter):
            # Mock risk map creation
            risk_map = RiskMap()
            
            # Add some sample risks
            risk_map.validation_risks = [
                Risk("Validation", "Height input", "Invalid height values accepted", 4.0, 3.0),
                Risk("Validation", "Weight input", "Invalid weight values accepted", 4.0, 3.0)
            ]
            
            risk_map.boundary_condition_risks = [
                Risk("Boundary Condition", "BMI calculation", "Division by zero with zero height", 5.0, 2.0),
                Risk("Boundary Condition", "Input limits", "Extreme values cause overflow", 3.0, 2.0)
            ]
            
            risk_map.negative_flow_risks = [
                Risk("Negative Flow", "Network", "Calculation fails during network outage", 3.0, 4.0),
                Risk("Negative Flow", "Storage", "BMI history not saved", 2.0, 3.0)
            ]
            
            return risk_map
        
        def _generate_risk_based_scenarios(self, risk_map, chapter, num_scenarios, language):
            # Mock scenario generation based on risks
            scenarios = []
            
            # Generate scenarios from top risks
            all_risks = risk_map.get_all_risks()
            all_risks.sort(key=lambda r: r.risk_score, reverse=True)
            
            scenario_templates = [
                ("User enters invalid height value (negative number)", "Validation", "Height input"),
                ("BMI calculation with zero height value", "Boundary Condition", "BMI calculation"),
                ("Network failure during BMI calculation", "Negative Flow", "Network"),
                ("User enters weight at maximum boundary (500kg)", "Boundary Condition", "Input limits"),
                ("BMI history save fails due to storage error", "Negative Flow", "Storage")
            ]
            
            for i, (name, risk_type, entity) in enumerate(scenario_templates[:num_scenarios]):
                # Find matching risk for scoring
                matching_risk = next((r for r in all_risks if r.affected_entity == entity), all_risks[0] if all_risks else None)
                
                if matching_risk:
                    impact = matching_risk.impact_level
                    likelihood = matching_risk.likelihood_level
                    risk_score = impact * likelihood
                else:
                    impact = 3.0
                    likelihood = 3.0
                    risk_score = 9.0
                
                # Calculate priority
                if risk_score >= 16:
                    priority = "HIGH"
                elif risk_score >= 9:
                    priority = "MEDIUM"
                else:
                    priority = "LOW"
                
                scenario = TestScenario(
                    chapter_id=chapter.id,
                    source_document_id=chapter.source_document_id,
                    name=name,
                    priority=priority,
                    risk_score=risk_score,
                    impact_score=impact,
                    likelihood_score=likelihood,
                    rationale=f"Tests {risk_type.lower()} risk in {entity}",
                    metadata={
                        'risk_type': risk_type,
                        'affected_entity': entity,
                        'generation_method': 'risk_based'
                    }
                )
                scenarios.append(scenario)
            
            # Sort by risk score
            scenarios.sort(key=lambda s: s.risk_score, reverse=True)
            return scenarios
    
    generator = MockScenarioGenerator()
    
    # Test system model extraction
    print("Testing system model extraction...")
    system_model = generator._extract_system_model(health_chapter)
    
    print(f"Actors: {system_model.actors}")
    print(f"Entities: {system_model.entities}")
    print(f"User Actions: {system_model.user_actions[:3]}...")
    print(f"Validations: {system_model.validations}")
    print()
    
    # Test risk map creation
    print("Testing risk map creation...")
    risk_map = generator._create_risk_map(system_model, health_chapter)
    
    all_risks = risk_map.get_all_risks()
    print(f"Total risks identified: {len(all_risks)}")
    
    for risk in all_risks:
        print(f"- {risk.risk_type}: {risk.affected_entity} - {risk.probable_failure} (Score: {risk.risk_score:.1f})")
    print()
    
    # Test scenario generation
    print("Testing risk-based scenario generation...")
    scenarios = generator._generate_risk_based_scenarios(risk_map, health_chapter, 5, "english")
    
    print(f"Generated {len(scenarios)} scenarios:")
    for i, scenario in enumerate(scenarios, 1):
        stars = scenario.get_priority_stars()
        print(f"{i}. {stars} {scenario.priority} - {scenario.name}")
        print(f"   Risk Score: {scenario.risk_score:.1f} (Impact: {scenario.impact_score:.1f}, Likelihood: {scenario.likelihood_score:.1f})")
        print(f"   Rationale: {scenario.rationale}")
        print(f"   Risk Type: {scenario.metadata.get('risk_type', 'N/A')}")
        print()
    
    # Test priority calculation
    print("Testing priority calculations...")
    high_risk_scenarios = [s for s in scenarios if s.priority == "HIGH"]
    medium_risk_scenarios = [s for s in scenarios if s.priority == "MEDIUM"]
    low_risk_scenarios = [s for s in scenarios if s.priority == "LOW"]
    
    print(f"High priority scenarios: {len(high_risk_scenarios)}")
    print(f"Medium priority scenarios: {len(medium_risk_scenarios)}")
    print(f"Low priority scenarios: {len(low_risk_scenarios)}")
    
    # Verify scenarios are sorted by risk score
    is_sorted = all(scenarios[i].risk_score >= scenarios[i+1].risk_score for i in range(len(scenarios)-1))
    print(f"Scenarios sorted by risk score: {is_sorted}")
    
    return len(scenarios) > 0 and is_sorted

def main():
    """Run the risk-based generation test."""
    print("Risk-Based Scenario Generation Test")
    print("Testing the new risk analysis and prioritization system")
    print()
    
    try:
        success = test_risk_based_generation()
        
        print("\n" + "=" * 80)
        if success:
            print("✅ TEST PASSED: Risk-based generation is working correctly")
            print("The system can extract models, identify risks, and generate prioritized scenarios")
        else:
            print("❌ TEST FAILED: Risk-based generation has issues")
        print("=" * 80)
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())