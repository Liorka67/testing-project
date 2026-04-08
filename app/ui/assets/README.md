# UI Assets

## Matrix Logo

The Matrix logo is displayed in the main application header.

### Current Logo
- **File**: `matrix_logo.png` (or .jpg/.jpeg)
- **Format**: PNG/JPG (bitmap image formats)
- **Display width**: 150px (height scales automatically to preserve aspect ratio)
- **Usage**: Displayed in left column of main header

### Replacing the Logo

To replace with your actual Matrix logo:

1. **Save your original logo** as `matrix_logo.png` in this directory
2. **Alternative formats**: `matrix_logo.jpg` or `matrix_logo.jpeg` also supported
3. **Restart Streamlit**: The app will automatically detect and use your logo

### Adjusting Logo Size

To change the logo size, modify the `width` parameter in `app/ui/streamlit_app.py` (around line 125):

```python
st.image(logo_path, width=150)  # Change 150 to desired width in pixels
```

**Important**: Only specify width - height will scale automatically to preserve the original aspect ratio.

### Supported Formats
- **PNG** (recommended - supports transparency)
- **JPG/JPEG** (good for photos)
- **Note**: SVG removed to ensure original logo quality

### Layout Details
- **Column ratio**: 2:5 (logo column : title column)
- **Aspect ratio**: Always preserved
- **Fallback**: "🏢 Matrix" text if logo file not found
- **Error handling**: Graceful fallback if image loading fails

The app automatically tries multiple file formats in order: PNG, JPG, JPEG.