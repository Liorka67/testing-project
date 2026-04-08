# Testing Guide: Matrix Manual Testing Development

This guide walks you through testing the complete Streamlit application workflow.

## Prerequisites

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure AI service:**
   - Open `config/config.yaml`
   - Set `require_consent: false` under `ai_service` section
   - Add your OpenAI API key if needed

3. **Prepare test documents:**
   - Create a sample requirement document (PDF, DOCX, TXT, or MD)
   - Optionally, create a knowledge folder with supporting documents

## Running the Application

Start the Streamlit app:
```bash
streamlit run app/ui/streamlit_app.py
```

The app will open in your browser at `http://localhost:8501`

## Testing Workflow

### Phase 1: Document Upload & Chapter Review

**What to test:**

1. **Upload a document:**
   - Click "Browse files" or drag and drop
   - Try different formats: PDF, DOCX, TXT, MD
   - Verify the document is parsed successfully
   - Check that chapters are extracted and displayed

2. **Review extracted chapters:**
   - Expand each chapter to view content
   - Verify chapter names and content previews are correct
   - Check that content length is displayed

3. **Edit chapters:**
   - **Rename:** Click "✏️ Rename", enter new name, click "✅ Save"
   - **Remove:** Click "🗑️ Remove" to delete a chapter
   - **Merge:** Click "🔗 Merge with Next" to combine two chapters
   - **Add:** Use "➕ Add New Chapter" section to create a new chapter

4. **Save and proceed:**
   - Click "💾 Save Chapters" to persist changes
   - Click "➡️ Next Phase" to move to Phase 2

**Expected results:**
- Document uploads without errors
- Chapters display correctly with Hebrew/English content
- Edit operations work as expected
- Navigation to Phase 2 succeeds

---

### Phase 2: Scenario Generation

**What to test:**

1. **Knowledge folder (optional):**
   - Enter a path to a folder with knowledge documents
   - Verify the folder is recognized
   - Or skip this step to test without knowledge context

2. **Select a chapter:**
   - Choose a chapter from the dropdown
   - Expand "📄 Chapter Details" to review content

3. **Configure scenario generation:**
   - Set number of scenarios (1-20)
   - Select language mode: auto, english, or hebrew
   - Click "🚀 Generate Scenarios"

4. **Review generated scenarios:**
   - Verify scenarios are relevant to the chapter
   - Check that the correct number of scenarios was generated
   - Verify language matches selection (Hebrew/English)

5. **Edit scenarios:**
   - Modify scenario names directly in text inputs
   - Click "🗑️" to remove unwanted scenarios
   - Use "➕ Add New Scenario" to add manual scenarios

6. **Navigate:**
   - Click "⬅️ Back to Phase 1" to return
   - Click "➡️ Next Phase" to proceed to Phase 3

**Expected results:**
- AI generates relevant scenario names
- Language mode is respected (auto-detect, Hebrew, or English)
- Scenario editing works smoothly
- Navigation works correctly

**Troubleshooting:**
- If you see "AI service requires consent" error, check `config/config.yaml`
- If generation fails, check the error details in the expander

---

### Phase 3: Test Case Generation

**What to test:**

1. **Review prerequisites:**
   - Verify selected chapter and scenarios are displayed
   - Check scenario count is correct

2. **Select output language:**
   - Choose: auto, english, or hebrew

3. **Generate all test cases:**
   - Click "Generate All Test Cases"
   - Wait for batch generation to complete
   - Review success/error messages

4. **Review test cases:**
   - Expand each scenario section
   - Verify test case structure:
     - Title
     - Preconditions
     - Test steps (numbered with actions and expected results)
     - Expected results
   - Check version and timestamp metadata

5. **Regenerate individual test cases:**
   - Click "🔄 Regenerate" on any test case
   - Verify new version is created
   - Check that version number increments

6. **Export test cases:**
   - Click "📤 Export"
   - Select format: JSON or CSV
   - Configure options:
     - Include metadata (JSON)
     - Include detailed steps (CSV)
   - Click "📥 Download Export"
   - Verify file downloads correctly

7. **Navigate:**
   - Click "⬅️ Back to Phase 2" to return
   - Click "🏁 Finish" to complete the workflow

**Expected results:**
- Test cases are generated with proper structure
- Language matches selection
- Regeneration creates new versions
- Export produces valid JSON/CSV files
- Hebrew/English content is preserved in exports

**Troubleshooting:**
- If batch generation has errors, check the "View Errors" expander
- If regeneration fails, check AI service configuration

---

## Testing Bilingual Support

### Hebrew Content Test

1. **Create a Hebrew requirement document:**
   - Use Hebrew text for chapter names and content
   - Upload in Phase 1

2. **Generate scenarios with language_mode="auto":**
   - Verify scenarios are generated in Hebrew
   - Check that Hebrew characters display correctly

3. **Generate test cases:**
   - Verify test cases are in Hebrew
   - Check all fields (title, preconditions, steps, results)

4. **Export and verify:**
   - Export as JSON and CSV
   - Open files and verify Hebrew text is preserved
   - Check UTF-8 encoding is correct

