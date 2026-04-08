# Senior QA Level Scenario Generation Upgrade

## Overview

The scenario generation system has been upgraded from **basic requirement mapping** to **expert-level QA testing** that exposes real risks and complex business logic.

**Before**: 1 scenario per requirement, basic functional coverage
**After**: Multiple scenario types, intelligent categorization, risk-focused testing

---

## What Changed

### 1. **New Scenario Categories** (5 types)

Each scenario is now labeled with its testing purpose:

| Category | Target % | Focus | Risk Level | Examples |
|----------|----------|-------|-----------|----------|
| **FUNCTIONAL** | 30% | Happy path, valid operations | MEDIUM | User submits valid form, System accepts input |
| **BUSINESS_RULE** | 30% | Complex rule combinations, interdependencies | HIGH | Multiple rules apply simultaneously, Rule conflicts |
| **NEGATIVE** | 20% | Invalid states, errors, violations | HIGH | Invalid data rejected, Capacity limits exceeded |
| **EDGE_CASE** | 20% | Boundaries, timing, data inconsistencies | MEDIUM | Year-end quota reset, Concurrent operations |

### 2. **Enhanced TestScenario Model**

Added new field to `app/core/models.py`:

```python
category: str = "FUNCTIONAL"  # FUNCTIONAL, NEGATIVE, EDGE_CASE, BUSINESS_RULE, INTEGRATION
```

This field is now populated during scenario generation and used for:
- Risk prioritization
- Coverage analysis
- Test planning and organization

### 3. **Senior QA Prompts**

#### System Prompt Transformation

**OLD** (Basic):
```
You are a senior QA architect. Generate diverse test scenarios.
Response must be JSON array with name, type, and priority.
```

**NEW** (Expert-level):
```
You are a SENIOR QA ARCHITECT with 10+ years testing complex systems.

MISSION: Generate ADVANCED test scenarios that expose REAL RISKS, not just verify requirements.

CRITICAL THINKING FRAMEWORK:
- Go BEYOND requirement mapping - think about what can go wrong
- Identify IMPLICIT DEPENDENCIES and HIDDEN EDGE CASES
- Combine multiple business rules and conditions
- Test at SYSTEM BOUNDARIES and CONSTRAINT LIMITS
- Think about DATA INCONSISTENCIES and PARTIAL FAILURES

SENIOR QA INSTINCTS:
1. Happy path is only 10% of testing - focus on WHAT CAN FAIL
2. Business rules INTERACT - test combinations, not isolation
3. Constraints CONFLICT - test enforcement at limits
4. Edge cases hide in DATA TRANSITIONS and TIMING
5. Integration points are where REAL BUGS LIVE
```

#### User Prompt Strategy

Now includes detailed generation instructions for each category:

**FUNCTIONAL SCENARIOS (30%)**:
- User performs valid operation successfully
- System accepts valid input and processes correctly
- Happy path flows to completion

**BUSINESS_RULE SCENARIOS (30%)**:
- What happens when 2+ business rules interact?
- Do multiple rules apply to same action?
- Which rule takes precedence?
- Can rules conflict?
- State dependencies?

**NEGATIVE SCENARIOS (20%)**:
- Invalid data is rejected
- Missing required prerequisites
- Capacity/quota limits exceeded
- Forbidden state transitions
- Constraint violations
- Role restrictions enforced

**EDGE_CASE SCENARIOS (20%)**:
- Boundary values (min, max, 0, null)
- Date/calendar edge cases
- Concurrent operations
- Data inconsistencies
- Timing issues
- System transitions

### 4. **Intelligent Parsing & Categorization**

Updated `_parse_and_create_scenarios()` in `scenario_generator.py`:

```python
# Extract category from AI response
raw_category = item.get("category", "").strip().upper()
if raw_category in ["FUNCTIONAL", "BUSINESS_RULE", "NEGATIVE", "EDGE_CASE", "INTEGRATION"]:
    category = raw_category
else:
    # Intelligent inference based on name/description
    if any(word in combined for word in ["invalid", "error", "reject", "fails", "violation"]):
        category = "NEGATIVE"
    elif any(word in combined for word in ["rule", "combine", "together", "multiple", "conflict"]):
        category = "BUSINESS_RULE"
    # ... etc
```

### 5. **Risk-Based Priority Assignment**

