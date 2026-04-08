# Option 1.5 Implementation: Source-Grounded Test Generation with Traceability

## Overview

This implementation adds strict source grounding and traceability metadata to the existing test generation system. It strengthens prompts to prevent hallucination and ensures all generated scenarios and test cases can be traced back to explicit nodes and transitions in the requirement source.

This is an immediate practical improvement that works with the current architecture, bridging Option 1 (prompt-based) and Option 2 (full flow extraction).

## Problem Addressed

**Before**: Generated test cases were too generic and invented business terminology not present in the source. Tests used broad wording and didn't stay anchored to exact nodes, transitions, and terminology from requirement flows.

**After**: Generated test cases use ONLY terminology from the source, map directly to source nodes and transitions, and include traceability metadata for verification.

## Files Changed

### 1. `app/core/models.py`
**What changed**: Added traceability fields to TestScenario and TestCase models

**New fields in TestScenario**:
- `source_nodes: List[str]` - Node IDs/names from source flow
- `source_transitions: List[str]` - Transition IDs/labels from source
- `flow_type: Optional[str]` - 'happy', 'alternate', 'exception', 'rejection', 'recovery'
- `is_end_to_end: bool` - True if E2E scenario

**New fields in TestCase**:
- `source_nodes: List[str]` - Node IDs/names from source flow
- `source_transitions: List[str]` - Transition IDs/labels from source

**Backward compatibility**: All new fields have default values, so existing code continues to work.

### 2. `app/generation/scenario_generator.py`
**What changed**: Strengthened prompt with strict source grounding rules and updated parsing to handle traceability metadata

**Key prompt changes**:
- Added "EXTRACT FLOW STRUCTURE FROM SOURCE" section requiring explicit node/transition identification
- Added "STRICT GROUNDING REQUIREMENTS" forbidding invention of terms not in source
- Changed output format from simple string array to object array with metadata:
  ```json
  [
    {
      "name": "Scenario name using exact source terms",
      "source_nodes": ["Node1 from source", "Node2 from source"],
      "source_transitions": ["Transition1 from source"],
      "flow_type": "happy|alternate|exception|rejection|recovery|component",
      "is_end_to_end": true|false
    }
  ]
  ```
- Added explicit rules: "Use ONLY terms that explicitly appear in the requirement source"
- Added explicit rules: "DO NOT invent modules, entities, steps, or states not present in source"
- Added explicit rules: "If something is ambiguous, mark it as [AMBIGUOUS] instead of inventing"
- Added traceability requirement: "Every E2E scenario MUST be traceable to specific nodes and transitions in source"
- Added rejection rule: "If you cannot identify explicit source nodes for a scenario, DO NOT generate it"

**Parsing changes**:
- Updated `_parse_scenario_response()` to handle both old format (string) and new format (object with metadata)
- Extracts and populates `source_nodes`, `source_transitions`, `flow_type`, `is_end_to_end` fields
- Logs traceability metadata for debugging

### 3. `app/generation/template_manager.py`
**What changed**: Strengthened test case generation template with strict source grounding rules

**Key template changes**:
- Added "STRICT SOURCE GROUNDING REQUIREMENTS" section at top
- Changed all instructions to emphasize "EXACT source terms", "exact node names", "exact transition labels"
- Added explicit rules: "Use ONLY terms, nodes, transitions, and states that explicitly appear in the chapter content"
- Added explicit rules: "DO NOT invent steps, modules, screens, or business operations not present in source"
- Added explicit rules: "If something is ambiguous in source, note it as [AMBIGUOUS] instead of inventing"
- Added "REJECTION RULE": "If you cannot map test case steps to explicit nodes and transitions in source, DO NOT generate the test case"
- Changed output format to include traceability fields:
  ```json
  {
    "title": "...",
    "preconditions": [...],
    "steps": [...],
    "expected_result": "...",
    "source_nodes": ["Exact Node1 from source", "Exact Node2 from source"],
    "source_transitions": ["Exact Transition1 from source"]
  }
  ```
- Emphasized "Prioritize path fidelity over generic business elaboration"

### 4. `app/generation/test_case_generator.py`
**What changed**: Updated parsing to extract and store traceability metadata

**Parsing changes**:
- Updated `_parse_test_case_response()` to extract `source_nodes` and `source_transitions` from AI response
- Populates traceability fields in TestCase object
- Logs traceability metadata for debugging

## How Source Grounding Works

### 1. Flow Structure Extraction (in prompt)
The AI is instructed to:
1. Identify explicit nodes/boxes/steps mentioned in source
2. Identify explicit transitions/arrows/connections between nodes
3. Extract exact terminology, labels, and state names from source
4. NOT invent nodes, transitions, or terminology not present in source

