# Test Case Step Count Quality Improvements

## Overview
Implemented comprehensive improvements to address the uniformity issue in test case generation where almost all generated test cases had exactly 3 steps. The new system produces realistic variation in test case length based on scenario complexity and implements anti-uniformity validation.

## Problem Statement
- **Issue**: Generated test cases consistently had exactly 3 steps regardless of scenario complexity
- **Impact**: Unrealistic test cases that don't reflect actual business process complexity
- **Root Cause**: No step count guidance in AI prompts and no complexity analysis

## Solution Architecture

### 1. Scenario Complexity Analysis
**Method**: `_determine_target_step_count()`

**Complexity Factors**:
- **Scenario Name Length**: 1-3 words = simple, 4-6 words = medium, 7+ words = complex
- **E2E Indicators**: `[E2E]` prefix or "end-to-end" keywords add complexity
- **Source Nodes**: More nodes = higher complexity (if available)
- **Source Transitions**: More transitions = higher complexity (if available)
- **Business Process Keywords**: "approval", "review", "validation", "workflow", etc.

**Step Count Ranges**:
- **Simple scenarios**: 3-5 steps
- **Medium scenarios**: 5-10 steps  
- **Complex scenarios**: 8-20 steps

### 2. AI Prompt Enhancement
**Method**: `_build_test_case_prompt_with_step_count()`

**Enhancements**:
- Added explicit step count requirements to AI prompt
- Included complexity-based guidance
- Added instructions to avoid padding or compression
- Maintained business scenario focus

**Template Updates**:
- Added step count guidance section
- Emphasized natural complexity reflection
- Maintained source grounding requirements

### 3. Anti-Uniformity Validation
**Method**: `_validate_batch_step_count()`

**Rules**:
- **Maximum 2 test cases** with same step count per batch (for batches > 3)
- **Maximum 33%** of batch with same step count (for larger batches)
- **Retry mechanism** with up to 2 retries for uniformity violations

### 4. Enhanced Quality Validation
**Method**: `_validate_test_case_quality_with_step_count()`

**Validations**:
- **Minimum 3 steps** (absolute requirement)
- **Maximum 20 steps** (absolute limit)
- **Target tolerance**: ±33% or ±2 steps (whichever is larger)
- **Existing quality checks**: Anti-tautology, business progression, etc.

### 5. Batch-Level Processing
**Method**: Enhanced `generate_batch()`

**Features**:
- **Step count tracking** across batch generation
- **Retry logic** for anti-uniformity violations
- **Batch balancing** to ensure variety
- **Distribution logging** for monitoring

## Implementation Details

### Files Modified

#### 1. `app/generation/test_case_generator.py`
**New Methods Added**:
- `_determine_target_step_count()` - Complexity analysis and target determination
- `_generate_test_case_with_step_count()` - Generation with step count guidance
- `_build_test_case_prompt_with_step_count()` - Enhanced prompt building
- `_validate_test_case_quality_with_step_count()` - Enhanced quality validation
- `_validate_batch_step_count()` - Anti-uniformity validation
- `_log_batch_step_distribution()` - Batch distribution logging

**Modified Methods**:
- `generate_batch()` - Added step count variation and anti-uniformity logic

#### 2. `app/generation/template_manager.py`
**Template Updates**:
- Added step count guidance section
- Enhanced step granularity instructions
- Maintained source grounding requirements

#### 3. `tests/unit/test_generators.py`
**New Tests Added**:
- `test_determine_target_step_count_simple_scenario()`
- `test_determine_target_step_count_complex_scenario()`
- `test_determine_target_step_count_with_source_nodes()`
- `test_validate_batch_step_count_anti_uniformity()`
- `test_validate_test_case_quality_with_step_count()`
- `test_generate_batch_with_step_count_variation()`
- `test_log_batch_step_distribution()`

## How Step Count is Determined

### 1. Complexity Scoring
```python
complexity_score = 0

# Scenario name analysis
words = len(scenario.name.split())
if words <= 3: complexity_score += 1      # Simple
elif words <= 6: complexity_score += 2    # Medium  
else: complexity_score += 3               # Complex

# E2E detection
if '[E2E]' in scenario.name or 'end-to-end' in scenario.name:
    complexity_score += 3

# Source nodes/transitions (if available)
complexity_score += min(len(source_nodes) // 2, 3)
complexity_score += min(len(source_transitions) // 2, 2)

# Business process indicators
business_keywords = ['approval', 'review', 'validation', ...]
complexity_score += min(matching_keywords, 2)
```

