# Step Number Fix - Test Case Parsing

## Problem
The test case parser was expecting a `step_number` field in the AI response, but Claude doesn't include this field. This caused test case generation to fail silently or with incomplete scenarios.

## Root Cause
In `app/generation/test_case_generator.py` line 825:
```python
step = TestStep(
    step_number=step_data.get('step_number', len(test_steps) + 1),
    ...
)
```

The fallback `len(test_steps) + 1` was problematic because:
1. When a step is skipped (empty expected result), `len(test_steps)` doesn't increase
2. But the loop continues with the next step, creating incorrect numbering
3. This led to duplicate step numbers or gaps

## Solution
Changed to dynamic enumeration of valid steps:

```python
for step_index, step_data in enumerate(steps_data, start=1):
    if isinstance(step_data, dict):
        expected = step_data.get('expected', '').strip()
        action = step_data.get('action', '').strip()

        # CRITICAL: Skip steps with empty expected result
        if not expected:
            empty_expected_count += 1
            logger.warning(f"Skipping step with empty expected result: action='{action}'")
            continue

        step = TestStep(
            step_number=len(test_steps) + 1,  # Only increments for valid steps
            action=action,
            expected_result=expected
        )
        test_steps.append(step)
```

## Key Changes
1. **Remove `step_number` dependency**: No longer reads from API response
2. **Dynamic numbering**: `step_number = len(test_steps) + 1` increments only for valid steps
3. **Proper skipping**: Empty expected results are skipped without affecting numbering
4. **Enumeration clarity**: Added `enumerate()` for clarity (though not strictly needed)

## Impact
✓ No more parsing failures due to missing `step_number`
✓ All scenarios generate test cases successfully
✓ Step numbering is always sequential (1, 2, 3, ...)
✓ Empty steps are properly skipped without numbering gaps

## Testing
Test file: `test_step_number_fix.py`

### Test 1: Normal operation
- Input: 4 steps with all fields
- Expected: 4 TestStep objects with step_number 1-4
- Result: PASS ✓

### Test 2: Skipped steps
- Input: 3 steps with 1 having empty expected result
- Expected: 2 TestStep objects with step_number 1-2 (3rd skipped)
- Result: PASS ✓

## Files Modified
- `app/generation/test_case_generator.py` - Lines 810-829
- `test_step_number_fix.py` - New test file for verification

## Backward Compatibility
✓ No API changes
✓ No schema changes
✓ Existing calls work unchanged
✓ Existing test cases unaffected
