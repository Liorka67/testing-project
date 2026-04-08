# Requirements Document

## Introduction

This document specifies requirements for adding explicit business flow extraction, modeling, and visualization capabilities to the manual test case generation application. This enhancement (Option 2) builds upon the existing prompt-based approach (Option 1) by introducing structured flow models, automated flow extraction, visual flow representation, and flow-first test generation modes.

The system currently generates test scenarios and cases from requirement documents using AI-enhanced prompts. This enhancement adds the ability to explicitly extract, model, visualize, and edit business process flows before generating test cases, enabling more accurate end-to-end test coverage.

**Critical Design Principle**: Test scenario generation MUST be grounded in extracted flow structures, not free interpretation. The system extracts flows first, then generates scenarios from actual flow paths using only terminology present in the source. This prevents hallucination and ensures traceability from every test case back to specific nodes and transitions in the requirement source.

## Glossary

- **Application**: The manual test case generation system
- **FlowAnalyzer**: Component that extracts business flows from requirement text
- **BusinessFlow**: Model representing a complete business process with steps and transitions
- **ProcessStep**: Model representing a single step in a business flow
- **Transition**: Model representing movement between process steps
- **DecisionPoint**: Model representing conditional branching in a flow
- **ProcessGraph**: Graph-based representation of a business flow
- **FlowEditor**: UI component for visualizing and editing flows
- **FlowFirstMode**: Generation mode that creates test scenarios from extracted flows
- **ChapterFirstMode**: Existing generation mode that creates scenarios from chapter content
- **DiagramParser**: Component that extracts flows from flowchart images or diagram files
- **User**: QA engineer or tester using the application

## Requirements

### Requirement 1: Flow Data Models

**User Story:** As a developer, I want structured flow models, so that business processes can be represented programmatically

#### Acceptance Criteria

1. THE Application SHALL define a BusinessFlow model with id, name, description, source_chapter_id, steps, transitions, decision_points, start_step_id, end_step_ids, and metadata fields
2. THE Application SHALL define a ProcessStep model with id, name, description, step_type, position, and metadata fields
3. THE Application SHALL define a Transition model with id, from_step_id, to_step_id, condition, and label fields
4. THE Application SHALL define a DecisionPoint model with id, step_id, condition_expression, true_path_transition_id, false_path_transition_id, and branches fields
5. THE BusinessFlow model SHALL support serialization to JSON format
6. THE BusinessFlow model SHALL support deserialization from JSON format
7. FOR ALL valid BusinessFlow objects, serializing then deserializing SHALL produce an equivalent object (round-trip property)
8. THE Application SHALL extend TestScenario model with source_nodes field (list of node IDs/names from source)
9. THE Application SHALL extend TestScenario model with source_transitions field (list of transition IDs/labels from source)
10. THE Application SHALL extend TestScenario model with flow_type field (values: happy, alternate, exception, rejection, recovery)
11. THE Application SHALL extend TestScenario model with is_end_to_end field (boolean)
12. THE Application SHALL extend TestCase model with source_node field (optional reference to source flow node)
13. THE Application SHALL extend TestCase model with source_transition field (optional reference to source flow transition)

### Requirement 2: Flow Extraction from Text

**User Story:** As a user, I want flows automatically extracted from requirements, so that I don't have to manually model processes

#### Acceptance Criteria

1. THE FlowAnalyzer SHALL accept Chapter content as input
2. WHEN Chapter content contains process indicators, THE FlowAnalyzer SHALL identify potential business flows
3. THE FlowAnalyzer SHALL detect process steps from numbered lists, bullet points, and sequential text
4. THE FlowAnalyzer SHALL detect transitions from keywords including "then", "next", "after", "→", "->", "followed by"
5. THE FlowAnalyzer SHALL detect decision points from keywords including "if", "else", "when", "condition", "branch"
6. THE FlowAnalyzer SHALL identify start steps from keywords including "start", "begin", "first", "initiate"
7. THE FlowAnalyzer SHALL identify end steps from keywords including "end", "complete", "finish", "done"
8. THE FlowAnalyzer SHALL return a list of BusinessFlow objects extracted from the content
9. WHEN no flows are detected, THE FlowAnalyzer SHALL return an empty list
10. THE FlowAnalyzer SHALL use AI assistance to improve extraction accuracy
11. THE FlowAnalyzer SHALL preserve exact terminology from source when naming nodes and transitions
12. THE FlowAnalyzer SHALL NOT invent or generalize terminology not present in source
13. THE FlowAnalyzer SHALL assign unique IDs to each extracted node and transition for traceability
14. THE FlowAnalyzer SHALL extract path labels and conditions exactly as they appear in source

