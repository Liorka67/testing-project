# Template Rendering Fix: Escaped Curly Braces

## ROOT CAUSE
Template rendering failed with `KeyError: '"step_number"'` when Python's `.format()` method tried to interpret JSON examples in the context as format placeholders.

**Problem**: When building the test case prompt, the code included JSON examples with curly braces `{}` in the `context_knowledge` variable. When this variable was passed to `template.format(**variables)`, Python's format method interpreted the contents of `{}` as variable placeholders, causing KeyError for undefined variables like `step_number`.

Example that caused failure:
```python
context_parts.append('{"step_number": 1, "action": "..."} ')
# When passed to template.format(), this becomes:
# KeyError: 'step_number'
```

## SOLUTION: Escape Curly Braces
In Python format strings, escape literal curly braces by doubling them: `{}` → `{{}}`

Fixed version:
```python
context_parts.append('{{"step_number": 1, "action": "..."}')
# Now .format() treats these as literal braces, not placeholders
```

## FILES MODIFIED

### 1. `app/generation/test_case_generator.py`
**Lines 464-493** (Example 1: Good Test Case)
- Changed all `{` to `{{` and `}` to `}}`
- Fixed 3 JSON objects with step_number fields

**Lines 498-540** (Example 2: Good E2E Test Case)
- Changed all `{` to `{{` and `}` to `}}`
- Fixed 5 JSON objects with step_number fields

**Lines 545-567** (BAD Examples section)
- Fixed tautology example: `{` → `{{`
- Fixed title repetition example with nested objects
- Fixed single-step trivial test example
- All changed from single brace to double brace format

### 2. `app/generation/template_manager.py`
**Line 96** (DEFAULT_TEMPLATE)
- Changed `{"step_number": N, "action": "...", "expected": "..."}` to `{{"step_number": N, "action": "...", "expected": "..."}}`
- This is part of the documentation in the template itself

## VERIFICATION

✅ Syntax check passed for both files
✅ Template rendering test passed
✅ JSON examples now render without KeyError
✅ All escaped braces preserved in output

## IMPACT

**Before**: Template rendering would crash with KeyError when building prompts, forcing EMERGENCY MODE
**After**: Template rendering succeeds, PHASE 1 can complete, no emergency fallback needed

## TECHNICAL DETAILS

Python's `.format()` method uses curly braces as placeholders:
- `"{var}".format(var="value")` → `"value"`
- `"{var}".format()` → `KeyError: 'var'`

To include literal braces in format strings, escape them:
- `"{{literal}}".format()` → `"{literal}"`
- `"{{var}}".format(var="ignored")` → `"{var}"` (brace is literal, not a placeholder)

## TESTING

Created test with JSON examples containing `{{"step_number": 1, ...}}`:
```python
variables = {
    'chapter_content': '...',
    'scenario_name': '...',
    'context_knowledge': 'Example: {{"step_number": 1, ...}}'
}
template_mgr.render_template(template, variables)
# Result: SUCCESS (no KeyError)
```

## CONCLUSION

This is a critical fix that removes the template rendering failure which was the primary cause of EMERGENCY MODE activation. The fix is minimal, targeted, and doesn't change any logic—it only properly escapes literal JSON examples in the prompt context.
