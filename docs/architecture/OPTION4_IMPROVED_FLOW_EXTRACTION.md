# Option 4: Improved Flow Extraction - Actual Nodes vs Annotations

## Problem

Flow extraction was picking up explanatory text instead of actual flow diagram boxes:

**Extracted (WRONG)**:
- "חשוב שהמערכת ינהלו ממשקים ביניהן" (It's important that systems manage interfaces)
- "להבין איזה נתונים יש לשקף" (To understand which data to reflect)
- "איזה עדכונים יש לבצע בין המערכות" (Which updates to perform between systems)
- "תרשים שמתאר את התהליך" (Diagram describing the process)

**Should have extracted (CORRECT)**:
- "בעל עסק פתח בקשה לרישוי" (Business owner opens license request)
- "פותח בקשה להיתר שימוש חורג" (Opens exceptional use permit request)
- "בקשה מטופלת במערכת רישוי בניה" (Request processed in building licensing system)
- "יופק היתר לשימוש חורג" (Exceptional use permit will be issued)
- "בדיקת מעבר על רשומות" (Transition check on records)

## Root Cause

The extraction prompt did not distinguish between:
- Actual flow diagram boxes (concrete process steps)
- Explanatory text / side notes / annotations

The AI was extracting ANY text from the document, including meta-commentary about the diagram itself.



## Solution

### 1. Enhanced Extraction Prompt

Updated `_extract_flow_structure()` to explicitly distinguish between:

**ACTUAL FLOW NODES** (extract these):
- Business actor actions
- Process steps
- Business outcomes
- Decision points

**ANNOTATIONS** (separate these):
- Side notes
- Explanations
- Questions
- Meta-commentary

### 2. Clear Indicators

**Indicators of ACTUAL FLOW NODES**:
✓ Contains business actor (בעל עסק, מנהל, משתמש)
✓ Contains action verb (פתח, מטופל, יופק, נפתח)
✓ Contains business object (בקשה, היתר, רישוי)
✓ Describes a concrete step in the process
✓ Part of the sequential flow (has incoming/outgoing arrows)

**Indicators of ANNOTATIONS** (NOT flow nodes):
✗ Starts with "חשוב ש..." (It's important that...)
✗ Starts with "להבין..." (To understand...)
✗ Starts with "איזה..." (Which...)
✗ Contains "תרשים" (diagram), "מתאר" (describes)
✗ Meta-commentary about the process
✗ Questions about implementation
✗ General explanations without concrete action

### 3. Separate Output Structure

The extraction now returns:
```json
{
  "nodes": [
    {
      "node_id": "node_1",
      "node_text": "בעל עסק פתח בקשה לרישוי",
      "node_type": "action",
      "is_actual_flow_node": true
    }
  ],
  "annotations": [
    {
      "annotation_id": "ann_1",
      "annotation_text": "חשוב שהמערכת ינהלו ממשקים",
      "annotation_type": "side_note"
    }
  ]
}
```

### 4. Classification Filtering

Updated `_classify_nodes()` to:
- Only classify actual flow nodes
- Exclude annotations from classification
- Log how many annotations were separated

### 5. Enhanced Logging

Added detailed extraction review:
```
FLOW EXTRACTION REVIEW:
Extracted 5 actual flow nodes:
  [action] בעל עסק פתח בקשה לרישוי
  [action] פותח בקשה להיתר שימוש חורג
  [action] בקשה מטופלת במערכת רישוי בניה
  [decision] בדיקת מעבר על רשומות
  [action] יופק היתר לשימוש חורג

Separated 4 annotations (NOT flow nodes):
  [side_note] חשוב שהמערכת ינהלו ממשקים ביניהן
  [explanation] להבין איזה נתונים יש לשקף במערכת
  [question] איזה עדכונים יש לבצע בין המערכות
  [meta_commentary] תרשים שמתאר את התהליך
```



## Files Changed

**`app/generation/scenario_generator.py`**:
1. Enhanced `_extract_flow_structure()` prompt with clear distinction between nodes and annotations
2. Added indicators for actual flow nodes vs annotations
3. Added extraction review logging
4. Updated `_classify_nodes()` to filter out annotations before classification

## How Actual Flow Nodes are Extracted

### Step 1: Prompt Distinguishes Node Types

The extraction prompt now explicitly asks the AI to:
1. Identify actual flow diagram boxes (concrete actions/steps)
2. Identify decision diamonds (validation/decision points)
3. Separate explanatory text as annotations

### Step 2: Use Indicators

**For each text element, check**:
- Does it contain a business actor + action? → Flow node
- Does it describe a concrete process step? → Flow node
- Does it start with "חשוב ש..." or "להבין..."? → Annotation
- Is it meta-commentary about the diagram? → Annotation

### Step 3: Separate Output

Actual flow nodes go to `nodes` array.
Explanatory text goes to `annotations` array.

### Step 4: Only Classify Flow Nodes

Classification only processes actual flow nodes, not annotations.

## How Explanatory Text is Separated

### Annotation Types

1. **side_note**: Important notes (e.g., "חשוב שהמערכת ינהלו ממשקים")
2. **explanation**: Clarifications (e.g., "להבין איזה נתונים יש לשקף")
3. **question**: Implementation questions (e.g., "איזה עדכונים יש לבצע")
4. **meta_commentary**: Diagram descriptions (e.g., "תרשים שמתאר את התהליך")

### Separation Logic

```python
# In extraction prompt
if text starts with "חשוב ש..." or "להבין..." or "איזה...":
    → annotation
elif text contains "תרשים" or "מתאר":
    → annotation
elif text contains business_actor + action_verb + business_object:
    → actual flow node
```

### In Classification

```python
# Filter to actual flow nodes only
actual_nodes = [
    n for n in flow_structure.get('nodes', [])
    if n.get('is_actual_flow_node', True)
]
# Annotations are excluded from classification
```

## How to Review Extraction

### Console Logs (Automatic)

When generating scenarios, check logs for:

```
Phase 1: Extracting explicit flow structure from source
================================================================================
FLOW EXTRACTION REVIEW:
================================================================================
Extracted 5 actual flow nodes:
  [action] בעל עסק פתח בקשה לרישוי
  [action] פותח בקשה להיתר שימוש חורג
  [action] בקשה מטופלת במערכת רישוי בניה
  [decision] בדיקת מעבר על רשומות
  [action] יופק היתר לשימוש חורג

Separated 4 annotations (NOT flow nodes):
  [side_note] חשוב שהמערכת ינהלו ממשקים ביניהן
  [explanation] להבין איזה נתונים יש לשקף במערכת
  [question] איזה עדכונים יש לבצע בין המערכות
  [meta_commentary] תרשים שמתאר את התהליך
================================================================================

Phase 1.5: Classifying nodes (required gate before generation)
Classifying 5 actual flow nodes (excluding 4 annotations)
```

### Verify Extraction Quality

**Good extraction**:
- Actual flow nodes contain business actors, actions, and objects
- Annotations contain explanatory text, questions, or meta-commentary
- Flow nodes are concrete and actionable
- Annotations are abstract or descriptive

**Bad extraction**:
- Flow nodes contain "חשוב ש..." or "להבין..." text
- Annotations contain concrete process steps
- Flow nodes are vague or generic
- Annotations are missing (all text treated as flow nodes)



## Expected Improvements

### Before (Extracting Everything)

```
Extraction:
- "חשוב שהמערכת ינהלו ממשקים ביניהן"
- "להבין איזה נתונים יש לשקף במערכת"
- "איזה עדכונים יש לבצע בין המערכות"
- "תרשים שמתאר את התהליך"

Classification:
- All 4 items classified as generic_noise or technical_supporting_step
- Result: No business nodes found, generation blocked
```

### After (Separating Nodes from Annotations)

```
Extraction:
Actual Flow Nodes:
- "בעל עסק פתח בקשה לרישוי"
- "פותח בקשה להיתר שימוש חורג"
- "בקשה מטופלת במערכת רישוי בניה"
- "יופק היתר לשימוש חורג"
- "בדיקת מעבר על רשומות"

Annotations (separated):
- "חשוב שהמערכת ינהלו ממשקים ביניהן"
- "להבין איזה נתונים יש לשקף במערכת"
- "איזה עדכונים יש לבצע בין המערכות"
- "תרשים שמתאר את התהליך"

Classification:
- Only 5 actual flow nodes are classified
- Result: 5 business nodes found, generation proceeds
```

## Test Results

✅ All 15 ScenarioGenerator tests pass
- No breaking changes
- Backward compatible (is_actual_flow_node defaults to True)
- Annotations are optional (won't break if not present)

## Key Improvements

1. ✅ Extraction now distinguishes actual flow nodes from explanatory text
2. ✅ Annotations are separated and excluded from classification
3. ✅ Only concrete process steps are classified as business nodes
4. ✅ Detailed extraction review shows what was extracted and what was separated
5. ✅ Classification only processes actual flow nodes
6. ✅ Generic explanatory text no longer blocks generation

## Summary

Flow extraction now prioritizes actual flow diagram boxes over surrounding explanatory text.
The extraction prompt explicitly distinguishes between concrete process steps (flow nodes) and
abstract explanations (annotations). Only actual flow nodes are passed to classification,
ensuring that generic explanatory text doesn't block generation or pollute the business node list.

**Key Achievement**: The system now extracts the real business process flow from diagrams,
not the meta-commentary or explanatory text surrounding the diagram.
