# CRITICAL FIX: Safe step_number Access (2026-03-29)

## Problem
System was accessing `step.step_number` directly without checking if the attribute exists. This caused crashes when step objects were missing this field.

## Solution
Replaced all direct `.step_number` access with safe patterns:
- `getattr(step, 'step_number', fallback_index)` for non-loop contexts
- `getattr(step, 'step_number', i + 1)` for loop contexts with enumeration

## Files Fixed (5 total)

### 1. app/generation/test_case_generator.py (Line 706)
**Before:**
```python
logger.warning(f"Step {step.step_number} has tautology: ...")
```
**After:**
```python
step_num = getattr(step, 'step_number', i + 1)
logger.warning(f"Step {step_num} has tautology: ...")
```

### 2. app/storage/export_engine.py (Line 141)
**Before:**
```python
steps_str = "; ".join([
    f"{step.step_number}. {step.action} -> {step.expected_result}"
    for step in tc.test_steps
])
```
**After:**
```python
steps_str = "; ".join([
    f"{getattr(step, 'step_number', i + 1)}. {step.action} -> {step.expected_result}"
    for i, step in enumerate(tc.test_steps)
])
```

### 3. app/ui/streamlit_app.py (Line 1684)
**Before:**
```python
for step in test_case.test_steps:
    st.markdown(f"{step.step_number}. **Action:** {step.action}")
```
**After:**
```python
for i, step in enumerate(test_case.test_steps):
    step_num = getattr(step, 'step_number', i + 1)
    st.markdown(f"{step_num}. **Action:** {step.action}")
```

### 4. app/integrations/jira_connector.py (Line 169)
**Before:**
```python
for step in test_case.test_steps:
    description_parts.append(f"{step.step_number}. *Action:* {step.action}")
```
**After:**
```python
for i, step in enumerate(test_case.test_steps):
    step_num = getattr(step, 'step_number', i + 1)
    description_parts.append(f"{step_num}. *Action:* {step.action}")
```

### 5. app/integrations/tfs_connector.py (Line 183)
**Before:**
```python
for step in test_case.test_steps:
    step_xml = f'<step id="{step.step_number}" type="ActionStep">'
```
**After:**
```python
for i, step in enumerate(test_case.test_steps):
    step_num = getattr(step, 'step_number', i + 1)
    step_xml = f'<step id="{step_num}" type="ActionStep">'
```

## Verification
✓ All 5 files compile without errors
✓ No remaining direct `.step_number` access in codebase
✓ Fallback uses sequential numbering (i + 1)

## Expected Behavior
- If `step_number` exists on step object: uses it
- If `step_number` missing: falls back to enumeration index (1-based)
- System never crashes on missing step_number

## Testing
System should now generate 5+ test cases without `step_number` errors.
