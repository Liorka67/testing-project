# Upgrade Guide: OpenAI to Anthropic Claude

## What's New

This upgrade transforms the Matrix Manual Testing application with:

1. **Anthropic Claude Integration** - Cost-efficient, high-quality test generation
2. **Multimodal Support** - Analyzes both text and images from documents
3. **Guaranteed Minimum Scenarios** - Multi-pass generation ensures requested test count
4. **Enhanced Prompts** - QA architect-level guidance for comprehensive coverage

---

## Pre-Upgrade Checklist

- [ ] Backup current `config/config.yaml` (optional, will auto-update)
- [ ] Python 3.8+ installed
- [ ] Virtual environment activated (recommended)

---

## Installation Steps

### 1. Update Dependencies

```bash
pip install -r requirements.txt
```

This will:
- Remove: `openai==1.12.0`
- Add: `anthropic>=0.40.0`
- Add: `pillow>=10.0.0` (for image handling)
- Add: `pymupdf>=1.23.0` (for PDF image extraction)

### 2. Set Environment Variable

**Linux/macOS:**
```bash
export ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxxxxxx
```

**Windows (PowerShell):**
```powershell
$env:ANTHROPIC_API_KEY="sk-ant-xxxxxxxxxxxxxxxxxxxx"
```

**Windows (Command Prompt):**
```cmd
set ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxxxxxx
```

### 3. Verify Configuration

The app automatically uses the config in `config/config.yaml`:

```yaml
ai_service:
  provider: "anthropic"
  model: "claude-3-5-sonnet-20241022"
  temperature: 0.7
  max_tokens: 4096
  timeout: 60
  retry_attempts: 3
  require_consent: false
```

### 4. Test Installation

```bash
python -c "from anthropic import Anthropic; print('✓ Anthropic SDK installed')"
```

---

## Key Changes

### API Key Environment Variable

**OLD:**
```bash
export OPENAI_API_KEY=sk-...
```

**NEW:**
```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

### Python Imports

All app code now imports from `anthropic` instead of `openai`. Existing code calling `ai_connector.generate_completion()` works unchanged.

### Configuration

**OLD (config.yaml):**
```yaml
ai_service:
  provider: "openai"
  model: "gpt-4o-mini"
  max_tokens: 2000
```

**NEW (config.yaml):**
```yaml
ai_service:
  provider: "anthropic"
  model: "claude-3-5-sonnet-20241022"
  max_tokens: 4096
```

---

## New Features

### 1. Multimodal Document Analysis

Documents with images (DOCX, PDF) are automatically analyzed:

```
✓ Extracts all images from Word documents
✓ Extracts all images from PDF files
✓ Converts to base64 for API compatibility
✓ Uses images in UI-based test generation (Pass 4)
```

### 2. Multi-Pass Test Generation

When you request 20 scenarios but get fewer:

```
Requested: 20 scenarios
Generated: 12 scenarios (after initial pass)

→ Multi-pass generation activates:
  Pass 1: 5 functional tests
  Pass 2: 4 edge case tests
  Pass 3: 3 negative tests
  Pass 4: 2 UI tests (from images)

Total: 20+ scenarios (deduplicated to 20)
```

### 3. Improved Test Coverage

System prompts now guide Claude to generate:
- ✓ Happy path scenarios
- ✓ Edge cases and boundaries
- ✓ Negative/error conditions
- ✓ Validation rules
- ✓ UI interactions
- ✓ Integration scenarios

---

## Usage

### Command Line

```bash
# Start the Streamlit app
streamlit run app/ui/streamlit_app.py
```

### In the UI

1. Upload a `.docx` or `.pdf` file
2. Select a chapter
3. Enter number of scenarios (e.g., 20)
4. Click "Generate Scenarios"
5. Watch the console for multi-pass generation logs

### Python API

```python
from app.generation.ai_connector import AIServiceConnector
from app.core.config import Config

# Initialize (reads config.yaml)
config = Config.load()
ai = AIServiceConnector(config)

