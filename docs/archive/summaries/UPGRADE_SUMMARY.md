# Senior QA Level Scenario Generation - Implementation Summary

## What Was Done

Your scenario generation system has been **completely upgraded** to produce **expert-level QA test scenarios** instead of basic requirement mapping.

---

## The Problem (Before)

- Generated 1 scenario per requirement (basic requirement restatement)
- All scenarios were "happy path" functional tests
- No edge cases, negative scenarios, or business rule complexity
- No intelligent prioritization or risk assessment
- Junior-level output that misses real bugs

## The Solution (After)

- **5 scenario types**: FUNCTIONAL, BUSINESS_RULE, NEGATIVE, EDGE_CASE, INTEGRATION
- **Intelligent categorization**: Each scenario labeled with its testing purpose
- **Expert thinking**: Prompts guide Claude to think like a senior QA architect
- **Risk-focused**: Emphasizes what CAN GO WRONG, not just requirements
- **Targeted distribution**: 30% functional / 30% business rules / 20% negative / 20% edge cases
- **Automatic prioritization**: Categories automatically assigned risk scores and priorities

---

## Files Changed

### 1. **app/core/models.py**
- Added `category` field to TestScenario class
- Allows tracking scenario type (FUNCTIONAL, BUSINESS_RULE, NEGATIVE, EDGE_CASE, INTEGRATION)

### 2. **app/generation/scenario_generator.py** (ENHANCED)
- Upgraded system prompt from basic to **senior QA expert-level**
- Enhanced user prompt with detailed generation strategies for each category
- Improved parsing to extract and infer category from AI response
- Added category-based priority assignment (NEGATIVE/BUSINESS_RULE = HIGH, others = MEDIUM)
- Updated fallback scenarios to include proper categorization
- New `_enforce_category_distribution()` method logs coverage stats

### 3. **app/generation/senior_qa_generator.py** (NEW)
- Complete Senior QA generation framework
- `SeniorQAGenerator` class with helper methods
- `build_senior_qa_system_prompt()` - Expert-level instructions
- `build_senior_qa_user_prompt()` - Detailed generation strategies
- `distribute_scenarios_by_category()` - 30/30/20/20 distribution
- `categorize_parsed_scenarios()` - Intelligent inference
- `convert_to_test_scenarios()` - Scenario object creation
- `get_category_distribution_stats()` - Coverage analysis

---

## Key Features

### 1. Scenario Categories (5 Types)

| Category | Purpose | Target % | Priority | Risk Score |
|----------|---------|----------|----------|-----------|
| **FUNCTIONAL** | Valid operations, happy path | 30% | MEDIUM | 9.0 |
| **BUSINESS_RULE** | Complex rule combinations, interdependencies | 30% | HIGH | 18.0 |
| **NEGATIVE** | Invalid states, errors, violations | 20% | HIGH | 20.0 |
| **EDGE_CASE** | Boundaries, timing, data issues | 20% | MEDIUM | 12.0 |

### 2. Senior QA Thinking

The system prompt now tells Claude:

```
You are a SENIOR QA ARCHITECT with 10+ years testing complex systems.

MISSION: Generate ADVANCED test scenarios that expose REAL RISKS, not just verify requirements.

CRITICAL THINKING:
- Go BEYOND requirement mapping - think about what can go wrong
- Identify IMPLICIT DEPENDENCIES and HIDDEN EDGE CASES
- Combine multiple business rules and conditions
- Test at SYSTEM BOUNDARIES and CONSTRAINT LIMITS
- Think about DATA INCONSISTENCIES and PARTIAL FAILURES
```

### 3. Detailed Generation Strategy

Each category has explicit instructions:

**FUNCTIONAL** (30%):
- Valid operations complete successfully
- Happy path scenarios
- Use exact terms from requirement

**BUSINESS_RULE** (30%):
- What happens when 2+ rules interact?
- Which rule takes precedence?
- Can rules conflict?
- State dependencies?

**NEGATIVE** (20%):
- Invalid data rejected
- Missing prerequisites
- Capacity limits exceeded
- Constraint violations
- Role restrictions enforced

**EDGE_CASE** (20%):
- Boundary values (min, max, 0, null)
- Date/calendar edge cases
- Concurrent operations
- Data inconsistencies
- Timing issues

### 4. Intelligent Parsing

The system:
- Extracts category from AI response if provided
- Infers category from scenario name/description if missing
- Assigns priorities and risk scores based on category
- Logs distribution for visibility

### 5. No UI Assumptions

Prompts explicitly prevent:
- Mentioning UI elements (dropdowns, buttons, forms)
- Assuming error message formats
- Inventing system components
- Making untested assumptions

---

## Example Transformation

### Before (Basic)

```
Chapter: License Request Processing

Scenarios:
1. User submits license request
2. System validates request
3. Request is approved
4. Permit is issued
```

### After (Senior QA)

