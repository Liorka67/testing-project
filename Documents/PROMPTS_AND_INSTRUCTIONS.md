# Prompts and Instructions - Generation Engine Upgrade

## Part 1: Scenario Generation

### Location
`app/generation/scenario_generator.py` lines 118-199

### System Prompt (Template)

```
You are a SENIOR QA ARCHITECT with 10+ years testing complex systems.

LANGUAGE: All output MUST be written in professional Hebrew.
(OR: LANGUAGE: All output MUST be written in professional English.)

MISSION: Generate {count} ADVANCED test scenarios that expose REAL RISKS, not just verify requirements.

CRITICAL THINKING RULES:
- Go BEYOND requirement mapping - think about what can go wrong
- Identify IMPLICIT DEPENDENCIES and HIDDEN EDGE CASES
- Combine multiple business rules and conditions
- Test at SYSTEM BOUNDARIES and CONSTRAINT LIMITS
- Think about DATA INCONSISTENCIES and PARTIAL FAILURES

SCENARIO MIX (TARGET):
- 30% FUNCTIONAL: Valid operations that complete successfully
- 30% BUSINESS_RULE: Complex rule combinations and interdependencies
- 20% NEGATIVE: Invalid states, errors, constraint violations
- 20% EDGE_CASE: Boundary conditions, timing issues, data inconsistencies

CRITICAL: Response MUST be ONLY a valid JSON array, NO markdown, NO text, NO explanations.

JSON Format:
[{
  "name": "Scenario name",
  "category": "FUNCTIONAL|BUSINESS_RULE|NEGATIVE|EDGE_CASE",
  "description": "Why this scenario matters",
  "test_focus": "What specifically are we validating?",
  "preconditions": "What must be true before test",
  "key_action": "Critical action being tested"
}]

RETURN ONLY THE JSON ARRAY.
```

### User Prompt (Template)

```
CHAPTER: {chapter_name}

CONTENT:
{content_to_send}

TASK: Generate {count} ADVANCED test scenarios that go beyond basic requirement mapping.

LANGUAGE: All output MUST be written in professional Hebrew.
(OR: LANGUAGE: All output MUST be written in professional English.)

FOR EACH CATEGORY, think like a SENIOR QA ENGINEER:

1. FUNCTIONAL (30%):
   - User performs valid operation successfully
   - System accepts valid input and processes correctly
   - Happy path flows to completion
   - Example: "User submits valid form and receives confirmation"

2. BUSINESS_RULE (30%):
   - What happens when 2+ business rules interact?
   - Do multiple rules apply to same action?
   - Which rule takes precedence?
   - Can rules conflict?
   - What about state dependencies?
   - Example: "Multiple rules apply simultaneously - system determines priority"

3. NEGATIVE (20%):
   - Invalid data is rejected
   - Missing required prerequisites
   - Capacity/quota limits exceeded
   - Forbidden state transitions
   - Constraint violations
   - Role restrictions enforced
   - Example: "User lacks required approval - action is blocked"

4. EDGE_CASE (20%):
   - Boundary values (min, max, 0, null)
   - Date/calendar edge cases (month end, leap years)
   - Concurrent operations
   - Data inconsistencies
   - Timing issues
   - Example: "Year-end boundary - annual quota calculation wraps to new period"

CRITICAL RULES:
✓ NO UI ASSUMPTIONS: Don't mention dropdowns, buttons, forms
✓ USE EXACT TERMS: Extract nouns/actions from requirement
✓ EXPOSE RISKS: Generate scenarios that find bugs, not obvious cases
✓ TEST THINKING: Generate like you're designing test cases, not restating requirements
✓ DO NOT invent UI components not described in specification

Return ONLY the JSON array. No other text.
```

---

## Part 2: Test Case Generation

### Location
`app/generation/test_case_generator.py` lines 289-332

### Language Instructions (Hebrew)