### 2. Range Mapping
```python
if complexity_score <= 3:
    range = (3, 5)      # Simple
elif complexity_score <= 6:
    range = (5, 10)     # Medium
else:
    range = (8, 20)     # Complex
```

### 3. Batch Balancing
```python
# Sort candidates by frequency (prefer less frequent counts)
candidates.sort(key=lambda x: (frequency[x], random.random()))
target = candidates[0]  # Pick least frequent
```

## Anti-Uniformity Validation

### Rules Applied
1. **No more than 2 test cases** with identical step count (for batches > 3)
2. **No more than 33%** with same step count (for larger batches)
3. **Retry mechanism** with up to 2 attempts per scenario
4. **Graceful degradation** - log warnings but don't block generation

### Validation Logic
```python
current_frequency = step_count_tracker.get(step_count, 0)

# Rule 1: Maximum 2 identical counts
if total_scenarios > 3 and current_frequency >= 2:
    return False, "Anti-uniformity violation"

# Rule 2: Maximum 33% identical for large batches  
if total_scenarios > 5:
    max_same = max(2, total_scenarios // 3)
    if current_frequency >= max_same:
        return False, "Batch uniformity violation"
```

## Batch-Level Step Variation

### Distribution Tracking
- **Step count frequency** tracked during generation
- **Real-time validation** prevents excessive uniformity
- **Distribution logging** provides visibility

### Balancing Strategy
1. **Analyze existing counts** in current batch
2. **Prefer less frequent** step counts for new test cases
3. **Deterministic randomness** using scenario name hash
4. **Retry logic** for uniformity violations

## Testing Strategy

### Unit Tests Coverage
- **Complexity analysis** for different scenario types
- **Step count determination** with various inputs
- **Anti-uniformity validation** with edge cases
- **Batch generation** with variation requirements
- **Quality validation** with step count bounds

### Test Scenarios
- Simple scenarios (3-5 steps expected)
- Complex E2E scenarios (8-20 steps expected)
- Scenarios with source nodes/transitions
- Batch uniformity prevention
- Quality validation edge cases

## Usage Instructions

### For Developers
1. **No code changes required** - improvements are automatic
2. **Monitor logs** for step count distribution information
3. **Check test results** for natural variation in step counts

### For Testing
1. **Generate test cases** using existing UI/API
2. **Verify step count variation** across generated batch
3. **Confirm business complexity** is reflected in step counts

### Example Usage
```python
# Existing code works unchanged
test_cases, errors = generator.generate_batch(chapter, scenarios)

# New behavior:
# - Scenarios analyzed for complexity
# - Step counts vary based on complexity
# - Anti-uniformity validation applied
# - Distribution logged automatically
```

## Expected Results

### Before Implementation
- **Uniform step counts**: Almost all test cases had exactly 3 steps
- **Unrealistic complexity**: Simple and complex scenarios identical
- **Poor user experience**: Generated tests didn't reflect real business processes

### After Implementation
- **Natural variation**: Step counts range from 3-20 based on complexity
- **Realistic complexity**: Simple scenarios get fewer steps, complex scenarios get more
- **Anti-uniformity**: No more than 2 test cases with identical step count
- **Quality maintained**: All existing quality validations preserved

### Sample Distribution
For a batch of 5 scenarios:
- Simple login: 3 steps
- User registration: 5 steps  
- E2E approval workflow: 12 steps
- Password reset: 4 steps
- Multi-factor setup: 7 steps

**Result**: Natural variation (3, 4, 5, 7, 12) instead of uniform (3, 3, 3, 3, 3)

## Monitoring and Validation

### Logging
- **Step count distribution** logged for each batch
- **Uniformity warnings** when excessive repetition detected
- **Complexity analysis** logged at debug level

### Metrics to Monitor
- **Step count variance** across batches
- **Distribution spread** (min, max, average)
- **Uniformity violations** and retry rates
- **Quality validation** pass/fail rates

## Future Enhancements

### Potential Improvements
1. **Machine learning** complexity scoring based on historical data
2. **User feedback** integration for step count preferences
3. **Domain-specific** complexity rules (finance, healthcare, etc.)
4. **Advanced balancing** algorithms for larger batches

### Configuration Options
1. **Step count ranges** per complexity level
2. **Anti-uniformity thresholds** customization
3. **Retry limits** configuration
4. **Quality tolerance** adjustments

This implementation provides a robust foundation for generating realistic, varied test cases that properly reflect business process complexity while maintaining high quality standards.