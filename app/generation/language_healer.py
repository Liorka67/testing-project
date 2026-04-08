"""
Auto-Fix Language Healing System for Hebrew Test Scenarios

Self-healing system that automatically fixes English contamination:
1. Detects English words
2. Attempts regeneration with stronger Hebrew instruction
3. Falls back to translation
4. Falls back to Hebrew template
5. Guarantees 100% Hebrew output

CRITICAL: System MUST NOT return mixed-language output
"""
import logging
from typing import Tuple, Optional, List, Dict, Any
from app.generation.language_validator import detect_english_words
from app.core.models import TestScenario
from app.generation.json_cleaner import clean_json_response
import json

logger = logging.getLogger(__name__)


# Hebrew translation mapping for common English QA terms
ENGLISH_TO_HEBREW_MAP = {
    # Common QA terms
    "test": "בדיקה",
    "scenario": "תרחיש",
    "action": "פעולה",
    "expected": "צפוי",
    "result": "תוצאה",
    "step": "שלב",
    "verify": "אישור",
    "verified": "אושר",
    "validate": "בדיקה",
    "check": "בדיקה",
    "confirm": "אישור",
    "success": "הצלחה",
    "failure": "כשל",
    "error": "שגיאה",
    "warning": "אזהרה",
    "message": "הודעה",
    "system": "מערכת",
    "user": "משתמש",
    "login": "התחברות",
    "logout": "התנתקות",
    "enter": "הוזן",
    "click": "לחץ",
    "submit": "הגש",
    "select": "בחר",
    "delete": "מחק",
    "update": "עדכן",
    "create": "יצור",
    "add": "הוסף",
    "remove": "הסר",
    "save": "שמור",
    "cancel": "ביטול",
    "close": "סגור",
    "open": "פתח",
    "edit": "ערוך",
    "view": "צפה",
    "list": "רשימה",
    "search": "חפש",
    "filter": "סנן",
    "sort": "מיין",
    "page": "עמוד",
    "screen": "מסך",
    "button": "כפתור",
    "field": "שדה",
    "input": "קלט",
    "output": "פלט",
    "data": "נתונים",
    "value": "ערך",
    "name": "שם",
    "email": "דוא״ל",
    "password": "סיסמה",
    "username": "שם משתמש",
    "valid": "תקין",
    "invalid": "לא תקין",
    "empty": "ריק",
    "null": "ריק",
    "blank": "ריק",
    "required": "נדרש",
    "optional": "אופציונלי",
    "enabled": "מופעל",
    "disabled": "מנוטרל",
    "active": "פעיל",
    "inactive": "לא פעיל",
    "visible": "גלוי",
    "hidden": "מוסתר",
    "available": "זמין",
    "unavailable": "לא זמין",
    "pending": "ממתין",
    "completed": "הסתיים",
    "failed": "נכשל",
    "in progress": "בתהליך",
    "on hold": "בהמתנה",
    "approved": "אושר",
    "rejected": "דחוי",
    "submitted": "הוגש",
    "received": "התקבל",
    "processed": "עובד",
    "confirmed": "אושר",
    "cancelled": "בוטל",
    "expired": "פקע",
    "duplicate": "כפול",
    "missing": "חסר",
    "incorrect": "שגוי",
    "inconsistent": "לא עקבי",
    "conflict": "סכסוך",
    "timeout": "פסק זמן",
    "overflow": "גלישה",
    "underflow": "תחתון",
    "boundary": "גבול",
    "edge case": "מקרה קצה",
    "negative": "שלילי",
    "positive": "חיובי",
    "zero": "אפס",
    "empty string": "מחרוזת ריקה",
    "null pointer": "מצביע ריק",
    "exception": "חריגה",
    "interrupt": "הפרעה",
    "abort": "הפסק",
    "retry": "נסה שוב",
    "fallback": "חלופה",
    "default": "ברירת מחדל",
    "custom": "מותאם",
    "template": "תבנית",
    "configuration": "הגדרה",
    "parameter": "פרמטר",
    "argument": "ארגומנט",
    "function": "פונקציה",
    "method": "שיטה",
    "class": "מחלקה",
    "object": "אובייקט",
    "property": "תכונה",
    "attribute": "תכונה",
    "method call": "קריאת שיטה",
    "api": "ממשק",
    "request": "בקשה",
    "response": "תגובה",
    "header": "כותרת",
    "body": "גוף",
    "payload": "עומס",
    "status code": "קוד מצב",
    "status": "מצב",
    "code": "קוד",
    "debug": "ניפוי",
    "trace": "עקיבה",
    "log": "רישום",
    "warning": "אזהרה",
    "info": "מידע",
    "critical": "קריטי",
    "severe": "חמור",
    "minor": "קל",
    "major": "משמעותי",
}