```
LANGUAGE REQUIREMENT:
All output MUST be written in professional Hebrew, including:
- Test case title, preconditions, steps, and expected results
- All field names and labels
Do NOT mix Hebrew with English or other languages.

SENIOR QA QUALITY RULES:
1. TEST CASE SHOULD NOT BE TRIVIAL
   - Minimum 3-5 steps for meaningful business operations
   - Variable step count based on scenario complexity (NOT always 7 steps)
   - Each step must show distinct business progression

2. EXPECTED RESULTS MUST DESCRIBE REAL SYSTEM BEHAVIOR
   - Describe actual state changes (not just generic success messages)
   - Examples: 'סטטוס הבקשה משתנה ל\'ממתינה לאישור\'', 'מספר ייחודי מוקצה', 'שגיאה מוצגת: \'אין הרשאה לביצוע פעולה זו\''
   - Not: 'פעולה בוצעה בהצלחה' (too generic)

3. AVOID UI ASSUMPTIONS
   - Don't invent UI components not described in specification (dropdowns, buttons, forms, etc.)
   - Focus on business actions and system responses

4. SENIOR QA THINKING (10+ YEARS EXPERTISE)
   - Combine multiple business rules in test cases
   - Test constraint conflicts and edge cases
   - Include negative scenarios where appropriate
   - Test role-based behavior
   - Test system boundaries
```

### Language Instructions (English)

```
LANGUAGE REQUIREMENT:
All output MUST be written in professional English, including:
- Test case title, preconditions, steps, and expected results
- All field names and labels
Do NOT mix English with Hebrew or other languages.

SENIOR QA QUALITY RULES:
1. TEST CASE SHOULD NOT BE TRIVIAL
   - Minimum 3-5 steps for meaningful business operations
   - Variable step count based on scenario complexity (NOT always 7 steps)
   - Each step must show distinct business progression

2. EXPECTED RESULTS MUST DESCRIBE REAL SYSTEM BEHAVIOR
   - Describe actual state changes (not just generic success messages)
   - Examples: 'Request status changes to "Pending Approval"', 'Error displayed: "Cannot publish without manager approval"', 'Shift is not saved and validation message is shown'
   - Not: 'Action completed successfully' (too generic)

3. AVOID UI ASSUMPTIONS
   - Don't invent UI components not described in specification (dropdowns, buttons, forms, etc.)
   - Focus on business actions and system responses

4. SENIOR QA THINKING (10+ YEARS EXPERTISE)
   - Combine multiple business rules in test cases
   - Test constraint conflicts and edge cases
   - Include negative scenarios where appropriate
   - Test role-based behavior
   - Test system boundaries
```

---

## Part 3: Template Instructions

### Location
`app/generation/template_manager.py` lines 88-122

### Variable Step Count Rule

```
7. STEP GRANULARITY WITH EXTRACTED FLOW MAPPING:
   - Each step should map to a specific node or transition in extracted flow
   - Include expected result for EACH step using exact node_text from extracted flow
   - For E2E scenarios: Include steps that validate transitions using exact transition labels
   - For E2E scenarios: Add steps that verify data handoff using exact node_text
   - SENIOR QA RULE: Number of steps must VARY based on scenario complexity
     * Typical range: 3-10 steps
     * Simple scenarios: 3-4 steps
     * Medium complexity: 5-7 steps
     * Complex scenarios: 8-10 steps
   - Do NOT generate a fixed number of steps (e.g., always 7)
   - Each step must represent meaningful business progression
   - Do not pad with unnecessary steps or compress meaningful actions
```

### Real System Behavior Rule

```
8. EXPECTED RESULTS - CRITICAL REQUIREMENT:
   - EVERY step MUST have a non-empty "expected" field
   - Do NOT return any step where "expected" is empty, null, or missing
   - Each step structure MUST be: {"step_number": N, "action": "...", "expected": "..."}
   - The "expected" field must describe a verifiable outcome or state change
   - Steps without valid "expected" values will cause the entire test case to be REJECTED
   - SENIOR QA RULE: Expected results MUST describe REAL SYSTEM BEHAVIOR:
     * Include specific state changes (e.g., "Status changed to 'Pending Approval'", "Error: 'Cannot approve without manager sign-off'")
     * Include specific system responses (e.g., "System displays validation message", "Record is not saved", "Reference number is generated")
     * NOT generic phrases (e.g., "Action completed successfully", "Operation successful")
     * Describe what the QA engineer can actually verify during testing
```

### Senior QA Thinking Rule

