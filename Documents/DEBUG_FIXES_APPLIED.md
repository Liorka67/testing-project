# Debug Fixes Applied - Zero Scenarios Generation Issue

## Problem Identified
System was returning 0 test scenarios with NO error messages. This is a **silent failure** that made debugging extremely difficult.

## Root Causes Found

1. **API Error Not Exposed**: When Claude API call fails (e.g., 404 Model Not Found), the error was caught in exception handlers but not surfaced to the user
2. **Silent Fallback Chains**: If risk-based generation failed, it tried fallback. If fallback also failed, it returned empty list silently
3. **No Error Handling in Streamlit**: The `generate_scenarios()` call in streamlit_app.py had no try-catch to catch exceptions
4. **Insufficient Logging**: Critical failures were only logged at DEBUG level, not visible in production logs

## Fixes Applied

### 1. Enhanced AI Connector Logging (app/generation/ai_connector.py)
- Added DEBUG logs for API calls showing:
  - Model being called
  - Response received (number of content blocks)
  - Extracted text preview (first 200 chars)
- Enhanced error handling for 404 "Model Not Found" errors
- Maps model not found errors to clear error messages
- Added full exception type and traceback logging

**Key additions:**
```python
logger.debug(f"Calling Anthropic API with model: {self.model}")
logger.debug(f"API Response received. Content blocks: {len(response.content)}")
logger.error(f"API call exception: {type(e).__name__}: {str(e)}")

# Special handling for model not found
if '404' in error_str or 'not found' in error_str:
    raise AIServiceError(f"Model '{self.model}' not found or not accessible")
```

### 2. Critical Error Handling in Streamlit (app/ui/streamlit_app.py)
- Wrapped `generate_scenarios()` call in try-catch block
- Added explicit check for empty scenario list
- Display helpful error messages to user
- Log critical errors with full traceback
- Return early if generation fails (prevents cascade failures)

**Key additions:**
```python
try:
    scenarios = scenario_gen.generate_scenarios(...)
except Exception as e:
    logger.error(f"CRITICAL: Scenario generation failed: {str(e)}")
    st.error(f"Failed to generate scenarios: {str(e)}")
    return

if not scenarios:
    logger.error("CRITICAL: No scenarios were generated")
    st.error("No scenarios were generated. Possible causes:...")
    return
```

### 3. Aggressive Logging in Scenario Generator (app/generation/scenario_generator.py)
- Added WARNING-level logs (always visible) at key checkpoints:
  - Entry point: "GENERATE_SCENARIOS CALLED"
  - Exit point: "RETURNING N SCENARIOS FROM generate_scenarios"
  - Fallback triggered: "FALLBACK TRIGGERED: Falling back to standard..."
  - API call made: "Calling AI connector for risk-based scenario generation..."
  - Response received: "Received response (length: X chars)"
  - JSON parsing: "Parsed JSON response: ..."
  - Exception caught: "FAILED: Risk-based scenario generation exception..."

**Key additions:**
```python
logger.warning("=" * 80)
logger.warning("GENERATE_SCENARIOS CALLED")
logger.warning("=" * 80)

# ... at exception points:
logger.error(f"FAILED: Risk-based scenario generation exception: {type(e).__name__}: {str(e)}")
import traceback
logger.error(f"Traceback: {traceback.format_exc()}")

# ... at exit:
logger.warning(f"RETURNING {len(valid_scenarios)} SCENARIOS FROM generate_scenarios")
if not valid_scenarios:
    logger.error("CRITICAL: Returning empty scenario list from generate_scenarios")
```

## How to Use These Fixes

1. **Check Logs**: Always check logs for WARNING and ERROR level messages
2. **Look for Markers**: Search logs for "=" * 80 markers to find critical points
3. **Trace the Flow**: Follow the path from "GENERATE_SCENARIOS CALLED" to "RETURNING X SCENARIOS"
4. **Spot Failures**: Look for "FAILED:" or "FALLBACK TRIGGERED:" to see where it went wrong

## Expected Log Output When Working

```
================================================================================
GENERATE_SCENARIOS CALLED
================================================================================
Generating 5 scenarios for chapter: ...
================================================================================
Calling AI connector for risk-based scenario generation...
Received response from AI connector (length: 850 chars)
Parsed JSON response: [{'name': 'scenario1'}, ...]
Created scenario 1: scenario1
Created scenario 2: scenario2
Generated 2 risk-based scenarios
================================================================================
RETURNING 2 SCENARIOS FROM generate_scenarios
================================================================================
```

## Expected Log Output When Failing

```
================================================================================
GENERATE_SCENARIOS CALLED
================================================================================
Generating 5 scenarios for chapter: ...
FAILED: Risk-based scenario generation exception: AIServiceError: Model 'claude-3-5-sonnet-20241022' not found
Traceback: ...
Attempting fallback standard generation...
================================================================================
FALLBACK TRIGGERED: Falling back to standard scenario generation
...
[fallback also fails or returns empty]
================================================================================
CRITICAL: Returning empty scenario list from generate_scenarios
================================================================================
```

## Debugging Next Steps

If you still see empty scenarios, check:

1. **API Key**: Is ANTHROPIC_API_KEY set correctly?
2. **Model Access**: Does your API key have access to the configured model?
3. **API Status**: Is api.anthropic.com accessible?
4. **Logs**: What does the "FAILED:" message say specifically?
5. **Config**: Is the correct model name in config.yaml?

## Testing the Fixes

Run the debug script to test connectivity:
```bash
python debug_claude_api.py
```

This will show:
- API key detection
- Anthropic client initialization
- Simple API call
- JSON response parsing
- AIServiceConnector integration