### Requirement 3: Process Graph Representation

**User Story:** As a developer, I want graph-based flow representation, so that flows can be analyzed and traversed programmatically

#### Acceptance Criteria

1. THE Application SHALL provide a ProcessGraph class that accepts a BusinessFlow object
2. THE ProcessGraph SHALL represent steps as graph nodes
3. THE ProcessGraph SHALL represent transitions as directed graph edges
4. THE ProcessGraph SHALL support finding all paths from start to end steps
5. THE ProcessGraph SHALL support detecting cycles in the flow
6. THE ProcessGraph SHALL support finding unreachable steps
7. THE ProcessGraph SHALL validate that all transitions reference existing steps
8. WHEN a flow has invalid references, THE ProcessGraph SHALL raise a validation error

### Requirement 4: Flow Visualization UI

**User Story:** As a user, I want to see extracted flows visually, so that I can understand the business process structure

#### Acceptance Criteria

1. WHEN flows are extracted from a chapter, THE Application SHALL display them in the UI
2. THE FlowEditor SHALL render flows as visual diagrams with nodes and edges
3. THE FlowEditor SHALL display process steps as labeled nodes
4. THE FlowEditor SHALL display transitions as directed arrows between nodes
5. THE FlowEditor SHALL highlight decision points with distinct visual styling
6. THE FlowEditor SHALL display start steps with distinct visual markers
7. THE FlowEditor SHALL display end steps with distinct visual markers
8. THE FlowEditor SHALL support zooming and panning for large flows
9. WHEN a user clicks a step node, THE FlowEditor SHALL display step details

### Requirement 5: Flow Editing Capabilities

**User Story:** As a user, I want to edit extracted flows, so that I can correct extraction errors or refine the process model

#### Acceptance Criteria

1. THE FlowEditor SHALL allow users to add new process steps
2. THE FlowEditor SHALL allow users to delete existing process steps
3. THE FlowEditor SHALL allow users to edit step names and descriptions
4. THE FlowEditor SHALL allow users to add transitions between steps
5. THE FlowEditor SHALL allow users to delete transitions
6. THE FlowEditor SHALL allow users to add decision points
7. THE FlowEditor SHALL allow users to edit decision point conditions
8. THE FlowEditor SHALL allow users to mark steps as start or end steps
9. WHEN a user saves edits, THE Application SHALL persist the modified BusinessFlow
10. WHEN a user deletes a step, THE Application SHALL remove all associated transitions

### Requirement 6: Mandatory Flow Extraction Before Scenario Generation

**User Story:** As a user, I want flow extraction to happen before scenario generation, so that test scenarios are grounded in actual requirement flows

#### Acceptance Criteria

1. WHEN flow-first mode is selected, THE Application SHALL extract structured flow representation BEFORE generating any scenarios
2. THE Application SHALL NOT generate scenarios until flow extraction is complete
3. THE FlowAnalyzer SHALL identify nodes, transitions, decisions, start points, end points, and path labels from requirement source
4. THE FlowAnalyzer SHALL represent extracted flows in structured internal format (BusinessFlow model)
5. THE Application SHALL reject scenario generation requests when no flows have been extracted
6. THE Application SHALL display extracted flow structure to user for validation before scenario generation
7. WHEN flow extraction produces empty results, THE Application SHALL notify user and prevent scenario generation

### Requirement 7: Source-Grounded Scenario Generation

**User Story:** As a user, I want scenarios generated from extracted flow paths, so that test cases reflect actual requirement flows without hallucination

#### Acceptance Criteria

