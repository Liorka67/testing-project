# Core Scenario Generation Fix - Bugfix Design

## Overview

This bugfix addresses critical benchmark leakage in the scenario generation system where hardcoded Hebrew municipality/licensing examples contaminate generated scenarios regardless of the actual document content. The fix implements source grounding validation, anti-benchmark leakage detection, and chapter-grounding validation with overlap scoring to ensure scenarios are generated only from the selected document content.

## Glossary

- **Bug_Condition (C)**: The condition that triggers benchmark leakage - when generated scenarios contain terms from hardcoded examples that don't appear in the selected document
- **Property (P)**: The desired behavior when scenarios are generated - they should contain only terms, actions, and concepts from the selected document
- **Preservation**: Existing scenario generation functionality that must remain unchanged when documents actually contain the benchmark domain content
- **ScenarioGenerator**: The class in `app/generation/scenario_generator.py` that handles scenario generation with embedded hardcoded examples
- **EXAMPLE_SCENARIOS**: Hardcoded Hebrew municipality/licensing examples embedded in prompt templates that contaminate generation
- **Source Grounding**: Validation that ensures generated content is traceable to the source document
- **Benchmark Leakage**: When hardcoded examples are reused as content instead of serving as style guidance only
- **Chapter-Grounding Validation**: Overlap scoring between chapter terms and scenario terms to detect weak grounding

## Bug Details

### Bug Condition

The bug manifests when the scenario generation system produces scenarios containing terms, actions, entities, or concepts from hardcoded benchmark examples that do not appear in the selected document. The `_build_scenario_prompt` method includes extensive Hebrew municipality/licensing examples that contaminate AI output regardless of actual document content.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type ScenarioGenerationRequest
  OUTPUT: boolean
  
  RETURN hasGeneratedScenarios(input)
         AND containsBenchmarkTerms(input.generated_scenarios, HARDCODED_EXAMPLES)
         AND NOT containsTermsInDocument(input.generated_scenarios, input.selected_document)
