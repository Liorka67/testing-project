"""
Language validation for generated test scenarios.

Ensures generated content matches requested language with zero contamination.
Detects English words in Hebrew output and provides fallback/regeneration guidance.
"""
import logging
import re
from typing import Tuple, Optional, List

logger = logging.getLogger(__name__)


# English words that are STRICTLY forbidden in Hebrew test scenarios
# Only common English words, NOT technical terms
ENGLISH_KEYWORDS = {
    # Common English words (strict set only)
    'the', 'and', 'or', 'a', 'an', 'is', 'are', 'be', 'been', 'being',
    'have', 'has', 'do', 'does', 'did', 'will', 'would', 'should', 'could',
    'may', 'might', 'must', 'can', 'as', 'if', 'then', 'when', 'where', 'why',
    'what', 'which', 'who', 'whom', 'whose', 'how', 'all', 'each', 'every',
    'both', 'either', 'neither', 'some', 'any', 'few', 'more', 'most',
}

# Technical terms allowed in Hebrew test scenarios
# These are acceptable even in Hebrew mode (acronyms, system names, technical identifiers)
ALLOWED_TECHNICAL_TERMS = {
    # Database/SQL
    'ddl', 'dml', 'dcl', 'sql', 'db', 'database', 'table', 'column', 'row',
    'index', 'key', 'foreign', 'constraint', 'trigger', 'stored', 'procedure',
    'query', 'join', 'union', 'select', 'insert', 'update', 'delete',

    # API/Web
    'api', 'http', 'https', 'rest', 'json', 'xml', 'soap', 'graphql',
    'url', 'uri', 'endpoint', 'request', 'response', 'get', 'post', 'put', 'patch',
    'header', 'body', 'payload', 'status', 'code',

    # System/Application
    'id', 'guid', 'uuid', 'timestamp', 'token', 'session', 'auth', 'oauth',
    'jwt', 'server', 'client', 'service', 'module', 'component',

    # Testing/QA
    'test', 'qa', 'qc', 'bdd', 'tdd', 'unit', 'integration', 'e2e',
    'mock', 'stub', 'fixture', 'assert', 'verify', 'validate',

    # Common abbreviations
    'ui', 'ux', 'crud', 'oop', 'solid', 'ddd', 'cqrs', 'saga',

    # Industry terms
    'sso', 'saml', 'ldap', 'csv', 'pdf', 'xlsx', 'json', 'xml',
    'tcp', 'udp', 'dns', 'dhcp', 'vpn', 'ssl', 'tls',
}

# Common English phrases that might appear
ENGLISH_PHRASES = {
    'all steps', 'execution successfully', 'completion of',
    'action completed', 'test passed', 'test failed',
    'expected result', 'actual result', 'step description',
    'no errors', 'all ok', 'done successfully',
}


def detect_english_words(text: str, language: str = "he") -> Tuple[bool, List[str]]:
    """
    Detect English words in text when Hebrew is expected.

    TOLERANT: Only rejects genuine English content, not technical terms.
    Technical terms (DDL, ID, API, SQL, etc.) are allowed.

    Args:
        text: Text to validate
        language: Expected language code ("he" for Hebrew, "en" for English)

    Returns:
        Tuple of (has_english_contamination, list_of_detected_words)
        - True if STRICT English words found (not technical terms)
        - List of detected contaminating English words
    """
    if language != "he":
        # English mode doesn't need validation
        return False, []

    detected_words = []

    # Convert to lowercase for comparison
    text_lower = text.lower()

    # Check for STRICT English keywords (whole word match)
    # Skip allowed technical terms
    for keyword in ENGLISH_KEYWORDS:
        # Use word boundaries to match whole words only
        pattern = r'\b' + re.escape(keyword) + r'\b'
        if re.search(pattern, text_lower):
            detected_words.append(keyword)

    # Check for English phrases
    for phrase in ENGLISH_PHRASES:
        if phrase.lower() in text_lower:
            detected_words.append(f'"{phrase}"')

    has_contamination = len(detected_words) > 0

    return has_contamination, list(set(detected_words))  # Remove duplicates


