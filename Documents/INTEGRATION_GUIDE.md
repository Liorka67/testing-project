# Quick Integration Guide: Emergency Mode

## TL;DR - 3 Simple Steps

### Step 1: Import Smart Generator
```python
from app.generation.smart_test_case_generator import SmartTestCaseGenerator
from app.generation.ai_connector import AIServiceConnector
```

### Step 2: Wrap Existing Generator
```python
# OLD CODE (keep existing setup)
test_case_gen = TestCaseGenerator(
    ai_connector=ai_connector,
    template_manager=template_manager,
    knowledge_indexer=knowledge_indexer,
    language_mode=language_mode
)

# NEW: Wrap with smart generator
smart_gen = SmartTestCaseGenerator(
    structured_generator=test_case_gen,
    ai_connector=ai_connector
)
```

### Step 3: Use Same API
```python
# SAME API - no changes needed in the rest of code
test_cases, errors = smart_gen.generate_batch(
    chapter=selected_chapter,
    scenarios=scenarios,
    target_count=25
)
```

## That's it! ✅

The system now:
- ✓ Tries structured generation first (normal path)
- ✓ Automatically falls back to emergency mode if needed
- ✓ Guarantees 25 test cases
- ✓ Logs everything for debugging

---

## Optional: Show Mode to User

```python
mode = smart_gen.get_mode()

if mode == "emergency":
    st.warning("⚠️ Using EMERGENCY MODE (plain text generation)")
else:
    st.success("✓ Using normal structured generation")
```

---

## Optional: Force Emergency Mode (Testing)

```python
test_cases = smart_gen.generate_batch(
    chapter=selected_chapter,
    scenarios=scenarios,
    target_count=25,
    force_emergency=True  # <- Force it
)
```

---

## Files Involved

```
Your code (Streamlit app)
    ↓
SmartTestCaseGenerator (NEW - orchestrator)
    ├─ Tries: TestCaseGenerator (existing)
    └─ Fallback: EmergencyTestCaseGenerator (NEW)
```

**Zero breaking changes** - all existing code continues to work.

---

## Detailed Integration in Streamlit

### Current Code Location
File: `app/ui/streamlit_app.py`, Line ~1574

### Change (Search & Replace)

**FIND:**
```python
from app.generation.test_case_generator import TestCaseGenerator
# ... later ...
test_case_gen = TestCaseGenerator(
    ai_connector=ai_connector,
    template_manager=template_manager,
    knowledge_indexer=knowledge_indexer,
    language_mode=language_mode
)

test_cases, errors = test_case_gen.generate_batch(
    selected_chapter,
    scenarios
)
```

**REPLACE WITH:**
```python
from app.generation.test_case_generator import TestCaseGenerator
from app.generation.smart_test_case_generator import SmartTestCaseGenerator

# ... later ...
test_case_gen = TestCaseGenerator(
    ai_connector=ai_connector,
    template_manager=template_manager,
    knowledge_indexer=knowledge_indexer,
    language_mode=language_mode
)

# Wrap with smart generator for auto-fallback
smart_gen = SmartTestCaseGenerator(
    structured_generator=test_case_gen,
    ai_connector=ai_connector
)

test_cases, errors = smart_gen.generate_batch(
    chapter=selected_chapter,
    scenarios=scenarios,
    target_count=25
)

# OPTIONAL: Show which mode was used
mode = smart_gen.get_mode()
logger.warning(f"Test case generation completed in {mode} mode")
```

---

## Handling Test Cases (No Changes)

Rest of the code stays the same:
```python
# Store test cases (unchanged)
for test_case in test_cases:
    if test_case.scenario_id not in st.session_state.test_cases:
        st.session_state.test_cases[test_case.scenario_id] = []
    st.session_state.test_cases[test_case.scenario_id].append(test_case)

    st.session_state.output_store.save_test_case(
        st.session_state.project_id,
        test_case
    )
```

---

## Display Test Cases (Optional Enhancement)

### Current Display (Should Still Work)
```python
for test_case in test_cases:
    # Display test case
```

### Optional: Show Emergency Status
```python
from app.ui.emergency_display import EmergencyDisplay

# Show summary
EmergencyDisplay.print_summary(test_cases)

# Display each
for test_case in test_cases:
    if test_case.metadata.get("mode") == "emergency":
        st.info("🚨 This test case was generated in emergency mode")

    # Your existing display code
```

---

## Debugging

### Check Logs
```
PHASE 1: Attempting structured test case generation
PHASE 2: Switching to EMERGENCY MODE (plain text)
FINAL RESULT: 25 test cases (emergency mode)
```

### Force Emergency Mode to Test
```python
test_cases = smart_gen.generate_batch(
    chapter=selected_chapter,
    scenarios=scenarios,
    force_emergency=True
)
```

### Check Which Mode Was Used
```python
print(smart_gen.get_mode())  # "structured" or "emergency"
```

---

## Verification Checklist

- [ ] Import new modules
- [ ] Create SmartTestCaseGenerator
- [ ] Replace test_case_gen.generate_batch() call
- [ ] Test with normal scenarios
- [ ] Check logs for "PHASE 1 SUCCESS" (normal path)
- [ ] Test error case or use force_emergency=True
- [ ] Check logs for "PHASE 2" (emergency path)
- [ ] Verify 25 test cases returned
- [ ] Verify no crashes on failures

---

## That's All!

Emergency mode is now integrated and automatic. No manual intervention needed.

- ✅ Normal cases: Fast structured generation
- ✅ Error cases: Automatic fallback to plain text
- ✅ Edge cases: Always returns 25+ results
- ✅ User unaware: Seamless fallback

**Questions?** Check `EMERGENCY_MODE_DOCUMENTATION.md` for details.