1. THE Application SHALL generate E2E scenarios from extracted flow paths, NOT from free interpretation of chapter content
2. THE Application SHALL use ONLY terms that explicitly appear in the requirement source
3. THE Application SHALL NOT invent modules, entities, steps, or states not present in requirement source
4. WHEN terminology is ambiguous, THE Application SHALL mark it as ambiguous instead of inventing clarification
5. THE Application SHALL generate one scenario per complete path through the extracted flow
6. THE Application SHALL generate scenarios for happy path flows ONLY IF they exist in source
7. THE Application SHALL generate scenarios for alternate path flows ONLY IF they exist in source
8. THE Application SHALL generate scenarios for exception path flows ONLY IF they exist in source
9. THE Application SHALL generate scenarios for rejection/failure path flows ONLY IF they exist in source
10. THE Application SHALL generate scenarios for recovery path flows ONLY IF they exist in source
11. THE Application SHALL prioritize path fidelity over generic business elaboration
12. THE Application SHALL treat arrows and connections in flow diagrams as first-class meaning

### Requirement 8: Mandatory Traceability Metadata

**User Story:** As a user, I want traceability metadata for every scenario, so that I can verify scenarios map to actual requirement flows

#### Acceptance Criteria

1. THE Application SHALL include source_nodes field in TestScenario model containing list of node IDs/names from requirement source
2. THE Application SHALL include source_transitions field in TestScenario model containing list of transition IDs/labels from requirement source
3. THE Application SHALL include flow_type field in TestScenario model with values: happy, alternate, exception, rejection, or recovery
4. THE Application SHALL include is_end_to_end field in TestScenario model as boolean
5. THE Application SHALL populate all traceability fields for every generated scenario
6. THE Application SHALL include source_node field in TestCase model referencing the source flow node
7. THE Application SHALL include source_transition field in TestCase model referencing the source flow transition
8. WHEN a scenario cannot be traced to source nodes and transitions, THE Application SHALL reject the scenario
9. THE Application SHALL display traceability metadata in the UI for user verification

### Requirement 9: Test Case Alignment to Flow Paths

**User Story:** As a user, I want test case steps aligned to actual flow paths, so that tests execute the exact sequence from requirements

#### Acceptance Criteria

1. THE Application SHALL generate test case steps that align directly to actual flow path in requirement source
2. THE Application SHALL ensure each test case step is traceable to a source node or transition
3. THE Application SHALL preserve the exact sequence of nodes and transitions from the source flow path
4. THE Application SHALL use exact terminology from source nodes in test case step descriptions
5. THE Application SHALL NOT add test case steps that do not correspond to source flow nodes or transitions
6. WHEN generating test cases from a scenario, THE Application SHALL validate that all steps map to source_nodes or source_transitions
7. THE Application SHALL reject test cases that include steps not traceable to the source flow

### Requirement 10: Non-Traceable Scenario Rejection

**User Story:** As a user, I want non-traceable scenarios rejected, so that only source-grounded test cases are generated

#### Acceptance Criteria

1. THE Application SHALL validate that every generated scenario can be traced back to explicit source nodes and transitions
2. WHEN a scenario cannot be traced to source, THE Application SHALL reject the scenario and log the rejection reason
3. THE Application SHALL NOT generate generic E2E flows not directly supported by requirement source
4. THE Application SHALL validate that scenario flow_type matches actual paths in extracted flow
5. THE Application SHALL validate that all source_nodes in a scenario exist in the extracted BusinessFlow
6. THE Application SHALL validate that all source_transitions in a scenario exist in the extracted BusinessFlow
7. THE Application SHALL validate that the sequence of source_nodes and source_transitions forms a valid path in the ProcessGraph
8. WHEN validation fails, THE Application SHALL display specific validation errors identifying which scenarios were rejected and why

### Requirement 11: Diagram Parsing Support

**User Story:** As a user, I want to upload flowchart diagrams, so that existing visual process models can be imported

#### Acceptance Criteria

