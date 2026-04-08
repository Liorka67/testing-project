# CRITICAL ISSUE: TestCaseGenerator Still Uses Full Raw Chapter Text

## Current Status

### ✅ ScenarioGenerator (FIXED)
- **Uses classified nodes**: YES
- **Filters to business nodes only**: YES (in business_only mode)
- **Excludes technical nodes from prompt**: YES
- **Status**: WORKING CORRECTLY

### ❌ TestCaseGenerator (BROKEN)
- **Uses classified nodes**: NO
- **Uses full raw chapter text**: YES (Line 262: `chapter.content`)
- **Allows technical content to leak**: YES
- **Status**: NEEDS FIX

## The Problem

**TestCaseGenerator Line 262**:
```python
variables = {
    'chapter_content': chapter.content + flow_section,  # ← USES FULL RAW TEXT
    'scenario_name': scenario.name,
    'context_knowledge': context + language_instruction
}
```

This means:
1. ScenarioGenerator correctly filters to business nodes
2. Scenarios are generated from business nodes only ✅
3. BUT TestCaseGenerator still gets the FULL raw chapter text ❌
4. Test case generation can still reference technical/generic content ❌

## What Needs to Happen

TestCaseGenerator must:
1. Use ONLY classified business nodes from chapter metadata
2. Build a "business-only context" from classified nodes
3. NOT use the full raw chapter.content
4. Filter flow structure to business nodes only

## Fix Required

Update `_build_test_case_prompt()` to:
```python
# Get classified nodes from chapter metadata
node_classification = chapter.metadata.get('node_classification')
if node_classification:
    # Filter to business nodes only
    business_nodes = [
        n for n in node_classification['classified_nodes']
        if n['classification'] in ['business_actor_action', 'business_decision', 'business_outcome']
    ]
    
    # Build business-only context from classified nodes
    business_context = "\n".join([
        f"- {n['node_text']}"
        for n in business_nodes
    ])
else:
    # Fallback to full chapter content if no classification
    business_context = chapter.content

variables = {
    'chapter_content': business_context + flow_section,  # ← USE BUSINESS CONTEXT ONLY
    'scenario_name': scenario.name,
    'context_knowledge': context + language_instruction
}
```

## Impact

**Before fix**:
- Scenarios: Business-focused ✅
- Test cases: Can leak technical content ❌

**After fix**:
- Scenarios: Business-focused ✅
- Test cases: Business-focused ✅

## Next Steps

1. Fix TestCaseGenerator to use classified business nodes only
2. Test with customer document
3. Verify test cases no longer leak technical content
4. Confirm both scenarios AND test cases are business-focused