### English Content Test

1. **Create an English requirement document**
2. **Follow same steps as Hebrew test**
3. **Verify English output throughout**

### Mixed Content Test

1. **Create a document with both Hebrew and English chapters**
2. **Test auto-detection:**
   - Hebrew chapters should generate Hebrew scenarios/test cases
   - English chapters should generate English scenarios/test cases

---

## Testing Storage and Versioning

### Verify Storage Structure

1. **After completing a workflow, check the `output_store/` directory:**
   ```
   output_store/
   └── projects/
       └── {project_id}/
           ├── chapters/
           │   └── chapters.json
           ├── scenarios/
           │   └── {chapter_id}/
           │       └── scenarios.json
           └── test_cases/
               └── {scenario_id}/
                   └── {test_case_id}/
                       ├── v1.json
                       ├── v2.json
                       └── ...
   ```

2. **Verify versioning:**
   - Regenerate a test case multiple times
   - Check that v1.json, v2.json, v3.json are created
   - Open each version and verify content differs

### Verify Export Files

1. **Check the `exports/` directory:**
   ```
   exports/
   ├── test_cases_{timestamp}.json
   └── test_cases_{timestamp}.csv
   ```

2. **Verify JSON export:**
   - Open the JSON file
   - Check structure includes all test cases
   - Verify metadata is present (if selected)
   - Verify Hebrew/English text is readable

3. **Verify CSV export:**
   - Open the CSV file in Excel or text editor
   - Check columns: ID, Title, Preconditions, Steps, Expected Results
   - Verify detailed steps are included (if selected)
   - Verify Hebrew/English text is readable

---

## Testing Error Handling

### Invalid Document Upload

1. **Upload an unsupported file type** (e.g., .xlsx)
   - Expected: Error message displayed

2. **Upload a corrupted file**
   - Expected: Graceful error handling

### Invalid Knowledge Folder

1. **Enter a non-existent folder path**
   - Expected: Warning message displayed

### AI Service Errors

1. **Set invalid API key in config.yaml**
   - Expected: Authentication error displayed

2. **Test with consent enabled:**
   - Set `require_consent: true` in config.yaml
   - Expected: Consent error before AI calls

### Partial Batch Failures

1. **Generate test cases with some scenarios that might fail**
   - Expected: Successful test cases are saved
   - Expected: Errors are displayed in expander
   - Expected: Workflow continues

---

## Testing Session Management

### Multi-Session Test

1. **Complete Phase 1 and Phase 2**
2. **Close the browser tab**
3. **Reopen the app**
   - Expected: Session state is lost (by design for MVP)
   - Expected: Can start a new project

### Reset Project Test

1. **Complete a full workflow**
2. **Click "🔄 Start New Project" in sidebar**
   - Expected: All session state is cleared
   - Expected: Returns to Phase 1
   - Expected: Previous project data remains in storage

---

## Performance Testing

### Large Document Test

1. **Upload a large document (50+ pages)**
   - Verify parsing completes without timeout
   - Check memory usage

2. **Generate many scenarios (15-20)**
   - Verify batch generation completes
   - Check for rate limiting issues

### Knowledge Folder Test

1. **Index a large knowledge folder (100+ files)**
   - Verify indexing completes
   - Check that context retrieval works

---

## Unit Test Verification

Run all unit tests to verify implementation:

```bash
pytest tests/unit/ -v
```

**Expected results:**
- All tests pass
- No errors or warnings
- Coverage includes all core functionality

---

## Common Issues and Solutions

### Issue: "AI service requires consent"
**Solution:** Set `require_consent: false` in `config/config.yaml`

### Issue: Hebrew text displays as boxes/question marks
**Solution:** Ensure your browser supports Hebrew fonts

### Issue: Export files are empty
**Solution:** Verify test cases were generated before exporting

### Issue: Regeneration doesn't create new version
**Solution:** Check that test case ID is preserved during regeneration

### Issue: Knowledge folder not found
**Solution:** Use absolute path or path relative to where you run the app

---

## Success Criteria

The application is working correctly if:

✅ All document formats (PDF, DOCX, TXT, MD) can be uploaded and parsed
✅ Chapters can be extracted, viewed, and edited
✅ Scenarios are generated with relevant names
✅ Test cases have proper structure (title, preconditions, steps, results)
✅ Bilingual support works (Hebrew and English)
✅ Versioning creates new files on regeneration
✅ JSON and CSV exports contain correct data
✅ UTF-8 encoding preserves Hebrew/English text
✅ Error handling is graceful and informative
✅ Navigation between phases works smoothly
✅ All unit tests pass

---

## Next Steps After Testing

Once testing is complete:

1. **Document any bugs found**
2. **Proceed to Phase F tasks:**
   - F1: Create default test case template
   - F2: Create sample test fixtures
   - F3: Write end-to-end integration test
   - F4: Implement basic logging sanitization
   - F5: Create README.md
   - F6: Final checkpoint

3. **Consider post-MVP enhancements** (see tasks.md)