# Generate text-based completion
response = ai.generate_completion(
    prompt="Generate test scenarios for...",
    system_prompt="You are a QA expert"
)

# Generate multimodal (text + images)
images_base64 = [...]  # List of base64 image strings
response = ai.generate_with_images(
    text="Analyze these mockups...",
    images=images_base64,
    system_prompt="You are a UI testing expert"
)
```

---

## Troubleshooting

### Issue: "ANTHROPIC_API_KEY environment variable not set"

**Solution:** Set the environment variable before running the app.

```bash
# Verify it's set
echo $ANTHROPIC_API_KEY  # Should print your key (not empty)

# If not set, add to ~/.bashrc or ~/.zshrc:
export ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxxxxxx
```

### Issue: "anthropic package not installed"

**Solution:** Install dependencies.

```bash
pip install -r requirements.txt
```

### Issue: "Generation failed / No response from API"

**Solutions:**
1. Verify `ANTHROPIC_API_KEY` is valid (starts with `sk-ant-`)
2. Check internet connection
3. Verify API key has quota remaining
4. Check Anthropic status page: https://status.anthropic.com

### Issue: PDF image extraction not working

**Solutions:**
1. Verify `pymupdf>=1.23.0` is installed: `pip list | grep pymupdf`
2. Ensure PDF is not encrypted
3. Verify images exist in PDF (not just scanned text)

### Issue: Scenario count is less than requested

**Expected behavior:** Multi-pass generation will automatically run 4 passes to reach the minimum.

**If it still falls short:**
1. Check logs for "Multi-pass generation" messages
2. Verify chapter content is not empty
3. Try with more specific/detailed chapter content

---

## Performance Notes

### Model Selection

- **Claude Sonnet** (current): Good balance of speed, cost, and quality
- **Claude Opus**: Higher quality (slower, more expensive)
- **Claude Haiku**: Faster (lower quality)

To change model, edit `config/config.yaml`:

```yaml
ai_service:
  model: "claude-opus-4-1-20250805"  # For higher quality
```

### Token Usage

- Max tokens increased from 2000 → 4096 (supports longer responses)
- Multi-pass generation may use more tokens overall
- Deduplication reduces wasted API calls

### Latency

Multi-pass generation takes longer:
- Initial pass: ~5-10 seconds
- Each additional pass: ~5-10 seconds each
- Total for 4 passes: ~20-40 seconds

This is acceptable for guaranteed quality and quantity.

---

## Migration Checklist for Teams

- [ ] Update all developer environments
- [ ] Set `ANTHROPIC_API_KEY` in CI/CD pipelines
- [ ] Update any deployment scripts
- [ ] Test with sample documents
- [ ] Verify scenario quality
- [ ] Update documentation
- [ ] Decommission OpenAI integration (optional: keep config.py defaults)

---

## Rollback (if needed)

If issues arise:

1. Restore requirements.txt to previous version
2. Restore config.yaml provider/model to "openai"/"gpt-4o-mini"
3. Run `pip install -r requirements.txt`
4. Set `OPENAI_API_KEY` environment variable

However, rollback should not be necessary. All changes are backward compatible with existing code.

---

## Support & Issues

- Check `MIGRATION_SUMMARY.md` for detailed file changes
- Review logs in `./logs/app.log` for generation details
- See `app/generation/scenario_generator.py` for multi-pass implementation

---

## Next Steps

1. Install dependencies: `pip install -r requirements.txt`
2. Set API key: `export ANTHROPIC_API_KEY=...`
3. Run app: `streamlit run app/ui/streamlit_app.py`
4. Test with sample documents
5. Verify scenario quality and count
6. Deploy to production (if satisfied)

---

## Questions?

Refer to:
- `MIGRATION_SUMMARY.md` - Detailed changes
- `app/generation/ai_connector.py` - API implementation
- `app/generation/scenario_generator.py` - Multi-pass logic
- `app/parsers/docx_parser.py` / `pdf_parser.py` - Image extraction
