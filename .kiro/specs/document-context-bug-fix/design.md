# Document Context Contamination Bugfix Design

## Overview

The system experiences critical document context contamination where scenario generation uses cached content from previously uploaded documents instead of the current document. This occurs due to persistent caching in the KnowledgeIndexer class and insufficient session state clearing in the Streamlit application. The fix requires implementing proper cache invalidation, document context isolation, and comprehensive session state management to ensure scenarios are generated exclusively from the current document.

## Glossary

- **Bug_Condition (C)**: The condition that triggers document context contamination - when cached content from previous documents affects scenario generation for new documents
- **Property (P)**: The desired behavior where scenario generation uses only current document content with proper traceability validation
- **Preservation**: Existing functionality for single document uploads, configuration management, and output storage that must remain unchanged
- **KnowledgeIndexer**: The class in `app/knowledge/indexer.py` that manages document indexing and caching with persistent `_cached_index` and `_cached_folder_path` attributes
- **Session State**: Streamlit's session management system that persists data across user interactions but lacks proper cache clearing for knowledge indexer instances
- **Document Context Isolation**: The requirement that each document upload creates a completely isolated processing environment

## Bug Details

### Bug Condition

The bug manifests when a user uploads a new document after previously uploading other documents in the same session. The KnowledgeIndexer retains cached content from previous documents, and the "Start New Project" functionality fails to clear all cached document context, leading to scenario generation that incorporates content from previous documents instead of exclusively using the current document.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type DocumentUploadEvent
  OUTPUT: boolean
  
  RETURN input.isNewDocument = true
         AND previousDocumentsExistInSession = true
         AND knowledgeIndexerHasCachedContent = true
         AND scenarioGenerationUsesCache = true