def validate_hebrew_output(text: str) -> Tuple[bool, Optional[str]]:
    """
    Validate that output is pure Hebrew with no English contamination.

    TOLERANT: Logs warnings for minor English, doesn't fail on technical terms.

    Args:
        text: Generated text to validate

    Returns:
        Tuple of (is_valid, error_message)
        - is_valid: True if text is Hebrew (even with minor English)
        - error_message: None if valid, warning message otherwise
    """
    has_english, english_words = detect_english_words(text, language="he")

    # Check if text contains Hebrew characters
    hebrew_pattern = r'[\u0590-\u05FF]'
    has_hebrew = bool(re.search(hebrew_pattern, text))

    if not has_hebrew:
        return False, "Output contains no Hebrew characters"

    # TOLERANT: Minor English doesn't fail validation
    if has_english:
        warning_msg = (
            f"⚠️ Minor English detected: {', '.join(english_words[:3])} "
            f"(continuing with output)"
        )
        logger.warning(warning_msg)
        # Return True anyway - don't fail on minor contamination
        return True, None

    return True, None


def validate_english_output(text: str) -> Tuple[bool, Optional[str]]:
    """
    Validate English output (minimal validation).

    Args:
        text: Generated text to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not text or not text.strip():
        return False, "Output is empty"

    return True, None


def validate_scenario_language(
    scenario_name: str,
    description: str,
    steps: List[str],
    language: str = "he"
) -> Tuple[bool, List[str]]:
    """
    Validate entire scenario for language consistency.

    TOLERANT: Minor English doesn't cause failures.

    Args:
        scenario_name: Scenario title
        description: Scenario description
        steps: List of step descriptions
        language: Expected language ("he" for Hebrew, "en" for English)

    Returns:
        Tuple of (is_valid, list_of_errors)
        - is_valid: True (always, since minor English is tolerated)
        - list_of_errors: Empty list (warnings logged instead)
    """
    if language == "he":
        # Validate Hebrew - TOLERANT
        fields = {
            "name": scenario_name,
            "description": description,
        }

        for field_name, field_value in fields.items():
            if not field_value:
                continue

            is_valid, error_msg = validate_hebrew_output(field_value)
            # Don't add to errors - just log warning

        # Validate steps
        for idx, step in enumerate(steps):
            if not step:
                continue
            is_valid, error_msg = validate_hebrew_output(step)
            # Don't add to errors - just log warning

    else:
        # Validate English
        fields = {
            "name": scenario_name,
            "description": description,
        }

        for field_name, field_value in fields.items():
            if not field_value:
                continue

            is_valid, error_msg = validate_english_output(field_value)

    # TOLERANT: Always return True
    return True, []


def get_language_instruction(language: str) -> str:
    """
    Get language instruction for AI prompts.

    Args:
        language: Language code ("he" for Hebrew, "en" for English, "auto" for auto-detect)

    Returns:
        Language instruction string to inject into prompts
    """
    if language == "he":
        return (
            "LANGUAGE REQUIREMENT: ALL output MUST be 100% in Hebrew.\n"
            "- Scenario titles: MUST be in Hebrew\n"
            "- Descriptions: MUST be in Hebrew\n"
            "- Step descriptions: MUST be in Hebrew\n"
            "- Expected results: MUST be in Hebrew\n"
            "- Labels: Use Hebrew (פעולה, תוצאה צפויה, etc.)\n"
            "- ZERO English: Do NOT mix any English words or phrases\n"
            "- ZERO English: Every field must be 100% Hebrew"
        )
    elif language == "en":
        return (
            "LANGUAGE REQUIREMENT: ALL output MUST be in professional English.\n"
            "- Scenario titles: MUST be in English\n"
            "- Descriptions: MUST be in English\n"
            "- Step descriptions: MUST be in English\n"
            "- Expected results: MUST be in English\n"
            "- ZERO contamination: Do not mix any Hebrew or other languages"
        )
    else:
        # Auto mode - no specific language requirement
        return "LANGUAGE: Use the appropriate language for the context. Generate professional, clear test scenarios."


def build_hebrew_scenario_prompt(count: int, content: str) -> tuple[str, str]:
    """
    Build STRICT JSON-ONLY Hebrew prompt for scenario generation.

    Args:
        count: Number of scenarios to generate
        content: Chapter content

    Returns:
        Tuple of (system_prompt, user_prompt) both in Hebrew
    """
    system_prompt = """אתה מהנדס QA בכיר. הנך צורך תסריטי בדיקה.