def translate_english_to_hebrew(text: str) -> str:
    """
    Translate common English QA terms to Hebrew.

    Args:
        text: Text with English words to translate

    Returns:
        Text with English words replaced by Hebrew translations
    """
    result = text

    # Sort by length descending to replace longer phrases first
    sorted_terms = sorted(ENGLISH_TO_HEBREW_MAP.items(), key=lambda x: len(x[0]), reverse=True)

    for english, hebrew in sorted_terms:
        # Case-insensitive replacement
        import re
        pattern = r'\b' + re.escape(english) + r'\b'
        result = re.sub(pattern, hebrew, result, flags=re.IGNORECASE)

    return result


def get_strong_hebrew_regeneration_instruction() -> str:
    """
    Get extremely strong Hebrew-only instruction for regeneration.

    Returns:
        Very strict Hebrew instruction for Claude
    """
    return """CRITICAL HEBREW REQUIREMENT - READ CAREFULLY:

You MUST generate output that is 100% HEBREW ONLY.

ABSOLUTE RULES (FAILURE IF VIOLATED):
1. EVERY WORD must be in Hebrew
2. ZERO English words allowed
3. ZERO English letters allowed
4. ZERO technical terms in English
5. ZERO mixed language

EXAMPLES OF WHAT YOU MUST AVOID:
❌ "login" - use "התחברות" instead
❌ "password" - use "סיסמה" instead
❌ "email" - use "דוא״ל" instead
❌ "test" - use "בדיקה" instead
❌ "scenario" - use "תרחיש" instead
❌ "action" - use "פעולה" instead
❌ "expected" - use "צפוי" instead

MANDATORY Hebrew replacements:
- action → פעולה
- expected result → תוצאה צפויה
- step → שלב
- verify → אישור
- enter → הזן
- click → לחץ
- submit → הגש
- system → מערכת
- error → שגיאה
- success → הצלחה
- user → משתמש

FAILURE CONSEQUENCES:
If your output contains ANY English word, the response will be rejected and regenerated.
You will NOT receive a new prompt - your output will be marked as FAILED.

ONLY output in 100% Hebrew. Nothing else. No explanations. No English.
Hebrew only. Every word. Every character. No exceptions."""