END FUNCTION
```

### Examples

- **Multi-Document Upload**: User uploads Document A, generates scenarios, then uploads Document B. Scenario generation for Document B includes content references from Document A instead of being isolated to Document B content.
- **Start New Project Failure**: User clicks "Start New Project" button, uploads new document, but scenario generation still retrieves cached context from the previous project's documents.
- **Knowledge Folder Contamination**: User sets knowledge folder for Document A, then uploads Document B without changing knowledge folder. The KnowledgeIndexer cache contains indexed content from Document A processing that contaminates Document B scenario generation.
- **Session Persistence**: User works with Document A, closes browser tab, returns later, uploads Document B. The persistent session state contains cached knowledge indexer data that affects Document B processing.

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- Single document upload and processing must continue to work correctly without any performance degradation
- Configuration management and output storage functionality must remain completely unaffected
- Mouse clicks, UI interactions, and navigation between phases must continue to work exactly as before

**Scope:**
All inputs that do NOT involve multiple document uploads or project resets should be completely unaffected by this fix. This includes:
- First document upload in a clean session
- Scenario generation with no previous documents
- Configuration changes and export functionality
- Integration with external systems and file parsing

## Hypothesized Root Cause

Based on the code analysis, the most likely issues are:

1. **Persistent KnowledgeIndexer Cache**: The KnowledgeIndexer class maintains `_cached_index` and `_cached_folder_path` attributes that persist across document uploads
   - Cache is set in `index_folder()` method but never cleared
   - `refresh_index()` method reuses cached path instead of clearing context
   - New KnowledgeIndexer instances may still access cached data through class-level persistence

2. **Insufficient Session State Clearing**: The "Start New Project" functionality in `main()` clears session state but doesn't clear KnowledgeIndexer cache
   - Session state reset only handles Streamlit variables
   - KnowledgeIndexer instances created in `phase2_scenario_generation()` retain cached data
   - No explicit cache invalidation when switching between projects

3. **Knowledge Folder Path Persistence**: The knowledge folder path persists in session state across document uploads
   - Same folder path used for different documents leads to cache reuse
   - No validation that knowledge folder content matches current document context

4. **Scenario Generation Context Mixing**: The ScenarioGenerator receives KnowledgeIndexer with cached content from previous documents
   - No validation that retrieved context belongs to current document
   - Context retrieval in `get_relevant_context()` may return cached results from previous documents

## Correctness Properties

Property 1: Bug Condition - Document Context Isolation

_For any_ document upload where previous documents have been processed in the session (isBugCondition returns true), the fixed system SHALL generate scenarios exclusively from the current document content, with no contamination from cached previous document content, and SHALL validate traceability to current document only.

**Validates: Requirements 2.1, 2.2, 2.4**

Property 2: Preservation - Single Document Processing

_For any_ document upload that is the first in a session or where no previous documents exist (isBugCondition returns false), the fixed system SHALL produce exactly the same scenario generation behavior as the original system, preserving all existing functionality for single document processing, configuration management, and output storage.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `app/knowledge/indexer.py`

**Function**: `KnowledgeIndexer` class

**Specific Changes**:
1. **Add Cache Clearing Method**: Implement `clear_cache()` method to explicitly reset `_cached_index` and `_cached_folder_path`
   - Clear both cached index and folder path attributes
   - Add logging for cache clearing operations
   - Ensure thread-safe cache clearing if needed

2. **Modify index_folder Method**: Add document context validation and cache invalidation logic
   - Clear cache before indexing new folder if folder path differs from cached path
   - Add document fingerprinting to detect content changes
   - Implement cache invalidation based on folder modification time

3. **Enhance refresh_index Method**: Improve cache management and context isolation
   - Always clear cache before re-indexing
   - Add validation that refreshed content matches expected document context

**File**: `app/ui/streamlit_app.py`

**Function**: `main()` - "Start New Project" functionality

**Specific Changes**:
4. **Comprehensive Session Reset**: Extend session state clearing to include KnowledgeIndexer cache clearing
   - Clear any cached KnowledgeIndexer instances
   - Reset knowledge folder path to None
   - Add explicit cache clearing for all knowledge-related components

5. **Add Debug Logging**: Implement comprehensive debug logging for cache operations
   - Log cache clearing operations
   - Log knowledge indexer initialization and cache state
   - Add traceability logging for document context validation

**File**: `app/ui/streamlit_app.py`

**Function**: `phase2_scenario_generation()`

**Specific Changes**:
6. **Document Context Validation**: Add validation that knowledge folder content matches current document
   - Implement document fingerprinting and validation
   - Clear knowledge indexer cache when document context changes
   - Add warning messages when knowledge folder may contain outdated content

7. **Explicit Cache Management**: Ensure each document upload gets fresh KnowledgeIndexer instance
   - Create new KnowledgeIndexer instance for each document processing session
   - Clear cache before indexing knowledge folder
   - Add validation that retrieved context belongs to current document

**File**: `app/generation/scenario_generator.py`

**Function**: `generate_scenarios()` method

**Specific Changes**:
8. **Context Traceability Validation**: Add validation that retrieved context belongs to current document
   - Implement document fingerprinting for context validation
   - Add logging for context retrieval and validation
   - Reject context that cannot be traced to current document

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code, then verify the fix works correctly and preserves existing behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write tests that simulate multiple document uploads and verify that scenario generation uses only current document content. Run these tests on the UNFIXED code to observe failures and understand the root cause.

**Test Cases**:
1. **Multi-Document Cache Contamination**: Upload Document A, generate scenarios, upload Document B, verify scenarios use only Document B content (will fail on unfixed code)
2. **Start New Project Cache Persistence**: Upload Document A, click "Start New Project", upload Document B, verify no Document A content in scenarios (will fail on unfixed code)
3. **Knowledge Folder Contamination**: Set knowledge folder with Document A content, upload Document B, verify scenarios don't include Document A knowledge (will fail on unfixed code)
4. **Session Persistence Contamination**: Simulate session persistence across browser restarts with cached content affecting new document processing (may fail on unfixed code)

**Expected Counterexamples**:
- Scenario generation includes content references from previous documents
- Possible causes: persistent KnowledgeIndexer cache, insufficient session state clearing, knowledge folder path reuse

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL input WHERE isBugCondition(input) DO
  result := processDocument_fixed(input)
  ASSERT documentContextIsolation(result)
  ASSERT noContaminationFromPreviousDocuments(result)
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugCondition(input) DO
  ASSERT processDocument_original(input) = processDocument_fixed(input)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all single-document scenarios

**Test Plan**: Observe behavior on UNFIXED code first for single document uploads and configuration management, then write property-based tests capturing that behavior.

**Test Cases**:
1. **Single Document Processing Preservation**: Observe that first document upload works correctly on unfixed code, then write test to verify this continues after fix
2. **Configuration Management Preservation**: Observe that configuration changes work correctly on unfixed code, then write test to verify this continues after fix
3. **Output Storage Preservation**: Observe that output storage and export work correctly on unfixed code, then write test to verify this continues after fix

### Unit Tests

- Test KnowledgeIndexer cache clearing functionality with multiple document scenarios
- Test session state reset functionality with comprehensive cache clearing validation
- Test document context validation and traceability in scenario generation
- Test edge cases (empty knowledge folders, invalid paths, concurrent access)

### Property-Based Tests

- Generate random sequences of document uploads and verify complete context isolation
- Generate random knowledge folder configurations and verify no cross-contamination
- Test that all single-document processing scenarios continue to work across many configurations

### Integration Tests

- Test full workflow with multiple document uploads and project resets
- Test knowledge folder management across different document contexts
- Test that debug logging provides complete traceability for document context operations
- Test session persistence and recovery with proper cache management