Categories are automatically assigned priorities and risk scores:

```python
category_settings = {
    "NEGATIVE": {"priority": "HIGH", "risk_score": 20.0},
    "BUSINESS_RULE": {"priority": "HIGH", "risk_score": 18.0},
    "EDGE_CASE": {"priority": "MEDIUM", "risk_score": 12.0},
    "INTEGRATION": {"priority": "MEDIUM", "risk_score": 14.0},
    "FUNCTIONAL": {"priority": "MEDIUM", "risk_score": 9.0}
}
```

### 6. **New SeniorQAGenerator Module**

Created `app/generation/senior_qa_generator.py` with:

- `SeniorQAGenerator` class for advanced scenario analysis
- `build_senior_qa_system_prompt()` - Expert-level system instructions
- `build_senior_qa_user_prompt()` - Detailed generation strategy
- `distribute_scenarios_by_category()` - 30/30/20/20 distribution
- `categorize_parsed_scenarios()` - Intelligent categorization
- `convert_to_test_scenarios()` - Scenario object creation with categories
- `get_category_distribution_stats()` - Coverage analysis

### 7. **Distribution Analysis Logging**

New `_enforce_category_distribution()` method logs scenario breakdown:

```
SCENARIO CATEGORY DISTRIBUTION (25 total):
  FUNCTIONAL        :   7 ( 28.0% actual) target: 30%
  BUSINESS_RULE     :   8 ( 32.0% actual) target: 30%
  NEGATIVE          :   5 ( 20.0% actual) target: 20%
  EDGE_CASE         :   5 ( 20.0% actual) target: 20%
```

---

## Files Modified

| File | Changes |
|------|---------|
| `app/core/models.py` | Added `category` field to TestScenario class |
| `app/generation/scenario_generator.py` | Enhanced prompts, smart parsing, category inference |
| `app/generation/senior_qa_generator.py` | NEW - Senior QA generation framework |

---

## Key Capabilities

### 1. **Risk-Focused Thinking**
- Focuses on "what can go wrong" instead of "does requirement work"
- Tests edge cases, boundaries, and constraint limits
- Identifies implicit dependencies and hidden failure modes

### 2. **Business Rule Analysis**
- Tests combinations of multiple rules
- Identifies rule conflicts and precedence
- Validates state dependencies
- Tests constraint interactions

### 3. **No UI Assumptions**
- Tests business logic, not UI implementation
- Does NOT assume UI elements (dropdowns, buttons, forms)
- Does NOT assume error message formats
- Focuses on functionality, not presentation

### 4. **Expert Categorization**
- AI provides explicit categories (FUNCTIONAL, BUSINESS_RULE, NEGATIVE, EDGE_CASE)
- System infers categories from scenario content if not provided
- Categories drive priority and risk assignment

### 5. **Coverage Distribution**
- Target 30% FUNCTIONAL: Basic operations that work correctly
- Target 30% BUSINESS_RULE: Complex logic and rule interactions
- Target 20% NEGATIVE: Error conditions and violations
- Target 20% EDGE_CASE: Boundaries and unusual combinations

---

## Usage Example

### Before (Basic Generation)

```
Chapter: License Request Processing

Generated Scenarios:
1. User submits license request
2. System validates request
3. Request is approved
4. Permit is issued
```

**Problems**:
- All scenarios are happy path
- No edge cases or negative scenarios
- No rule interaction testing
- No risk prioritization
- No categorization

### After (Senior QA Generation)

```
Chapter: License Request Processing

Generated Scenarios:
1. [FUNCTIONAL] Business owner submits valid license request with complete documentation
   Priority: MEDIUM | Risk: 9.0

2. [BUSINESS_RULE] Early information check and building approval criteria combine
   Priority: HIGH | Risk: 18.0

3. [NEGATIVE] Request denied due to expired building permits
   Priority: HIGH | Risk: 20.0

4. [EDGE_CASE] Year-end boundary - annual permits expire and quota resets
   Priority: MEDIUM | Risk: 12.0

5. [BUSINESS_RULE] Multiple rules apply simultaneously - system determines priority
   Priority: HIGH | Risk: 18.0
```

**Benefits**:
- Mix of scenario types (30% functional, 30% rules, 20% negative, 20% edge cases)
- Explicit risk scores and priorities
- Tests what can go wrong
- Tests rule interactions
- Covers boundaries and edge cases