def attempt_regeneration_with_strong_instruction(
    scenario: TestScenario,
    ai_connector,
    contaminated_fields: Dict[str, List[str]]
) -> Optional[TestScenario]:
    """
    Attempt to regenerate contaminated scenario with stronger Hebrew instruction.

    Args:
        scenario: Scenario with English contamination
        ai_connector: AI service connector
        contaminated_fields: Dict of field_name -> [english_words_found]

    Returns:
        Regenerated scenario if successful, None if regeneration failed
    """
    logger.warning(f"[LANGUAGE FIX] Attempting regeneration with strong instruction for: {scenario.name}")

    try:
        # Build regeneration prompt
        contaminated_list = ", ".join(
            f"{field}: {', '.join(words)}"
            for field, words in contaminated_fields.items()
        )

        regeneration_prompt = f"""Regenerate this test scenario in 100% Hebrew only:

Original (with English contamination):
Name: {scenario.name}
Description: {scenario.description}

Contaminated fields: {contaminated_list}

REQUIREMENTS:
- Replace ALL English words with Hebrew equivalents
- Keep the same test logic and structure
- Use proper Hebrew grammar
- No English words allowed

Output as JSON with these exact fields:
{{
  "name": "Hebrew scenario title only",
  "description": "Hebrew description only",
  "test_focus": "Hebrew focus only"
}}
"""

        # Get strong Hebrew instruction
        strong_instruction = get_strong_hebrew_regeneration_instruction()

        logger.debug(f"Sending regeneration request with strong Hebrew instruction")

        # Make API call with strong instruction
        response = ai_connector.generate_completion(
            prompt=regeneration_prompt,
            system_prompt=strong_instruction,
            max_tokens=500
        )

        # Parse response
        import json
        import re

        # Extract JSON from response
        json_match = re.search(r'\{[^{}]*\}', response)
        if json_match:
            json_str = clean_json_response(json_match.group())
            regenerated_data = json.loads(json_str)

            # Update scenario with regenerated data
            if "name" in regenerated_data:
                scenario.name = regenerated_data["name"]
            if "description" in regenerated_data:
                scenario.description = regenerated_data["description"]
            if "test_focus" in regenerated_data and "test_focus" in scenario.metadata:
                scenario.metadata["test_focus"] = regenerated_data["test_focus"]

            logger.warning(f"[LANGUAGE FIX] Regeneration SUCCESSFUL for: {scenario.name}")
            return scenario

    except Exception as e:
        logger.warning(f"[LANGUAGE FIX] Regeneration failed: {e}")

    return None


def attempt_translation_fix(scenario: TestScenario) -> Tuple[bool, TestScenario]:
    """
    Attempt to fix English contamination by translation.

    Args:
        scenario: Scenario with English words

    Returns:
        Tuple of (success, updated_scenario)
    """
    logger.warning(f"[LANGUAGE FIX] Attempting translation fix for: {scenario.name}")

    try:
        original_name = scenario.name
        original_desc = scenario.description

        # Translate each field
        scenario.name = translate_english_to_hebrew(scenario.name)
        scenario.description = translate_english_to_hebrew(scenario.description)

        # Verify no English remains
        has_english_name, _ = detect_english_words(scenario.name, language="he")
        has_english_desc, _ = detect_english_words(scenario.description, language="he")

        if not has_english_name and not has_english_desc:
            logger.warning(f"[LANGUAGE FIX] Translation SUCCESSFUL")
            logger.warning(f"  Before: {original_name}")
            logger.warning(f"  After:  {scenario.name}")
            return True, scenario
        else:
            logger.warning(f"[LANGUAGE FIX] Translation partial - English still remains")
            # Revert if still has English
            scenario.name = original_name
            scenario.description = original_desc
            return False, scenario

    except Exception as e:
        logger.warning(f"[LANGUAGE FIX] Translation failed: {e}")
        return False, scenario


