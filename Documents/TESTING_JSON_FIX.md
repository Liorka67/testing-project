# Testing the JSON Parsing Fix

## Quick Test
Run the scenario generation and check logs:

```bash
python -m streamlit run app/ui/streamlit_app.py
```

Then in the UI:
1. Upload a test document
2. Select a chapter
3. Request scenario generation (e.g., 5 scenarios)
4. Monitor logs for the key indicators below

## What to Look For in Logs

### Success Path ✅
```
[INFO] Pass 1: Generating functional/happy path test scenarios
[DEBUG] Calling Anthropic API with model: claude-3-5-sonnet-20241022
[DEBUG] API Response received. Content blocks: 1
[DEBUG] Extracted text (first 200 chars): [
[DEBUG] Test Generation (functional): RAW RESPONSE (first 500 chars):
[...]
[DEBUG] Test Generation (functional): After markdown removal (first 300 chars): [{"name": "Test...
[INFO] Test Generation (functional): Successfully parsed JSON response (type: list)
[INFO] Test Generation (functional): Parsed 3 items from response
[INFO] Test Generation (functional): Successfully created 3 scenarios
```

### Failure with Fallback Recovery ⚠️ → ✅
```
[ERROR] Test Generation (functional): JSON parsing FAILED: Expecting value: line 1 column 5 (char 4)
[WARNING] Test Generation (functional): Attempting fallback extraction...
[WARNING] Test Generation (functional): Fallback extraction succeeded!
[INFO] Test Generation (functional): Successfully parsed JSON response (type: list)
```

### Critical Issues ❌
```
[ERROR] Test Generation (functional): Parsed data is None or empty
[ERROR] Test Generation (functional): Parsed data is not a list. Type: dict
[ERROR] Test Generation (functional): JSON parsing FAILED: No JSON object could be decoded
```

## Key Debug Points

### 1. Raw Response Check
Look for the RAW RESPONSE log - it should be pure JSON:
```
[DEBUG] Test Generation (functional): RAW RESPONSE (first 500 chars):
[{"name": "scenario 1", "type": "functional"}, {"name": "scenario 2", "type": "functional"}]
```

**Bad example** (has markdown/text):
```
Here are the functional test scenarios:

```json
[{"name": "scenario 1", "type": "functional"}]
```

Let me know if you need more scenarios...
```

### 2. Parse Success Messages
Should see clear success messages:
```
[INFO] Test Generation (functional): Successfully parsed JSON response (type: list)
[INFO] Test Generation (functional): Parsed 5 items from response
[INFO] Test Generation (functional): Successfully created 5 scenarios
```

### 3. Final Scenario Count
After all passes, check the total:
```
[INFO] Final scenario count: 15 (from 15 before deduplication)
[INFO] Enforcement passed: Generated 15 scenarios (>= 5 requested)
```

## Testing Scenarios

### Test 1: Single Pass Success
**Condition:** Request 3 scenarios
**Expected:** Generated in Pass 1 (functional tests)
```
[INFO] Pass 1: Generating functional/happy path test scenarios
[INFO] Pass 1 generated 3 additional scenarios
[INFO] Enforcement passed: Generated 3 scenarios (>= 3 requested)
```

### Test 2: Multi-Pass Generation
**Condition:** Request 20 scenarios from small document
**Expected:** Goes through multiple passes
```
[INFO] Multi-pass generation - Pass 1/4
[INFO] Current count: 0, Target: 20
[INFO] Multi-pass generation - Pass 2/4
[INFO] Current count: 5, Target: 20
[INFO] Multi-pass generation - Pass 3/4
[INFO] Current count: 10, Target: 20
[INFO] Multi-pass generation - Pass 4/4
[INFO] Current count: 15, Target: 20
```

### Test 3: With Images (UI Tests)
**Condition:** PDF with embedded images, request scenarios
**Expected:** Pass 4 triggers
```
[INFO] Pass 4: Generating UI-based test scenarios from document images
[DEBUG] Calling Anthropic API with 3 images and model: claude-3-5-sonnet-20241022
```

## Debugging Failed Parsing

### Step 1: Check Raw Response
Look at RAW RESPONSE log - does it have markdown?
```
[DEBUG] RAW RESPONSE (first 500 chars):
```

### Step 2: Check Cleaned Response
After markdown removal, is it valid JSON?
```
[DEBUG] After markdown removal (first 300 chars):
```

### Step 3: Check Parse Error
Line and column of JSON error:
```
[ERROR] Error at line 2, column 15
```

### Step 4: Check Fallback
Did fallback extraction work?
```
[WARNING] Fallback extraction succeeded!
```

## Performance Metrics

### Expected Times
- **Single pass (3-5 scenarios):** 5-10 seconds
- **Two passes (10 scenarios):** 15-20 seconds
- **Four passes (20 scenarios):** 40-60 seconds

### Token Usage
- **Per scenario:** ~30-50 tokens
- **Full multi-pass (20 scenarios):** ~1500-2500 tokens

## Common Issues & Fixes

| Issue | Indicator | Fix |
|-------|-----------|-----|
| Model returns markdown | ````json` in raw response | Check STRICT rules in system prompt |
| Model returns explanation text | Text before/after JSON | Ensure "OUTPUT ONLY" in prompt |
| Empty scenarios created | Logs show parsed but 0 created | Check name validation in _parse_and_create_scenarios |
| Wrong JSON format | Parse error but valid JSON | Model returned dict instead of list - check fallback |
| Timeout on large docs | Long delays between logs | Reduce scenario count or use smaller documents |

## Log Verbosity Control

To see more detailed logs, ensure logger is at DEBUG level:
```python
# In config/config.yaml or app/core/logger.py
logging:
  level: DEBUG
```

To reduce noise, set to INFO:
```python
logging:
  level: INFO
```

## Verification Checklist

- [ ] Raw response is pure JSON (no markdown)
- [ ] Parsed successfully as list
- [ ] Item count matches expected scenarios
- [ ] All scenarios have non-empty names
- [ ] Final count >= requested minimum
- [ ] No critical errors in logs
- [ ] Fallback extraction not needed (but works if needed)
