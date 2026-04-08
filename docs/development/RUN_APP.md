# Running the Matrix Manual Testing Development App

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Streamlit App

```bash
streamlit run app/ui/streamlit_app.py
```

The app will open automatically in your default browser at `http://localhost:8501`

## What You Can Do

### Phase 1: Document Upload & Chapter Review

1. **Upload a requirement document** (PDF, DOCX, TXT, or Markdown)
2. **Review extracted chapters** - The app automatically extracts chapters from your document
3. **Edit chapters** with these operations:
   - ✏️ **Rename** - Change chapter name
   - 🗑️ **Remove** - Delete a chapter
   - 🔗 **Merge with Next** - Combine two consecutive chapters
   - ➕ **Add New Chapter** - Manually add a chapter
4. **Save chapters** to storage
5. **Proceed to Phase 2** (coming soon)

## Supported File Formats

- **PDF** (.pdf) - Extracts text and attempts to identify headings
- **DOCX** (.docx) - Uses heading styles (Heading 1, Heading 2, etc.)
- **TXT** (.txt) - Plain text files
- **Markdown** (.md) - Parses Markdown heading syntax (# ## ###)

## Bilingual Support

The app fully supports both **Hebrew** and **English** content:
- Upload documents in either language
- Chapter names and content display correctly
- All editing operations preserve Unicode characters

## Storage Location

Chapters are saved to: `./output_store/projects/{project_id}/chapters/`

## Troubleshooting

### App won't start
- Make sure all dependencies are installed: `pip install -r requirements.txt`
- Check that you're in the project root directory

### Document parsing fails
- Verify the file format is supported
- For PDFs, ensure the file is not password-protected
- For DOCX, ensure the file is not corrupted

### Hebrew text displays incorrectly
- This should not happen as the app uses UTF-8 encoding
- If you see issues, please report them

## Next Steps

After Phase 1 is complete:
- **Phase 2**: Generate test scenarios from selected chapters
- **Phase 3**: Generate detailed test cases from scenarios
- **Export**: Export test cases to JSON or CSV

## Need Help?

Check the sidebar for:
- Current phase indicator
- Project information
- Reset button to start over
