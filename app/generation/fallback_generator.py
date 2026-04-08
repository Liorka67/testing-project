"""
Fallback Generator - Structured Fallback

When JSON recovery fails, generates structured test cases programmatically.
Ensures system NEVER breaks due to JSON failure.

Guarantees:
  - Valid TestCase objects
  - Required fields filled
  - Proper categorization
  - Language-aware content (Hebrew/English)
"""
import logging
from typing import List, Optional, Literal
from app.core.models import TestCase, TestStep, Chapter, TestScenario

logger = logging.getLogger(__name__)

LanguageMode = Literal["hebrew", "english", "auto"]


class FallbackTestCaseGenerator:
    """
    Generate structured test cases when JSON parsing fails.

    Ensures system never crashes - always produces valid output.
    """

    def __init__(self, language: LanguageMode = "auto"):
        self.language = language

    def generate_from_scenario(
        self,
        chapter: Chapter,
        scenario: TestScenario,
        language: Optional[LanguageMode] = None
    ) -> TestCase:
        """
        Generate fallback test case from scenario.

        Args:
            chapter: Chapter containing the scenario
            scenario: Scenario to generate test case for
            language: Override language

        Returns:
            Valid TestCase object (never None or invalid)
        """
        lang = language or self.language or self._detect_language(chapter.content)

        logger.warning("=" * 80)
        logger.warning("🔴 [FALLBACK] Generating fallback test case")
        logger.warning(f"Scenario: {scenario.name}")
        logger.warning(f"Language: {lang}")
        logger.warning("=" * 80)

        # Extract scenario info
        scenario_name = scenario.name or "Test Scenario"
        category = scenario.category or "FUNCTIONAL"

        # Generate test case title
        title = self._generate_title(scenario_name, category, lang)

        # Generate test steps
        steps = self._generate_steps(scenario_name, category, lang)

        # Create TestCase
        test_case = TestCase(
            chapter_id=chapter.id,
            scenario_id=scenario.id,
            title=title,
            preconditions=[],
            test_steps=steps,
            expected_results=[],
            source_nodes=[],
            source_transitions=[]
        )

        logger.warning(f"✅ [FALLBACK] Generated fallback test case: '{title}'")
        logger.warning(f"   Steps: {len(steps)}")
        logger.warning("=" * 80)

        return test_case

    def _detect_language(self, text: str) -> str:
        """Detect language from text."""
        if not text:
            return "english"

        # Simple heuristic: count Hebrew characters
        hebrew_pattern = r'[\u0590-\u05FF]'
        import re
        hebrew_chars = len(re.findall(hebrew_pattern, text))

        if hebrew_chars > 10:
            return "hebrew"
        return "english"

    def _generate_title(self, scenario_name: str, category: str, lang: str) -> str:
        """Generate test case title."""
        if lang == "hebrew":
            titles = {
                "FUNCTIONAL": f"תרחיש: {scenario_name} - נתיב אופטימלי",
                "BUSINESS_RULE": f"תרחיש: {scenario_name} - כלל עסקי",
                "NEGATIVE": f"תרחיש: {scenario_name} - מקרה שלילי",
                "EDGE_CASE": f"תרחיש: {scenario_name} - מקרה קצה",
                "INTEGRATION": f"תרחיש: {scenario_name} - אינטגרציה",
            }
            return titles.get(category, titles["FUNCTIONAL"])
        else:
            titles = {
                "FUNCTIONAL": f"Test: {scenario_name} - Happy Path",
                "BUSINESS_RULE": f"Test: {scenario_name} - Business Rule",
                "NEGATIVE": f"Test: {scenario_name} - Negative Case",
                "EDGE_CASE": f"Test: {scenario_name} - Edge Case",
                "INTEGRATION": f"Test: {scenario_name} - Integration",
            }
            return titles.get(category, titles["FUNCTIONAL"])

    def _generate_steps(
        self,
        scenario_name: str,
        category: str,
        lang: str,
        num_steps: int = 5
    ) -> List[TestStep]:
        """Generate fallback test steps with concrete, specific expected results."""
        steps = []

        if lang == "hebrew":
            # Hebrew template steps - ALL with concrete expected results
            # NO generic phrases like "הצלחה", "בוצע בהצלחה", etc.
            templates = [
                (
                    "משתמש מתחיל את התהליך",
                    "המערכת מציגה את הדף הראשוני עם כל השדות הנדרשים מוצגים ופעילים"
                ),
                (
                    "משתמש מעדכן את הנתונים הדרושים בשדות",
                    "כל ערך שהוזן מתקבל; לא מוצגות הודעות שגיאה לנתונים תקינים"
                ),
                (
                    "משתמש משלח את הטופס",
                    "המערכת מטבעת את כל השדות; לא מוצגות שגיאות והגשה מתקבלת; מסך טעינה מופיע"
                ),
                (
                    "מערכת מעבדת את הבקשה",
                    "הבקשה עוברת למצב הבא; הסטטוס משתנה ל-'בעיבוד' ומזהה ייחודי מוצמד"
                ),
                (
                    "משתמש מוודא את התוצאה",
                    "דף התוצאה מציג את הרשומה המעודכנת עם הסטטוס החדש ומזהה ייחודי"
                ),
                (
                    "משתמש משלים את התהליך",
                    "המערכת מציגה את מצב ההשלמה; הרשומות עודכנו והמשתמש קיבל אישור סיום"
                ),
            ]
        else:
            # English template steps - with concrete state changes
            # NEVER use generic phrases like "operation successful", "outcome verified", etc.
            templates = [
                (
                    "User initiates the process and confirms the starting state",
                    "Process entry point is reached; system displays initial form or state with required fields highlighted"
                ),
                (
                    "User enters required information in all mandatory fields",
                    "Each entered value is validated on input; no field-level errors are shown for valid data"
                ),
                (
                    "User submits the form for processing",
                    "System validates all fields; no errors are shown and submission is accepted; a processing indicator appears"
                ),
                (
                    "System processes the submitted request",
                    "Request moves to the next state; status changes to 'In Progress' and a tracking ID is assigned and displayed"
                ),
                (
                    "User reviews the processing result",
                    "Result page displays the updated record with its new status, assigned ID, and all auto-populated fields populated"
                ),
                (
                    "User confirms the final business outcome",
                    "System displays completion state; relevant records show updated status and timestamps; confirmation message appears"
                ),
            ]

        # Use first num_steps templates
        for i in range(min(num_steps, len(templates))):
            action, expected = templates[i]
            step = TestStep(
                step_number=i + 1,
                action=action,
                expected_result=expected
            )
            steps.append(step)

        return steps

    def _extract_keywords(self, scenario_name: str) -> list:
        """Extract actionable keywords from scenario name for dynamic fallback."""
        import re
        # Remove common prefixes/suffixes
        name = re.sub(r'^(test|verify|check|ensure|validate)\s+', '', scenario_name.lower())
        name = re.sub(r'\s+(test|verification|check|validation)$', '', name)

        # Split on common delimiters
        keywords = re.split(r'[_\s\-]+', name)
        return [kw for kw in keywords if kw and len(kw) > 2]

    def _infer_steps_from_scenario(self, scenario_name: str, language: str) -> tuple:
        """Infer realistic steps from scenario name."""
        keywords = self._extract_keywords(scenario_name)

        if language == "hebrew":
            # Hebrew: Build scenario-specific steps
            main_keyword = keywords[0] if keywords else "הפעולה"

            action1 = f"משתמש מנווט לחלק '{scenario_name}' במערכת"
            expected1 = f"דף '{scenario_name}' מוצג עם כל השדות הנדרשים זמינים"

            action2 = f"משתמש בוחר את פעולת '{main_keyword}' הרלוונטית"
            expected2 = "המערכת מציגה את הטופס עם כל השדות הנדרשים מסומנים"

            action3 = f"משתמש מעדכן את הנתונים הדרושים לביצוע '{main_keyword}'"
            expected3 = "כל ערך שהוזן מתקבל; אין הודעות שגיאה לנתונים תקינים"

            action4 = f"משתמש משלח את הטופס לביצוע '{main_keyword}'"
            expected4 = f"המערכת מטבעת את הנתונים; '{main_keyword}' מבוצע; מזהה ייחודי מוצמד"

            action5 = "משתמש מוודא את התוצאה הסופית"
            expected5 = "דף התוצאה מציג את הרשומה המעודכנת עם סטטוס חדש ומזהה"

            return (
                [
                    (action1, expected1),
                    (action2, expected2),
                    (action3, expected3),
                    (action4, expected4),
                    (action5, expected5),
                ],
                f"תרחיש: {scenario_name}"
            )
        else:
            # English: Build scenario-specific steps
            main_keyword = keywords[0] if keywords else "action"

            action1 = f"User navigates to the '{scenario_name}' section in the system"
            expected1 = f"Page '{scenario_name}' is displayed with all required fields and controls visible"

            action2 = f"User selects the '{main_keyword}' operation from available options"
            expected2 = "System displays the operation form with all mandatory fields highlighted"

            action3 = f"User enters required information for '{main_keyword}' operation"
            expected3 = "Each entered value is validated on input; no field-level errors appear for valid data"

            action4 = f"User submits the request to execute '{main_keyword}'"
            expected4 = f"System validates all data; '{main_keyword}' executes successfully; a unique tracking ID is assigned and displayed"

            action5 = "User reviews the final result and confirmation"
            expected5 = "Result page displays the updated record with new status, tracking ID, and timestamp"

            return (
                [
                    (action1, expected1),
                    (action2, expected2),
                    (action3, expected3),
                    (action4, expected4),
                    (action5, expected5),
                ],
                f"Test: {scenario_name}"
            )

    def generate_minimal(
        self,
        chapter_id: str,
        scenario_id: str,
        scenario_name: str,
        language: str = "english"
    ) -> TestCase:
        """
        Generate minimal test case (bare minimum).

        Used when even fallback generation needs to be minimal.
        CRITICAL: Even minimal cases must have concrete expected results based on scenario.

        Args:
            chapter_id: Chapter ID
            scenario_id: Scenario ID
            scenario_name: Scenario name
            language: Language mode

        Returns:
            Minimal but valid TestCase with specific, scenario-based expected results
        """
        logger.warning("[FALLBACK] Generating minimal test case")

        # Extract steps dynamically from scenario
        steps_data, title = self._infer_steps_from_scenario(scenario_name, language)

        # Use first step only for minimal
        action, expected = steps_data[0]

        step = TestStep(
            step_number=1,
            action=action,
            expected_result=expected
        )

        test_case = TestCase(
            chapter_id=chapter_id,
            scenario_id=scenario_id,
            title=title,
            preconditions=[],
            test_steps=[step],
            expected_results=[],
            source_nodes=[],
            source_transitions=[]
        )

        logger.warning(f"✅ [FALLBACK] Generated minimal test case")
        return test_case


# Global instance
_fallback_generator = FallbackTestCaseGenerator()


def generate_fallback_test_case(
    chapter: Chapter,
    scenario: TestScenario,
    language: Optional[LanguageMode] = None
) -> TestCase:
    """
    Convenience function: Generate fallback test case.

    Args:
        chapter: Chapter containing scenario
        scenario: Scenario to generate for
        language: Language override

    Returns:
        Valid TestCase (never None or invalid)
    """
    return _fallback_generator.generate_from_scenario(chapter, scenario, language)


def get_fallback_generator() -> FallbackTestCaseGenerator:
    """Get global fallback generator instance."""
    return _fallback_generator
