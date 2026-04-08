# Option 2 Implementation: Node Classification Gate

## Overview

This implementation adds explicit node extraction and classification as a REQUIRED GATE before scenario and test case generation. Nodes are classified into 5 categories, and only business nodes are used for generation in business_only mode.

## Problem Addressed

**Before**: Even with improved prompts, test case content still fell back to generic technical/system-integration content because:
- No explicit node classification
- No gate to prevent technical nodes from being used
- No way to review extracted nodes before generation
- Prompt-based filtering was insufficient

**After**: Explicit node classification gate ensures:
- All nodes are classified before generation
- Technical and noise nodes are excluded in business_only mode
- Classification can be reviewed before generation
- Generation is blocked if classification quality is poor
- Clear logging shows which nodes are used

## Files Changed

### 1. `app/core/models.py`

**Added `FlowNode` dataclass**:
```python
@dataclass
class FlowNode:
    """Represents a classified node from flow extraction"""
    node_id: str
    node_text: str
    node_type: str  # start, action, decision, end
    classification: str  # business_actor_action, business_decision, business_outcome, technical_supporting_step, generic_noise
    confidence: float  # 0.0 to 1.0
    description: Optional[str] = None
```

### 2. `app/generation/scenario_generator.py`

**Added `_classify_nodes()` method**:
- Classifies each extracted node into one of 5 categories
- Assigns confidence score (0.0 to 1.0)
- Returns classification summary with quality assessment
- Logs classification results for review

**Updated `generate_scenarios()` method**:
- Added Phase 1.5: Node classification (REQUIRED GATE)
- Checks classification quality before proceeding
- Blocks generation if no business nodes found
- Logs detailed classification review
- Stores classification in chapter metadata

**Updated `_build_scenario_prompt()` method**:
- Filters to business nodes only in business_only mode
- Shows only classified business nodes in prompt
- Filters transitions to only those between business nodes
- Adds explicit rule to use only business nodes

**Added `export_node_classification()` method**:
- Exports classification to JSON file for review
- Includes classification summary and instructions
- Allows reviewing nodes before generation

## Node Classification Categories

### 1. business_actor_action
**Description**: Business actor performing action

**Examples**:
- Hebrew: `בעל עסק פתח בקשה לרישוי` (Business owner opens license request)
- English: "Business owner opens license request", "Manager approves building permit"

**Used in generation**: ✅ YES (business_only mode)

### 2. business_decision
**Description**: Business validation or decision point

**Examples**:
- Hebrew: `בדיקת מעבר על רשומות` (Transition check on records)
- English: "Early information check", "Building approval decision"

**Used in generation**: ✅ YES (business_only mode)

### 3. business_outcome
**Description**: Business result or state change

**Examples**:
- Hebrew: `יופק היתר לשימוש חורג` (Exceptional use permit will be issued)
- English: "Permit issuance", "Request rejection"

**Used in generation**: ✅ YES (business_only mode)

### 4. technical_supporting_step
**Description**: Technical implementation detail

**Examples**:
- Hebrew: `שקוף נתונים במערכת` (Data transparency in system)
- English: "Interface management between systems", "Data synchronization"

**Used in generation**: ❌ NO (excluded in business_only mode)

### 5. generic_noise
**Description**: Vague or non-specific content

**Examples**:
- Hebrew: `להבין איזה נתונים` (Understanding which data)
- English: "Describing the process", "General workflow"

**Used in generation**: ❌ NO (excluded in business_only mode)

## How Node Classification Works

### Phase 1: Flow Extraction
1. Extract nodes and transitions from source document
2. Use exact terminology from source
3. Identify node types (start, action, decision, end)

### Phase 1.5: Node Classification (REQUIRED GATE)
1. Classify each extracted node into one of 5 categories
2. Assign confidence score (0.0 to 1.0)
3. Calculate classification summary:
   - business_node_count
   - technical_node_count
   - noise_node_count
   - overall_quality (high/medium/low)
4. Check quality and business node count
5. Block generation if:
   - Classification fails
   - No business nodes found
   - Quality is too low (optional warning)

### Phase 2: Scenario Generation
1. Filter to business nodes only (in business_only mode)
2. Build prompt with only business nodes
3. Generate scenarios from business nodes only
4. Filter scenarios based on generation mode

### Phase 3: Test Case Generation
1. Use classified nodes from chapter metadata
2. Generate test cases from business nodes only
3. Ensure test case content aligns with business nodes

## Classification Review Output

### Console Logging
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

### JSON Export
```json
{
  "chapter_id": "abc123",
  "chapter_name": "License Request Process",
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
      "node_type": "action",
      "classification": "business_actor_action",
      "confidence": 1.0,
      "reasoning": "Business actor performing action"
    },
    {
      "node_id": "node_2",
      "node_text": "שקוף נתונים במערכת רישוי עסקים",
      "node_type": "action",
      "classification": "technical_supporting_step",
      "confidence": 0.8,
      "reasoning": "Technical implementation detail"
    }
  ],
  "review_instructions": {
    "business_nodes": "These nodes WILL be used for scenario generation",
    "technical_nodes": "These nodes will be EXCLUDED in business_only mode",
    "noise_nodes": "These nodes will be EXCLUDED in business_only mode",
    "how_to_fix": "If classification is incorrect, update the source document to be more explicit about business vs technical content"
  }
}
```

## How Technical/Generic Nodes are Excluded

### 1. Classification Phase
- Each node is explicitly classified
- Technical and noise nodes are identified
- Confidence scores indicate classification certainty

### 2. Filtering Phase
In business_only mode:
```python
business_nodes = [
    n for n in classified_nodes
    if n['classification'] in ['business_actor_action', 'business_decision', 'business_outcome']
]
```

