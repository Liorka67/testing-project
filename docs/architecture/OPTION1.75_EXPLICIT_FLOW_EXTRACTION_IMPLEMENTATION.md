# Option 1.75 Implementation: Explicit Flow Extraction with Diagram-Faithful Generation

## Overview

This implementation adds explicit flow structure extraction BEFORE scenario generation, creating a structured flow table that captures exact node texts and transitions from the requirement diagram. This prevents generic high-level scenarios and ensures diagram-faithful test generation.

This is a stronger improvement over Option 1.5, implementing a lightweight version of Option 2's flow extraction as an immediate practical enhancement.

## Problem Addressed

**Before (Option 1.5)**: Generated scenarios were still too high-level and generic, focusing on broad system integration wording instead of exact business process terms from the diagram. Examples:
- Too much focus on "licensing systems integration"
- Insufficient focus on exact terms like "exceptional use", "permit request", "decision outcomes", "permit issuance"
- Scenarios broader than explicit business flow in diagram
- source_nodes and source_transitions too generic

**After (Option 1.75)**: Generated scenarios use EXACT node texts and transition labels from the diagram, with explicit flow extraction creating a structured flow table before scenario generation.

## Two-Phase Approach

### Phase 1: Explicit Flow Extraction
Before generating any scenarios, extract a structured flow table from the requirement source:

**Flow Structure**:
```json
{
  "nodes": [
    {
      "node_id": "unique_id",
      "node_text": "EXACT text from source box/step",
      "node_type": "start|action|decision|end",
      "description": "brief description if provided"
    }
  ],
  "transitions": [
    {
      "from_node_id": "source_node_id",
      "to_node_id": "target_node_id",
      "label": "EXACT arrow label/condition from source",
      "transition_type": "normal|conditional|exception"
    }
  ],
  "decision_points": [
    {
      "node_id": "decision_node_id",
      "condition": "EXACT condition text from source",
      "branches": [
        {"label": "EXACT branch label", "to_node_id": "target_node_id"}
      ]
    }
  ]
}
```

### Phase 2: Scenario Generation from Extracted Flow
Generate scenarios ONLY from extracted flow paths using exact terminology:
- Use EXACT node_text from extracted nodes
- Use EXACT transition labels from extracted transitions
- Generate E2E scenarios only from actual extracted flow paths
- Populate source_nodes with exact node_text values
- Populate source_transitions with exact transition labels

## Files Changed

### 1. `app/generation/scenario_generator.py`
**What changed**: Added two-phase approach with explicit flow extraction

**New method: `_extract_flow_structure()`**:
- Extracts explicit flow structure from chapter content
- Creates structured flow table with nodes, transitions, decision points
- Uses AI to parse requirement content and extract exact terminology
- Returns dictionary with 'nodes' and 'transitions' lists
- Stores extracted flow in chapter.metadata['extracted_flow']

**Updated method: `generate_scenarios()`**:
- Now calls `_extract_flow_structure()` BEFORE generating scenarios
- Logs extracted flow structure (number of nodes and transitions)
- Passes extracted flow to `_build_scenario_prompt()`
- Stores flow structure in chapter metadata for later use by test case generator

**Updated method: `_build_scenario_prompt()`**:
- Now accepts `flow_structure` parameter
- Builds flow section showing extracted nodes and transitions
- Emphasizes using extracted flow as PRIMARY source
- Instructs AI to use EXACT node_text and transition labels
- Adds stricter rules: "Generate scenarios ONLY from extracted flow paths"
- Adds stricter rules: "DO NOT generate scenarios based on broad business interpretation"
- Adds stricter rules: "PATH FIDELITY OVER CREATIVITY"

**Key prompt changes**:
```
EXTRACTED FLOW STRUCTURE (USE THIS AS PRIMARY SOURCE):

Nodes (use EXACT text):
  - [start] Submit Permit Request
  - [action] Standard Review
  - [decision] Compliance Check
  - [action] Manager Approval
  - [end] Permit Issued

Transitions (use EXACT labels):
  - Submit Permit Request → Standard Review: Request Submitted
  - Standard Review → Compliance Check: Review Complete
  - Compliance Check → Manager Approval: If compliant
  - Manager Approval → Permit Issued: Approved

CRITICAL: Generate scenarios ONLY from these extracted nodes and transitions.
Use the EXACT node_text and transition labels shown above.
```

### 2. `app/generation/test_case_generator.py`
**What changed**: Updated to use extracted flow structure from chapter metadata