END FUNCTION
```

### Examples

- **Health Document Input**: User uploads document about "BMI calculation, blood pressure measurement, weight tracking"
  - **Expected**: Scenarios about health measurements, BMI calculations, vital signs monitoring
  - **Actual**: Scenarios about "בעל עסק פתח בקשה לרישוי" (business owner opens license request), municipality permits
- **Financial Document Input**: User uploads document about "budget planning, expense tracking, financial reporting"
  - **Expected**: Scenarios about financial processes, budget management, expense validation
  - **Actual**: Scenarios about "בקשה מטופלת במערכת רישוי בניה" (request processed in building licensing system)
- **Edge Case**: Document contains both health content AND municipality content
  - **Expected**: Scenarios covering both domains based on actual document content
  - **Actual**: Scenarios heavily biased toward municipality examples regardless of content balance
## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- Scenario generation format and structure must continue to work exactly as before
- When documents actually contain municipality/licensing content, appropriate scenarios must be generated
- Benchmark examples must continue to serve as style guidance for formatting and structure
- Other validation checks (syntax, structure, completeness) must continue to function

**Scope:**
All scenario generation requests where the selected document actually contains the benchmark domain content should be completely unaffected by this fix. This includes:
- Documents that legitimately discuss municipality processes, licensing, permits
- Style guidance usage of benchmark examples for formatting
- Existing validation and quality checks

## Hypothesized Root Cause

Based on the bug description and code analysis, the most likely issues are:

1. **Hardcoded Examples in Prompts**: The `_build_scenario_prompt` method contains extensive Hebrew municipality/licensing examples that are treated as content rather than style guidance
   - Examples like "בעל עסק פתח בקשה לרישוי" are embedded throughout the prompt
   - AI models naturally reuse these examples as content templates
   - No clear separation between style guidance and content generation

2. **Missing Source Grounding Validation**: The system lacks validation to ensure generated scenarios are traceable to the source document
   - No term extraction from selected documents
   - No overlap checking between document content and generated scenarios
   - No rejection mechanism for poorly grounded scenarios

3. **Inadequate Contamination Detection**: The existing `_detect_contamination_indicators` method is insufficient
   - Only checks for domain patterns in knowledge context, not in generated output
   - Doesn't detect benchmark leakage in the generation results
   - No validation against hardcoded examples

4. **Prompt Design Issues**: The prompt structure encourages benchmark reuse rather than document-based generation
   - Benchmark examples are presented as content to emulate
   - No clear instructions to treat examples as style guidance only
   - Missing emphasis on document-exclusive content generation

## Correctness Properties

Property 1: Bug Condition - Source Grounding Validation

_For any_ scenario generation request where generated scenarios contain terms that do not appear in the selected document but do appear in hardcoded benchmark examples, the fixed system SHALL reject those scenarios and regenerate new ones that are properly grounded in the document content.

**Validates: Requirements 2.1, 2.3, 2.4**

Property 2: Preservation - Legitimate Domain Content

_For any_ scenario generation request where the selected document actually contains municipality/licensing/permit content, the fixed system SHALL produce scenarios about that domain exactly as the original system would, preserving all existing functionality for legitimate domain matches.

**Validates: Requirements 3.1, 3.2, 3.3**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `app/generation/scenario_generator.py`

**Function**: `_build_scenario_prompt`

**Specific Changes**:
1. **Benchmark Example Isolation**: Modify prompt structure to clearly separate style guidance from content generation
   - Add explicit instructions that examples are for format only
   - Include warning against reusing example content
   - Emphasize document-exclusive content generation

2. **Source Grounding Validation**: Add new method `_validate_source_grounding`
   - Extract key terms from selected document
   - Extract terms from generated scenarios
   - Compute overlap score between document and scenarios
   - Reject scenarios with low grounding scores

3. **Anti-Benchmark Leakage Detection**: Add new method `_detect_benchmark_leakage`
   - Define hardcoded benchmark terms from examples
   - Check generated scenarios for benchmark term usage
   - Reject scenarios that reuse benchmark content not in document

4. **Chapter-Grounding Validation**: Enhance `_validate_context_traceability` method
   - Implement overlap scoring algorithm
   - Set minimum grounding threshold
   - Add regeneration logic for poorly grounded scenarios

5. **Debug Output Implementation**: Add debug information to UI
   - Show grounding scores for generated scenarios
   - Display detected benchmark leakage
   - Provide source term extraction results
## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate benchmark leakage on unfixed code, then verify the fix works correctly and preserves existing behavior for legitimate domain content.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate benchmark leakage BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Create test documents from non-municipality domains (health, finance, education) and run scenario generation on UNFIXED code to observe benchmark contamination patterns.

**Test Cases**:
1. **Health Document Test**: Upload BMI/blood pressure document, generate scenarios (will show municipality contamination on unfixed code)
2. **Financial Document Test**: Upload budget/expense document, generate scenarios (will show licensing contamination on unfixed code)
3. **Education Document Test**: Upload curriculum/assessment document, generate scenarios (will show permit contamination on unfixed code)
4. **Mixed Content Test**: Upload document with both health and municipality content (may show bias toward municipality on unfixed code)

**Expected Counterexamples**:
- Scenarios containing "בעל עסק פתח בקשה לרישוי" when document is about health measurements
- Scenarios about building permits when document is about financial planning
- Possible causes: hardcoded examples in prompts, missing source grounding, inadequate contamination detection

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL input WHERE isBugCondition(input) DO
  result := generateScenarios_fixed(input)
  ASSERT sourceGroundingValidation(result, input.document)
  ASSERT NOT containsBenchmarkLeakage(result, HARDCODED_EXAMPLES)
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugCondition(input) DO
  ASSERT generateScenarios_original(input) = generateScenarios_fixed(input)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across different document types
- It catches edge cases where legitimate municipality content might be affected
- It provides strong guarantees that behavior is unchanged for properly grounded scenarios

**Test Plan**: Observe behavior on UNFIXED code first for legitimate municipality documents, then write property-based tests capturing that behavior.

**Test Cases**:
1. **Municipality Document Preservation**: Verify documents about actual licensing processes continue generating appropriate scenarios
2. **Style Guidance Preservation**: Verify benchmark examples continue providing formatting guidance without content contamination
3. **Validation Chain Preservation**: Verify other validation checks continue working correctly
4. **Performance Preservation**: Verify scenario generation speed and resource usage remain acceptable

### Unit Tests

- Test source grounding validation with various document types and scenario combinations
- Test anti-benchmark leakage detection with known contaminated and clean scenarios
- Test chapter-grounding validation overlap scoring algorithm
- Test edge cases (empty documents, documents with only benchmark terms, mixed content)

### Property-Based Tests

- Generate random document content from various domains and verify scenarios are properly grounded
- Generate random combinations of benchmark terms and document terms to test contamination detection
- Test overlap scoring across many document-scenario pairs to verify grounding thresholds

### Integration Tests

- Test full scenario generation flow with source grounding validation enabled
- Test UI debug output display for grounding scores and leakage detection
- Test regeneration logic when scenarios fail grounding validation
- Test performance impact of additional validation steps on large documents