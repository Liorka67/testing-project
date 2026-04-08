# Flow Extraction Fix Summary

## What Was Fixed

Flow extraction was picking up explanatory text instead of actual flow diagram boxes.

**Extracted (WRONG)**:
- "חשוב שהמערכת ינהלו ממשקים" (It's important that systems manage interfaces)
- "להבין איזה נתונים יש לשקף" (To understand which data to reflect)
- "תרשים שמתאר את התהליך" (Diagram describing the process)

**Should extract (CORRECT)**:
- "בעל עסק פתח בקשה לרישוי" (Business owner opens license request)
- "בקשה מטופלת במערכת רישוי בניה" (Request processed in building licensing system)
- "יופק היתר לשימוש חורג" (Exceptional use permit will be issued)

## Root Cause

The extraction prompt did not distinguish between:
- Actual flow diagram boxes (concrete process steps)
- Explanatory text / side notes / annotations

## Solution

### 1. Enhanced Extraction Prompt

Now explicitly distinguishes:

**ACTUAL FLOW NODES** (extract these):
✓ Business actor actions
✓ Process steps
✓ Business outcomes
✓ Decision points

**ANNOTATIONS** (separate these):
✗ Side notes ("חשוב ש...")
✗ Explanations ("להבין...")
✗ Questions ("איזה...")
✗ Meta-commentary ("תרשים...")

### 2. Clear Indicators

**Flow Node Indicators**:
- Contains business actor (בעל עסק, מנהל)
- Contains action verb (פתח, מטופל, יופק)
- Contains business object (בקשה, היתר, רישוי)
- Concrete step in process

**Annotation Indicators**:
- Starts with "חשוב ש...", "להבין...", "איזה..."
- Contains "תרשים", "מתאר"
- Meta-commentary
- Questions about implementation

### 3. Separate Output

```json
{
  "nodes": [/* actual flow nodes */],
  "annotations": [/* explanatory text */]
}
```

### 4. Classification Filtering

Only actual flow nodes are classified.
Annotations are excluded.

## Files Changed

**`app/generation/scenario_generator.py`**:
1. Enhanced `_extract_flow_structure()` prompt
2. Added extraction review logging
3. Updated `_classify_nodes()` to filter annotations

## How It Works

### Step 1: Extraction Distinguishes Types
```
Input: Chapter content with flow diagram + explanatory text

Extraction:
- Identifies actual flow boxes → nodes array
- Identifies explanatory text → annotations array
```

### Step 2: Review Logging
```
FLOW EXTRACTION REVIEW:
Extracted 5 actual flow nodes:
  [action] בעל עסק פתח בקשה לרישוי
  [action] בקשה מטופלת במערכת רישוי בניה
  ...

Separated 4 annotations (NOT flow nodes):
  [side_note] חשוב שהמערכת ינהלו ממשקים
  [explanation] להבין איזה נתונים יש לשקף
  ...
```

### Step 3: Classification
```
Classifying 5 actual flow nodes (excluding 4 annotations)
→ Only flow nodes are classified
→ Annotations are not passed to classification
```

## How to Test

1. Run: `streamlit run app/ui/streamlit_app.py`
2. Upload requirement document
3. Check console logs for FLOW EXTRACTION REVIEW
4. Verify actual flow nodes are extracted
5. Verify annotations are separated
6. Verify classification only processes flow nodes

## Expected Results

### Before
```
Extraction: 4 items (all explanatory text)
Classification: 0 business nodes
Result: Generation blocked
```

### After
```
Extraction: 5 flow nodes + 4 annotations
Classification: 5 business nodes
Result: Generation proceeds
```

## Key Improvements

1. ✅ Extracts actual flow diagram boxes
2. ✅ Separates explanatory text as annotations
3. ✅ Only flow nodes are classified
4. ✅ Detailed extraction review
5. ✅ All 15 tests pass

## Documentation

See `OPTION4_IMPROVED_FLOW_EXTRACTION.md` for complete technical details.
