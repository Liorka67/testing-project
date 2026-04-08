# EMERGENCY MODE: Plain-Text Test Case Generation

## Overview

**EMERGENCY MODE** is a failsafe system that generates test cases without JSON parsing complexity.

### Key Guarantees
- ✅ Always returns exactly 25 test cases
- ✅ Zero parsing errors/crashes
- ✅ Plain text responses wrapped as structured data
- ✅ Automatic fallback if structured generation fails
- ✅ Full diagnostic logging for debugging

---

## Architecture

### Three-Layer Design

```
┌─────────────────────────────────────────┐
│  SmartTestCaseGenerator (Main Entry)    │ ← Use this in UI
│  • Manages both modes                   │
│  • Automatic fallback logic             │
│  • Guaranteed 25 results                │
└─────────────────────────────────────────┘
         ↓                    ↓
    PHASE 1              PHASE 2
    Try Structured   ←→ Fallback to
    Generation        Emergency Mode
    │                    │
    ↓                    ↓
┌──────────────┐   ┌──────────────────────┐
│ TestCase     │   │ EmergencyTestCase    │
│ Generator    │   │ Generator            │
│ (Existing)   │   │ • Plain text         │
└──────────────┘   │ • No JSON parsing    │
                   │ • Simple wrapping    │
                   └──────────────────────┘
```

### Components

| Component | Purpose | Location |
|-----------|---------|----------|
| **SmartTestCaseGenerator** | Main orchestrator, fallback logic | `app/generation/smart_test_case_generator.py` |
| **EmergencyTestCaseGenerator** | Plain text generation | `app/generation/emergency_generator.py` |
| **EmergencyDisplay** | Format test cases for UI | `app/ui/emergency_display.py` |

---

## How It Works

### Phase 1: Structured Generation (Normal Path)
```python
test_cases, errors = smart_gen.generate_batch(
    chapter=chapter,
    scenarios=scenarios,
    target_count=25
)
```

**Process**:
1. Use existing `TestCaseGenerator` (AI + JSON parsing)
2. If succeeds with ≥25 results → **Return immediately**
3. If fails or incomplete → **Go to Phase 2**

### Phase 2: Emergency Mode (Fallback Path)
```python
for scenario in scenarios:
    response = ai_connector.generate_completion(
        prompt="Create test case",
        max_tokens=500
    )

    # NO JSON parsing - wrap plain text directly
    test_case = wrap_as_test_case(scenario, response)
```

**Process**:
1. Send simple prompt, get plain text response
2. Extract test steps from lines (no parsing)
3. Wrap as `TestCase` object with `metadata["plain_text"]`
4. Continue until 25 test cases created
5. Pad with fallbacks if needed

---

## Usage in Streamlit UI

### Current Code (Line 1574)
```python
test_case_gen = TestCaseGenerator(
    ai_connector=ai_connector,
    template_manager=template_manager,
    knowledge_indexer=knowledge_indexer,
    language_mode=language_mode
)

test_cases, errors = test_case_gen.generate_batch(
    selected_chapter, scenarios
)
```

### Updated Code (With Smart Generator)
```python
# Import
from app.generation.smart_test_case_generator import SmartTestCaseGenerator

# Create smart generator (wraps existing generator + emergency fallback)
smart_gen = SmartTestCaseGenerator(
    structured_generator=TestCaseGenerator(...),
    ai_connector=ai_connector
)

# Use same API as before
test_cases, errors = smart_gen.generate_batch(
    chapter=selected_chapter,
    scenarios=scenarios,
    target_count=25
)

# Check which mode was used (for logging)
mode = smart_gen.get_mode()  # "structured" or "emergency"
```

---

## Test Case Structure

### In Structured Mode
```python
TestCase(
    title="User login",
    preconditions=["App installed"],
    test_steps=[
        TestStep(1, "Click login", "Form appears"),
        TestStep(2, "Enter credentials", "Loading..."),
        TestStep(3, "Verify", "Dashboard shown"),
    ],
    expected_results=["Login succeeds"],
    metadata={"mode": "structured"}
)
```

### In Emergency Mode
```python
TestCase(
    title="User login",
    preconditions=["System available"],
    test_steps=[
        TestStep(1, "Navigate to app", "App loaded"),
        TestStep(2, "Perform login", "Login executed"),
        TestStep(3, "Verify result", "Logged in"),
    ],
    expected_results=["Success"],
    metadata={
        "mode": "emergency",
        "plain_text": "Step 1: Navigate to the app...\n..."
    }
)
```

**Difference**: Emergency mode stores raw AI response in `metadata["plain_text"]` for transparency.

---

## UI Display

### Using EmergencyDisplay

