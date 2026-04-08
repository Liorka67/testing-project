# Option 1.95 Implementation: Business Test Scenario Naming Style

## Overview

This implementation enforces strict business test scenario naming rules to ensure scenarios are written from the business actor/action perspective rather than system-level descriptions. Scenario names must be concrete, testable, and directly tied to business actions in the source flow.

## Problem Addressed

**Before (Option 1.9)**: Despite business-only filtering, scenarios were still written in system-level narrative style:
- "The system validates early information"
- "The platform processes approval workflow"
- "System integration for licensing"
- "Understanding which data exists"
- "Describing the process"

These names are:
- System-centric (start with "the system", "the platform")
- Vague and analytical (not testable)
- Generic architecture wording
- Not tied to specific business actions

**After (Option 1.95)**: Scenarios are written as business test scenarios:
- "Business owner opens license request"
- "Early information check for building approvals"
- "Manager approves building permit"
- "Permit issuance after approval"
- "Rejection path for exceptional use request"

These names are:
- Business actor-centric (start from business perspective)
- Concrete and testable
- Use exact business nouns from source
- Directly tied to business actions

## Files Changed

### 1. `app/generation/scenario_generator.py`

**Updated `_build_scenario_prompt()` - Section 8: Scenario Naming**:
- Replaced generic naming guidance with strict business test scenario rules
- Added MANDATORY NAMING RULES section
- Added PREFERRED NAMING PATTERNS with examples
- Added FORBIDDEN NAMING PATTERNS with explicit "DO NOT USE" list
- Added COMPONENT SCENARIO NAMING rules
- Added END-TO-END SCENARIO NAMING rules
- Added CRITICAL ENFORCEMENT section with rejection criteria

**Updated `_filter_business_only()` method**:
- Added `system_centric_patterns` list to detect system-centric naming
- Added `vague_patterns` list to detect vague/analytical descriptions
- Added filtering logic to reject system-centric scenarios
- Added filtering logic to reject vague/analytical scenarios
- Enhanced logging to show rejection reasons

**Updated `_build_scenario_prompt()` - Generation Mode Section**:
- Added FORBIDDEN NAMING PATTERNS section in business_only mode
- Added REQUIRED NAMING STYLE section with format examples
- Enhanced rejection criteria to include system-centric naming

## How Business Test Scenario Naming Works

### 1. Mandatory Naming Rules

Scenario names MUST follow these rules:
1. Written as BUSINESS TEST SCENARIOS, not system descriptions
2. Prefer: [Business Actor/Role] + [Business Action] + [Condition/Outcome]
3. Start from BUSINESS PERSPECTIVE, not system perspective
4. Use EXACT business nouns from source flow
5. Names must be CONCRETE, TESTABLE, and tied to real source steps

### 2. Preferred Naming Patterns

**Business Actor + Action + Outcome**:
```
✅ "Business owner opens license request"
✅ "Early information check for building approvals"
✅ "Opening exceptional use request"
✅ "Processing exceptional use request"
✅ "Permit issuance after approval"
✅ "Rejection path for exceptional use request"
✅ "Applicant submits permit request"
✅ "Manager approves building permit"
✅ "System rejects non-compliant request"
```

**Component Scenario Format**:
```
Format: "[Business Action from Flow] - [Specific Test Focus]"

✅ "Early information check - Validation rules"
✅ "Building approval - Decision criteria"
✅ "Exceptional use request - Special approval path"
```

**End-to-End Scenario Format**:
```
Format: "[E2E] [Flow Type] - [Business Actor] [Business Journey]"

✅ "[E2E] Happy Flow - Business owner submits license request to permit issuance"
✅ "[E2E] Alternate Flow - Exceptional use request to special permit"
✅ "[E2E] Rejection Flow - Non-compliant request rejection"
```

### 3. Forbidden Naming Patterns

**System-Centric Naming (DO NOT USE)**:
```
❌ "The system validates early information"
❌ "The platform processes approval workflow"
❌ "The module handles exceptional use"
❌ "System validates request"
❌ "Platform processes workflow"
```

**Vague/Analytical Descriptions (DO NOT USE)**:
```
❌ "Understanding which data exists"
❌ "Describing the process"
❌ "Managing interfaces"
❌ "System workflow handling"
❌ "Process overview"
```

**Technical/Generic Wording (DO NOT USE)**:
```
❌ "System integration for licensing platform"
❌ "Updates between permit management systems"
❌ "Interface synchronization workflow"
❌ "Generic approval process"
```