### 3. Prompt Phase
- Only business nodes are included in prompt
- Transitions filtered to only those between business nodes
- Explicit rule: "Generate scenarios ONLY from business nodes"

### 4. Generation Phase
- AI generates scenarios from business nodes only
- No technical/noise nodes in context
- Cannot generate technical content without technical nodes

## How to Review Extracted Business Nodes

### Method 1: Check Console Logs
Run scenario generation and check logs for:
```
NODE CLASSIFICATION REVIEW:
```

This shows:
- All classified nodes with categories
- Confidence scores
- Classification summary
- Overall quality

### Method 2: Export to JSON
```python
generator = ScenarioGenerator(ai_connector=ai_connector)
scenarios = generator.generate_scenarios(chapter)

# Export classification for review
generator.export_node_classification(
    chapter,
    output_path="node_classification_review.json"
)
```

Review the JSON file to see:
- All classified nodes
- Classification reasoning
- Summary statistics
- Review instructions

### Method 3: Check Chapter Metadata
```python
classification = chapter.metadata.get('node_classification')
if classification:
    summary = classification['summary']
    nodes = classification['classified_nodes']
    
    print(f"Business nodes: {summary['business_node_count']}")
    print(f"Technical nodes: {summary['technical_node_count']}")
    print(f"Noise nodes: {summary['noise_node_count']}")
    
    for node in nodes:
        print(f"[{node['classification']}] {node['node_text']}")
```

## How to Retest on Customer Document

### Step 1: Upload Document
Upload the same customer requirement document that previously generated poor test cases.

### Step 2: Generate Scenarios
```python
from app.generation.scenario_generator import ScenarioGenerator
from app.generation.ai_connector import AIServiceConnector

ai_connector = AIServiceConnector(user_consent=True)
generator = ScenarioGenerator(ai_connector=ai_connector)

# Generate scenarios (will trigger classification)
scenarios = generator.generate_scenarios(chapter)
```

### Step 3: Review Classification
Check console logs for classification review:
```
NODE CLASSIFICATION REVIEW:
[business_actor_action] (confidence: 1.0) בעל עסק פתח בקשה לרישוי
[technical_supporting_step] (confidence: 0.8) שקוף נתונים במערכת
...
Summary: 3 business, 2 technical, 2 noise
Overall Quality: high
```

Or export to JSON:
```python
generator.export_node_classification(
    chapter,
    output_path="classification_review.json"
)
```

### Step 4: Verify Business Nodes
Check that:
- Business actor/action nodes are correctly identified
- Business decision nodes are correctly identified
- Business outcome nodes are correctly identified
- Technical nodes are correctly excluded
- Noise nodes are correctly excluded

### Step 5: Generate Test Cases
```python
from app.generation.test_case_generator import TestCaseGenerator
from app.generation.template_manager import TemplateManager

template_manager = TemplateManager()
test_generator = TestCaseGenerator(ai_connector, template_manager)

# Generate test cases (will use classified nodes from chapter metadata)
for scenario in scenarios:
    test_case = test_generator.generate_test_case(chapter, scenario)
    print(f"Test Case: {test_case.title}")
    for step in test_case.test_steps:
        print(f"  {step.step_number}. {step.action}")
```

### Step 6: Verify Test Case Content
Check that test case content:
- Uses only business nodes
- Does NOT include technical/system integration content
- Does NOT include data synchronization content
- Does NOT include interface management content
- Focuses on business actor actions and outcomes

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
2. System performs early information check
3. Request routed for building approval decision
4. Manager reviews and approves request
5. System issues exceptional use permit
```

## Quality Gates

### Gate 1: Classification Success
- Classification must succeed
- If classification fails → generation blocked

### Gate 2: Business Node Count
- At least 1 business node required
- If 0 business nodes → generation blocked with error

### Gate 3: Quality Warning (Optional)
- If overall_quality == 'low' → warning logged
- Generation continues but user warned
- Can be made blocking if needed

## Error Handling

### Classification Fails
```
ERROR: Node classification failed - cannot proceed with generation
ValueError: Node classification failed. Cannot generate scenarios without classified nodes.
```

### No Business Nodes
```
ERROR: No business nodes found after classification
ValueError: No business nodes found in flow. Cannot generate business scenarios from technical/noise nodes only.
```

### Low Quality Warning
```
WARNING: Low classification quality detected. Only 1 business nodes found. Generated scenarios may be of poor quality.
```

## Backward Compatibility

⚠️ **Breaking change for flow-based generation**:
- Flow extraction now requires classification
- Generation blocked if classification fails
- May fail on documents with no clear business nodes

✅ **Backward compatible for non-flow generation**:
- Fallback generation still works
- No classification required if no flow extracted

## Configuration

No configuration changes needed. Classification is automatically applied when flow extraction succeeds:

```python
# Default (business_only mode with classification gate)
generator = ScenarioGenerator(ai_connector=ai_connector)
```

## Next Steps

1. **Test with customer document**: Verify classification works correctly
2. **Review classification output**: Check console logs and JSON export
3. **Verify business nodes**: Ensure correct classification
4. **Generate test cases**: Verify content uses only business nodes
5. **Iterate on classification**: Refine if needed based on results
6. **Add UI for review**: Consider adding Streamlit UI for classification review

## Summary

Option 2 implements explicit node classification as a required gate before generation. Nodes are classified into 5 categories, and only business nodes are used in business_only mode. Classification can be reviewed via console logs or JSON export. Generation is blocked if classification fails or no business nodes are found.

This ensures that test case content cannot fall back to technical/system integration content because technical nodes are explicitly excluded from the generation context.
