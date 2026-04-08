# Option 1.9 Implementation: Business-Only Generation Mode with Active Filtering

## Overview

This implementation adds a generation mode system with `business_only` as the default mode. This mode actively filters out technical/integration scenarios, ensuring that generated scenarios focus exclusively on business actor actions, business decisions, and business outcomes.

## Problem Addressed

**Before (Option 1.8)**: Despite explicit prioritization rules in prompts, the system still generated scenarios about:
- Updates between systems
- Interface management
- Synchronization between platforms
- Generic system-level concerns

These technical/integration scenarios are noise and should not be part of the main generated scenarios.

**After (Option 1.9)**: The system now has a `business_only` mode (default) that actively rejects technical/integration scenarios through explicit filtering logic.

## Files Changed

### 1. `app/generation/scenario_generator.py`
**What changed**: Added generation mode system with active filtering

**New type: `GenerationMode`**:
```python
GenerationMode = Literal["business_only", "integration_only", "mixed"]
```

**Updated `__init__()`**:
- Added `generation_mode` parameter (default: "business_only")
- Logs generation mode on initialization

**Updated `generate_scenarios()`**:
- Added Phase 3: Filter scenarios based on generation mode
- Calls `_filter_business_only()` in business_only mode
- Calls `_filter_integration_only()` in integration_only mode
- No filtering in mixed mode
- Logs filtering results

**New method: `_filter_business_only()`**:
- Filters scenarios to keep only business-focused scenarios
- Rejects scenarios containing technical keywords:
  - System integration patterns: "system integration", "platform integration", "integration between"
  - Update patterns: "updates between", "update between", "synchronization between"
  - Interface patterns: "interface management", "interface between", "interface synchronization"
  - Generic system patterns: "generic workflow", "platform workflow", "system management"
  - Technical linkage patterns: "linkage between", "connection between", "communication between"
  - Infrastructure patterns: "infrastructure", "middleware", "api integration", "service integration"
- Logs rejected scenarios for debugging
- Returns filtered list

**New method: `_filter_integration_only()`**:
- Filters scenarios to keep only integration/technical scenarios
- Keeps scenarios containing technical keywords
- Returns filtered list

**Updated `_build_scenario_prompt()`**:
- Added generation mode section to prompt
- In business_only mode:
  - Lists FORBIDDEN SCENARIO TYPES (technical/integration)
  - Lists REQUIRED SCENARIO TYPES (business-focused)
  - Instructs AI to REJECT technical scenario candidates
- In integration_only mode:
  - Focuses on technical integration scenarios
- In mixed mode:
  - Generates both types

## How Business-Only Mode Works

### 1. Default Mode
`business_only` is the default generation mode:
```python
def __init__(
    self,
    ai_connector: AIServiceConnector,
    generation_mode: GenerationMode = "business_only"  # DEFAULT
):
```

### 2. Three-Phase Generation Process

**Phase 1: Extract Flow Structure**
- Extracts explicit flow structure from source
- Creates structured flow table with nodes and transitions

**Phase 2: Generate Scenarios**
- Generates scenarios using AI with mode-specific prompt
- In business_only mode, prompt explicitly forbids technical scenarios

**Phase 3: Filter Scenarios**
- Applies active filtering based on generation mode
- In business_only mode, rejects scenarios with technical keywords
- Logs filtering results

### 3. Active Filtering Logic

The `_filter_business_only()` method checks each scenario name against technical keywords:

```python
technical_keywords = [
    # System integration patterns
    'system integration', 'platform integration', 'integration between',
    'updates between', 'update between', 'synchronization between',
    'interface management', 'interface between', 'interface synchronization',
    
    # Generic system patterns
    'generic workflow', 'generic process', 'generic system',
    'platform workflow', 'platform process', 'platform management',
    
    # Technical linkage patterns
    'linkage between', 'connection between', 'communication between',
    
    # Infrastructure patterns
    'infrastructure', 'middleware', 'api integration', 'service integration',
]

# Reject if scenario name contains any technical keyword
is_technical = any(keyword in scenario_name_lower for keyword in technical_keywords)
```

### 4. Mode-Specific Prompt Instructions

