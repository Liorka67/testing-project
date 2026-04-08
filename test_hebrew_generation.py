#!/usr/bin/env python3
"""
Test script to verify Hebrew test case generation with all recent fixes.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.models import Chapter, TestScenario
from app.generation.test_case_generator import TestCaseGenerator
from app.generation.template_manager import TemplateManager
from app.generation.ai_connector import AIServiceConnector
from app.core.config import Config
import json

def test_hebrew_generation():
    """Test Hebrew test case generation with the updated prompt and language instructions."""
    print("=" * 80)
    print("TESTING: Hebrew Test Case Generation with Updated Fixes")
    print("=" * 80)
    
    # Create test chapter about weekly work schedule
    chapter = Chapter(
        id="test_chapter_hebrew",
        name="סידור עבודה שבועי",
        content="""
        מערכת סידור העבודה השבועי מאפשרת למנהלי נפות לתכנן ולנהל את סידור העבודה של הפקחים.
        
        תהליך סידור העבודה כולל:
        1. פתיחת מסך סידור עבודה שבועי
        2. בחירת השבוע הרצוי מהרשימה הנפתחת
        3. הוספת משמרות לפקחים השונים
        4. בדיקת מכסות שעות נוספות לכל פקח
        5. אישור ופרסום הסידור לעובדים
        
        כללים עסקיים:
        - לא ניתן לשבץ פקח מעבר למכסת השעות הנוספות שלו
        - כל משמרת חייבת להיות מאוישת במינימום פקח אחד
        - לאחר פרסום הסידור, העובדים מקבלים התראה אוטומטית
        - הסידור מקבל מספר ייחודי ומעבר לסטטוס "מפורסם"
        """,
        source_document_id="test_doc_hebrew"
    )
    
    # Create test scenarios
    scenarios = [
        TestScenario(
            id="scenario_1",
            chapter_id=chapter.id,
            source_document_id=chapter.source_document_id,
            name="מנהל נפה יוצר סידור עבודה שבועי חדש",
            priority="HIGH",
            risk_score=20.0
        ),
        TestScenario(
            id="scenario_2", 
            chapter_id=chapter.id,
            source_document_id=chapter.source_document_id,
            name="מנהל מנסה לשבץ פקח מעבר למכסת השעות הנוספות",
            priority="HIGH",
            risk_score=18.0
        )
    ]
    
    try:
        # Load configuration
        config = Config.load_from_file("config/config.yaml")
        
        # Initialize components
        ai_connector = AIServiceConnector(config=config)
        template_manager = TemplateManager()
        
        # Create test case generator with Hebrew language mode
        test_case_gen = TestCaseGenerator(
            ai_connector=ai_connector,
            template_manager=template_manager,
            knowledge_indexer=None,
            language_mode="hebrew"
        )
        
        print("🔄 Generating Hebrew test cases...")
        print()
        
        # Generate test cases for each scenario
        for i, scenario in enumerate(scenarios, 1):
            print(f"📝 SCENARIO {i}: {scenario.name}")
            print("-" * 60)
            
            try:
                # Generate test case
                test_case = test_case_gen.generate_test_case(
                    chapter=chapter,
                    scenario=scenario,
                    language_mode="hebrew"
                )
                
                print(f"✅ Generated test case: {test_case.title}")
                print()
                print("📋 RAW TEST CASE OUTPUT:")
                print("=" * 40)
                
                # Display raw test case details
                print(f"Title: {test_case.title}")
                print()
                
                print("Preconditions:")
                for j, precond in enumerate(test_case.preconditions, 1):
                    print(f"  {j}. {precond}")
                print()
                
                print("Test Steps:")
                for step in test_case.test_steps:
                    print(f"  Step {step.step_number}:")
                    print(f"    Action: {step.action}")
                    print(f"    Expected: {step.expected_result}")
                    print()
                
                print("Expected Results:")
                for j, result in enumerate(test_case.expected_results, 1):
                    print(f"  {j}. {result}")
                
                print("=" * 40)
                print()
                
                # Validate Hebrew content
                hebrew_validation = validate_hebrew_content(test_case)
                if hebrew_validation['is_valid']:
                    print("✅ Hebrew validation: PASSED")
                else:
                    print(f"❌ Hebrew validation: FAILED - {hebrew_validation['issues']}")
                
                print()
                print("=" * 80)
                print()
                
            except Exception as e:
                print(f"❌ Error generating test case for scenario {i}: {e}")
                import traceback
                traceback.print_exc()
                print()
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

def validate_hebrew_content(test_case):
    """Validate that the test case content is properly in Hebrew."""
    issues = []
    
    # Check for forbidden generic phrases in Hebrew
    forbidden_hebrew = [
        "הפעולה בוצעה",
        "התהליך הסתיים", 
        "הפעולה הושלמה בהצלחה",
        "המערכת מגיבה כצפוי"
    ]
    
    # Check title
    for phrase in forbidden_hebrew:
        if phrase in test_case.title:
            issues.append(f"Forbidden phrase in title: {phrase}")
    
    # Check steps
    for step in test_case.test_steps:
        for phrase in forbidden_hebrew:
            if phrase in step.expected_result:
                issues.append(f"Forbidden phrase in step {step.step_number}: {phrase}")
    
    # Check for English words (basic check)
    english_indicators = ["the", "and", "or", "is", "are", "was", "were", "action", "expected", "result"]
    for step in test_case.test_steps:
        for word in english_indicators:
            if f" {word} " in step.action.lower() or f" {word} " in step.expected_result.lower():
                issues.append(f"Possible English word in step {step.step_number}: {word}")
    
    return {
        'is_valid': len(issues) == 0,
        'issues': issues
    }

def main():
    """Run the Hebrew generation test."""
    print("Hebrew Test Case Generation Verification")
    print("Testing all recent fixes: prompt template, language instructions, fallback")
    print()
    
    # Check if API key is available
    if not os.getenv('OPENAI_API_KEY') and not os.getenv('ANTHROPIC_API_KEY'):
        print("⚠️ WARNING: No AI API key found in environment variables")
        print("Set OPENAI_API_KEY or ANTHROPIC_API_KEY to test with real AI generation")
        print("This test will show the structure but may fail on AI calls")
        print()
    
    try:
        success = test_hebrew_generation()
        
        print("\n" + "=" * 80)
        if success:
            print("✅ HEBREW GENERATION TEST COMPLETED")
            print("Review the raw output above to verify:")
            print("• Hebrew language quality")
            print("• Professional test case structure")
            print("• Specific expected results (not generic)")
            print("• 4+ meaningful test steps")
            print("• Business-focused content")
        else:
            print("❌ HEBREW GENERATION TEST FAILED")
            print("Check the error messages above for issues")
        print("=" * 80)
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())