---

## Integration Points

### In scenario_generator.py

The enhanced prompts are integrated into the main `generate_scenarios()` method:

```python
# SENIOR QA SYSTEM PROMPT: Think like an architect exposing risks
system_prompt = f"""You are a SENIOR QA ARCHITECT with 10+ years testing complex systems.

MISSION: Generate {count} ADVANCED test scenarios that expose REAL RISKS...
"""

# SENIOR QA USER PROMPT: Detailed analysis instructions
prompt = f"""CHAPTER: {chapter.name}

CONTENT:
{content_to_send}

TASK: Generate {count} ADVANCED test scenarios that go beyond basic requirement mapping.

FOR EACH CATEGORY, think like a SENIOR QA ENGINEER:
...
"""
```

### Scenario Parsing

The `_parse_and_create_scenarios()` method now:
1. Extracts category from AI response
2. Infers category from scenario content if missing
3. Assigns priority and risk scores based on category
4. Creates metadata with test focus and preconditions

### Distribution Logging

The `_enforce_category_distribution()` method:
1. Counts scenarios by category
2. Compares actual vs. target distribution
3. Logs summary for visibility
4. Does NOT force redistribution (respects AI's intelligence)

---

## Testing & Validation

Run the demo to see the system in action:

```bash
cd C:\Users\liorkat\Documents\LiorComp\AI\IDE\kiro\matrix-manual-testing_application
python test_senior_qa_demo.py
```

This demonstrates:
- Senior QA system prompt
- Distribution calculation (30/30/20/20)
- Example scenarios with categories
- Risk scoring
- Comparison of before/after

---

## Configuration

### Target Distribution (Customizable)

In `SeniorQAGenerator.distribute_scenarios_by_category()`:

```python
distribution["FUNCTIONAL"] = round(num_scenarios * 0.30)      # 30%
distribution["BUSINESS_RULE"] = round(num_scenarios * 0.30)   # 30%
distribution["NEGATIVE"] = round(num_scenarios * 0.20)        # 20%
distribution["EDGE_CASE"] = round(num_scenarios * 0.20)       # 20%
```

### Risk Score Mapping

In `_parse_and_create_scenarios()`:

```python
category_settings = {
    "NEGATIVE": {"priority": "HIGH", "risk_score": 20.0},
    "BUSINESS_RULE": {"priority": "HIGH", "risk_score": 18.0},
    "EDGE_CASE": {"priority": "MEDIUM", "risk_score": 12.0},
    "INTEGRATION": {"priority": "MEDIUM", "risk_score": 14.0},
    "FUNCTIONAL": {"priority": "MEDIUM", "risk_score": 9.0}
}
```

---

## Performance

- **Single API Call**: Still maintains the optimized single-call approach
- **No Additional Latency**: Parsing and categorization are local operations
- **Smarter, Not Slower**: Same API cost, better quality scenarios

---

## Backward Compatibility

- Existing TestScenario usage is fully compatible
- Category field defaults to "FUNCTIONAL" if not provided
- All existing code continues to work unchanged
- New capabilities are opt-in through enhanced prompts

---

## Next Steps

### Advanced Features (Optional)

1. **Custom Category Distributions**: Allow per-chapter distribution targets
2. **Risk Heatmaps**: Visualize scenario risk across system
3. **Coverage Reports**: Track which business rules are tested
4. **Category Recommendations**: Suggest missing scenario categories
5. **Rule Dependency Analysis**: Identify interdependencies automatically

### Integration with Test Execution

1. Use categories to organize test execution order
2. Run NEGATIVE and BUSINESS_RULE tests first (HIGH priority)
3. Group FUNCTIONAL tests for efficiency
4. EDGE_CASE tests as additional coverage

---

## Summary

This upgrade transforms the scenario generation system from **junior-level requirement mapping** to **senior-level risk-based testing** by:

✓ Adding intelligent scenario categorization (5 types)
✓ Using expert-level thinking prompts
✓ Testing what can go WRONG, not just what works
✓ Validating business rule combinations
✓ Testing edge cases and boundaries
✓ Proper risk-based prioritization
✓ Targeting 30/30/20/20 coverage distribution

The result: **More comprehensive, intelligent, and valuable test scenarios** that expose real risks instead of just verifying requirements work under ideal conditions.