**Updated method: `_build_test_case_prompt()`**:
- Retrieves extracted flow structure from `chapter.metadata['extracted_flow']`
- Builds flow section showing extracted nodes and transitions
- Appends flow section to chapter content
- Instructs AI to use extracted flow as PRIMARY source for test steps
- Emphasizes mapping each test step to specific node or transition

**Key changes**:
```python
# Get extracted flow structure from chapter metadata if available
flow_structure = chapter.metadata.get('extracted_flow')

if flow_structure and flow_structure.get('nodes'):
    # Build flow section with exact node_text and transition labels
    flow_section = """
EXTRACTED FLOW STRUCTURE (USE THIS AS PRIMARY SOURCE):

Nodes (use EXACT text for test steps):
  - [action] Submit Permit Request
  - [action] Standard Review
  ...

Transitions (use EXACT labels for transition steps):
  - Submit Permit Request → Standard Review: Request Submitted
  ...

CRITICAL: Generate test case steps using EXACT node_text and transition labels from above.
"""
    
    # Append to chapter content
    variables['chapter_content'] = chapter.content + flow_section
```

### 3. `app/generation/template_manager.py`
**What changed**: Updated template to emphasize using extracted flow structure

**Key template changes**:
- Added "USE EXTRACTED FLOW STRUCTURE AS PRIMARY SOURCE" section
- Changed all instructions to reference "extracted flow" instead of "source"
- Emphasized "Each test step MUST map to a specific node or transition from extracted flow"
- Added explicit rules: "Use EXACT node_text from extracted nodes for step actions"
- Added explicit rules: "Use EXACT transition labels from extracted transitions for transition steps"
- Added explicit rules: "DO NOT invent steps not present in extracted flow"
- Changed rejection rule: "If you cannot map test case steps to explicit nodes and transitions in extracted flow, DO NOT generate the test case"

## How Explicit Flow Extraction Works

### 1. Flow Extraction Prompt
The AI receives a specialized prompt to extract flow structure:

```
CRITICAL TASK: Extract the EXPLICIT flow structure from this content.

EXTRACTION RULES:
1. Extract ONLY nodes/boxes/steps that are explicitly mentioned in the source
2. Use EXACT text from source for node names - do NOT paraphrase or generalize
3. Extract EXACT transition labels/conditions from arrows in source
4. Identify node types: start, action, decision, end
5. DO NOT invent nodes or transitions not present in source
6. DO NOT generalize terminology - use exact wording from source

EXAMPLES OF GOOD EXTRACTION:
If source says "Submit Permit Request" → extract node_text as "Submit Permit Request"
If source says "Request → Standard Review" → extract transition label as "Request → Standard Review"
If source says "If compliant → Manager Approval" → extract condition as "If compliant"

EXAMPLES OF BAD EXTRACTION:
Source: "Submit Permit Request" → BAD: "User submits application" (generalized)
Source: "Standard Review" → BAD: "System reviews request" (invented detail)
Source: "Approved → Permit Issued" → BAD: "Approval granted → Issue permit" (paraphrased)
```

### 2. Flow Structure Storage
Extracted flow is stored in `chapter.metadata['extracted_flow']` for reuse:
- Scenario generator extracts flow once
- Test case generator retrieves flow from metadata
- No need to re-extract for each test case

### 3. Flow-Based Scenario Generation
Scenarios are generated FROM extracted flow paths:
- AI receives extracted nodes and transitions
- AI generates scenarios using EXACT node_text
- AI populates source_nodes with exact node_text values
- AI populates source_transitions with exact transition labels

### 4. Flow-Based Test Case Generation
Test cases are generated FROM extracted flow structure:
- AI receives extracted nodes and transitions
- AI maps each test step to specific node or transition
- AI uses EXACT node_text for step actions
- AI uses EXACT transition labels for transition steps

## How Generic High-Level E2E Cases are Prevented

### 1. Explicit Flow Extraction First
- Flow structure is extracted BEFORE scenario generation
- AI cannot generate scenarios without seeing extracted flow
- Extracted flow contains ONLY explicit nodes/transitions from source

### 2. Strict Grounding to Extracted Flow
- Prompt instructs: "Generate scenarios ONLY from extracted flow paths"
- Prompt instructs: "DO NOT generate scenarios based on broad business interpretation"
- Prompt instructs: "Use EXACT node_text from extracted nodes"
- Prompt instructs: "Use EXACT transition labels from extracted transitions"

### 3. Path Fidelity Over Creativity
- Prompt emphasizes: "PATH FIDELITY OVER CREATIVITY"
- Prompt emphasizes: "Exact box text and arrow meaning are MORE IMPORTANT than generalized business wording"
- Prompt emphasizes: "Prioritize diagram fidelity over creative interpretation"

