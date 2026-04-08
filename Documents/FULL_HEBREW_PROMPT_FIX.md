# CRITICAL FIX: Full Hebrew Prompt Structure

**Date**: 2026-04-03  
**Problem**: Test steps were generated in English even when Hebrew mode was selected.  
**Root Cause**: Prompt instructions were in Hebrew, but the prompt STRUCTURE itself was in English.  
**Solution**: When language == Hebrew, the ENTIRE prompt structure is now in Hebrew (not just instructions).

---

## Problem Analysis

### What Was Wrong
Previously, the system injected a Hebrew language instruction into an English-structured prompt:

```
English Prompt Structure:
"Test Steps:
Action: ...
Expected: ..."

+ Hebrew Instruction:
"Output ONLY in Hebrew"

Result: LLM receives mixed signals, generates English with Hebrew translations (not native Hebrew thinking)
```

### Why This Matters
**Language of prompt structure = Language of LLM thinking**

When prompts are structured in English, the LLM:
- Thinks in English
- Then translates to Hebrew
- Results in awkward, translated Hebrew (not natural)

When prompts are fully Hebrew, the LLM:
- Thinks in Hebrew
- Generates naturally in Hebrew
- Results in authentic, professional Hebrew

---

## Solution Implemented

### 1. New Functions in `language_validator.py`

Added two functions that return FULL prompt structures in the target language:

```python
build_hebrew_scenario_prompt(count: int, content: str) -> tuple[str, str]
build_english_scenario_prompt(count: int, content: str) -> tuple[str, str]
```

Each returns:
- **system_prompt**: Full prompt structure in target language
- **user_prompt**: Full prompt structure in target language

### Hebrew Prompt Structure Example
```
מִשׁימה: צור 5 תסריטי בדיקה מתקדמים החושפים סיכונים אמיתיים

פורמט JSON:
[{
  "name": "שם תסריט בעברית",
  "category": "FUNCTIONAL|BUSINESS_RULE|NEGATIVE|EDGE_CASE",
  "description": "למה תסריט זה חשוב",
  ...
}]
```

### English Prompt Structure Example
```
MISSION: Generate 5 ADVANCED test scenarios that expose REAL RISKS

JSON Format:
[{
  "name": "Scenario name",
  "category": "FUNCTIONAL|BUSINESS_RULE|NEGATIVE|EDGE_CASE",
  "description": "Why this scenario matters",
  ...
}]
```

### 2. Updated `scenario_generator.py`

Before:
```python
language_instruction = get_language_instruction(lang_code)
system_prompt = f"""You are a SENIOR QA ARCHITECT...
{language_instruction}
MISSION: Generate {count} ADVANCED test scenarios...
```

After:
```python
if lang_code == "he":
    system_prompt, prompt = build_hebrew_scenario_prompt(count, content_to_send)
else:
    system_prompt, prompt = build_english_scenario_prompt(count, content_to_send)
```

### 3. Updated `emergency_generator.py`

Added two new functions:
```python
build_hebrew_test_case_prompt(scenario_name: str, chapter_name: str, content: str) -> tuple[str, str]
build_english_test_case_prompt(scenario_name: str, chapter_name: str, content: str) -> tuple[str, str]
```

Both emergency generation paths now use language-appropriate prompts with full Hebrew structure when needed.

---

## Hebrew Labels in Prompts

Key Hebrew labels now appear throughout:
- `תנאים מוקדמים` (Preconditions)
- `שלבי בדיקה` (Test Steps)
- `פעולה` (Action)
- `תוצאה צפויה` (Expected Result)
- `משימה` (Mission/Task)
- `כללים קריטיים` (Critical Rules)

---

## Files Modified

1. **app/generation/language_validator.py**
   - Added `build_hebrew_scenario_prompt()`
   - Added `build_english_scenario_prompt()`

2. **app/generation/scenario_generator.py**
   - Updated imports to include new prompt builders
   - Modified `generate_scenarios()` to use language-specific prompts

3. **app/generation/emergency_generator.py**
   - Added `build_hebrew_test_case_prompt()`
   - Added `build_english_test_case_prompt()`
   - Modified test case generation to use language-specific prompts

---

## Validation

All syntax checks pass:
```
app/generation/language_validator.py ✓
app/generation/scenario_generator.py ✓
app/generation/emergency_generator.py ✓
```

---

## Expected Outcomes

### Hebrew Mode (lang_code == "he")
✅ Entire prompt is 100% Hebrew  
✅ Labels like "תנאים מוקדמים", "שלבי בדיקה" appear in prompts  
✅ LLM thinks in Hebrew, not translates to Hebrew  
✅ Output: Natural, professional Hebrew scenarios  

### English Mode (lang_code == "en")
✅ Entire prompt is 100% English  
✅ Labels like "Test Steps", "Expected Result" appear  
✅ LLM thinks in English  
✅ Output: Natural, professional English scenarios  

---

## Testing Recommendation

1. Generate scenarios with `language_mode="hebrew"`
2. Verify output is 100% Hebrew (check for Hebrew characters in names, descriptions, steps)
3. Verify no English contamination (no "Test Steps", "Action", etc.)
4. Compare output quality with previous implementation
5. Test emergency mode fallback with Hebrew

---

## Technical Notes

- Prompts are dynamically built based on language_code
- No hardcoded English text in Hebrew mode
- Language instruction is now the prompt structure itself
- System prompt and user prompt are both in target language
- Fallback chains remain intact
