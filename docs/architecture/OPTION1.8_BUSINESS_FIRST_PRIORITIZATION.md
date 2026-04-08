# Option 1.8 Implementation: Business-First Scenario Prioritization

## Overview

This implementation adds explicit business-first prioritization rules to scenario generation, ensuring that generated scenarios focus on the actual business journey (actor actions, business decisions, business outcomes) rather than technical system integration concepts.

## Problem Addressed

**Before (Option 1.75)**: Generated scenarios were still centered around system relationships, interfaces, updates between systems, or generic platform wording. Examples:
- "System integration between licensing platforms"
- "Updates between permit management systems"
- "Interface synchronization workflow"
- "Generic approval process management"

**After (Option 1.8)**: Generated scenarios focus on the actual business journey using exact business terms from the source. Examples:
- "Business owner opens license request"
- "Early information check - Compliance validation"
- "Building approval - Decision outcome"
- "[E2E] Happy Flow - License request to permit issuance"
- "Exceptional use request - Special approval path"

## Files Changed

### 1. `app/generation/scenario_generator.py`
**What changed**: Added explicit business-first prioritization rules to `_build_scenario_prompt()`

**Key additions**:

**BUSINESS-FIRST PRIORITIZATION section**:
```
In flow-based requirements, prioritize scenarios around THE ACTUAL BUSINESS JOURNEY:

A. PRIMARY SCENARIOS (generate these FIRST):
   - Actor actions (e.g., "Business owner opens license request")
   - Business decisions (e.g., "Early information check")
   - Business outcomes (e.g., "Permit issuance", "Request rejection")
   - Full business process progression
   - Business state transitions

B. SECONDARY SCENARIOS (generate these ONLY if explicitly central in source):
   - Technical system integration
   - Updates between systems
   - Interface management
   - System synchronization
   - Generic platform workflows
```

**USE EXACT BUSINESS TERMS FROM SOURCE section**:
```
- If source mentions "license request" → use "license request", NOT "licensing system"
- If source mentions "early information" → use "early information", NOT "preliminary data"
- If source mentions "building approval" → use "building approval", NOT "construction validation"
- If source mentions "exceptional use" → use "exceptional use", NOT "special case handling"
- If source mentions "permit issuance" → use "permit issuance", NOT "document generation"
```

**AVOID GENERIC TECHNICAL SCENARIO NAMES section**:
```
DO NOT generate scenarios like:
- "System integration between platforms"
- "Updates between licensing systems"
- "Management of system interfaces"
- "Generic workflow synchronization"
- "Platform data exchange"

UNLESS these are explicitly the main goal of the source.
```

**PRIORITIZATION ORDER**:
```
1. FIRST: Business actor actions and business decisions from extracted flow
2. SECOND: Business outcomes and state transitions from extracted flow
3. THIRD: Full business process progressions (E2E scenarios)
4. LAST: Technical/system integration scenarios (only if explicitly central in source)
```

**GOOD vs BAD Examples**:
```
GOOD Examples using extracted business flow:
- "Open License Request - Initial submission"
- "Early Information Check - Compliance validation"
- "[E2E] Happy Flow - License request to permit issuance via standard review"
- "[E2E] Alternate Flow - Exceptional use request to special permit"
- "Building Approval - Decision outcome"

BAD Examples (too technical/generic):
- "System integration for licensing platform"
- "Updates between permit management systems"
- "Interface synchronization workflow"
- "Generic approval process"
```

## How Business-First Prioritization Works

### 1. Explicit Prioritization Rules
The prompt now includes explicit prioritization order:
1. **FIRST**: Business actor actions and business decisions
2. **SECOND**: Business outcomes and state transitions
3. **THIRD**: Full business process progressions (E2E)
4. **LAST**: Technical/system integration (only if central)

### 2. Business Term Mapping
The prompt provides explicit examples of business term usage:
- "license request" (business term) vs "licensing system" (technical term)
- "early information" (business term) vs "preliminary data" (generic term)
- "building approval" (business term) vs "construction validation" (technical term)
- "exceptional use" (business term) vs "special case handling" (generic term)
- "permit issuance" (business term) vs "document generation" (technical term)