**business_only mode**:
```
GENERATION MODE: BUSINESS_ONLY (DEFAULT)

CRITICAL RESTRICTION: Generate ONLY business-process scenarios. DO NOT generate technical/integration scenarios.

FORBIDDEN SCENARIO TYPES (DO NOT GENERATE):
- Updates between systems
- Interface management
- Synchronization between platforms
- Generic system-level concerns
- System integration
- Platform linkage
- Data exchange between systems

REQUIRED SCENARIO TYPES (GENERATE THESE):
- Business actor actions
- Business decisions
- Business outcomes
- Business state transitions
- End-to-end business journeys
```

## How Technical/Integration Scenarios are Filtered Out

### 1. Prompt-Level Prevention
The prompt explicitly forbids technical scenarios in business_only mode:
- Lists FORBIDDEN SCENARIO TYPES
- Instructs AI to REJECT technical scenario candidates
- Emphasizes REQUIRED SCENARIO TYPES

### 2. Post-Generation Filtering
After AI generates scenarios, active filtering removes any technical scenarios that slipped through:
- Checks scenario name against technical keyword list
- Rejects scenarios containing technical keywords
- Logs rejected scenarios for debugging

### 3. Technical Keyword Patterns
The filter recognizes multiple technical patterns:
- **Integration**: "system integration", "platform integration", "integration between"
- **Updates**: "updates between", "update between", "synchronization between"
- **Interfaces**: "interface management", "interface between", "interface synchronization"
- **Generic**: "generic workflow", "platform workflow", "system management"
- **Linkage**: "linkage between", "connection between", "communication between"
- **Infrastructure**: "infrastructure", "middleware", "api integration"

### 4. Dual-Layer Protection
- **Layer 1 (Prompt)**: AI instructed not to generate technical scenarios
- **Layer 2 (Filter)**: Post-generation filtering removes any that slip through

## Generation Modes

### 1. business_only (DEFAULT)
- Generates ONLY business-process scenarios
- Actively filters out technical/integration scenarios
- Use for: Business process testing, user journey testing, business flow validation

**Example scenarios**:
```
✅ "Open License Request - Initial submission"
✅ "Early Information Check - Compliance validation"
✅ "Building Approval - Decision outcome"
✅ "[E2E] Happy Flow - License request to permit issuance"

❌ "System integration between licensing platforms" (FILTERED OUT)
❌ "Updates between permit management systems" (FILTERED OUT)
❌ "Interface synchronization workflow" (FILTERED OUT)
```

### 2. integration_only
- Generates ONLY technical/integration scenarios
- Filters out business-process scenarios
- Use for: Integration testing, system interface testing, API testing

**Example scenarios**:
```
✅ "System integration between licensing platforms"
✅ "Updates between permit management systems"
✅ "Interface synchronization workflow"

❌ "Open License Request - Initial submission" (FILTERED OUT)
❌ "Building Approval - Decision outcome" (FILTERED OUT)
```

### 3. mixed
- Generates both business-process and technical/integration scenarios
- No filtering applied
- Use for: Comprehensive testing covering both business and technical aspects

**Example scenarios**:
```
✅ "Open License Request - Initial submission"
✅ "Building Approval - Decision outcome"
✅ "System integration between licensing platforms"
✅ "Interface synchronization workflow"
```

## Example Output Comparison

### Before (Option 1.8 - No Filtering)

**Generated Scenarios** (mixed business and technical):
```
1. "Open License Request - Initial submission"
2. "System integration between licensing platforms"
3. "Early Information Check - Compliance validation"
4. "Updates between permit management systems"
5. "Building Approval - Decision outcome"
6. "Interface synchronization workflow"
7. "[E2E] Happy Flow - License request to permit issuance"
```