1. WHERE diagram parsing is enabled, THE DiagramParser SHALL accept image files as input
2. THE DiagramParser SHALL support PNG, JPG, and SVG image formats
3. THE DiagramParser SHALL use OCR to extract text from diagram nodes
4. THE DiagramParser SHALL use computer vision to detect node shapes and connections
5. THE DiagramParser SHALL identify flowchart symbols including rectangles, diamonds, ovals, and arrows
6. THE DiagramParser SHALL map flowchart symbols to ProcessStep types
7. THE DiagramParser SHALL detect arrow directions to determine transition flow
8. THE DiagramParser SHALL return a BusinessFlow object extracted from the diagram
9. IF diagram parsing fails, THEN THE DiagramParser SHALL return an error message with failure reason
10. THE DiagramParser SHALL use AI vision models to improve extraction accuracy
11. THE DiagramParser SHALL treat arrows and connections as first-class semantic elements defining flow paths
12. THE DiagramParser SHALL preserve arrow labels and conditions exactly as they appear in the diagram
13. THE DiagramParser SHALL extract node text exactly as it appears without generalization or interpretation

### Requirement 15: Flow Path Fidelity

**User Story:** As a user, I want generated scenarios to reflect exact flow paths, so that tests execute the precise sequence defined in requirements

#### Acceptance Criteria

1. THE Application SHALL prioritize flow path fidelity over generic business elaboration
2. WHEN generating scenarios from flows, THE Application SHALL follow the exact sequence of nodes and transitions
3. THE Application SHALL NOT add intermediate steps not present in the extracted flow
4. THE Application SHALL NOT skip steps present in the extracted flow
5. THE Application SHALL NOT reorder steps from their sequence in the extracted flow
6. THE Application SHALL treat each arrow/transition in the flow as a mandatory element of the test path
7. WHEN a flow path includes a decision point, THE Application SHALL generate separate scenarios for each branch
8. THE Application SHALL preserve decision conditions exactly as extracted from source

### Requirement 16: Flow Storage and Retrieval

**User Story:** As a user, I want flows saved with my project, so that I can reuse them across sessions

#### Acceptance Criteria

1. THE Application SHALL store BusinessFlow objects in WorkflowState
2. THE WorkflowState SHALL include a flows field mapping chapter_id to list of BusinessFlow objects
3. WHEN a user saves the project, THE Application SHALL persist all flows to storage
4. WHEN a user loads a project, THE Application SHALL restore all flows from storage
5. THE Application SHALL support exporting flows to JSON format
6. THE Application SHALL support importing flows from JSON format
7. FOR ALL valid flow JSON exports, importing then exporting SHALL produce equivalent JSON (round-trip property)

### Requirement 17: Flow Quality Validation

**User Story:** As a user, I want flow validation, so that I can identify incomplete or invalid process models

#### Acceptance Criteria

1. THE Application SHALL validate that every BusinessFlow has at least one start step
2. THE Application SHALL validate that every BusinessFlow has at least one end step
3. THE Application SHALL validate that all steps except end steps have outgoing transitions
4. THE Application SHALL validate that all steps except start steps have incoming transitions
5. THE Application SHALL validate that all decision points have at least two outgoing transitions
6. THE Application SHALL validate that all transition references point to existing steps
7. WHEN validation fails, THE Application SHALL display specific validation errors to the user
8. THE Application SHALL highlight invalid steps and transitions in the FlowEditor

### Requirement 18: Integration with Existing Workflow

**User Story:** As a user, I want flow extraction integrated into the existing workflow, so that I can choose between chapter-first and flow-first modes

#### Acceptance Criteria

1. WHEN a user uploads a requirements document, THE Application SHALL automatically attempt flow extraction
2. THE Application SHALL display extracted flows in Phase 2 alongside chapter content
3. THE Application SHALL provide a mode selector for chapter-first or flow-first generation
4. WHEN chapter-first mode is selected, THE Application SHALL use existing scenario generation logic
5. WHEN flow-first mode is selected, THE Application SHALL require flow extraction to complete before allowing scenario generation
6. WHEN flow-first mode is selected, THE Application SHALL use flow-based scenario generation logic that generates from extracted flow paths
7. THE Application SHALL allow users to switch between modes without losing data
8. THE Application SHALL preserve backward compatibility with existing projects that have no flows
9. WHEN no flows are extracted, THE Application SHALL default to chapter-first mode
10. THE Application SHALL prevent scenario generation in flow-first mode until at least one valid BusinessFlow exists
