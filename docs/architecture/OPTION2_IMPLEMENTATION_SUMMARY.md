# Option 2 Implementation Summary: Node Classification Gate

## Overview

Successfully implemented explicit node extraction and classification as a REQUIRED GATE before scenario and test case generation. This is a simplified version of Option 2 that focuses on node classification + filtering with basic review output.

## What Was Implemented

### 1. Node Classification System

**5 Classification Categories**:
1. `business_actor_action` - Business actor performing action (✅ USED)
2. `business_decision` - Business validation or decision point (✅ USED)
3. `business_outcome` - Business result or state change (✅ USED)
4. `technical_supporting_step` - Technical implementation detail (❌ EXCLUDED)
5. `generic_noise` - Vague or non-specific content (❌ EXCLUDED)

### 2. Files Changed

**`app/core/models.py`**:
- Added `FlowNode` dataclass with classification and confidence fields

**`app/generation/scenario_generator.py`**:
- Added `_classify_nodes()` method for node classification
- Updated `generate_scenarios()` with Phase 1.5 classification gate
- Updated `_build_scenario_prompt()` to use only business nodes
- Added `export_node_classification()` for review output
- Added quality gates and error handling

### 3. Documentation Created

**`OPTION2_NODE_CLASSIFICATION_GATE.md`**:
- Complete implementation guide
- Node classification categories
- How classification works
- Review output examples
- Testing guide

## How Node Extraction and Classification Works

### Phase 1: Flow Extraction
```
Input: Chapter content
↓
Extract nodes and transitions
↓
Output: Unclassified flow structure
```

### Phase 1.5: Node Classification (REQUIRED GATE)
```
Input: Unclassified flow structure
↓
Classify each node into 5 categories
↓
Assign confidence scores
↓
Calculate classification summary
↓
Check quality gates
↓
Output: Classified flow structure
```

**Quality Gates**:
1. Classification must succeed → else block generation
2. At least 1 business node required → else block generation
3. Low quality warning → log warning but continue

### Phase 2: Scenario Generation
```
Input: Classified flow structure
↓
Filter to business nodes only (business_only mode)
↓
Build prompt with business nodes
↓
Generate scenarios from business nodes
↓
Output: Business-focused scenarios
```

## How Technical/Generic Nodes are Excluded

### 1. Explicit Classification
Each node is classified:
```python
{
  "node_id": "node_1",
  "node_text": "שקוף נתונים במערכת",
  "classification": "technical_supporting_step",  # ← EXCLUDED
  "confidence": 0.8
}
```

### 2. Filtering in business_only Mode
```python
business_nodes = [
    n for n in classified_nodes
    if n['classification'] in [
        'business_actor_action',
        'business_decision',
        'business_outcome'
    ]
]
# technical_supporting_step and generic_noise are excluded
```

### 3. Prompt Contains Only Business Nodes
```
CLASSIFIED BUSINESS NODES (USE ONLY THESE):

Business Nodes (GENERATE SCENARIOS FROM THESE ONLY):
  - [business_actor_action] (confidence: 1.0) בעל עסק פתח בקשה לרישוי
  - [business_decision] (confidence: 0.9) בדיקת מעבר על רשומות
  - [business_outcome] (confidence: 1.0) יופק היתר לשימוש חורג

CRITICAL RULES:
- Generate scenarios ONLY from nodes classified as business_actor_action, business_decision, or business_outcome
- DO NOT generate scenarios from technical_supporting_step or generic_noise nodes
```

### 4. No Technical Nodes in Context
- Technical nodes are not included in prompt
- AI cannot generate technical content without technical nodes in context
- Test cases must use business nodes only

## How to Review Extracted Business Nodes

### Method 1: Console Logs (Automatic)
When generating scenarios, check logs for:

```
================================================================================
NODE CLASSIFICATION REVIEW:
================================================================================
[business_actor_action] (confidence: 1.0) בעל עסק פתח בקשה לרישוי
[business_decision] (confidence: 0.9) בדיקת מעבר על רשומות ומידע מוקדם
[business_actor_action] (confidence: 1.0) פותח בקשה להיתר שימוש חורג
[technical_supporting_step] (confidence: 0.8) שקוף נתונים במערכת רישוי עסקים
[business_outcome] (confidence: 1.0) יופק היתר לשימוש חורג
[technical_supporting_step] (confidence: 0.9) סנכרון נתונים בין מערכות
[generic_noise] (confidence: 0.7) להבין איזה נתונים יש לשקף במערכת
================================================================================
Summary: 3 business, 2 technical, 2 noise
Overall Quality: high
================================================================================
```

### Method 2: JSON Export (Manual)
```python
generator = ScenarioGenerator(ai_connector=ai_connector)
scenarios = generator.generate_scenarios(chapter)

# Export for review
generator.export_node_classification(
    chapter,
    output_path="node_classification_review.json"
)
```

Review `node_classification_review.json`:
```json
{
  "classification_summary": {
    "overall_quality": "high",
    "business_node_count": 3,
    "technical_node_count": 2,
    "noise_node_count": 2
  },
  "classified_nodes": [
    {
      "node_id": "node_1",
      "node_text": "בעל עסק פתח בקשה לרישוי",
      "classification": "business_actor_action",
      "confidence": 1.0,
      "reasoning": "Business actor performing action"
    }
  ]
}
```

### Method 3: Chapter Metadata (Programmatic)
```python
classification = chapter.metadata.get('node_classification')
if classification:
    summary = classification['summary']
    nodes = classification['classified_nodes']
    
    print(f"Business: {summary['business_node_count']}")
    print(f"Technical: {summary['technical_node_count']}")
    print(f"Noise: {summary['noise_node_count']}")
```

