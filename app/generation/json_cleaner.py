"""
JSON cleaning utilities for markdown-wrapped JSON responses.

Handles both pure JSON and markdown-wrapped JSON:
- ```json ... ```
- ``` ... ```
- `...` or `` ... ``
- "json" prefix
"""


def clean_json_response(text: str) -> str:
    """
    Clean JSON response by removing markdown wrapping and prefixes.

    Handles both pure JSON and markdown-wrapped JSON.

    Args:
        text: Raw response that may contain markdown

    Returns:
        Cleaned JSON string ready for parsing
    """
    text = text.strip()

    # Remove markdown code blocks: ```json...``` or ```...```
    if text.startswith('```'):
        parts = text.split('```')
        if len(parts) >= 3:
            text = parts[1]  # Get middle part between first and second ```
        else:
            text = parts[-1] if len(parts) > 1 else text

    # Remove backtick wrapping: `...`, `` ... ``, or similar
    text = text.strip()
    while text and text.startswith('`') and text.endswith('`'):
        # Remove outer backticks
        text = text[1:-1].strip()
        # Stop if we've reached actual JSON
        if text and text[0] in ('{', '['):
            break

    # Remove optional "json" prefix
    text = text.strip()
    if text.lower().startswith('json'):
        text = text[4:].strip()

    return text.strip()
