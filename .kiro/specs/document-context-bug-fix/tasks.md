# Implementation Plan

- [x] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - Document Context Contamination Detection
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: Focus on concrete failing cases: multi-document uploads with cache contamination
  - Test that scenario generation for Document B after uploading Document A produces isolated content (from Bug Condition in design)
  - Test cases: Multi-document cache contamination, Start New Project cache persistence, Knowledge folder contamination
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists)
  - Document counterexamples found to understand root cause
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 2.1, 2.2, 2.4_

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Single Document Processing Behavior
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for single document uploads (non-buggy inputs)
  - Write property-based tests capturing observed behavior patterns from Preservation Requirements
  - Property-based testing generates many test cases for stronger guarantees
  - Test cases: Single document processing, configuration management, output storage functionality
  - Run tests on UNFIXED code
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2, 3.3, 3.4_

- [x] 3. Fix for document context contamination

  - [x] 3.1 Implement KnowledgeIndexer cache management
    - Add `clear_cache()` method to explicitly reset `_cached_index` and `_cached_folder_path`
    - Modify `index_folder()` method to clear cache before indexing new folder if folder path differs
    - Enhance `refresh_index()` method to always clear cache before re-indexing
    - Add document fingerprinting to detect content changes
    - Implement thread-safe cache clearing if needed
    - Add logging for cache clearing operations
    - _Bug_Condition: isBugCondition(input) where input.isNewDocument = true AND previousDocumentsExistInSession = true_
    - _Expected_Behavior: documentContextIsolation(result) AND noContaminationFromPreviousDocuments(result) from design_
    - _Preservation: Single document processing, configuration management, output storage from design_
    - _Requirements: 2.1, 2.2, 2.4_

  - [x] 3.2 Implement comprehensive session state management
    - Extend "Start New Project" functionality in `main()` to clear KnowledgeIndexer cache
    - Clear any cached KnowledgeIndexer instances from session state
    - Reset knowledge folder path to None on project reset
    - Add explicit cache clearing for all knowledge-related components
    - Implement comprehensive debug logging for cache operations
    - Add traceability logging for document context validation
    - _Bug_Condition: isBugCondition(input) where knowledgeIndexerHasCachedContent = true_
    - _Expected_Behavior: Complete session isolation with proper cache clearing from design_
    - _Preservation: Existing UI interactions and navigation functionality from design_
    - _Requirements: 2.1, 2.3, 2.4_

  - [x] 3.3 Implement document context validation in scenario generation
    - Add validation in `phase2_scenario_generation()` that knowledge folder content matches current document
    - Implement document fingerprinting and validation logic
    - Clear knowledge indexer cache when document context changes
    - Create new KnowledgeIndexer instance for each document processing session
    - Add warning messages when knowledge folder may contain outdated content
    - Add validation that retrieved context belongs to current document
    - _Bug_Condition: isBugCondition(input) where scenarioGenerationUsesCache = true_
    - _Expected_Behavior: Context traceability validation ensuring current document only from design_
    - _Preservation: Scenario generation functionality for single documents from design_
    - _Requirements: 2.2, 2.4_

  - [x] 3.4 Implement context traceability validation in ScenarioGenerator
    - Add validation in `generate_scenarios()` method that retrieved context belongs to current document
    - Implement document fingerprinting for context validation
    - Add logging for context retrieval and validation operations
    - Reject context that cannot be traced to current document
    - Add comprehensive error handling for context validation failures
    - _Bug_Condition: isBugCondition(input) where context mixing occurs in scenario generation_
    - _Expected_Behavior: Complete context isolation with traceability validation from design_
    - _Preservation: Existing scenario generation quality and performance from design_
    - _Requirements: 2.2, 2.4_

  - [x] 3.5 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - Document Context Isolation Validation
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run bug condition exploration test from step 1
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed)
    - _Requirements: Expected Behavior Properties from design_

  - [x] 3.6 Verify preservation tests still pass
    - **Property 2: Preservation** - Single Document Processing Validation
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run preservation property tests from step 2
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Confirm all tests still pass after fix (no regressions)

- [x] 4. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.