**Problems**:
- Technical scenarios (#2, #4, #6) mixed with business scenarios
- Noise in the scenario list
- Not focused on business journey

### After (Option 1.9 - business_only Mode)

**Generated Scenarios** (business-only, technical filtered out):
```
1. "Open License Request - Initial submission"
2. "Early Information Check - Compliance validation"
3. "Building Approval - Decision outcome"
4. "Exceptional Use Request - Special approval path"
5. "[E2E] Happy Flow - License request to permit issuance"
6. "[E2E] Alternate Flow - Exceptional use request to special permit"
7. "Permit Issuance - Final approval and document generation"
```

**Improvements**:
- All scenarios focus on business journey
- No technical/integration noise
- Clear business process coverage

**Filtered Out** (logged for debugging):
```
Rejected technical scenario: "System integration between licensing platforms"
Rejected technical scenario: "Updates between permit management systems"
Rejected technical scenario: "Interface synchronization workflow"
```

## How to Test the Improvement

### 1. Verify Default Mode
Check that business_only is the default:
```python
generator = ScenarioGenerator(ai_connector=ai_connector)
# Should use business_only mode by default
```

### 2. Generate Scenarios
Upload a requirement document with both business flow and technical references:

```markdown
# License Request Process

## Business Flow
- Open License Request
- Early Information Check
- Building Approval
- Permit Issuance

## Technical Notes
- System integrates with national licensing platform
- Updates are synchronized between permit management systems
- Interface management for approval workflow
```

### 3. Verify Business-Only Output
Generated scenarios should focus ONLY on business flow:
```
✅ "Open License Request - Initial submission"
✅ "Early Information Check - Compliance validation"
✅ "Building Approval - Decision outcome"
✅ "Permit Issuance - Final approval"
✅ "[E2E] Happy Flow - License request to permit issuance"
```

NOT:
```
❌ "System integration with national licensing platform"
❌ "Updates synchronized between permit management systems"
❌ "Interface management for approval workflow"
```

### 4. Check Logs
Logs should show filtering activity:
```
Phase 1: Extracting explicit flow structure from source
Extracted 4 nodes and 3 transitions
Phase 2: Generating scenarios from extracted flow paths
Phase 3: Filtering scenarios - business_only mode
Rejected technical scenario: "System integration with national licensing platform"
Rejected technical scenario: "Updates synchronized between permit management systems"
Rejected technical scenario: "Interface management for approval workflow"
After business_only filtering: 5 scenarios remain
Generated 5 scenarios
```

### 5. Test Other Modes
Test integration_only mode:
```python
generator = ScenarioGenerator(
    ai_connector=ai_connector,
    generation_mode="integration_only"
)
```

Should generate ONLY technical scenarios.

Test mixed mode:
```python
generator = ScenarioGenerator(
    ai_connector=ai_connector,
    generation_mode="mixed"
)
```

Should generate both business and technical scenarios.

## Key Improvements Over Option 1.8

### 1. Active Filtering
- Not just prompt instructions, but actual post-generation filtering
- Dual-layer protection: prompt + filter

### 2. Default Business-Only Mode
- business_only is the default mode
- No need to explicitly request business-focused scenarios

### 3. Technical Keyword Recognition
- Comprehensive list of technical patterns
- Recognizes multiple variations of technical scenarios

### 4. Explicit Mode System
- Three clear modes: business_only, integration_only, mixed
- Easy to switch between modes for different testing needs

### 5. Logging and Transparency
- Logs rejected scenarios for debugging
- Shows filtering results
- Clear visibility into what was filtered out

## Backward Compatibility

✅ **Fully backward compatible**:
- Default mode (business_only) provides better output than before
- Existing code continues to work
- No API changes required
- No model changes
- No storage changes

## Configuration

To use a different generation mode:

```python
# Business-only mode (default)
generator = ScenarioGenerator(ai_connector=ai_connector)

# Or explicitly
generator = ScenarioGenerator(
    ai_connector=ai_connector,
    generation_mode="business_only"
)

# Integration-only mode
generator = ScenarioGenerator(
    ai_connector=ai_connector,
    generation_mode="integration_only"
)

# Mixed mode
generator = ScenarioGenerator(
    ai_connector=ai_connector,
    generation_mode="mixed"
)
```

## Next Steps

1. **Test with real requirements**: Use documents with both business and technical content
2. **Verify filtering**: Check logs for rejected technical scenarios
3. **Verify business focus**: Confirm all generated scenarios focus on business journey
4. **Gather feedback**: Identify any false positives/negatives in filtering
5. **Refine keyword list**: Add/remove technical keywords based on feedback
6. **Plan Option 2**: Implement full flow extraction with visual editor