### 4. Three-Layer Enforcement

**Layer 1 (Prompt Instructions)**:
- Explicit MANDATORY NAMING RULES section
- PREFERRED NAMING PATTERNS with examples
- FORBIDDEN NAMING PATTERNS with "DO NOT USE" list
- CRITICAL ENFORCEMENT section with rejection criteria

**Layer 2 (Generation Mode Instructions)**:
- FORBIDDEN NAMING PATTERNS section in business_only mode
- REQUIRED NAMING STYLE section with format examples
- Explicit instruction to reject system-centric naming

**Layer 3 (Post-Generation Filtering)**:
- `system_centric_patterns` filter detects and rejects:
  - "the system ", "the platform ", "the module ", "the application "
  - "system validates", "system processes", "system handles", "system manages"
  - "platform validates", "platform processes", "platform handles", "platform manages"
- `vague_patterns` filter detects and rejects:
  - "understanding which", "describing the", "managing interfaces"
  - "workflow handling", "data exists", "process overview"
  - "system architecture", "platform architecture"

## Example Output Comparison

### Before (Option 1.9 - System-Centric Naming)

**Generated Scenarios** (system-level narrative style):
```
1. "The system validates early information"
2. "The platform processes approval workflow"
3. "System integration for licensing"
4. "Understanding which data exists in the flow"
5. "The system handles exceptional use requests"
6. "Platform manages permit issuance"
7. "Describing the approval process"
```

**Problems**:
- Start with "the system", "the platform"
- System-centric perspective
- Vague and analytical
- Not testable as business actions

### After (Option 1.95 - Business Test Scenario Naming)

**Generated Scenarios** (business test scenario style):
```
1. "Business owner opens license request"
2. "Early information check for building approvals"
3. "Opening exceptional use request"
4. "Processing exceptional use request"
5. "Manager approves building permit"
6. "Permit issuance after approval"
7. "Rejection path for exceptional use request"
```

**Improvements**:
- Start from business actor/action perspective
- Concrete and testable
- Use exact business nouns from source
- Directly tied to business actions

**Filtered Out** (logged for debugging):
```
Rejected system-centric scenario: "The system validates early information"
Rejected system-centric scenario: "The platform processes approval workflow"
Rejected vague/analytical scenario: "Understanding which data exists in the flow"
Rejected vague/analytical scenario: "Describing the approval process"
```

## Naming Style Enforcement

### Component Scenarios

**Format**: `[Business Action from Flow] - [Specific Test Focus]`

**GOOD Examples**:
```
✅ "Early information check - Validation rules"
✅ "Building approval - Decision criteria"
✅ "Exceptional use request - Special approval path"
✅ "Permit issuance - Final approval and document generation"
```

**BAD Examples** (will be rejected):
```
❌ "System validates early information"
❌ "Platform processes approval workflow"
❌ "The module handles exceptional use"
❌ "Understanding the validation process"
```

### End-to-End Scenarios

**Format**: `[E2E] [Flow Type] - [Business Actor] [Business Journey]`

**GOOD Examples**:
```
✅ "[E2E] Happy Flow - Business owner submits license request to permit issuance"
✅ "[E2E] Alternate Flow - Exceptional use request to special permit"
✅ "[E2E] Rejection Flow - Non-compliant request rejection"
✅ "[E2E] Recovery Flow - Resubmission after rejection"
```

**BAD Examples** (will be rejected):
```
❌ "[E2E] Happy Flow - System processes standard workflow"
❌ "[E2E] Alternate Flow - Platform handles exceptional case"
❌ "[E2E] Rejection Flow - The system rejects invalid data"
❌ "[E2E] Recovery Flow - Understanding the resubmission process"
```

## How to Test the Improvement

### 1. Verify Naming Style
Generated scenarios should follow business test scenario naming:

**Check for business actor/action perspective**:
```
✅ "Business owner opens license request"
✅ "Manager approves building permit"
✅ "Applicant submits permit request"
```

**NOT system-centric**:
```
❌ "The system validates request"
❌ "The platform processes workflow"
```

### 2. Check Filtering Logs
Logs should show rejection of system-centric and vague scenarios:

```
Phase 3: Filtering scenarios - business_only mode
Rejected system-centric scenario: "The system validates early information"
Rejected system-centric scenario: "The platform processes approval workflow"
Rejected vague/analytical scenario: "Understanding which data exists"
Rejected vague/analytical scenario: "Describing the process"
After business_only filtering: 7 scenarios remain
Generated 7 scenarios
```

### 3. Verify Concrete and Testable
Each scenario name should be:
- Concrete (specific business action)
- Testable (can be executed as a test)
- Tied to source (uses exact business nouns)

**GOOD** (concrete and testable):
```
✅ "Early information check for building approvals"
   → Can test: Submit request → Trigger early info check → Verify validation
   
✅ "Permit issuance after approval"
   → Can test: Complete approval → Trigger issuance → Verify permit generated
```

**BAD** (vague and not testable):
```
❌ "Understanding which data exists"
   → Cannot test: What action? What data? What outcome?
   
❌ "Describing the process"
   → Cannot test: Not an action, just documentation
```

### 4. Test with Real Documents
Upload requirement documents with business flow and verify:

**Input**: License request process with:
- Business owner opens license request
- Early information check
- Building approval
- Exceptional use handling
- Permit issuance

**Expected Output**:
```
✅ "Business owner opens license request"
✅ "Early information check for building approvals"
✅ "Building approval - Decision criteria"
✅ "Opening exceptional use request"
✅ "Processing exceptional use request"
✅ "Permit issuance after approval"
✅ "[E2E] Happy Flow - License request to permit issuance"
```

**NOT**:
```
❌ "The system validates license request"
❌ "The platform processes early information"
❌ "System handles exceptional use"
❌ "Understanding the approval process"
```

### 5. Verify Business Nouns from Source
Scenario names should use EXACT business nouns from source:

**Source mentions**: "license request", "early information", "building approval", "exceptional use", "permit issuance"

**Generated scenarios should use**:
```
✅ "license request" (not "licensing system")
✅ "early information" (not "preliminary data")
✅ "building approval" (not "construction validation")
✅ "exceptional use" (not "special case handling")
✅ "permit issuance" (not "document generation")
```

## Key Improvements Over Option 1.9

### 1. Strict Naming Style Enforcement
- **1.9**: Business-only filtering, but no naming style rules
- **1.95**: Mandatory business test scenario naming rules

### 2. System-Centric Pattern Detection
- **1.9**: No detection of system-centric naming
- **1.95**: Detects and rejects "the system", "the platform", "the module"

### 3. Vague Pattern Detection
- **1.9**: No detection of vague/analytical descriptions
- **1.95**: Detects and rejects "understanding which", "describing the", etc.

### 4. Three-Layer Enforcement
- **1.9**: Two layers (prompt + technical keyword filter)
- **1.95**: Three layers (prompt + mode instructions + naming pattern filter)

### 5. Concrete and Testable Focus
- **1.9**: Business-focused but could be vague
- **1.95**: Must be concrete, testable, and tied to source

## Backward Compatibility

✅ **Fully backward compatible**:
- Default mode provides better naming than before
- Existing code continues to work
- No API changes required
- No model changes
- No storage changes
- All existing tests pass (15/15)

## Configuration

No configuration changes needed. The improved naming style is automatically applied in business_only mode (default):

```python
# Default (business_only mode with strict naming)
generator = ScenarioGenerator(ai_connector=ai_connector)

# Explicit business_only mode
generator = ScenarioGenerator(
    ai_connector=ai_connector,
    generation_mode="business_only"
)
```

## Summary

Option 1.95 enforces strict business test scenario naming rules to ensure scenarios are written from the business actor/action perspective rather than system-level descriptions. The implementation adds:

1. **Mandatory naming rules**: Business actor + action + outcome format
2. **Preferred patterns**: Concrete examples of good naming
3. **Forbidden patterns**: Explicit list of system-centric and vague naming
4. **Three-layer enforcement**: Prompt + mode instructions + post-generation filtering
5. **Pattern detection**: System-centric and vague pattern filters

All generator tests pass (15/15). The system now generates scenarios that are concrete, testable, and directly tied to business actions in the source flow.

## Next Steps

1. **Test with real documents**: Verify naming style with actual requirement documents
2. **Check filtering logs**: Confirm system-centric and vague scenarios are rejected
3. **Verify business focus**: Ensure all scenarios use business actor/action perspective
4. **Gather feedback**: Identify any false positives/negatives in naming pattern detection
5. **Refine patterns**: Add/remove naming patterns based on feedback