### 4. Rejection of Non-Traceable Scenarios
- Prompt instructs: "If you cannot map to extracted nodes/transitions, DO NOT generate the scenario"
- Prompt instructs: "DO NOT invent modules, entities, or process steps not in extracted flow"
- Prompt instructs: "DO NOT generalize beyond explicit flow unless clearly implied"

### 5. Exact Terminology Enforcement
- source_nodes must contain EXACT node_text from extracted flow
- source_transitions must contain EXACT transition labels from extracted flow
- Scenario names must use EXACT node_text sequence
- Test case steps must use EXACT node_text and transition labels

## Example Output Comparison

### Before (Option 1.5 - Still Too Generic)

**Scenario**:
```json
{
  "name": "[E2E] Happy Flow - Complete permit approval process",
  "source_nodes": ["Permit submission", "Review process", "Approval workflow", "Permit issuance"],
  "source_transitions": ["Submit to review", "Review to approval", "Approval to issuance"],
  "flow_type": "happy",
  "is_end_to_end": true
}
```

**Problems**:
- Generic terms: "Permit submission", "Review process", "Approval workflow"
- Not exact diagram terminology
- Broad system integration wording

### After (Option 1.75 - Diagram-Faithful)

**Extracted Flow Structure**:
```json
{
  "nodes": [
    {"node_id": "n1", "node_text": "Submit Permit Request", "node_type": "start"},
    {"node_id": "n2", "node_text": "Standard Review", "node_type": "action"},
    {"node_id": "n3", "node_text": "Manager Approval", "node_type": "action"},
    {"node_id": "n4", "node_text": "Permit Issued", "node_type": "end"}
  ],
  "transitions": [
    {"from_node_id": "n1", "to_node_id": "n2", "label": "Request Submitted → Standard Review"},
    {"from_node_id": "n2", "to_node_id": "n3", "label": "Review Complete → Manager Approval"},
    {"from_node_id": "n3", "to_node_id": "n4", "label": "Approved → Permit Issued"}
  ]
}
```

**Scenario**:
```json
{
  "name": "[E2E] Happy Flow - Submit Permit Request to Permit Issued via Standard Review",
  "source_nodes": ["Submit Permit Request", "Standard Review", "Manager Approval", "Permit Issued"],
  "source_transitions": ["Request Submitted → Standard Review", "Review Complete → Manager Approval", "Approved → Permit Issued"],
  "flow_type": "happy",
  "is_end_to_end": true
}
```

**Test Case**:
```json
{
  "title": "[E2E] Happy Flow - Submit Permit Request to Permit Issued via Standard Review",
  "steps": [
    {"step_number": 1, "action": "Submit Permit Request", "expected": "Request in Standard Review queue"},
    {"step_number": 2, "action": "Request Submitted → Standard Review", "expected": "Standard Review in progress"},
    {"step_number": 3, "action": "Standard Review", "expected": "Review complete, ready for Manager Approval"},
    {"step_number": 4, "action": "Review Complete → Manager Approval", "expected": "Manager Approval pending"},
    {"step_number": 5, "action": "Manager Approval", "expected": "Approval granted"},
    {"step_number": 6, "action": "Approved → Permit Issued", "expected": "Permit Issued status"},
    {"step_number": 7, "action": "Permit Issued", "expected": "Permit available for download"}
  ],
  "source_nodes": ["Submit Permit Request", "Standard Review", "Manager Approval", "Permit Issued"],
  "source_transitions": ["Request Submitted → Standard Review", "Review Complete → Manager Approval", "Approved → Permit Issued"]
}
```

**Improvements**:
- Uses EXACT node texts: "Submit Permit Request", "Standard Review", "Manager Approval", "Permit Issued"
- Uses EXACT transition labels: "Request Submitted → Standard Review", "Review Complete → Manager Approval", "Approved → Permit Issued"
- Each test step maps to specific node or transition from extracted flow
- No generic terms like "submission", "review process", "approval workflow"

## Testing the Improvement

### 1. Prepare a Flow Diagram Requirement

Create a Markdown file with explicit flow structure:

```markdown
# Permit Approval Process

## Standard Approval Flow

**Submit Permit Request**
- Applicant submits permit application
- System validates required fields

**Request Submitted → Standard Review**
- If all fields valid → Standard Review
- If fields missing → Return to Applicant

**Standard Review**
- Reviewer checks compliance
- Reviewer adds notes

**Review Complete → Manager Approval**
- If compliant → Manager Approval
- If non-compliant → Rejected

**Manager Approval**
- Manager reviews and decides

**Approved → Permit Issued**
- If approved → Permit Issued
- If denied → Rejected

**Permit Issued**
- Permit available for download
- Applicant notified

## Exceptional Use Flow

**Exceptional Use Request**
- Special circumstances require additional review

**Request → Exceptional Use Review**
- Requires additional documentation

**Exceptional Use Review**
- Extended review process

**Review → Board Approval**
- Monthly board meeting required

**Board Approval**
- Board votes on request

**Approved → Exceptional Use Permit Issued**
```

### 2. Upload and Generate Scenarios

1. Upload the document in Phase 1
2. Generate scenarios in Phase 2
3. Check the logs for flow extraction output

**Expected log output**:
```
Phase 1: Extracting explicit flow structure from source
Successfully extracted flow structure with 7 nodes
Extracted 7 nodes and 6 transitions
Phase 2: Generating scenarios from extracted flow paths
```

### 3. Verify Extracted Flow Structure

Check `chapter.metadata['extracted_flow']` contains:
- Exact node texts: "Submit Permit Request", "Standard Review", "Manager Approval", "Permit Issued"
- Exact transition labels: "Request Submitted → Standard Review", "Review Complete → Manager Approval", "Approved → Permit Issued"
- Node types: start, action, decision, end

### 4. Verify Scenario Output

**Expected scenarios**:
- "[E2E] Happy Flow - Submit Permit Request to Permit Issued via Standard Review"
- "[E2E] Alternate Flow - Exceptional Use Request to Exceptional Use Permit Issued"
- "Submit Permit Request - Field validation"
- "Standard Review - Compliance check"

**NOT expected** (generic scenarios):
- "[E2E] Happy Flow - Complete permit approval process"
- "[E2E] Happy Flow - Licensing system integration"
- "Permit submission workflow"

### 5. Verify Test Case Output

**Expected test case steps**:
```
1. Submit Permit Request → Expected: Request in Standard Review queue
2. Request Submitted → Standard Review → Expected: Standard Review in progress
3. Standard Review → Expected: Review complete
4. Review Complete → Manager Approval → Expected: Manager Approval pending
5. Manager Approval → Expected: Approval granted
6. Approved → Permit Issued → Expected: Permit Issued status
7. Permit Issued → Expected: Permit available for download
```

**NOT expected** (generic steps):
```
1. User submits permit application
2. System processes request
3. Approval workflow initiated
4. Permit issued to user
```

### 6. Verify Traceability Metadata

Check exported JSON/CSV:
- `source_nodes` contains EXACT node texts from diagram
- `source_transitions` contains EXACT transition labels from diagram
- No generic system names unless they appear in diagram

## Key Improvements Over Option 1.5

### 1. Explicit Flow Extraction
- Flow structure extracted BEFORE scenario generation
- Structured flow table with exact node texts and transition labels
- No reliance on AI interpretation during scenario generation

### 2. Diagram Fidelity
- Uses EXACT node texts from diagram
- Uses EXACT transition labels from diagram
- Path fidelity prioritized over creativity

### 3. Prevention of Generic Scenarios
- Cannot generate scenarios without extracted flow
- Cannot use generic terms not in extracted flow
- Cannot invent modules/entities not in extracted flow

### 4. Stronger Grounding
- source_nodes contains exact node_text values
- source_transitions contains exact transition labels
- Test steps map to specific nodes/transitions

### 5. Two-Phase Approach
- Phase 1: Extract explicit flow structure
- Phase 2: Generate from extracted flow paths
- Clear separation of extraction and generation

## Backward Compatibility

✅ **Fully backward compatible**:
- Flow extraction is automatic, no API changes
- Falls back gracefully if extraction fails
- Existing test cases continue to work
- No breaking changes to models or storage

## Limitations

This is still a prompt-based approach. Full Option 2 implementation will add:
- Visual flow editor
- Manual flow editing
- Flow validation
- Diagram image parsing
- Flow-first UI mode

## Next Steps

1. **Test with real flow diagrams**: Use requirement documents with explicit flow structure
2. **Verify flow extraction**: Check logs for extracted nodes and transitions
3. **Evaluate scenario quality**: Confirm scenarios use exact diagram terminology
4. **Verify test case fidelity**: Confirm test steps map to extracted flow
5. **Gather feedback**: Identify remaining gaps
6. **Plan Option 2**: Implement full flow extraction architecture with visual editor