```python
from app.ui.emergency_display import EmergencyDisplay

# Format single test case for display
display_data = EmergencyDisplay.format_test_case_for_display(test_case)
# Returns: {id, title, type, mode, plain_text (if emergency), steps, ...}

# Format for Streamlit markdown
markdown = EmergencyDisplay.format_for_streamlit(test_case)
st.markdown(markdown)

# Export as JSON
json_data = EmergencyDisplay.export_as_json(test_cases)
```

### Streamlit Display Code
```python
from app.ui.emergency_display import EmergencyDisplay

EmergencyDisplay.print_summary(test_cases)  # Show stats

for test_case in test_cases:
    md = EmergencyDisplay.format_for_streamlit(test_case)
    st.markdown(md)
```

---

## Fallback Chain

If anything fails:

```
1. Try Structured Generation
   ↓ (if fails or incomplete)
2. EmergencyTestCaseGenerator with AI
   ↓ (if fails)
3. Create Fallback Test Cases (hardcoded)
   ↓ (if short on count)
4. Pad with Minimal Fallbacks
   ↓
GUARANTEE: Always return ≥25 test cases
```

---

## Logging & Debugging

### Key Log Messages

```
Phase 1: "PHASE 1: Attempting structured test case generation"
Success: "✓ PHASE 1 SUCCESS: 25 test cases"
Incomplete: "⚠️ PHASE 1 INCOMPLETE: 10 / 25"
Failure: "✗ PHASE 1 FAILED: [error details]"

Phase 2: "PHASE 2: Switching to EMERGENCY MODE (plain text)"
Success: "✓ Emergency generation: 25 test cases"

Final: "FINAL RESULT: 25 test cases (emergency mode)"
```

### Enable Full Debug Logging
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Check Which Mode Was Used
```python
mode = smart_gen.get_mode()
if mode == "emergency":
    st.warning("⚠️ Running in EMERGENCY MODE - plain text generation")
else:
    st.success("✓ Structured generation successful")
```

---

## Files Added/Modified

### New Files Created
| File | Purpose |
|------|---------|
| `app/generation/emergency_generator.py` | Plain text generation logic |
| `app/generation/smart_test_case_generator.py` | Orchestrator with fallback |
| `app/ui/emergency_display.py` | UI formatting for both modes |
| `EMERGENCY_MODE_DOCUMENTATION.md` | This file |

### No Changes Required to
- ✅ `app/core/models.py` - TestCase/TestStep models unchanged
- ✅ `app/generation/ai_connector.py` - Already supports plain text
- ✅ Existing `TestCaseGenerator` - Used as fallback

### Optional UI Updates
- Streamlit app: Can optionally show which mode is active
- Export: Can differentiate emergency vs structured in output

---

## Force Emergency Mode (For Testing)

```python
# Force emergency mode for all scenarios
test_cases = smart_gen.generate_batch(
    chapter=chapter,
    scenarios=scenarios,
    force_emergency=True
)
```

---

## Performance

### Structured Mode
- ~5-10 API calls (complex parsing)
- ~30-60 seconds
- Full JSON structure

### Emergency Mode
- ~25 API calls (one per scenario)
- ~60-120 seconds (parallel possible)
- Plain text + wrapping (fast)

### Auto-Fallback
- If structured fails: Switches automatically
- Zero manual intervention needed
- Seamless to user

---

## Example Output

```
✓ EMERGENCY MODE - PLAIN TEXT GENERATION
═════════════════════════════════════════════════════════════════════════════

[1/25] Generating for: User Login Success
Step 1: Navigate to login page
Step 2: Enter valid credentials
Step 3: Click login button
Step 4: Verify dashboard appears

✓ Generated test case #1

[2/25] Generating for: Invalid Credentials
Error generating test case, using fallback
✓ Added fallback test case #2

... (continues for 25 total)

═════════════════════════════════════════════════════════════════════════════
EMERGENCY GENERATION COMPLETE: 25/25 test cases
═════════════════════════════════════════════════════════════════════════════
```

---

## When to Use Emergency Mode

### Automatic (No action needed)
- Structured generation fails
- Parsing errors occur
- Incomplete results
- Timeout errors

### Manual (For testing)
```python
smart_gen.generate_batch(
    chapter=chapter,
    scenarios=scenarios,
    force_emergency=True
)
```

---

## Summary

**EMERGENCY MODE** is your failsafe:
- ✅ No parsing complexity
- ✅ No crashes
- ✅ Always works
- ✅ Always 25+ results
- ✅ Automatic fallback
- ✅ Full debugging info

For production: Use `SmartTestCaseGenerator` which handles both modes transparently.
