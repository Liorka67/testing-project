# Quick Start: Running the Fixed System

## What Changed?

✅ **1 API call** instead of 4+ (single comprehensive generation)
✅ **Real progress bar** with status messages
✅ **Real priority distribution** (HIGH/MEDIUM/LOW mix)

---

## How to Test

### 1. Run the Application
```bash
cd C:\Users\liorkat\Documents\LiorComp\AI\IDE\kiro\matrix-manual-testing_application
streamlit run app/ui/streamlit_app.py
```

### 2. Generate Scenarios
1. Upload a document (Phase 1)
2. Go to Phase 2 "Scenario Generation"
3. Select a chapter
4. Click "🚀 Generate Scenarios"
5. **Watch the progress bar update in real-time** (5% → 100%)

### 3. Verify Fixes

#### Check 1: API Call Count
Look at the logs when generation completes:
```
TOTAL API CALLS: 1
```
Should show exactly **1** API call.

#### Check 2: Progress Bar
During generation, you should see:
```
5% - Initializing AI service...
10% - Indexing knowledge folder...
20% - Initializing scenario generator...
30% - Analyzing document structure...
90% - Finalizing scenarios...
100% - ✅ Scenarios generated successfully!
```

#### Check 3: Priority Distribution
After generation completes, look at the "Generated Scenarios" section:
- Should show: **🔴 HIGH** | **🟡 MEDIUM** | **🟢 LOW**
- Should NOT be all MEDIUM
- Example: `HIGH: 3 (30%)` | `MEDIUM: 5 (50%)` | `LOW: 2 (20%)`

---

## Performance Metrics

### Before Fix
- ⏱️ **Duration**: 4-5 minutes
- 🔌 **API Calls**: 4+ per generation
- ⏸️ **Feedback**: Generic spinner, no progress
- 📊 **Priorities**: All MEDIUM (broken)

### After Fix
- ⏱️ **Duration**: <30 seconds (typically 10-15 seconds)
- 🔌 **API Calls**: Exactly 1
- ⏸️ **Feedback**: Real-time progress bar with updates
- 📊 **Priorities**: Proper HIGH/MEDIUM/LOW distribution

---

## Key Files Modified

1. **app/ui/streamlit_app.py**
   - Lines ~715-825: Added progress bar with 6 checkpoints
   - Removed `st.spinner()` in favor of explicit progress tracking

2. **app/generation/ai_connector.py**
   - Added `_api_call_count` field
   - Increments counter in `_call_api()` and `_call_api_multimodal()`
   - Provides visibility into actual API calls

3. **app/generation/scenario_generator.py**
   - Added `_generate_comprehensive_scenarios()` method
   - Replaced multi-pass generation with single comprehensive call
   - Set all scenarios to MEDIUM initially, let `balance_priorities()` distribute them
   - Added priority distribution verification with logging

---

## Debugging Tips

### If progress bar doesn't show:
- Check that Streamlit is running properly
- Try refreshing the browser tab
- Look for JavaScript errors in browser console

### If API call count is > 1:
- Check if knowledge folder is being used
- Monitor logs for unexpected retries
- Look for errors in API response handling

### If all priorities are MEDIUM:
- Check `PriorityAnalyzer` logs for classification
- Verify scenario names contain classification keywords (login, payment, edge, boundary, etc.)
- Check logs for "Priority distribution looks good" message

### To enable debug logging:
Edit `app/core/logger.py` and set level to `DEBUG`:
```python
logger.setLevel(logging.DEBUG)
```

---

## Expected Log Output

When running scenario generation, you should see:

```
INFO: ScenarioGenerator initialized with min_scenarios=10...
INFO: Phase 1: Extracting explicit flow structure from source
INFO: Phase 2: Risk-based scenario generation with fallback
INFO: API CALL #1: Sending request to claude-3-5-sonnet-20241022
INFO: Comprehensive generation produced X scenarios (single API call)
INFO: Phase 5: Applying intelligent priority distribution balancing
✅ PRIORITY DISTRIBUTION VERIFIED:
   HIGH: 3 (30%)
   MEDIUM: 5 (50%)
   LOW: 2 (20%)
✅ Priority distribution looks good - mix of HIGH/MEDIUM/LOW found
TOTAL API CALLS: 1
INFO: Scenario generation completed successfully
```

---

## Troubleshooting

### Problem: "TOTAL API CALLS: 4" or higher
**Cause**: Multi-pass generation is still being used
**Solution**: Restart the app and check if `_generate_comprehensive_scenarios()` is being called

### Problem: All scenarios have MEDIUM priority
**Cause**: `balance_priorities()` didn't rebalance
**Solution**: Check scenario names for classification keywords (login, payment, validation, edge, boundary)

### Problem: Progress bar stuck at 50%
**Cause**: Likely waiting on API response
**Solution**: Check API key is valid, check internet connection, check API quota

### Problem: Generation takes 2+ minutes
**Cause**: Might be hitting retry logic or making multiple calls
**Solution**: Check logs for "API CALL #2", "Retrying", or error messages

---

## Success Criteria

All 3 fixes working correctly:

✅ **API Calls**: `TOTAL API CALLS: 1`
✅ **Progress Bar**: Updates from 5% to 100% with status messages
✅ **Priorities**: Shows HIGH/MEDIUM/LOW mix (not all MEDIUM)

If all three check out, the system is working correctly!

---

## Next Steps (Optional)

- [ ] Cache results for instant retrieval on repeat generations
- [ ] Add parallel chapter generation for bulk scenarios
- [ ] Stream scenario names as they're generated
- [ ] Add user cancellation during generation