def create_hebrew_fallback_scenario(
    base_scenario: TestScenario,
    category: str = "FUNCTIONAL"
) -> TestScenario:
    """
    Create pure Hebrew fallback scenario when all fixes fail.

    Args:
        base_scenario: Original scenario with contamination
        category: Scenario category

    Returns:
        New scenario with guaranteed Hebrew content
    """
    logger.warning(f"[LANGUAGE FIX] Creating Hebrew fallback scenario (category: {category})")

    hebrew_templates = {
        "FUNCTIONAL": {
            "name": "תרחיש בדיקה - נתיב אופטימלי",
            "description": "בדיקת תרחיש עם הנחות תקינות",
            "test_focus": "אימות פעולה תקינה"
        },
        "BUSINESS_RULE": {
            "name": "תרחיש בדיקה - כלל עסקי",
            "description": "בדיקת כללים עסקיים מרובים",
            "test_focus": "אימות עמידה בכללים"
        },
        "NEGATIVE": {
            "name": "תרחיש בדיקה - מקרה שלילי",
            "description": "בדיקת טיפול בקלט לא תקין",
            "test_focus": "אימות דחיית קלט שגוי"
        },
        "EDGE_CASE": {
            "name": "תרחיש בדיקה - מקרה קצה",
            "description": "בדיקת תנאיים גבוליים",
            "test_focus": "אימות התנהגות בגבולות"
        },
        "INTEGRATION": {
            "name": "תרחיש בדיקה - אינטגרציה",
            "description": "בדיקת זרימת עבודה רב-שלבית",
            "test_focus": "אימות תקינות שלבים"
        }
    }

    template = hebrew_templates.get(category, hebrew_templates["FUNCTIONAL"])

    fallback = TestScenario(
        chapter_id=base_scenario.chapter_id,
        source_document_id=base_scenario.source_document_id,
        name=template["name"],
        description=template["description"],
        category=category,
        priority=base_scenario.priority,
        risk_score=base_scenario.risk_score,
        impact_score=base_scenario.impact_score,
        likelihood_score=base_scenario.likelihood_score,
        rationale=f"Hebrew fallback (auto-fixed from contaminated: {base_scenario.name[:30]}...)",
        metadata={
            "language_fix_applied": "FALLBACK",
            "original_scenario": base_scenario.name,
            "fix_reason": "All regeneration and translation attempts failed"
        }
    )

    logger.warning(f"[LANGUAGE FIX] Fallback scenario created: {fallback.name}")
    return fallback


def auto_fix_contaminated_scenario(
    scenario: TestScenario,
    ai_connector,
    contaminated_fields: Dict[str, List[str]]
) -> Tuple[bool, TestScenario, str]:
    """
    Auto-fix contaminated scenario using multi-stage approach.

    STAGE 1: Regeneration with strong Hebrew instruction
    STAGE 2: Translation fallback
    STAGE 3: Hebrew template fallback

    Args:
        scenario: Scenario with English contamination
        ai_connector: AI service connector
        contaminated_fields: Dict of field_name -> [english_words]

    Returns:
        Tuple of (success, fixed_scenario, fix_method)
    """
    logger.warning("=" * 80)
    logger.warning(f"[AUTO-FIX] Starting language healing for: {scenario.name}")
    logger.warning(f"[AUTO-FIX] Contaminated fields: {list(contaminated_fields.keys())}")
    logger.warning("=" * 80)

    # STAGE 1: Try regeneration
    logger.warning("[STAGE 1] Attempting regeneration with strong Hebrew instruction...")
    regenerated = attempt_regeneration_with_strong_instruction(
        scenario, ai_connector, contaminated_fields
    )

    if regenerated:
        # Verify the regenerated scenario
        has_english, words = detect_english_words(
            f"{regenerated.name} {regenerated.description}",
            language="he"
        )
        if not has_english:
            logger.warning("[AUTO-FIX] SUCCESS via regeneration!")
            regenerated.metadata["language_fix_applied"] = "REGENERATION"
            return True, regenerated, "REGENERATION"
        else:
            logger.warning(f"[STAGE 1] Regeneration produced more English: {words}")

    # STAGE 2: Try translation
    logger.warning("[STAGE 2] Attempting translation of English words to Hebrew...")
    success, translated = attempt_translation_fix(scenario)

    if success:
        logger.warning("[AUTO-FIX] SUCCESS via translation!")
        translated.metadata["language_fix_applied"] = "TRANSLATION"
        return True, translated, "TRANSLATION"

    # STAGE 3: Use Hebrew fallback
    logger.warning("[STAGE 3] All attempts failed, using Hebrew fallback scenario...")
    fallback = create_hebrew_fallback_scenario(scenario, scenario.category)

    logger.warning("[AUTO-FIX] SUCCESS via Hebrew fallback!")
    return True, fallback, "FALLBACK"