```
Chapter: License Request Processing

Scenarios:
1. [FUNCTIONAL] Business owner submits valid license request with complete documentation
   Risk: 9.0 | Priority: MEDIUM

2. [BUSINESS_RULE] Early information check and building approval criteria combine
   Risk: 18.0 | Priority: HIGH
   Focus: Multiple rules apply simultaneously - which takes precedence?

3. [NEGATIVE] Request denied due to expired building permits
   Risk: 20.0 | Priority: HIGH
   Focus: Valid request fails - constraint violation handling

4. [EDGE_CASE] Year-end boundary - annual permits expire and quota resets
   Risk: 12.0 | Priority: MEDIUM
   Focus: Calendar boundary edge case interaction

5. [BUSINESS_RULE] Multiple rules apply - system determines priority
   Risk: 18.0 | Priority: HIGH
   Focus: Rule conflict resolution
```

---

## How It Works

### 1. Single API Call (Optimized)
```python
# Calls Claude ONCE with enhanced prompt
response = self.ai_connector.generate_completion(
    senior_qa_user_prompt,
    system_prompt=senior_qa_system_prompt,
    max_tokens=calculated_based_on_scenario_count
)
```

### 2. Intelligent Parsing
```python
# Extract category from response
category = item.get("category", "")

# Or infer from content
if "error" or "invalid" in name:
    category = "NEGATIVE"
elif "rule" or "combine" in name:
    category = "BUSINESS_RULE"
elif "boundary" or "edge" in name:
    category = "EDGE_CASE"
```

### 3. Risk Assignment
```python
# Automatically set priority and risk based on category
category_settings = {
    "NEGATIVE": {"priority": "HIGH", "risk_score": 20.0},
    "BUSINESS_RULE": {"priority": "HIGH", "risk_score": 18.0},
    ...
}
```

### 4. Distribution Logging
```
SCENARIO CATEGORY DISTRIBUTION (25 total):
  FUNCTIONAL        :   7 ( 28.0% actual) target: 30%
  BUSINESS_RULE     :   8 ( 32.0% actual) target: 30%
  NEGATIVE          :   5 ( 20.0% actual) target: 20%
  EDGE_CASE         :   5 ( 20.0% actual) target: 20%
```

---

## Testing

Run the demo to see it in action:

```bash
cd C:\Users\liorkat\Documents\LiorComp\AI\IDE\kiro\matrix-manual-testing_application
python test_senior_qa_demo.py
```

Output shows:
- System prompt and expert thinking framework
- Distribution calculation (30/30/20/20)
- Example scenarios with categories
- Risk scoring and priorities
- Before/after comparison

---

## Performance

✓ **Single API Call**: Same as before (no additional calls)
✓ **Same Cost**: No API cost increase
✓ **Better Quality**: Smarter scenarios with same resources
✓ **Fast Parsing**: Local processing, no delays

---

## Integration

The enhanced system integrates seamlessly into the existing flow:

1. When `generate_scenarios()` is called
2. Builds senior QA prompts (system + user)
3. Makes single API call to Claude
4. Parses response and extracts categories
5. Creates TestScenario objects with proper categorization
6. Logs distribution statistics
7. Returns scenarios with risk scores and priorities

---

## Backward Compatibility

✓ Fully compatible with existing code
✓ Category field defaults to "FUNCTIONAL"
✓ All existing TestScenario usage unchanged
✓ New capabilities are transparent

---

## Configuration

### Custom Distribution (Optional)

In `senior_qa_generator.py`, modify `distribute_scenarios_by_category()`:

```python
distribution["FUNCTIONAL"] = round(num_scenarios * 0.30)      # Change 0.30
distribution["BUSINESS_RULE"] = round(num_scenarios * 0.30)   # Change 0.30
distribution["NEGATIVE"] = round(num_scenarios * 0.20)        # Change 0.20
distribution["EDGE_CASE"] = round(num_scenarios * 0.20)       # Change 0.20
```

### Custom Risk Scores (Optional)

In `scenario_generator.py`, modify `category_settings`:

```python
category_settings = {
    "NEGATIVE": {"priority": "HIGH", "risk_score": 20.0},     # Change 20.0
    "BUSINESS_RULE": {"priority": "HIGH", "risk_score": 18.0}, # Change 18.0
    ...
}
```

---

## Summary

This upgrade transforms your scenario generation from:

❌ **Junior Level**
- 1 scenario per requirement
- Basic happy path coverage
- No risk assessment
- Misses real bugs

✅ **Senior Level**
- Multiple scenario types (5 categories)
- Expert risk-focused thinking
- Complex business logic testing
- Edge cases and boundaries
- Intelligent prioritization
- 30/30/20/20 coverage distribution

**Result**: Test scenarios that expose real risks instead of just verifying requirements work under ideal conditions.

---

## Documentation

For detailed information, see:
- `SENIOR_QA_UPGRADE.md` - Complete technical documentation
- `test_senior_qa_demo.py` - Working demo and examples