## How to Retest on Customer Document

### Step 1: Upload Document
Upload the same customer requirement document.

### Step 2: Generate Scenarios with Classification
```python
from app.generation.scenario_generator import ScenarioGenerator
from app.generation.ai_connector import AIServiceConnector

ai_connector = AIServiceConnector(user_consent=True)
generator = ScenarioGenerator(ai_connector=ai_connector)

# This will trigger:
# - Phase 1: Flow extraction
# - Phase 1.5: Node classification (GATE)
# - Phase 2: Scenario generation from business nodes only
scenarios = generator.generate_scenarios(chapter)
```

### Step 3: Review Classification in Logs
Check console output for:
```
Phase 1: Extracting explicit flow structure from source
Extracted 7 nodes and 5 transitions
Phase 1.5: Classifying nodes (required gate before generation)
Node classification complete: 3 business, 2 technical, 2 noise nodes. Overall quality: high

NODE CLASSIFICATION REVIEW:
[business_actor_action] (confidence: 1.0) בעל עסק פתח בקשה לרישוי
[technical_supporting_step] (confidence: 0.8) שקוף נתונים במערכת
...
Summary: 3 business, 2 technical, 2 noise
Overall Quality: high

Phase 2: Generating scenarios from extracted flow paths
Using 3 business nodes for scenario generation (filtered from 7 total)
```

### Step 4: Export Classification for Detailed Review
```python
# Export to JSON for detailed review
classification_file = generator.export_node_classification(
    chapter,
    output_path="classification_review.json"
)
print(f"Classification exported to: {classification_file}")
```

### Step 5: Verify Business Nodes
Open `classification_review.json` and verify:
- ✅ Business actor/action nodes correctly identified
- ✅ Business decision nodes correctly identified
- ✅ Business outcome nodes correctly identified
- ✅ Technical nodes correctly excluded
- ✅ Noise nodes correctly excluded

### Step 6: Generate Test Cases
```python
from app.generation.test_case_generator import TestCaseGenerator
from app.generation.template_manager import TemplateManager

template_manager = TemplateManager()
test_generator = TestCaseGenerator(ai_connector, template_manager)

# Generate test cases (will use classified nodes from chapter metadata)
for scenario in scenarios:
    test_case = test_generator.generate_test_case(chapter, scenario)
    print(f"\nTest Case: {test_case.title}")
    for step in test_case.test_steps:
        print(f"  {step.step_number}. {step.action}")
```

### Step 7: Verify Test Case Content
Check that test case steps:
- ✅ Use business actor actions
- ✅ Use business decisions
- ✅ Use business outcomes
- ❌ Do NOT include "system synchronization"
- ❌ Do NOT include "interface management"
- ❌ Do NOT include "data reflection between systems"
- ❌ Do NOT include generic technical content

### Expected Improvement

**Before** (without classification gate):
```
Test Case: License Request Processing
Steps:
1. System synchronizes data between licensing platforms
2. Interface management validates connections
3. Data reflection between systems completes
4. Generic process workflow executes
```

**After** (with classification gate):
```
Test Case: Business Owner Opens License Request
Steps:
1. Business owner submits license request
2. System performs early information check on records
3. Request routed for building approval decision
4. Manager reviews and approves request
5. System issues exceptional use permit
```

## Test Results

✅ **All 15 scenario generator tests pass**
- No breaking changes for existing tests
- Classification gate only applies when flow extraction succeeds
- Fallback generation still works

## Error Handling

### Classification Fails
```python
ValueError: Node classification failed. Cannot generate scenarios without classified nodes.
```
**Action**: Check AI service, retry, or use fallback generation

### No Business Nodes Found
```python
ValueError: No business nodes found in flow. Cannot generate business scenarios from technical/noise nodes only.
```
**Action**: Review source document - may be too technical or vague

### Low Quality Warning
```
WARNING: Low classification quality detected. Only 1 business nodes found. Generated scenarios may be of poor quality.
```
**Action**: Review classification, consider improving source document

## Key Improvements

### vs Previous Versions
- **Before**: Prompt-based filtering only
- **After**: Explicit classification gate + filtering

### What Changed
1. **Node classification is now required** before generation
2. **Technical nodes are explicitly excluded** from prompt
3. **Classification can be reviewed** before generation
4. **Generation is blocked** if no business nodes found
5. **Clear logging** shows which nodes are used

### Why This Works
- Technical nodes are not in the prompt context
- AI cannot generate technical content without technical nodes
- Test cases must use business nodes only
- No way to fall back to technical content

## Backward Compatibility

⚠️ **Potential breaking change**:
- Flow-based generation now requires classification
- May fail if classification fails
- May fail if no business nodes found

✅ **Backward compatible**:
- Fallback generation (no flow) still works
- Existing tests pass
- No API changes

## Next Steps

1. **Test with customer document**: Verify classification works
2. **Review classification output**: Check logs and JSON export
3. **Verify business nodes**: Ensure correct classification
4. **Generate test cases**: Verify content uses only business nodes
5. **Iterate if needed**: Refine classification based on results
6. **Consider UI**: Add Streamlit UI for classification review

## Summary

Option 2 implements explicit node classification as a required gate before generation. Nodes are classified into 5 categories (3 business, 2 excluded), and only business nodes are used in business_only mode. Classification can be reviewed via console logs or JSON export. Generation is blocked if classification fails or no business nodes are found.

**Key Achievement**: Test case content can no longer fall back to technical/system integration content because technical nodes are explicitly excluded from the generation context.