### 3. Technical Scenario De-Prioritization
The prompt explicitly lists technical/system scenarios to AVOID:
- System integration between platforms
- Updates between licensing systems
- Management of system interfaces
- Generic workflow synchronization
- Platform data exchange

These are generated ONLY if explicitly central in the source.

### 4. Business Journey Focus
The prompt emphasizes "THE ACTUAL BUSINESS JOURNEY":
- Actor actions (who does what)
- Business decisions (what decisions are made)
- Business outcomes (what results occur)
- Business state transitions (how states change)
- Full business process progression (complete journey)

## How Technical/System-Oriented Scenarios are Pushed to Lower Priority

### 1. Explicit Secondary Classification
Technical scenarios are explicitly classified as "SECONDARY SCENARIOS":
```
B. SECONDARY SCENARIOS (generate these ONLY if explicitly central in source):
   - Technical system integration
   - Updates between systems
   - Interface management
   - System synchronization
   - Generic platform workflows
```

### 2. Conditional Generation
Technical scenarios are generated ONLY if:
- They are explicitly the main goal of the source
- They are central to the requirement
- They are not just supporting infrastructure

### 3. Prioritization Order
Technical scenarios are placed LAST in the prioritization order:
```
1. FIRST: Business actor actions and business decisions
2. SECOND: Business outcomes and state transitions
3. THIRD: Full business process progressions
4. LAST: Technical/system integration scenarios
```

### 4. Explicit Avoidance List
The prompt provides an explicit list of technical scenario patterns to avoid:
- "System integration between..."
- "Updates between..."
- "Management of system..."
- "Generic workflow..."
- "Platform data..."

## Example Output Comparison

### Before (Option 1.75 - Technical Focus)

**Extracted Flow**:
```
Nodes:
- Open License Request
- Early Information Check
- Building Approval
- Exceptional Use Request
- Permit Issuance
```

**Generated Scenarios** (WRONG - too technical):
```
1. "System integration between licensing platforms"
2. "Updates between permit management systems"
3. "Interface management for approval workflow"
4. "Generic workflow synchronization"
5. "[E2E] Happy Flow - Licensing system integration to permit generation"
```

**Problems**:
- Focus on "system integration", "updates", "interface management"
- Generic terms: "licensing platforms", "permit management systems", "workflow"
- Not using exact business terms from source

### After (Option 1.8 - Business Focus)

**Extracted Flow**:
```
Nodes:
- Open License Request
- Early Information Check
- Building Approval
- Exceptional Use Request
- Permit Issuance
```

**Generated Scenarios** (CORRECT - business focused):
```
1. "Open License Request - Initial submission"
2. "Early Information Check - Compliance validation"
3. "Building Approval - Decision outcome"
4. "Exceptional Use Request - Special approval path"
5. "[E2E] Happy Flow - License request to permit issuance via building approval"
6. "[E2E] Alternate Flow - Exceptional use request to special permit"
7. "Permit Issuance - Final approval and document generation"
```

**Improvements**:
- Focus on business actions: "Open License Request", "Early Information Check", "Building Approval"
- Uses exact business terms from source
- Prioritizes business journey over technical integration
- E2E scenarios describe business process, not system integration

## How to Verify Business-First Prioritization

### 1. Check First Generated Scenarios
The first 3-5 scenarios should focus on:
- Business actor actions (e.g., "Open License Request")
- Business decisions (e.g., "Early Information Check")
- Business outcomes (e.g., "Permit Issuance")

NOT on:
- System integration
- Updates between systems
- Interface management

### 2. Check Scenario Names for Business Terms
Scenario names should use exact business terms from source:
- "license request" (not "licensing system")
- "early information" (not "preliminary data")
- "building approval" (not "construction validation")
- "exceptional use" (not "special case handling")
- "permit issuance" (not "document generation")

### 3. Check E2E Scenario Descriptions
E2E scenarios should describe business journeys:
- "[E2E] Happy Flow - License request to permit issuance"
- "[E2E] Alternate Flow - Exceptional use request to special permit"

NOT technical integration:
- "[E2E] Happy Flow - Licensing system integration"
- "[E2E] Happy Flow - Platform data synchronization"