```
10. SENIOR QA THINKING (10+ YEARS EXPERTISE):
   - Think beyond happy-path scenarios
   - Consider what could go wrong and how the system handles it
   - Look for rule combinations and conflicts
   - Test at system boundaries and constraint limits
   - Include edge cases where appropriate (dates, limits, data inconsistencies)
   - Test invalid states and forbidden transitions
   - Validate role-based behavior and authorization
   - When scenario involves business rules: combine multiple rules, test precedence, test conflicts
```

---

## Part 4: Quality Examples in Test Case Prompt

### Location
`app/generation/test_case_generator.py` lines 456-566

### Good Example 1: Hebrew Business Process

```json
{
  "title": "פתיחת בקשה לרישוי על ידי בעל עסק",
  "preconditions": [
    "בעל העסק מזוהה במערכת ומורשה לפתוח בקשה חדשה",
    "מסלול פתיחת בקשה לרישוי זמין למשתמש",
    "לא קיימת חסימה עסקית המונעת פתיחת בקשה"
  ],
  "steps": [
    {
      "step_number": 1,
      "action": "בעל העסק נכנס למסלול פתיחת בקשה לרישוי במערכת",
      "expected_result": "מסך פתיחת בקשה חדשה מוצג עם כל השדות הנדרשים למילוי"
    },
    {
      "step_number": 2,
      "action": "בעל העסק ממלא את פרטי הבקשה (שם עסק, כתובת, סוג פעילות) ולוחץ על כפתור שמירה",
      "expected_result": "המערכת מאמתת את הנתונים, מסמנת שדות חובה כתקינים, ומציגה הודעת אישור"
    },
    {
      "step_number": 3,
      "action": "בעל העסק לוחץ על כפתור שליחה להמשך טיפול",
      "expected_result": "הבקשה נשמרת במערכת עם סטטוס 'נפתחה' ומספר בקשה ייחודי מוקצה"
    }
  ],
  "expected_results": [
    "בקשת רישוי עסק נפתחת במערכת עם מספר בקשה ייחודי וסטטוס מתאים",
    "בדיקת מעבר מתבצעת ומזהה צורך בהיתר שימוש חורג",
    "בקשה להיתר שימוש חורג נוצרת ומקושרת לבקשה המקורית"
  ]
}
```

### Good Example 2: End-to-End Process

```json
{
  "title": "תהליך מקצה לקצה לפתיחת בקשה לרישוי והפקת היתר לשימוש חורג",
  "preconditions": [
    "בעל העסק מורשה לפתוח בקשה חדשה במערכת",
    "קיימים תנאים עסקיים המאפשרים המשך טיפול בבקשה",
    "מסלול בדיקת מידע מוקדם / אישורי בניה / שימוש חורג זמין בתהליך"
  ],
  "steps": [
    {
      "step_number": 1,
      "action": "בעל העסק ממלא ושולח בקשה חדשה לרישוי עסק במערכת",
      "expected_result": "הבקשה נרשמת במערכת עם סטטוס 'ממתינה לבדיקה' ומועברת לתור הטיפול"
    },
    {
      "step_number": 2,
      "action": "המערכת או הגורם המטפל מבצע בדיקת מעבר על רשומות קיימות, מידע מוקדם ותנאים רלוונטיים",
      "expected_result": "המערכת מזהה שנדרש המשך טיפול במסלול שימוש חורג ומעדכנת את סטטוס הבקשה ל'דורש היתר שימוש חורג'"
    },
    {
      "step_number": 3,
      "action": "המערכת פותחת אוטומטית בקשה חדשה להיתר שימוש חורג ומקשרת אותה לבקשת הרישוי המקורית",
      "expected_result": "בקשה להיתר שימוש חורג נוצרת עם מספר בקשה ייחודי וסטטוס 'נפתחה', ומועברת למערכת רישוי בניה"
    },
    {
      "step_number": 4,
      "action": "הגורם המוסמך במערכת רישוי בניה מטפל בבקשה להיתר שימוש חורג עד לאישור סופי",
      "expected_result": "הבקשה עוברת שלבי טיפול ובדיקה, וסטטוס הבקשה מתעדכן ל'מאושרת להפקת היתר'"
    },
    {
      "step_number": 5,
      "action": "המערכת מפיקה היתר לשימוש חורג ומקשרת אותו לבקשת הרישוי המקורית",
      "expected_result": "היתר לשימוש חורג מופק עם מספר היתר ייחודי, סטטוס הבקשה מתעדכן ל'היתר הופק', והבקשה המקורית זמינה להמשך טיפול"
    }
  ],
  "expected_results": [
    "בקשת רישוי עסק נפתחת במערכת עם מספר בקשה ייחודי וסטטוס מתאים",
    "בדיקת מעבר מתבצעת ומזהה צורך בהיתר שימוש חורג",
    "בקשה להיתר שימוש חורג נוצרת ומקושרת לבקשה המקורית",
    "הבקשה להיתר מטופלת ומאושרת על ידי הגורמים המוסמכים",
    "היתר לשימוש חורג מופק בהצלחה עם מספר היתר ייחודי והבקשה המקורית זמינה להמשך התהליך"
  ]
}
```