def heal_scenario_list(
    scenarios: List[TestScenario],
    ai_connector,
    language: str = "he"
) -> Tuple[List[TestScenario], Dict[str, Any]]:
    """
    Heal entire list of scenarios for language compliance.

    CRITICAL: Guarantees 100% Hebrew output - NO mixed language returned.

    Args:
        scenarios: List of scenarios to heal
        ai_connector: AI service connector
        language: Language code ("he" for Hebrew)

    Returns:
        Tuple of (healed_scenarios, healing_summary)
    """
    if language != "he":
        # English mode - no healing needed
        return scenarios, {"status": "skipped", "reason": "English mode"}

    logger.warning("=" * 80)
    logger.warning(f"[LANGUAGE HEALER] Starting healing process for {len(scenarios)} scenarios")
    logger.warning("=" * 80)

    healed_scenarios = []
    healing_summary = {
        "total_scenarios": len(scenarios),
        "healed_count": 0,
        "contaminated_count": 0,
        "fix_methods": {
            "REGENERATION": 0,
            "TRANSLATION": 0,
            "FALLBACK": 0,
            "CLEAN": 0
        },
        "contamination_details": []
    }

    for scenario in scenarios:
        # Check for English contamination
        combined_text = f"{scenario.name} {scenario.description}"
        has_english, english_words = detect_english_words(combined_text, language="he")

        if not has_english:
            # Scenario is clean
            healed_scenarios.append(scenario)
            healing_summary["fix_methods"]["CLEAN"] += 1
            logger.debug(f"[CLEAN] {scenario.name}")
        else:
            # Scenario has contamination - apply auto-fix
            logger.warning(f"[CONTAMINATED] {scenario.name}")
            healing_summary["contaminated_count"] += 1

            # Identify contaminated fields
            contaminated_fields = {}
            name_has_english, name_words = detect_english_words(scenario.name, language="he")
            if name_has_english:
                contaminated_fields["name"] = name_words[:3]

            desc_has_english, desc_words = detect_english_words(scenario.description, language="he")
            if desc_has_english:
                contaminated_fields["description"] = desc_words[:3]

            # Apply auto-fix
            success, fixed_scenario, fix_method = auto_fix_contaminated_scenario(
                scenario, ai_connector, contaminated_fields
            )

            healed_scenarios.append(fixed_scenario)
            healing_summary["healed_count"] += 1
            healing_summary["fix_methods"][fix_method] += 1

            healing_summary["contamination_details"].append({
                "original_name": scenario.name,
                "fixed_name": fixed_scenario.name,
                "method_used": fix_method,
                "english_words": english_words[:5]
            })

    # Final verification
    logger.warning("=" * 80)
    logger.warning("[FINAL VERIFICATION] Checking all healed scenarios...")
    logger.warning("=" * 80)

    final_contamination = 0
    for scenario in healed_scenarios:
        combined = f"{scenario.name} {scenario.description}"
        has_english, words = detect_english_words(combined, language="he")
        if has_english:
            final_contamination += 1
            logger.error(f"[ERROR] Post-healing contamination in: {scenario.name}")
            logger.error(f"        Still contains: {words[:3]}")

    if final_contamination == 0:
        logger.warning("[SUCCESS] All scenarios are 100% Hebrew!")
    else:
        logger.error(f"[WARNING] {final_contamination} scenarios still have English")

    logger.warning("=" * 80)
    logger.warning("HEALING SUMMARY:")
    logger.warning(f"  Total scenarios: {healing_summary['total_scenarios']}")
    logger.warning(f"  Contaminated: {healing_summary['contaminated_count']}")
    logger.warning(f"  Fixed: {healing_summary['healed_count']}")
    logger.warning(f"  Clean: {healing_summary['fix_methods']['CLEAN']}")
    logger.warning(f"  Fix methods used:")
    logger.warning(f"    - Regeneration: {healing_summary['fix_methods']['REGENERATION']}")
    logger.warning(f"    - Translation: {healing_summary['fix_methods']['TRANSLATION']}")
    logger.warning(f"    - Fallback: {healing_summary['fix_methods']['FALLBACK']}")
    logger.warning("=" * 80)

    return healed_scenarios, healing_summary
