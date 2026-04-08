# Migration Summary: OpenAI to Anthropic Claude

## Overview

Successfully migrated the Matrix Manual Testing application from OpenAI GPT to Anthropic Claude with the following enhancements:

1. **AI Provider**: Replaced OpenAI with Anthropic Claude (cost-efficient Sonnet model)
2. **Multimodal Support**: Added image extraction from Word and PDF documents
3. **Minimum Scenario Count Enforcement**: Implemented multi-pass generation to guarantee requested scenario count
4. **Improved Prompts**: Enhanced system prompts for comprehensive test coverage

---

## Files Modified

### 1. **requirements.txt**
- **Removed**: `openai==1.12.0`
- **Added**: `anthropic>=0.40.0`, `pillow>=10.0.0`, `pymupdf>=1.23.0`

### 2. **app/generation/ai_connector.py** (Complete Rewrite)
- Replaced OpenAI client with Anthropic client
- Updated API key env var: `OPENAI_API_KEY` → `ANTHROPIC_API_KEY`
- Changed API call: `chat.completions.create()` → `messages.create()`
- Added multimodal support: `generate_with_images()` method
- Updated response extraction: `response.choices[0].message.content` → `response.content[0].text`
- Model now supports `system` parameter (Anthropic separates system prompt)

### 3. **app/core/models.py**
- Added `images: List[str] = field(default_factory=list)` to `ParsedDocument` dataclass
- Stores base64-encoded image strings extracted from documents

### 4. **app/parsers/docx_parser.py**
- Added `extract_images(file_path)` method
- Extracts images from Word document using `python-docx` internals
- Returns base64-encoded PNG strings
- Called in `parse()` and stored in `ParsedDocument.images`

### 5. **app/parsers/pdf_parser.py**
- Added `extract_images(file_path)` method
- Uses PyMuPDF (fitz) for efficient image extraction from PDF
- Converts images to PNG and encodes as base64
- Gracefully handles missing PyMuPDF library
- Called in `parse()` and stored in `ParsedDocument.images`

### 6. **app/generation/scenario_generator.py**
- **Added multi-pass generation methods**:
  - `_enforce_minimum_scenario_count()` - Main orchestrator
  - `_generate_functional_tests()` - Happy path scenarios
  - `_generate_edge_case_tests()` - Boundary conditions
  - `_generate_negative_tests()` - Error conditions
  - `_generate_ui_tests_from_images()` - UI interaction scenarios
  - `_parse_and_create_scenarios()` - Helper to parse AI responses
  - `_deduplicate_scenarios()` - Remove duplicate scenarios

- **Updated prompts**:
  - Improved system prompt for comprehensive coverage guidance
  - Added minimum scenario count enforcement in system prompt
  - Updated fallback generation with better instructions

- **Updated `generate_scenarios()` flow**:
  - Added minimum count enforcement loop after initial generation
  - Calls multi-pass generation if needed to reach requested count
  - Deduplicates scenarios before returning

### 7. **config/config.yaml**
- Changed `ai_service.provider`: `"openai"` → `"anthropic"`
- Changed `ai_service.model`: `"gpt-4o-mini"` → `"claude-3-5-sonnet-20241022"`
- Increased `max_tokens`: `2000` → `4096` (Claude Sonnet supports larger context)

### 8. **app/ui/streamlit_app.py**
- Updated error message (2 occurrences):
  - From: `"Set the OPENAI_API_KEY environment variable"`
  - To: `"Set the ANTHROPIC_API_KEY environment variable"`

---

## Key Features

### 1. Multimodal Support
```python
# Images from documents are automatically extracted
parsed_doc.images  # List of base64-encoded image strings

# Multimodal generation with images
response = ai_connector.generate_with_images(
    text="Analyze these UI mockups",
    images=image_list,
    system_prompt="You are a UI test expert"
)
```

### 2. Multi-Pass Generation
When requested scenario count > generated scenarios:

1. **Pass 1**: Functional tests (happy path)
2. **Pass 2**: Edge case tests (boundary conditions)
3. **Pass 3**: Negative tests (error handling)
4. **Pass 4**: UI-based tests (from document images)

Results are merged and deduplicated, ensuring **minimum count guaranteed**.

### 3. Improved Prompts
- System prompt guides Claude to generate comprehensive test coverage
- Emphasizes minimum scenario count requirement
- Covers happy path, negative cases, edge cases, validation, and UI

---

## Environment Setup

### Required Environment Variable
```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

### Installation
```bash
pip install -r requirements.txt
```

### Optional (for better PDF image extraction)
```bash
pip install pymupdf>=1.23.0  # Already in requirements.txt
```

---

## Testing Checklist

- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Set `ANTHROPIC_API_KEY` environment variable
- [ ] Run Streamlit UI: `streamlit run app/ui/streamlit_app.py`
- [ ] Upload a `.docx` or `.pdf` file
- [ ] Request N scenarios (e.g., 20)
- [ ] Verify:
  - No OpenAI errors appear
  - Generation completes with >= N scenarios
  - Images from document are referenced in logs
  - Multi-pass generation executes if needed
- [ ] Test with image-rich documents (DOCX, PDF with images)
- [ ] Verify scenario count >= requested amount

---

## Backward Compatibility

- `generate_completion(prompt, temperature, max_tokens)` signature unchanged
- Existing code calling `generate_completion()` works without modification
- New `generate_with_images()` method is additive (not breaking)
- Config file format unchanged; just updated provider/model values

---

## Cost Optimization

- Using Claude Sonnet (cheaper than Opus, faster than Haiku)
- Multi-pass generation ensures minimum quality without excessive retries
- Deduplication reduces unnecessary API calls

---

## Troubleshooting

### "ANTHROPIC_API_KEY not set" Error
```bash
export ANTHROPIC_API_KEY=your-key-here
```

### PDF Image Extraction Not Working
- Ensure `pymupdf>=1.23.0` is installed
- Check PDF is not encrypted
- Verify images exist in PDF (PyPDF2 can only extract text)

### Scenario Count Below Requested
- Multi-pass generation will automatically run 4 passes
- Check logs for "Multi-pass generation" messages
- Verify chapter content is not empty

---

## Files Summary

| File | Change Type | Impact |
|------|-------------|--------|
| requirements.txt | Updated dependencies | Install new packages |
| ai_connector.py | Complete rewrite | Switch to Anthropic |
| models.py | Minor addition | Add images field |
| docx_parser.py | Enhanced | Add image extraction |
| pdf_parser.py | Enhanced | Add image extraction |
| scenario_generator.py | Major enhancement | Multi-pass + improved prompts |
| config.yaml | Configuration update | Switch provider/model |
| streamlit_app.py | Minor update | Fix error message |

---

## Future Enhancements

1. Support for Claude Opus for higher-quality scenarios
2. Image quality analysis and filtering
3. Cache frequently used multi-pass results
4. A/B testing for different prompt variations
5. Batch processing for large documents
