"""
Unit tests for language_validator module.

Tests the detection of English contamination in Hebrew text,
validation of scenarios for language compliance.
"""
import unittest
from app.generation.language_validator import (
    detect_english_words,
    validate_hebrew_output,
    validate_english_output,
    validate_scenario_language,
    get_language_instruction,
)


class TestEnglishDetection(unittest.TestCase):
    """Test English word detection in Hebrew text."""

    def test_pure_hebrew_no_english(self):
        """Pure Hebrew text should have no English contamination."""
        text = "תרחיש בדיקה עם טקסט מלא בעברית"
        has_english, words = detect_english_words(text, language="he")
        self.assertFalse(has_english, "Pure Hebrew should not detect English")
        self.assertEqual(len(words), 0, "Should find no English words")

    def test_hebrew_with_single_english_word(self):
        """Hebrew text with one English word should be detected."""
        text = "תרחיש בדיקה עם המילה test בעברית"
        has_english, words = detect_english_words(text, language="he")
        self.assertTrue(has_english, "Should detect English word 'test'")
        self.assertIn("test", words, "Should identify 'test' as English")

    def test_hebrew_with_multiple_english_words(self):
        """Hebrew text with multiple English words should be detected."""
        text = "The user clicks the button and submits the form בעברית"
        has_english, words = detect_english_words(text, language="he")
        self.assertTrue(has_english, "Should detect multiple English words")
        self.assertGreater(len(words), 3, "Should detect several English words")

    def test_english_mode_no_validation(self):
        """English mode should not trigger validation."""
        text = "Any text in English mode"
        has_english, words = detect_english_words(text, language="en")
        self.assertFalse(has_english, "English mode should not validate for English words")

    def test_hebrew_text_with_common_qa_words(self):
        """Test detection of common QA terms in Hebrew text."""
        text = "בדיקה של login ו logout בעברית"
        has_english, words = detect_english_words(text, language="he")
        self.assertTrue(has_english, "Should detect 'login' and 'logout'")
        self.assertIn("login", words, "Should identify 'login'")
        self.assertIn("logout", words, "Should identify 'logout'")


class TestHebrewValidation(unittest.TestCase):
    """Test validation of Hebrew output."""

    def test_pure_hebrew_validation(self):
        """Pure Hebrew text should pass validation."""
        text = "תרחיש בדיקה עם תיאור מלא בעברית"
        is_valid, error = validate_hebrew_output(text)
        self.assertTrue(is_valid, "Pure Hebrew should be valid")
        self.assertIsNone(error, "Should have no error message")

    def test_hebrew_with_english_fails(self):
        """Hebrew text with English should fail validation."""
        text = "תרחיש בדיקה עם המילה login בעברית"
        is_valid, error = validate_hebrew_output(text)
        self.assertFalse(is_valid, "Hebrew with English should fail")
        self.assertIsNotNone(error, "Should have error message")
        self.assertIn("login", error, "Error should mention the English word")

    def test_english_only_fails_hebrew_validation(self):
        """English-only text should fail Hebrew validation."""
        text = "Test scenario with only English text"
        is_valid, error = validate_hebrew_output(text)
        self.assertFalse(is_valid, "English-only should fail Hebrew validation")

    def test_empty_text_fails(self):
        """Empty Hebrew text should fail validation."""
        text = ""
        is_valid, error = validate_hebrew_output(text)
        self.assertFalse(is_valid, "Empty text should fail")


class TestScenarioValidation(unittest.TestCase):
    """Test full scenario validation."""

    def test_hebrew_scenario_valid(self):
        """Valid Hebrew scenario should pass."""
        is_valid, errors = validate_scenario_language(
            scenario_name="תרחיש בדיקה להתחברות",
            description="בדיקה של התחברות למערכת עם פרטים נכונים",
            steps=["הזן שם משתמש", "הזן סיסמה", "לחץ על כפתור ההתחברות"],
            language="he"
        )
        self.assertTrue(is_valid, "Valid Hebrew scenario should pass")
        self.assertEqual(len(errors), 0, "Should have no errors")

    def test_hebrew_scenario_with_english_fails(self):
        """Hebrew scenario with English should fail."""
        is_valid, errors = validate_scenario_language(
            scenario_name="תרחיש login בעברית",
            description="בדיקה של התחברות",
            steps=["הזן email", "הזן password"],
            language="he"
        )
        self.assertFalse(is_valid, "Should detect English contamination")
        self.assertGreater(len(errors), 0, "Should have error messages")

    def test_english_scenario_valid(self):
        """Valid English scenario should pass."""
        is_valid, errors = validate_scenario_language(
            scenario_name="Test Login Scenario",
            description="Testing login with valid credentials",
            steps=["Enter username", "Enter password", "Click Login"],
            language="en"
        )
        self.assertTrue(is_valid, "Valid English scenario should pass")


class TestLanguageInstructions(unittest.TestCase):
    """Test language instruction generation."""

    def test_hebrew_instruction(self):
        """Hebrew instruction should contain Hebrew requirements."""
        instruction = get_language_instruction("he")
        self.assertIn("Hebrew", instruction, "Should mention Hebrew")
        self.assertIn("100%", instruction, "Should mention 100% requirement")
        self.assertIn("פעולה", instruction, "Should mention Hebrew labels")

    def test_english_instruction(self):
        """English instruction should contain English requirements."""
        instruction = get_language_instruction("en")
        self.assertIn("English", instruction, "Should mention English")
        self.assertIn("professional", instruction, "Should mention professional")

    def test_auto_instruction(self):
        """Auto mode should have generic instruction."""
        instruction = get_language_instruction("auto")
        self.assertIn("professional", instruction, "Should mention professional")
        self.assertNotIn("Hebrew", instruction, "Should not mandate Hebrew")


if __name__ == "__main__":
    unittest.main()
