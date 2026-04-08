# Implementation Plan: Matrix Manual Testing Development (MVP)

## Overview

This implementation plan delivers a focused MVP with Streamlit UI, essential functionality, and basic testing. The plan is organized into 6 phases (A-F) with approximately 33 tasks total. All Flask, CLI, property-based tests, and advanced features are moved to Post-MVP.

**MVP Scope:**
- Streamlit UI only (no Flask, no CLI)
- Essential unit tests only
- 1 end-to-end integration test
- Local file storage with basic security (consent check, file permissions, basic logging sanitization)
- JSON and CSV export only (no Jira formats)
- Simple keyword-based knowledge indexing

## MVP Tasks

### Phase A - Foundation

- [x] A1. Project setup and configuration
  - Create project directory structure (app/, tests/, config/, output_store/, logs/)
  - Set up requirements.txt with core dependencies: streamlit, PyPDF2, python-docx, openai, pytest
  - Create config.yaml with essential settings (storage path, AI service, logging)
  - Set up basic logging configuration with INFO level
  - _Requirements: 6.5, 6.7_

- [x] A2. Create core data models
  - Create models.py with dataclasses: ParsedDocument, DocumentSection, Chapter, TestScenario, TestCase, TestStep, KnowledgeBase, KnowledgeDocument, WorkflowState
  - Add JSON serialization/deserialization methods to each model
  - _Requirements: 6.5_

- [x] A3. Write unit tests for data models
  - Test dataclass instantiation and field validation
  - Test JSON serialization/deserialization round-trip
  - _Requirements: 6.5_

### Phase B - Document Processing

- [x] B1. Create parser base and factory
  - Create DocumentParser abstract base class with parse() method
  - Implement ParserFactory to select parser by file extension (.pdf, .docx, .txt, .md)
  - _Requirements: 1.1, 1.7, 6.1, 6.2_

- [x] B2. Implement PDF parser
  - Use PyPDF2 to extract text content from PDF files
  - Identify heading structure using font size and formatting heuristics
  - Handle errors gracefully (corrupted files, password-protected)
  - _Requirements: 1.1, 1.7, 10.1_

- [x] B3. Implement DOCX parser
  - Use python-docx to extract text and headings
  - Identify document structure based on heading styles (Heading 1, Heading 2, etc.)
  - Handle file access errors gracefully
  - _Requirements: 1.1, 1.7, 10.1_

