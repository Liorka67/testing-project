#!/usr/bin/env python3
"""
Test script to verify that the SmartTestCaseGenerator removal works correctly.
This tests that we now get exactly one test case per scenario (not forced to 25).
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.models import Chapter, TestScenario
from app.generation.test_case_generator import TestCaseGenerator
from app.generation.template_manager import TemplateManager
from app.generation.ai_connector import AIServiceConnector
from app.core.config import Config

def test_direct_generation():
    """Test direct TestCaseGenerator usage (without SmartTestCaseGenerator wrapper)."""
    
    print("=" * 80)
    print("TESTING DIRECT TEST CASE GENERATION (NO SMART WRAPPER)")
    print("=" * 80)
    
    # Load config
    config = Config.load_from_file('config/config.yaml')
    
    # Create test chapter
    chapter = Chapter(
        id="test_chapter",
        name="סידור עבודה שבועי",
        content="""
        פרק זה עוסק בסידור עבודה שבועי למנהלי נפות.
        
        תהליך סידור העבודה כולל:
        1. פתיחת מסך סידור עבודה שבועי
        2. בחירת השבוע הרצוי
        3. שיבוץ עובדים למשמרות
        4. בדיקת מכסות שעות נוספות
        5. פרסום הסידור לעובדים
        
        כללים עסקיים:
        - לא ניתן לחרוג ממכסת שעות נוספות
        - כל משמרת חייבת להיות מאוישת
        - עובד לא יכול לעבוד יותר מ-12 שעות ביום
        """
    )
    
    # Create test scenarios (only 3 scenarios, not 25)
    scenarios = [
        TestScenario(
            id="scenario_1",
            name="שיבוץ עובד למשמרת רגילה",
            description="מנהל נפה משבץ עובד למשמרת רגילה בשבוע הנוכחי",
            priority="HIGH",
            impact_score=3.0,
            likelihood_score=4.0,
            risk_score=12.0
        ),
        TestScenario(
            id="scenario_2", 
            name="חריגה ממכסת שעות נוספות",
            description="ניסיון שיבוץ עובד שכבר הגיע למכסת השעות הנוספות",
            priority="HIGH",
            impact_score=5.0,
            likelihood_score=4.0,
            risk_score=20.0
        ),
        TestScenario(
            id="scenario_3",
            name="פרסום סידור עבודה",
            description="מנהל מפרסם את סידור העבודה השבועי לאחר השלמת כל השיבוצים",
            priority="MEDIUM",
            impact_score=2.0,
            likelihood_score=3.0,
            risk_score=6.0
        )
    ]
    
    print(f"Chapter: {chapter.name}")
    print(f"Scenarios: {len(scenarios)}")
    print()
    
    try:
        # Initialize components
        ai_connector = AIServiceConnector(config=config)
        template_manager = TemplateManager()
        
        # Create direct TestCaseGenerator (no SmartTestCaseGenerator wrapper)
        test_case_gen = TestCaseGenerator(
            ai_connector=ai_connector,
            template_manager=template_manager,
            knowledge_indexer=None,
            language_mode="hebrew"
        )
        
        print("Generating test cases directly (one per scenario)...")
        print()
        
        # Generate test cases - should get exactly 3 (one per scenario)
        test_cases, errors = test_case_gen.generate_batch(
            chapter=chapter,
            scenarios=scenarios,
            language_mode="hebrew"
        )
        
        print("=" * 80)
        print("RESULTS:")
        print("=" * 80)
        print(f"✓ Generated {len(test_cases)} test cases (expected: {len(scenarios)})")
        print(f"✓ Errors: {len(errors)}")
        print()
        
        # Show first 2 test cases as requested
        for i, test_case in enumerate(test_cases[:2], 1):
            print(f"--- TEST CASE {i} ---")
            print(f"Title: {test_case.title}")
            print(f"Scenario: {test_case.scenario_id}")
            print(f"Steps: {len(test_case.test_steps)}")
            print()
            
            for j, step in enumerate(test_case.test_steps[:3], 1):  # Show first 3 steps
                print(f"  Step {j}:")
                print(f"    Action: {step.action}")
                print(f"    Expected: {step.expected_result}")
                print()
        
        # Verify we got exactly one test case per scenario (not 25!)
        if len(test_cases) == len(scenarios):
            print("✅ SUCCESS: Got exactly one test case per scenario (no forced padding to 25)")
        else:
            print(f"❌ ISSUE: Expected {len(scenarios)} test cases, got {len(test_cases)}")
            
        if errors:
            print("\nErrors:")
            for error in errors:
                print(f"  - {error}")
                
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_direct_generation()