### 4. Check for Technical Scenarios
Technical scenarios (if any) should appear LAST:
- Should be minimal (1-2 scenarios max)
- Should only appear if explicitly central in source
- Should not dominate the scenario list

### 5. Verify Against Source Diagram
Compare generated scenarios to source diagram:
- Do scenario names match exact node texts from diagram?
- Do scenarios focus on business actions shown in diagram?
- Are technical/system concepts only present if shown in diagram?

## Testing the Improvement

### 1. Prepare a Business Flow Requirement

Create a Markdown file with business-focused flow:

```markdown
# License Request Process

## Standard License Flow

**Open License Request**
- Business owner initiates license request
- System captures initial information

**Early Information Check**
- Preliminary compliance validation
- Check against building regulations

**Building Approval**
- Review building plans
- Decision: Approve or Reject

**Permit Issuance**
- Generate permit document
- Notify business owner

## Exceptional Use Flow

**Exceptional Use Request**
- Special circumstances require additional review
- Business owner provides justification

**Exceptional Use Review**
- Extended review process
- Additional documentation required

**Special Permit Issuance**
- Issue special permit with conditions
```

### 2. Generate Scenarios

Upload the document and generate scenarios.

**Expected FIRST scenarios** (business-focused):
```
1. "Open License Request - Initial submission"
2. "Early Information Check - Compliance validation"
3. "Building Approval - Decision outcome"
4. "Exceptional Use Request - Special approval path"
5. "[E2E] Happy Flow - License request to permit issuance"
6. "[E2E] Alternate Flow - Exceptional use request to special permit"
```

**NOT expected FIRST scenarios** (technical-focused):
```
1. "System integration for licensing platform"
2. "Updates between permit management systems"
3. "Interface synchronization workflow"
4. "Generic approval process management"
```

### 3. Verify Business Term Usage

Check that scenarios use exact business terms:
- ✅ "Open License Request" (exact from source)
- ✅ "Early Information Check" (exact from source)
- ✅ "Building Approval" (exact from source)
- ✅ "Exceptional Use Request" (exact from source)
- ✅ "Permit Issuance" (exact from source)

NOT:
- ❌ "Licensing system initialization"
- ❌ "Preliminary data validation"
- ❌ "Construction approval workflow"
- ❌ "Special case handling"
- ❌ "Document generation process"

### 4. Verify Prioritization Order

Check that scenarios are ordered by business priority:
1. Business actor actions (Open License Request, Exceptional Use Request)
2. Business decisions (Early Information Check, Building Approval)
3. Business outcomes (Permit Issuance, Special Permit Issuance)
4. E2E business journeys
5. Technical scenarios (if any, should be last and minimal)

### 5. Compare to Source Diagram

Verify that:
- Scenario names match exact node texts from diagram
- Scenarios focus on business actions shown in diagram
- No invented technical/system concepts
- Business journey is clearly represented

## Key Improvements Over Option 1.75

### 1. Explicit Business-First Prioritization
- Clear prioritization order: business actions → business decisions → business outcomes → E2E → technical
- Explicit rules for what to prioritize and what to de-prioritize

### 2. Business Term Mapping
- Explicit examples of business terms vs technical terms
- Clear guidance on using exact business terminology

### 3. Technical Scenario De-Prioritization
- Explicit list of technical scenarios to avoid
- Conditional generation: only if explicitly central in source

### 4. Business Journey Focus
- Emphasis on "THE ACTUAL BUSINESS JOURNEY"
- Focus on actor actions, decisions, outcomes, state transitions

### 5. Good vs Bad Examples
- Concrete examples of good business-focused scenarios
- Concrete examples of bad technical-focused scenarios

## Backward Compatibility

✅ **Fully backward compatible**:
- Only prompt changes, no API changes
- No model changes
- No storage changes
- Existing test cases continue to work

## Next Steps

1. **Test with business flow diagrams**: Use requirements with clear business processes
2. **Verify business-first prioritization**: Check that first scenarios focus on business actions
3. **Verify business term usage**: Confirm exact business terms from source are used
4. **Verify technical de-prioritization**: Confirm technical scenarios are minimal/absent
5. **Gather feedback**: Identify remaining gaps
6. **Plan Option 2**: Implement full flow extraction with visual editor