- [x] B4. Implement TXT and Markdown parsers
  - Extract content from plain text files
  - Parse Markdown heading syntax (# ## ###) for structure
  - Handle encoding issues gracefully
  - _Requirements: 1.1, 1.7, 10.1_

- [x] B5. Create ChapterExtractor class
  - Implement extract_from_document() using heading detection
  - Implement chapter editing operations: merge_chapters(), split_chapter(), add_chapter(), remove_chapter(), rename_chapter()
  - _Requirements: 1.2, 1.3, 1.6_

- [x] B6. Write unit tests for parsers and ChapterExtractor
  - Test each parser with sample documents
  - Test chapter extraction with various document structures
  - Test chapter editing operations (merge, split, add, remove, rename)
  - _Requirements: 1.1, 1.2, 1.3, 1.6, 1.7_

### Phase C - Knowledge and Generation

- [x] C1. Create KnowledgeIndexer class
  - Implement index_folder() to scan folder and extract text from supported files
  - Validate folder exists, is accessible, and size is under limit (1GB)
  - Store indexed content in simple JSON format locally
  - _Requirements: 2.2, 2.3, 2.4, 11.4_

- [x] C2. Implement simple context retrieval
  - Implement get_relevant_context() using basic keyword matching
  - Implement refresh_index() to update after folder changes
  - Implement save_index() and load_index() for persistence
  - _Requirements: 2.5, 2.6_

- [x] C3. Write unit tests for KnowledgeIndexer
  - Test folder indexing with mixed file types
  - Test folder validation (exists, accessible, size limits)
  - Test basic keyword-based context retrieval
  - Test index save/load persistence
  - _Requirements: 2.2, 2.3, 2.4, 2.5, 2.6_

- [x] C4. Create TemplateManager class
  - Implement load_template() to read template files
  - Implement validate_template() to check for required variables
  - Implement render_template() to substitute variables (chapter_content, scenario_name, context_knowledge)
  - Implement get_default_template() with built-in template
  - Add fallback to default template on load failure
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6_

- [x] C5. Write unit tests for TemplateManager
  - Test template loading and validation
  - Test variable substitution
  - Test fallback to default template on errors
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6_

- [x] C6. Create AIServiceConnector class
  - Implement __init__() to load API credentials from config
  - Implement generate_completion() for single prompts
  - Add retry logic with exponential backoff for transient failures
  - Handle API errors (authentication, rate limiting, timeout)
  - Check consent configuration before making external calls
  - _Requirements: 10.5, 12.2, 12.3_

- [x] C7. Write unit tests for AIServiceConnector
  - Test with mocked API responses
  - Test error handling (auth failure, timeout, rate limiting)
  - Test retry logic with simulated transient failures
  - Test consent-based external transmission check
  - _Requirements: 10.5, 12.2, 12.3_

- [x] C8. Create ScenarioGenerator class
  - Implement __init__() with AIServiceConnector and KnowledgeIndexer dependencies
  - Implement generate_scenarios() to create scenario names from chapter content
  - Use knowledge context when generating scenarios
  - Generate at least configured minimum scenarios (default 5)
  - _Requirements: 3.1, 3.2, 3.4_

- [x] C9. Create TestCaseGenerator class
  - Implement __init__() with AIServiceConnector, KnowledgeIndexer, and TemplateManager
  - Implement generate_test_case() for single scenario
  - Implement generate_batch() for multiple scenarios with error resilience
  - Parse AI response to extract test case structure (title, preconditions, steps, expected results)
  - Continue processing remaining scenarios on individual failures
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.6, 4.7_

- [x] C10. Write unit tests for generators
  - Test ScenarioGenerator with mocked AI responses
  - Test TestCaseGenerator single and batch generation
  - Test batch generation with partial failures
  - Test knowledge context integration
  - _Requirements: 3.1, 3.2, 3.4, 4.1, 4.2, 4.3, 4.4, 4.6, 4.7_

### Phase D - Storage and Export

- [x] D1. Create OutputStore class
  - Implement __init__() to set up base storage path
  - Create hierarchical directory structure (projects/{project_id}/chapters/{chapter_id}/test_cases/)
  - Implement save_chapters() and get_chapters() methods
  - Implement save_scenarios() and get_scenarios() methods
  - _Requirements: 5.1, 5.2, 5.5, 6.1_

- [x] D2. Implement versioned test case storage
  - Implement save_test_case() with automatic versioning
  - Implement get_test_case_versions() to retrieve all versions
  - Store metadata (timestamps, source references, generation parameters)
  - Set file permissions (0600 for files, 0700 for directories)
  - _Requirements: 5.2, 5.3, 5.8, 5.9, 12.5_

- [x] D3. Implement JSON and CSV export
  - Create export_engine.py with format_json() and format_csv() methods
  - Implement export_artifacts() to export all test cases for a project
  - Store exports in exports/ subdirectory with timestamps
  - Handle export errors gracefully
  - _Requirements: 5.7_

- [x] D4. Write unit tests for OutputStore and export
  - Test directory creation and hierarchical structure
  - Test save and retrieve operations
  - Test versioning logic
  - Test file permissions
  - Test JSON and CSV export formats
  - _Requirements: 5.1, 5.2, 5.3, 5.5, 5.6, 5.7, 12.5_

### Phase E - Streamlit MVP UI

- [x] E1. Create Streamlit application structure
  - Create streamlit_app.py as main entry point
  - Set up session state management for workflow (current_phase, project_id, chapters, scenarios, test_cases)
  - Initialize all components with explicit dependency passing
  - Load configuration from config.yaml
  - _Requirements: 6.3, 6.4, 7.5_

- [x] E2. Implement Phase 1 UI - Document upload and chapter review
  - Create file uploader for requirement documents (PDF, DOCX, TXT, MD)
  - Display parsed chapters in expandable sections
  - Add chapter edit controls (rename, merge, split, add, remove)
  - Show progress spinner during parsing
  - Display error messages using st.error()
  - Add "Next Phase" button to proceed to Phase 2
  - _Requirements: 1.5, 1.6, 7.1, 7.2, 7.4, 7.7_

- [x] E3. Implement Phase 2 UI - Knowledge folder selection and scenario generation
  - Create folder selection interface for knowledge folder
  - Display chapter selection dropdown
  - Show "Generate Scenarios" button
  - Display generated scenarios with edit controls (add, remove, modify)
  - Show progress spinner during generation
  - Add "Back" button to return to Phase 1 and "Next Phase" button to proceed to Phase 3
  - _Requirements: 2.1, 3.6, 3.7, 7.1, 7.2, 7.3, 7.4_

- [x] E4. Implement Phase 3 UI - Test case generation and review
  - Display chapter and scenario selection interface
  - Show "Generate Test Cases" button
  - Display generated test cases in expandable sections
  - Provide "Regenerate" button for individual test cases
  - Show progress spinner during batch generation
  - Add "Back" button to return to Phase 2
  - _Requirements: 4.5, 5.9, 7.1, 7.2, 7.3, 7.4_

- [x] E5. Implement export UI
  - Add export section with format selection (JSON, CSV)
  - Show "Export" button
  - Display success message with export file path
  - Handle export errors gracefully
  - _Requirements: 5.7, 7.7_

### Phase F - MVP Validation

- [ ] F1. Create default test case template
  - Write config/templates/test_case_template.txt with required variables
  - Include structure for title, preconditions, steps, expected results
  - Add instructions for JSON output format
  - _Requirements: 8.5_

- [ ] F2. Create sample test fixtures
  - Create sample requirement documents (PDF, DOCX, TXT, Markdown)
  - Create sample knowledge folder with various document types
  - Add to tests/fixtures/ directory
  - _Requirements: 1.7, 2.3_

- [ ] F3. Write end-to-end integration test
  - Test complete workflow: document upload → chapter extraction → scenario generation → test case generation → export
  - Test knowledge integration throughout workflow
  - Test multi-session persistence (save and reload)
  - _Requirements: 5.6, 7.1, 7.2, 7.3_

- [ ] F4. Implement basic logging sanitization
  - Ensure log messages do not contain verbatim document content
  - Log only references (file names, IDs) and metadata
  - _Requirements: 12.6_

- [ ] F5. Create README.md with run instructions
  - Add installation instructions (Python 3.10+, pip install -r requirements.txt)
  - Add basic usage guide (workflow phases)
  - Document configuration options (config.yaml)
  - Add command to run: `streamlit run app/ui/streamlit_app.py`
  - _Requirements: 9.7_

- [ ] F6. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Post-MVP Enhancements

The following features are deferred to post-MVP iterations:

### Post-MVP: Alternative UIs
- Flask web interface with HTML templates and session management
- CLI interface with rich text formatting and interactive prompts

### Post-MVP: Property-Based Testing
- Implement hypothesis-based property tests for all 37 properties in design document
- Add comprehensive randomized input testing

### Post-MVP: Advanced Export Formats
- Markdown exporter
- Jira CSV exporter with field mapping
- Jira JSON exporter with field mapping
- Direct Jira integration via API

### Post-MVP: Advanced Knowledge Retrieval
- Semantic search capabilities
- Vector embeddings
- RAG (Retrieval-Augmented Generation)

### Post-MVP: Advanced Performance Testing
- Large document processing benchmarks (100+ pages)
- Batch generation performance testing
- Knowledge folder indexing performance testing (1GB)

### Post-MVP: Continuous Testing Pipeline
- Automated test runs on commit
- Nightly property-based test runs
- Performance regression testing

### Post-MVP: Advanced Security Hardening
- Comprehensive log sanitization testing
- Advanced file permission testing
- Security audit and penetration testing

### Post-MVP: Advanced Features
- Workflow state auto-save every 5 minutes
- Advanced caching with efficiency tracking
- Parallel/batch AI generation
- Multi-project management UI
- Collaborative features (multi-user)
- Advanced analytics and reporting

## Notes

- MVP contains 33 tasks across 6 phases (A-F)
- All tasks marked with `*` are post-MVP and should not be implemented in the initial release
- Each task references specific requirements for traceability
- The MVP uses simple constructor-based dependency passing (no DI frameworks)
- All external API calls require explicit user consent via configuration
- All data is stored locally with appropriate file permissions (0600 files, 0700 directories)
- Basic logging sanitization ensures no document content appears in logs
- The architecture supports future enhancements without major refactoring
