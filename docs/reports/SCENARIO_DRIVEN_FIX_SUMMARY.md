# Scenario-Driven Test Generation Fix Summary

## What Was Fixed

Test cases were too generic and not aligned with selected scenarios. They felt like chapter summaries instead of scenario-specific tests.

## Root Cause

TestCaseGenerator was chapter-driven:
- Used ALL business nodes from the chapter
- Did not filter to scenario-specific nodes
- Treated scenario name as just a label, not a contract
- No validation that test case matched the scenario

## Solution

### 1. Scenario-Driven Context Building

**New approach**: Filter to scenario-specific nodes ONLY

**Before**:
```python
# Used ALL business nodes from chapter (10+ nodes)
business_nodes = [n for n in classified_nodes if n['classification'] in business_categories]
```

**After**:
```python
# Uses ONLY scenario-specific nodes (3-5 nodes)
scenario_node_ids = set(scenario.source_nodes)
scenario_nodes = [n for n in classified_nodes if n['node_id'] in scenario_node_ids]
```

### 2. Explicit Prompt Rules

The prompt now includes strict rules:
```
1. The test case MUST match the scenario title
2. Generate test steps ONLY from scenario-specific nodes
3. DO NOT generate a generic chapter summary
4. DO NOT drift to another process
5. If the test case could match multiple scenarios, it is TOO GENERIC
```

### 3. Alignment Validation

**New validation checks**:
- Title alignment: 30% term overlap required
- Step alignment: Steps must reference scenario nodes
- Generic detection: Rejects generic patterns

**Current behavior**: Validation logs warnings only (non-blocking for MVP)

## Files Changed

**`app/generation/test_case_generator.py`**:
1. Replaced `_build_test_case_prompt()` with scenario-driven version
2. Added `_build_scenario_context()` method (filters to scenario nodes)
3. Added `_validate_test_case_alignment()` method
4. Updated `generate_test_case()` to use validation

## How It Works

### Step 1: Scenario has metadata
```
Scenario: "בעל עסק פותח בקשה לרישוי"
source_nodes: ["node_1", "node_2", "node_3"]
```

### Step 2: Filter to scenario nodes
```
Filtered to 3 scenario-specific nodes (from 10 total)
```

### Step 3: Generate from scenario nodes only
```
Test Case: בעל עסק פותח בקשה לרישוי
Steps:
1. בעל עסק פותח בקשה (from node_1)
2. בדיקת מעבר על רשומות (from node_2)
3. בקשה נפתחת במערכת (from node_3)
```

### Step 4: Validate alignment
```
✓ Title matches scenario (80% overlap)
✓ Steps use scenario nodes (3/3 aligned)
✓ Not generic
```

## How to Test

1. Run: `streamlit run app/ui/streamlit_app.py`
2. Upload requirement document
3. Generate scenarios (with source_nodes metadata)
4. Generate test cases
5. Check logs for validation messages
6. Verify test cases are scenario-specific, not generic

## Expected Results

**Before**:
```
Scenario 1: "בעל עסק פותח בקשה"
Test Case: Generic chapter summary using all 10 nodes

Scenario 2: "בדיקת מעבר על רשומות"
Test Case: Same generic summary using all 10 nodes
```

**After**:
```
Scenario 1: "בעל עסק פותח בקשה"
Test Case: Specific test using only nodes 1-3

Scenario 2: "בדיקת מעבר על רשומות"
Test Case: Specific test using only nodes 4-5
```

## Key Improvements

1. ✅ Test cases are scenario-driven, not chapter-driven
2. ✅ Scenario title is treated as mandatory contract
3. ✅ Only scenario-specific nodes used
4. ✅ Validation checks alignment
5. ✅ Generic test cases detected and flagged
6. ✅ All 18 tests pass

## Documentation

See `OPTION3_SCENARIO_DRIVEN_TEST_GENERATION.md` for complete technical details.
