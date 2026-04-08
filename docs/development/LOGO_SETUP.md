# Matrix Logo Setup Instructions

## Quick Setup

To add your actual Matrix logo to the Streamlit app:

1. **Save your original Matrix logo image** in the `app/ui/assets/` directory as:
   - `matrix_logo.png` (recommended)
   - `matrix_logo.jpg` or `matrix_logo.jpeg` (also supported)

2. **Replace the placeholder file**: The app will automatically detect and use your logo file when you restart Streamlit.

3. **Restart the Streamlit app** to see the changes:
   ```bash
   streamlit run app/ui/streamlit_app.py
   ```

## Logo Size Adjustment

To change the logo size, modify the `width` parameter in `app/ui/streamlit_app.py` (around line 125):

```python
st.image(logo_path, width=150)  # Change 150 to desired width in pixels
```

**Size recommendations:**
- **Small**: 100px width
- **Medium**: 150px width (current)
- **Large**: 200px width

**Note**: The aspect ratio is automatically preserved - only specify width, and height will scale proportionally.

## Current Implementation

- **Location**: Main app header, left side
- **Layout**: Logo in left column (2/7 width), title in right column (5/7 width)
- **Aspect ratio**: Automatically preserved
- **Supported formats**: PNG, JPG, JPEG
- **Fallback**: "🏢 Matrix" text if logo file not found

## File Structure

```
app/ui/assets/
├── matrix_logo.png          # Your actual Matrix logo (replace placeholder)
├── README.md               # Detailed documentation
└── (backup formats)        # matrix_logo.jpg, matrix_logo.jpeg (optional)
```

The app automatically tries multiple file formats and uses the first one found.