### 2. Strict Grounding Rules (enforced in prompt)
- Use ONLY terms that explicitly appear in requirement source
- DO NOT invent modules, entities, steps, or states
- DO NOT generalize or elaborate beyond what source states
- If ambiguous, mark as "[AMBIGUOUS]" instead of inventing
- Prioritize path fidelity over generic business elaboration
- Treat arrows and connections as first-class semantic elements

### 3. Traceability Metadata (captured in response)
Every scenario includes:
- `source_nodes`: List of exact node/box/step names from source
- `source_transitions`: List of exact transition/arrow labels from source
- `flow_type`: Type of flow path (happy, alternate, exception, rejection, recovery, component)
- `is_end_to_end`: Boolean indicating if scenario spans multiple nodes

Every test case includes:
- `source_nodes`: List of exact node names that test case covers
- `source_transitions`: List of exact transition labels that test case validates

### 4. Rejection Rules (enforced in prompt)
- If scenario cannot be traced to source nodes/transitions → DO NOT generate
- If test case steps cannot map to source nodes/transitions → DO NOT generate
- Generate E2E scenarios ONLY when explicit flow paths exist in source
- Generate flow types ONLY when they actually exist in source

## How Traceability Metadata is Used

### Scenario Generation
1. AI analyzes chapter content for explicit nodes and transitions
2. AI generates scenarios using exact terminology from source
3. AI populates `source_nodes` and `source_transitions` for each scenario
4. AI sets `flow_type` based on actual path type in source
5. AI sets `is_end_to_end` based on whether scenario spans multiple nodes

### Test Case Generation
1. AI receives chapter content and scenario name
2. AI identifies source nodes and transitions relevant to scenario
3. AI generates test steps using exact node names and transition labels
4. AI populates `source_nodes` and `source_transitions` for test case
5. Each test step maps to a specific node or transition in source

### Verification
Users can verify source grounding by:
1. Checking `source_nodes` field - should contain exact node names from requirement
2. Checking `source_transitions` field - should contain exact transition labels from requirement
3. Checking test case steps - should use exact terminology from source
4. Comparing scenario name to source - should use exact process names from source

## Example Output Comparison

### Before (Generic, Invented)

**Scenario**:
```
"[E2E] Happy Flow - Complete order processing workflow"
```

**Test Case**:
```json
{
  "title": "[E2E] Happy Flow - Complete order processing workflow",
  "steps": [
    {"step_number": 1, "action": "User places order", "expected": "Order created"},
    {"step_number": 2, "action": "System processes payment", "expected": "Payment successful"},
    {"step_number": 3, "action": "Warehouse fulfills order", "expected": "Order shipped"},
    {"step_number": 4, "action": "Customer receives order", "expected": "Order delivered"}
  ]
}
```

**Problems**:
- Generic business terms ("User", "System", "Warehouse", "Customer")
- Invented steps not necessarily in source
- No traceability to source nodes/transitions

### After (Source-Grounded, Traceable)

**Scenario** (assuming source has specific permit approval flow):
```json
{
  "name": "[E2E] Happy Flow - Permit approval with standard review",
  "source_nodes": ["Submit Permit Request", "Standard Review", "Manager Approval", "Permit Issued"],
  "source_transitions": ["Request Submitted → Standard Review", "Review Complete → Manager Approval", "Approved → Permit Issued"],
  "flow_type": "happy",
  "is_end_to_end": true
}
```

**Test Case**:
```json
{
  "title": "[E2E] Happy Flow - Permit approval with standard review",
  "steps": [
    {"step_number": 1, "action": "Submit Permit Request", "expected": "Request in Standard Review queue"},
    {"step_number": 2, "action": "Complete Standard Review", "expected": "Request moves to Manager Approval"},
    {"step_number": 3, "action": "Manager Approval granted", "expected": "Permit Issued status"},
    {"step_number": 4, "action": "Verify Permit Issued", "expected": "Permit available for download"}
  ],
  "source_nodes": ["Submit Permit Request", "Standard Review", "Manager Approval", "Permit Issued"],
  "source_transitions": ["Request Submitted → Standard Review", "Review Complete → Manager Approval", "Approved → Permit Issued"]
}
```

**Improvements**:
- Uses exact terminology from source ("Permit Request", "Standard Review", "Manager Approval", "Permit Issued")
- Steps map directly to source nodes
- Transitions use exact labels from source
- Traceability metadata allows verification

## Testing the Improvement

### 1. Prepare a Flow-Oriented Requirement Document

Create a Markdown file with explicit flow structure:

```markdown
# Permit Approval Process

## Standard Approval Flow

1. **Submit Permit Request**
   - Applicant submits permit application
   - System validates required fields

2. **Request Submitted → Standard Review**
   - If all fields valid → Standard Review
   - If fields missing → Return to Applicant

3. **Standard Review**
   - Reviewer checks compliance
   - Reviewer adds notes

4. **Review Complete → Manager Approval**
   - If compliant → Manager Approval
   - If non-compliant → Rejected

5. **Manager Approval**
   - Manager reviews and decides
   
6. **Approved → Permit Issued**
   - If approved → Permit Issued
   - If denied → Rejected

7. **Permit Issued**
   - Permit available for download
   - Applicant notified

## Exception Paths

- **Exceptional Use Request**
  - If special circumstances → Exceptional Use Review
  - Requires additional documentation
```

### 2. Upload and Generate Scenarios

1. Upload the document in Phase 1
2. Generate scenarios in Phase 2
3. Observe the generated scenarios

**Expected results**:
- Scenario names use exact terms: "Submit Permit Request", "Standard Review", "Manager Approval", "Permit Issued"
- NOT generic terms like "User submits form", "System processes request"
- `source_nodes` field populated with exact node names from source
- `source_transitions` field populated with exact transition labels from source
- `flow_type` matches actual path type in source
- `is_end_to_end` set to true for multi-node scenarios

### 3. Generate Test Cases

1. Select a scenario in Phase 3
2. Generate test case
3. Observe the test case structure

**Expected results**:
- Test case title uses exact terminology from source
- Test steps use exact node names: "Submit Permit Request", "Standard Review", etc.
- NOT generic steps like "User enters data", "System validates"
- Expected results use exact state names from source: "Standard Review queue", "Manager Approval", "Permit Issued status"
- `source_nodes` field populated with exact nodes covered by test
- `source_transitions` field populated with exact transitions validated by test

### 4. Verify Traceability

Check the exported JSON or CSV:
1. Look for `source_nodes` field in scenarios - should contain exact node names from requirement
2. Look for `source_transitions` field in scenarios - should contain exact transition labels
3. Look for `flow_type` field - should match actual path type in source
4. Look for `is_end_to_end` field - should be true for multi-node scenarios
5. Compare test case steps to source - should use exact terminology

### 5. Test with Different Content Types

**A. Simple component (no flow)**:
```markdown
# Login Button

The login button should be blue, centered, and clickable.
When clicked, it submits the login form.
```

**Expected**: 
- Component-level scenarios only
- `is_end_to_end` = false
- `source_nodes` contains "Login Button"
- No invented flow terminology

**B. Complex flow with specific terminology**:
```markdown
# Exceptional Use Permit Process

1. **Exceptional Use Request Submitted**
2. **Request → Exceptional Use Review**
3. **Exceptional Use Review** (requires additional documentation)
4. **Review → Board Approval**
5. **Board Approval** (monthly board meeting)
6. **Approved → Exceptional Use Permit Issued**
```

**Expected**:
- Scenarios use exact terms: "Exceptional Use Request", "Exceptional Use Review", "Board Approval", "Exceptional Use Permit"
- NOT generic terms like "Special request", "Additional review", "Final approval"
- `source_nodes` contains exact node names from source
- `source_transitions` contains exact transition labels from source

## Key Improvements

### 1. Source Grounding
- AI uses ONLY terms from source
- AI does NOT invent terminology
- AI does NOT generalize beyond source

### 2. Traceability
- Every scenario has `source_nodes` and `source_transitions`
- Every test case has `source_nodes` and `source_transitions`
- Users can verify scenarios map to source

### 3. Path Fidelity
- Scenarios follow exact paths in source
- Test steps map to exact nodes in source
- Transitions use exact labels from source

### 4. Rejection of Non-Traceable Content
- Scenarios without source nodes are not generated
- Test cases without source mapping are not generated
- Generic E2E flows not supported by source are not generated

## Backward Compatibility

✅ **Fully backward compatible**:
- All new fields have default values
- Old format responses (string arrays) still work
- Existing test cases continue to work
- No breaking changes to API or storage

## Limitations

This is an intermediate improvement that relies on AI prompt engineering. Full Option 2 implementation will add:
- Explicit flow extraction before scenario generation
- Visual flow editor
- Flow validation
- Diagram parsing
- Flow-first generation mode

## Next Steps

1. **Test with real flow diagrams**: Use requirement documents with explicit flow structure
2. **Evaluate output quality**: Check if scenarios use exact source terminology
3. **Verify traceability**: Confirm `source_nodes` and `source_transitions` are populated correctly
4. **Gather feedback**: Identify remaining gaps in source grounding
5. **Plan Option 2**: Implement full flow extraction architecture when needed
