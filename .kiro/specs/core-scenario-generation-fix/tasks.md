# Implementation Plan

- [ ] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - Hardcoded Municipality/Licensing Content Contamination
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate benchmark leakage exists
  - **Scoped PBT Approach**: Test health measurement documents (BMI, blood pressure, weight, pulse) to ensure they don't generate municipality/licensing scenarios
  - Test that scenario generation for health documents produces only health-related scenarios (from Bug Condition in design)
  - The test assertions should match the Expected Behavior Properties from design (scenarios built only from document terms)
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves benchmark leakage exists)
  - Document counterexamples found (e.g., health document generates "municipality licensing" scenarios)
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.1, 1.2, 1.3_

- [ ] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Valid Domain-Specific Scenario Generation
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for documents that actually contain municipality/licensing content
  - Write property-based tests capturing that municipality/licensing documents should continue generating appropriate scenarios for that domain
  - Property-based testing generates many test cases for stronger guarantees
  - Run tests on UNFIXED code
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2_

- [ ] 3. Fix for hardcoded benchmark contamination and missing validation

  - [ ] 3.1 Remove hardcoded municipality/licensing examples from prompt template
    - Remove hardcoded Hebrew municipality/licensing examples from _build_scenario_prompt method
    - Replace with dynamic example generation based on actual document content
    - Ensure examples are derived from the selected chapter content, not from static benchmark data
    - _Bug_Condition: isBugCondition(input) where input contains health content but generates municipality scenarios_
    - _Expected_Behavior: expectedBehavior(result) scenarios built only from document terms_
    - _Preservation: Municipality documents continue generating appropriate scenarios_
    - _Requirements: 1.1, 1.2, 2.1, 2.2_

  - [ ] 3.2 Implement source grounding validation
    - Add validation method to ensure generated scenarios use only terms from selected chapter
    - Extract key terms from chapter content and generated scenarios
    - Compute overlap score and reject scenarios with weak grounding
    - Add threshold-based validation (minimum overlap required)
    - _Bug_Condition: isBugCondition(input) where scenarios contain terms not in selected chapter_
    - _Expected_Behavior: expectedBehavior(result) scenarios rejected if not grounded in source_
    - _Preservation: Valid scenarios continue to be accepted_
    - _Requirements: 1.4, 2.3, 2.4_

  - [ ] 3.3 Enhance anti-benchmark leakage detection
    - Extend _detect_contamination_indicators method with health domain patterns
    - Add detection for municipality/licensing terms in health document scenarios
    - Implement cross-domain contamination detection (health vs municipality/licensing)
    - Add validation to reject scenarios containing benchmark domain terms when processing different domains
    - _Bug_Condition: isBugCondition(input) where health documents generate municipality terms_
    - _Expected_Behavior: expectedBehavior(result) benchmark leakage detected and rejected_
    - _Preservation: Same-domain scenarios continue to be accepted_
    - _Requirements: 1.5, 2.4_

  - [ ] 3.4 Strengthen chapter-grounding validation
    - Enhance _validate_context_traceability method with stricter validation
    - Increase minimum overlap threshold for chapter-scenario term matching
    - Add semantic similarity checking beyond simple term overlap
    - Implement regeneration logic when grounding validation fails
    - _Bug_Condition: isBugCondition(input) where scenarios have weak chapter grounding_
    - _Expected_Behavior: expectedBehavior(result) weak grounding triggers regeneration_
    - _Preservation: Well-grounded scenarios continue to pass validation_
    - _Requirements: 2.5_

  - [ ] 3.5 Add debug output to UI for validation transparency
    - Add debug information showing source grounding validation results
    - Display anti-benchmark leakage detection results
    - Show chapter-grounding validation scores and decisions
    - Include rejected scenario information with rejection reasons
    - _Bug_Condition: isBugCondition(input) where validation decisions are opaque_
    - _Expected_Behavior: expectedBehavior(result) validation process is transparent_
    - _Preservation: Existing UI functionality continues to work_
    - _Requirements: 2.3, 2.4, 2.5_

  - [ ] 3.6 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - Health Documents Generate Health Scenarios Only
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run bug condition exploration test from step 1
    - **EXPECTED OUTCOME**: Test PASSES (confirms benchmark leakage is fixed)
    - _Requirements: Expected Behavior Properties from design_

  - [ ] 3.7 Verify preservation tests still pass
    - **Property 2: Preservation** - Municipality Documents Still Generate Municipality Scenarios
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run preservation property tests from step 2
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Confirm all tests still pass after fix (no regressions)

- [ ] 4. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.