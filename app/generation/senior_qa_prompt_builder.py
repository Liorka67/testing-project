"""
Senior QA Prompt Builder

Builds optimized prompts that guide AI to generate test cases
meeting the 7-point Senior QA quality standards.

Focuses on:
1. Concrete test scenarios (not generic)
2. Requirements-based tests
3. Proper 3-component format
4. Hebrew language (100%)
5. Senior QA principles (edge cases, negative, business rules)
"""

from typing import List, Optional
from app.core.models import Chapter


class SeniorQAPromptBuilder:
    """
    Builds AI prompts that enforce Senior QA quality standards.

    The prompt structure guides AI to:
    - Generate concrete, testable scenarios
    - Link to actual requirements
    - Include all 3 components (precondition, action, result)
    - Use specific language, not generic terms
    - Cover Senior QA test types
    """

    # Quality guidance
    QUALITY_GUIDELINES = """
### מדריך איכות בדיקות - Senior QA

כל בדיקה חייבת לעמוד בתקן זה:

1. **קונקרטיות**: אל תשתמש בשפה גנרית. כתוב ערכים ספציפיים, שמות שדות, טקסט הודעות בפועל.
   - ❌ לא טוב: "לחץ על הכפתור"
   - ✅ טוב: "לחץ על כפתור 'שמור'" או "לחץ על כפתור ה-OK"

2. **קשר לדרישות**: כל בדיקה חייבת לבדוק דרישה ספציפית.
   - בדוק איזה דרישה תבדוק
   - קשר זה בבדיקה בעצמה

3. **פורמט 3 חלקים**: כל בדיקה צריכה:
   - תנאי קדם ספציפיים (setup)
   - פעולה קונקרטית (action)
   - תוצאה מדידה (expected result)

4. **עברית טהורה**: 100% עברית בלבד. אין מילים או ביטויים בעברית.

5. **טיפוסי בדיקה Senior QA**:
   - בדיקות זרימה החיובית (happy path)
   - בדיקות edge cases (תנאי גבול)
   - בדיקות negative (שגיאות)
   - בדיקות כללים עסקיים
   - בדיקות ממשק משתמש (UI)

6. **חוסר כפילויות**: כל בדיקה צריכה לבדוק משהו שונה. בדוק לא לחזור על בדיקה קיימת.

7. **בדיקת איכות לפני החזרה**:
   - אם בדיקה לא קונקרטית -> כתוב מחדש
   - אם אין קשר לדרישה -> הוסף קשר או אל תכלול
   - אם יש אנגלית -> תרגם או החלף
"""

    # Common pitfalls to avoid
    ANTI_PATTERNS = """
### תבניות שיש להימנע מהן (Anti-Patterns):

❌ **גנריות במקום קונקרטיות:**
- "בדוק כי המערכת עובדת" → ✅ "וודא שהמערכת מחזירה קוד 200"
- "הזן ערך" → ✅ "הזן את המספר '12345'"
- "לחץ על כפתור" → ✅ "לחץ על כפתור 'שמור' בפינה השמאלית תחתונה"

❌ **תוצאות לא מדידות:**
- "המערכת עובדת" → ✅ "מופיע הודעת ההצלחה 'שמור בהצלחה'"
- "משהו משתנה" → ✅ "הסטטוס משתנה מ-'ממתין' ל-'הושלם'"
- "אין שגיאה" → ✅ "הושלמה הפעולה ללא הודעת שגיאה"

❌ **שפה פסיבית (חלשה):**
- "צריך להזין" → ✅ "הזן"
- "אמור להיות" → ✅ "מופיע"
- "יש לבדוק" → ✅ "וודא"

❌ **אנגלית בתוך העברית:**
- "לחץ על button" → ✅ "לחץ על כפתור"
- "בדוק את ה-error message" → ✅ "בדוק את הודעת השגיאה"
- "verify the ID" → ✅ "וודא את המזהה"

❌ **חוסר קשר לדרישות:**
- בדיקה שנראית שנוצרה 'בחלל' → ✅ תמיד קשר לדרישה ספציפית

❌ **תנאים אבסטרקטיים:**
- "משתמש קיים" → ✅ "משתמש עם ת.ז. '123456789' קיים במערכת"
- "נתונים תקינים" → ✅ "שדה שם מכיל לפחות 3 תווים"
"""

    # Requirement linking guidance
    REQUIREMENT_LINKING = """
### קשר לדרישות - איך לעשות זאת נכון:

כל בדיקה צריכה לענות על:
1. **איזו דרישה** היא בודקת?
2. **איך** היא בודקת אותה?
3. **מה** התוצאה הצפויה?

דוגמה טובה:
```
דרישה: "המערכת חייבת לאמת שם משתמש בעל לפחות 3 תווים"

בדיקה:
- תנאי קדם: "משתמש ביצוע התחברות לעמוד הרשמה"
- פעולה: "הזן 'ab' בשדה שם המשתמש"
- תוצאה: "מופיעה הודעת שגיאה: 'שם משתמש חייב להיות לפחות 3 תווים'"
```

קשר לדרישה ברור: בדיקה זו בודקת בדיוק את האימות של אורך שם המשתמש.
"""

    @staticmethod
    def build_test_case_generation_prompt(
        chapter: Chapter,
        num_test_cases: int,
        requirement_text: Optional[str] = None,
        language: str = "hebrew",
        include_quality_guidelines: bool = True
    ) -> str:
        """
        Build a comprehensive prompt for generating high-quality test cases.

        Args:
            chapter: Chapter/requirement to test.
            num_test_cases: Number of test cases to generate.
            requirement_text: Full requirement document text.
            language: Output language ("hebrew" or "english").
            include_quality_guidelines: Include quality guidelines in prompt.

        Returns:
            Prompt string for AI.
        """
        prompt_parts = []

        # Header
        prompt_parts.append(f"# Generate {num_test_cases} High-Quality Test Cases\n")

        # Quality guidelines (if requested)
        if include_quality_guidelines:
            if language == "hebrew":
                prompt_parts.append(SeniorQAPromptBuilder.QUALITY_GUIDELINES)
            else:
                prompt_parts.append(SeniorQAPromptBuilder._translate_guidelines_to_english())

        # Chapter context
        prompt_parts.append(f"\n## קשר לפרק: {chapter.name}\n")
        prompt_parts.append(f"תוכן: {chapter.content[:500]}...\n")

        # Requirement context (if provided)
        if requirement_text:
            prompt_parts.append(f"\n## דרישות:\n{requirement_text[:1000]}...\n")

        # Anti-patterns to avoid
        if language == "hebrew":
            prompt_parts.append(SeniorQAPromptBuilder.ANTI_PATTERNS)
        else:
            prompt_parts.append(SeniorQAPromptBuilder._translate_antipatterns_to_english())

        # Requirement linking guidance
        if language == "hebrew":
            prompt_parts.append(SeniorQAPromptBuilder.REQUIREMENT_LINKING)

        # Task description
        if language == "hebrew":
            prompt_parts.append(f"""
## משימה:

צור {num_test_cases} בדיקות ידניות מהנדסות של Senior QA בעברית טהורה.

דרישות:
1. **לא יותר מ-2 בדיקות** מאותו סוג (happy path, edge case, negative, etc.)
2. **כל בדיקה** חייבת לעמוד בכל 7 התקנים לעיל
3. **כל בדיקה** צריכה לבדוק דרישה או חלק שונה מה-requirement
4. **שום ערך** לא צריך להיות גנרי (רשום ערכים ספציפיים בפועל)
5. **100% עברית** - אל תכלול אפילו מילה בעברית
6. **שלושה חלקים**: תנאי קדם, פעולה, תוצאה צפויה
7. **עצמאיות**: כל בדיקה צריכה להיות בעצמאית (לא תלויה בבדיקה קודמת)

פורמט הפלט (JSON):
```json
{{
  "test_cases": [
    {{
      "title": "כותרת קונקרטית הבודקת דרישה ספציפית",
      "preconditions": ["תנאי קדם 1", "תנאי קדם 2"],
      "test_steps": [
        {{
          "step_number": 1,
          "action": "פעולה קונקרטית עם ערכים בפועל",
          "expected_result": "תוצאה מדידה וספציפית"
        }}
      ],
      "expected_results": ["תוצאה צפויה 1", "תוצאה צפויה 2"],
      "priority": "high|medium|low",
      "category": "FUNCTIONAL|NEGATIVE|EDGE_CASE|BUSINESS_RULE",
      "tags": ["tag1", "tag2"]
    }}
  ]
}}
```
""")
        else:
            prompt_parts.append(SeniorQAPromptBuilder._translate_task_to_english(num_test_cases))

        return "\n".join(prompt_parts)

    @staticmethod
    def build_scenario_generation_prompt(
        chapter: Chapter,
        num_scenarios: int,
        language: str = "hebrew"
    ) -> str:
        """
        Build prompt for generating test scenarios (names).

        Args:
            chapter: Chapter to generate scenarios for.
            num_scenarios: Number of scenarios to generate.
            language: Output language.

        Returns:
            Prompt string.
        """
        if language == "hebrew":
            prompt = f"""
# יצירת תרחישי בדיקה - Senior QA

## דרישה:
{chapter.name}

{chapter.content}

## משימה:
יצור {num_scenarios} תרחישי בדיקה בעברית טהורה שיכסו:

1. **בדיקות זרימה חיובית** (happy path) - המצב שבו הכל עובד כצפוי
2. **בדיקות edge cases** - תנאי גבול וערכים קיצוניים
3. **בדיקות negative** - הטיפול בשגיאות
4. **בדיקות כללים עסקיים** - יישום הכללים והתנאים
5. **בדיקות ממשק** - ה-UI והחוויה

כל תרחיש חייב להיות:
- קונקרטי (ערכים ספציפיים)
- בעברית טהורה
- בודק דרישה שונה
- בעל 1-2 משפטים בלבד

פורמט הפלט (JSON):
```json
{{
  "scenarios": [
    {{"scenario_id": 1, "name": "תרחיש קונקרטי וספציפי", "category": "FUNCTIONAL"}},
    ...
  ]
}}
```
"""
        else:
            prompt = f"""
# Generate Test Scenarios - Senior QA

## Requirement:
{chapter.name}

{chapter.content}

## Task:
Generate {num_scenarios} high-quality test scenarios in English that cover:

1. **Happy path** - system working as expected
2. **Edge cases** - boundary conditions and extreme values
3. **Negative cases** - error handling and invalid inputs
4. **Business rules** - complex rule combinations
5. **UI scenarios** - user interface and experience

Each scenario must be:
- Concrete (specific values)
- Clear and concise (1-2 sentences)
- Testing a unique requirement aspect
- Focused on a specific behavior

Output format (JSON):
```json
{{
  "scenarios": [
    {{"scenario_id": 1, "name": "Specific and concrete scenario", "category": "FUNCTIONAL"}},
    ...
  ]
}}
```
"""

        return prompt

    @staticmethod
    def _translate_guidelines_to_english() -> str:
        """Translate quality guidelines to English."""
        return """
### Quality Guidelines - Senior QA

Each test must meet this standard:

1. **Concreteness**: Use specific values, field names, actual message text. Don't use generic language.
   - ❌ Bad: "Click the button"
   - ✅ Good: "Click the 'Save' button" or "Click the OK button"

2. **Requirement Linking**: Each test must verify a specific requirement.
   - Identify which requirement is being tested
   - Link it explicitly in the test

3. **3-Part Format**: Each test needs:
   - Specific preconditions (setup)
   - Concrete action (what to do)
   - Measurable result (what happens)

4. **Pure Language**: 100% English or 100% Hebrew. No mixing.

5. **Senior QA Test Types**:
   - Happy path tests
   - Edge case tests (boundary conditions)
   - Negative tests (error handling)
   - Business rule tests
   - UI interaction tests

6. **No Duplication**: Each test must cover something different.

7. **Quality Check**: Before returning, ensure:
   - All tests are concrete and specific
   - Each links to a requirement
   - No vague or generic language
   - All language is consistent
"""

    @staticmethod
    def _translate_antipatterns_to_english() -> str:
        """Translate anti-patterns to English."""
        return """
### Patterns to Avoid:

❌ **Generic instead of Concrete:**
- "Test that system works" → ✅ "Verify system returns HTTP 200"
- "Enter a value" → ✅ "Enter the number '12345'"
- "Click button" → ✅ "Click 'Save' button in lower left corner"

❌ **Non-measurable Results:**
- "System works" → ✅ "Success message 'Saved successfully' appears"
- "Something changes" → ✅ "Status changes from 'Pending' to 'Complete'"
- "No error" → ✅ "Action completes without error message"

❌ **Passive Voice (weak):**
- "Should be entered" → ✅ "Enter"
- "Should be verified" → ✅ "Verify"
- "To be checked" → ✅ "Check"

❌ **Language Mixing:**
- "Click on button" → ✅ Use one language consistently

❌ **No Requirement Link:**
- Tests that seem random → ✅ Always link to specific requirement

❌ **Abstract Conditions:**
- "User exists" → ✅ "User with ID '123456789' exists"
- "Valid data" → ✅ "Name field contains at least 3 characters"
"""

    @staticmethod
    def _translate_task_to_english(num_test_cases: int) -> str:
        """Translate task description to English."""
        return f"""
## Task:

Create {num_test_cases} Senior QA manual test cases in English.

Requirements:
1. **No more than 2 tests** of the same type
2. **Every test** must meet all 7 quality standards above
3. **Each test** must verify a different requirement aspect
4. **No generic values** - use specific real-world values
5. **Pure language** - no language mixing
6. **Three parts**: preconditions, action, expected result
7. **Independence**: each test must be self-contained

Output format (JSON):
```json
{{
  "test_cases": [
    {{
      "title": "Concrete title testing specific requirement",
      "preconditions": ["Precondition 1", "Precondition 2"],
      "test_steps": [
        {{
          "step_number": 1,
          "action": "Concrete action with specific values",
          "expected_result": "Measurable and specific result"
        }}
      ],
      "expected_results": ["Expected result 1", "Expected result 2"],
      "priority": "high|medium|low",
      "category": "FUNCTIONAL|NEGATIVE|EDGE_CASE|BUSINESS_RULE",
      "tags": ["tag1", "tag2"]
    }}
  ]
}}
```
"""
