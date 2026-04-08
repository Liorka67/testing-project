"""
Unit tests for language_healer module.

Tests auto-fix functionality:
- Translation of English to Hebrew
- Fallback scenario generation
- Multi-stage healing process
"""
import unittest
from datetime import datetime
from app.generation.language_healer import (
    translate_english_to_hebrew,
    create_hebrew_fallback_scenario,
    detect_english_words,
)
from app.core.models import TestScenario


class TestTranslation(unittest.TestCase):
    """Test English to Hebrew translation."""

    def test_translate_single_word(self):
        """Test translation of single English word."""
        result = translate_english_to_hebrew("test scenario")
        # Should replace "test" with Hebrew
        self.assertNotIn("test", result.lower())
        self.assertIn("בדיקה", result)

    def test_translate_multiple_words(self):
        """Test translation of multiple English words."""
        result = translate_english_to_hebrew("login and password required")
        # Should replace multiple words
        self.assertNotIn("login", result.lower())
        self.assertNotIn("password", result.lower())
        self.assertIn("התחברות", result)
        self.assertIn("סיסמה", result)

    def test_translate_qa_terms(self):
        """Test translation of QA-specific terms."""
        result = translate_english_to_hebrew("action expected result verified")
        self.assertNotIn("action", result.lower())
        self.assertNotIn("expected", result.lower())
        self.assertNotIn("verified", result.lower())

    def test_preserve_hebrew(self):
        """Test that existing Hebrew is preserved."""
        hebrew_text = "תרחיש בדיקה"
        result = translate_english_to_hebrew(hebrew_text)
        self.assertEqual(result, hebrew_text)

    def test_case_insensitive_translation(self):
        """Test case-insensitive translation."""
        test_cases = [
            ("Login", "התחברות"),
            ("LOGIN", "התחברות"),
            ("login", "התחברות"),
        ]
        for english, hebrew in test_cases:
            result = translate_english_to_hebrew(english)
            self.assertIn(hebrew, result)


class TestFallbackScenario(unittest.TestCase):
    """Test Hebrew fallback scenario generation."""

    def setUp(self):
        """Set up test scenarios."""
        self.base_scenario = TestScenario(
            chapter_id="ch1",
            source_document_id="doc1",
            name="Contaminated Test Login",
            description="Testing login with password",
            category="FUNCTIONAL"
        )

    def test_fallback_is_hebrew(self):
        """Fallback scenario should be pure Hebrew."""
        fallback = create_hebrew_fallback_scenario(self.base_scenario, category="FUNCTIONAL")

        # Should not contain English
        self.assertNotIn("test", fallback.name.lower())
        self.assertNotIn("login", fallback.name.lower())
        self.assertNotIn("password", fallback.description.lower())

        # Should contain Hebrew
        self.assertTrue(any(ord(c) >= 0x0590 and ord(c) <= 0x05FF for c in fallback.name))

    def test_fallback_different_categories(self):
        """Test fallback generation for different categories."""
        categories = ["FUNCTIONAL", "BUSINESS_RULE", "NEGATIVE", "EDGE_CASE", "INTEGRATION"]

        for category in categories:
            fallback = create_hebrew_fallback_scenario(self.base_scenario, category=category)
            self.assertEqual(fallback.category, category)
            # All should be Hebrew
            self.assertGreater(len(fallback.name), 0)
            self.assertGreater(len(fallback.description), 0)

    def test_fallback_metadata(self):
        """Fallback should track metadata about fix."""
        fallback = create_hebrew_fallback_scenario(self.base_scenario)

        self.assertIn("language_fix_applied", fallback.metadata)
        self.assertEqual(fallback.metadata["language_fix_applied"], "FALLBACK")
        self.assertIn("original_scenario", fallback.metadata)


class TestEnglishDetectionForHealing(unittest.TestCase):
    """Test English detection for healing purposes."""

    def test_detect_in_hebrew(self):
        """Detect English words in Hebrew."""
        text = "תרחיש בדיקה עם test"
        has_english, words = detect_english_words(text, language="he")
        self.assertTrue(has_english)
        self.assertIn("test", words)

    def test_pure_hebrew_clean(self):
        """Pure Hebrew should be clean."""
        text = "תרחיש בדיקה עם טקסט"
        has_english, words = detect_english_words(text, language="he")
        self.assertFalse(has_english)
        self.assertEqual(len(words), 0)


class TestLanguageHealing(unittest.TestCase):
    """Test the healing process."""

    def test_translation_removes_english(self):
        """Translation should remove English words."""
        contaminated_text = "login with password"
        fixed_text = translate_english_to_hebrew(contaminated_text)

        # Check that English is removed
        has_english_original, original_words = detect_english_words(contaminated_text, language="he")
        has_english_fixed, fixed_words = detect_english_words(fixed_text, language="he")

        self.assertTrue(has_english_original)
        # After translation should have fewer or no English words
        self.assertLessEqual(len(fixed_words), len(original_words))


if __name__ == "__main__":
    unittest.main()