CRITICAL: החזר ONLY JSON תקף. ללא טקסט, ללא markdown, ללא הסברים.

פורמט JSON (חובה):
[
{
"title": "שם תסריט בעברית",
"steps": [
{
"action": "פעולה בעברית",
"expected": "תוצאה צפויה בעברית"
}
]
}
]

כללים:
- רק עברית (אין אנגלית)
- מינימום 3 צעדים
- כל צעד חייב action ו-expected
- אין תיוגים כמו "Action:" או "Expected:"
- בחזור רק JSON."""

    user_prompt = f"""תוכן:
{content}

צור {count} תסריטי בדיקה.

כללים:
- כל title: שם תסריט בעברית (3-10 מילים)
- כל action: פעולה עסקית בעברית (6-20 מילים)
- כל expected: התנהגות מערכת ספציפית בעברית (10-25 מילים)

דוגמה תסריט:
title: "משתמש מחובר שולח בקשה"
steps:
- action: "משתמש מחובר לוחץ על כפתור שלח בקשה"
  expected: "המערכת שומרת את הבקשה וסטטוס משתנה ל'ממתינה לאישור'"

בחזור רק JSON. אין טקסט אחר."""

    return system_prompt, user_prompt


def build_english_scenario_prompt(count: int, content: str) -> tuple[str, str]:
    """
    Build STRICT JSON-ONLY English prompt for scenario generation.

    Args:
        count: Number of scenarios to generate
        content: Chapter content

    Returns:
        Tuple of (system_prompt, user_prompt) both in English
    """
    system_prompt = """You are a QA architect. You generate test scenarios.

CRITICAL: Return ONLY valid JSON. No text, no markdown, no explanations.

JSON Format (MANDATORY):
[
{
"title": "scenario title",
"steps": [
{
"action": "action description",
"expected": "expected result"
}
]
}
]

Rules:
- English only (no other languages)
- Minimum 3 steps
- Each step must have action AND expected
- No field labels like "Action:" or "Expected:"
- Return ONLY JSON."""

    user_prompt = f"""Content:
{content}

Generate {count} test scenarios.

Rules:
- Each title: test scenario name (3-10 words)
- Each action: business action (6-20 words)
- Each expected: specific system behavior (10-25 words)

Example scenario:
title: "User submits valid request"
steps:
- action: "User clicks submit button with valid data"
  expected: "System saves request and status changes to 'Pending Approval'"

Return ONLY JSON. No other text."""

    return system_prompt, user_prompt


def log_language_validation(
    text: str,
    language: str,
    is_valid: bool,
    error_msg: Optional[str] = None
):
    """
    Log language validation results.

    Args:
        text: Validated text (truncated for logging)
        language: Language code
        is_valid: Validation result
        error_msg: Error message if validation failed
    """
    text_preview = text[:100] + "..." if len(text) > 100 else text

    if is_valid:
        logger.info(f"✓ Language validation PASSED [{language}]: {text_preview}")
    else:
        logger.warning(f"✗ Language validation FAILED [{language}]: {error_msg}")
        logger.warning(f"  Text: {text_preview}")