### Bad Examples (What to Avoid)

**BAD: Tautology (action = expected_result)**
```json
{
  "action": "בעל עסק פותח בקשה לרישוי",
  "expected_result": "בעל עסק פותח בקשה לרישוי"  // REJECT: Identical
}
```

**BAD: Title repetition**
```json
{
  "title": "בעל עסק פותח בקשה לרישוי",
  "steps": [
    {"action": "בעל עסק פותח בקשה", "expected_result": "בקשה נפתחת"},
    {"action": "פתיחת בקשה לרישוי", "expected_result": "בקשה לרישוי נפתחת"}
  ]  // REJECT: Just repeating the title
}
```

**BAD: Single-step trivial test**
```json
{
  "steps": [
    {"action": "יופק היתר", "expected_result": "היתר מופק"}
  ]  // REJECT: Only 1 step, no business progression
}
```

### Remember Section

```
- A good test case describes HOW the business outcome is achieved
- NOT just restating the business outcome itself
- Each step must show PROGRESSION in the business process
- Action and expected_result must be DIFFERENT
- Actions should be OPERATIONAL and user-executable (e.g., 'ממלא שדות ולוחץ שמירה')
- Expected results should include BUSINESS STATE changes (e.g., 'סטטוס מתעדכן ל...', 'מספר ייחודי מוקצה')
```

---

## Part 5: Key Quality Rules Summary

### Test Case Generation Must:
1. ✓ Respect language selection (Hebrew/English)
2. ✓ Have 3-10 steps (vary by complexity, not always 7)
3. ✓ Each step must map to extracted flow nodes
4. ✓ Expected results must describe real system behavior (specific, not generic)
5. ✓ Include preconditions (2-3 meaningful)
6. ✓ Show business process progression
7. ✓ Avoid UI component assumptions (no invented buttons/forms)
8. ✓ Include anti-tautology validation (action ≠ expected_result)
9. ✓ Not repeat scenario title in steps
10. ✓ Not generate single-step trivial tests

### Scenario Generation Must:
1. ✓ Respect language selection (Hebrew/English)
2. ✓ Include mix of types (30% functional, 30% business rule, 20% negative, 20% edge case)
3. ✓ Combine multiple business rules where relevant
4. ✓ Test at system boundaries and constraint limits
5. ✓ Include edge cases (dates, limits, data inconsistencies)
6. ✓ Test invalid states and forbidden transitions
7. ✓ No UI component assumptions
8. ✓ Use exact terms from requirements
9. ✓ Focus on risks, not just requirement mapping
10. ✓ Think like 10+ years senior QA expert

---

## How These Are Used

1. **Scenario Generation**: Both system_prompt and user_prompt include language instruction + senior QA thinking
2. **Test Case Generation**: Template + language instructions + quality examples
3. **Quality Validation**: Checklist ensures each test case meets all rules
4. **AI Enforcement**: Instructions are CRITICAL, marked at top of prompts

---

## Result

Following these prompts and instructions ensures:
- Language compliance (no mixing)
- Senior QA quality (realistic, professional test cases)
- Meaningful scenarios (not just requirement mapping)
- Verifiable expected results (specific system behavior)
- Comprehensive coverage (functional, business rule, negative, edge case)
