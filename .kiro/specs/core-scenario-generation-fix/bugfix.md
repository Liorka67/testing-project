# Bugfix Requirements Document

## Introduction

The core scenario generation logic is incorrectly reusing benchmark examples from municipality/licensing domain instead of generating scenarios based on the actual selected document content. When users upload documents about health measurements (BMI, blood pressure, weight, pulse, measurement history), the system generates scenarios about municipality licensing and exceptional use permits, indicating severe benchmark leakage and prompt contamination.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN a user uploads a document about health measurements (BMI, blood pressure, weight, pulse, measurement history) THEN the system generates scenarios containing municipality/licensing/exceptional use content that does not appear in the selected document

1.2 WHEN the scenario generation prompt contains extensive benchmark examples from municipality/licensing domain THEN these examples contaminate the AI output regardless of the actual document content

1.3 WHEN generated scenarios contain terms like "municipality", "licensing", "exceptional use" that belong to benchmark examples but not to the selected chapter THEN the system displays these contaminated scenarios without validation

1.4 WHEN the system lacks source grounding validation THEN scenarios are generated using terms, actions, entities, and concepts that do not actually appear in the selected chapter

1.5 WHEN there is no anti-benchmark leakage validation THEN the system cannot detect and reject scenarios that reuse benchmark content instead of document content

### Expected Behavior (Correct)

2.1 WHEN a user uploads a document about health measurements THEN the system SHALL generate scenarios built only from terms, actions, entities, and concepts that actually appear in the selected document (e.g., BMI calculation, blood pressure measurement, weight tracking)

2.2 WHEN the scenario generation prompt contains benchmark examples THEN these examples SHALL be treated as style guidance only and SHALL NOT be reused as generated scenario content

2.3 WHEN generated scenarios contain terms that do not appear in the selected chapter THEN the system SHALL reject and regenerate those scenarios

2.4 WHEN generated scenarios contain terms that belong to previous benchmark documents but not to the selected chapter THEN the system SHALL detect this as benchmark leakage and reject them

2.5 WHEN performing chapter-grounding validation THEN the system SHALL extract key terms from both the selected chapter and generated scenarios, compute an overlap score, and regenerate scenarios if grounding is weak

### Unchanged Behavior (Regression Prevention)

3.1 WHEN the selected document actually contains municipality/licensing content THEN the system SHALL CONTINUE TO generate appropriate scenarios for that domain

3.2 WHEN benchmark examples are used as style guidance for formatting and structure THEN the system SHALL CONTINUE TO follow the example format while using only content from the selected document

3.3 WHEN the scenario generation produces valid scenarios that are properly grounded in the selected document THEN the system SHALL CONTINUE TO accept and display these scenarios

3.4 WHEN the system performs other validation checks (syntax, structure, completeness) THEN these validations SHALL CONTINUE TO function as before