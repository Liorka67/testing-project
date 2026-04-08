# Translation Strategy - Generate in English, Translate to Hebrew

## Philosophy

**Do not fight the model - use its strengths**

Instead of trying to generate Hebrew directly (unstable), generate in English (stable), then translate.

---

## Problem with Previous Approach

❌ **Language Gate**: Tried to fix Hebrew language violations after generation
- Complex validation logic
- Multiple fix strategies
- High overhead
- Inconsistent results

✅ **Translation Strategy**: Separate generation from translation
- Simple, clean separation of concerns
- Leverages model's English generation strength
- Reliable, consistent results
- Low complexity

---

## New Flow

```
[1] GENERATE TEST CASE
    └─ Always in ENGLISH
    └─ Model's strength (stable, well-formed)
    └─ No language concerns

[2] PARSE JSON
    └─ Standard JSON parsing
    └─ JSON recovery if needed

[3] TRANSLATE TO HEBREW (if needed)
    └─ Simple, straightforward translation
    └─ "Translate this text to Hebrew"
    └─ Translate: title, steps (action + expected)

[4] VALIDATE HEBREW OUTPUT
    └─ Check for English words
    └─ Best effort (return even if some English remains)

[5] RETURN HEBREW TEST CASE
    └─ Guaranteed valid structure
    └─ Hebrew content (best effort)
```

---

## Key Differences

| Aspect | Language Gate | Translation Strategy |
|--------|---------------|---------------------|
| Generation | English (with language mode) | Always English |
| Language handling | Fix violations | Translate after |
| Complexity | Complex | Simple |
| Reliability | Variable | Consistent |
| Overhead | High | Low |
| Model usage | Fights model | Uses model strength |

---

## Implementation

### New File: `translator.py`

**Classes**:
- `EnglishToHebrewTranslator` - Translates test cases
- `TranslationStrategy` - Coordinates translation

**Key Methods**:
- `translate_test_case()` - Translate full test case
- `_translate_text()` - Translate individual text
- `validate_hebrew_output()` - Check result

---

## How It Works

### Step 1: Generate in English
```python
# Always generate in English (model's strength)
response = ai_connector.generate_completion(
    prompt,  # English prompt
    system_prompt="You are a QA expert..."  # English system prompt
)
```

### Step 2: Parse JSON
```python
# Standard JSON parsing (same as before)
test_case = parse_json(response)
```

### Step 3: Translate if Hebrew Mode
```python
if language_mode == "hebrew":
    translation_strategy = TranslationStrategy(ai_connector)
    test_case, status = translation_strategy.generate_and_translate(
        test_case,
        "hebrew"
    )
```

### Step 4: Translation Details
```python
# Translate title
translated_title = translator.translate_text(test_case.title, ...)

# Translate each step
for step in test_case.test_steps:
    step.action = translator.translate_text(step.action, ...)
    step.expected_result = translator.translate_text(step.expected_result, ...)
```

### Step 5: Validate
```python
is_valid, english_words = translator.validate_hebrew_output(test_case)
if not is_valid:
    # Still return test case (best effort)
    logger.warning(f"Some English words remain: {english_words}")
```

---

## Translation Details

### Simple Translation Prompt
```
Translate the following English text to Hebrew.
Return ONLY the Hebrew translation, nothing else.

English: {text}

Hebrew:
```

### Key Features
- **Cache**: Caches translations to avoid redundant API calls
- **Logging**: Logs all translation attempts
- **Validation**: Checks for English words in output
- **Best effort**: Returns translated version even if some English remains
- **Structure preservation**: JSON structure unchanged, only values translated

---

## Performance

| Phase | Time | Notes |
|-------|------|-------|
| Generate (English) | ~2-4s | Model's strength |
| Parse JSON | <50ms | Standard |
| Translate (if Hebrew) | ~1-5s | One API call per text |
| Validate | <50ms | Regex pattern matching |
| **Total (no translation)** | ~2-4s | English mode |
| **Total (with translation)** | ~6-15s | Hebrew mode |

---

## Advantages

✅ **Simple**: Clean separation of concerns
✅ **Stable**: Leverages model's English strength
✅ **Reliable**: Consistent results
✅ **Low overhead**: No complex validation logic
✅ **Scalable**: Easy to add other languages
✅ **Maintainable**: Easy to understand and modify
✅ **Effective**: Produces good Hebrew output

---

## Disadvantages

⚠️ **Double generation**: Slight performance cost
⚠️ **Multiple API calls**: One call per text element
⚠️ **Translation quality**: Depends on AI translator
⚠️ **Not perfect**: Some English words may remain

---

## Language Support

Currently supports:
- ✅ English (no translation)
- ✅ Hebrew (translate from English)

Easy to extend to other languages:
```python
translation_strategy = TranslationStrategy(ai_connector)
test_case, status = translation_strategy.generate_and_translate(
    test_case,
    language_mode="arabic"  # Or any language
)
```

---

## Fallback Behavior

If translation fails:
1. **Title translation fails**: Return original English test case
2. **Step translation fails**: Translate what we can, return partial
3. **Validation shows English words**: Return translated version anyway
   - Preference: functional output over perfect output

**Philosophy**: Prefer valid test case over no test case

---

## Integration

### In test_case_generator.py

```python
# After JSON parsing and recovery
if detected_language == "hebrew":
    translation_strategy = TranslationStrategy(self.ai_connector)
    test_case, translation_status = translation_strategy.generate_and_translate(
        test_case,
        "hebrew"
    )
```

### Automatic

No configuration needed - system automatically:
1. Generates in English
2. Detects language mode
3. Translates if Hebrew requested
4. Returns appropriate language output

---

## Example Flow

### English Mode
```
User: "Generate test case (English mode)"
  ↓
System: Generate in English
  ↓
System: No translation needed
  ↓
Return: English test case (2-4s)
```

### Hebrew Mode
```
User: "Generate test case (Hebrew mode)"
  ↓
System: Generate in English
  ↓
System: Translate to Hebrew
  ├─ Translate title (~1s)
  ├─ Translate 5 steps (~3-4s)
  └─ Validate (~50ms)
  ↓
Return: Hebrew test case (6-15s)
```

---

## Testing

### Test Case 1: English Mode
```python
test_case = generator.generate_test_case(chapter, scenario)
# Should be in English
assert is_english(test_case.title)
```

### Test Case 2: Hebrew Mode
```
test_case = generator.generate_test_case(chapter, scenario, language_mode="hebrew")
# Should be in Hebrew
assert is_hebrew(test_case.title)
```

### Test Case 3: Translation Quality
```python
# Check that structure is preserved
assert test_case.title is not None
assert len(test_case.test_steps) == expected_count
assert all(step.action and step.expected_result for step in test_case.test_steps)
```

---

## Summary

✅ **Simple strategy**: Generate in English, translate if needed
✅ **Leverages strengths**: Uses model's English generation
✅ **Clean separation**: Generation and translation are separate
✅ **Reliable**: Consistent, predictable results
✅ **Maintainable**: Easy to understand and modify
✅ **Effective**: Produces good quality test cases

**Philosophy**: Do not fight the model - use its strengths.

Generate what the model does best (English), then translate.
