"""
Translation System - English to Hebrew

Strategy: Generate in English (stable), then translate to Hebrew.

Flow:
  1. Generate test case in ENGLISH (model's strength)
  2. Parse JSON (stable, well-formed)
  3. Translate to Hebrew:
     - Translate title
     - Translate all steps (action + expected)
  4. Validate (no English remains)
  5. Return Hebrew test case

Principle: Do not fight the model - use its strengths
"""
import json
import logging
import re
from typing import Optional, Tuple, List
from app.core.models import TestCase, TestStep

logger = logging.getLogger(__name__)


class EnglishToHebrewTranslator:
    """
    Translate English test cases to Hebrew.

    Strategy: Simple, reliable translation after generation.
    """

    def __init__(self, ai_connector=None):
        self.ai_connector = ai_connector
        self.translation_cache = {}

    def translate_test_case(
        self,
        test_case: TestCase,
        ai_connector=None
    ) -> Tuple[Optional[TestCase], bool, str]:
        """
        Translate test case from English to Hebrew.

        Args:
            test_case: English TestCase to translate
            ai_connector: Optional AI connector for translation

        Returns:
            Tuple of (translated_test_case, success, details)
        """
        connector = ai_connector or self.ai_connector

        if not connector:
            logger.warning("[TRANSLATOR] No AI connector available - returning English")
            return test_case, False, "no_ai_connector"

        logger.warning("=" * 80)
        logger.warning("[TRANSLATOR] Translating English test case to Hebrew")
        logger.warning(f"Title: {test_case.title}")
        logger.warning("=" * 80)

        try:
            # ===== Step 1: Translate title =====
            logger.warning("[TRANSLATOR] Translating title...")
            translated_title = self._translate_text(
                test_case.title,
                connector,
                context="test case title"
            )

            if not translated_title:
                logger.warning("⚠️ [TRANSLATOR] Title translation failed")
                return test_case, False, "title_translation_failed"

            test_case.title = translated_title

            # ===== Step 2: Translate steps =====
            logger.warning(f"[TRANSLATOR] Translating {len(test_case.test_steps)} steps...")

            for i, step in enumerate(test_case.test_steps, 1):
                # Translate action
                translated_action = self._translate_text(
                    step.action,
                    connector,
                    context=f"step {i} action"
                )

                if translated_action:
                    step.action = translated_action
                else:
                    logger.warning(f"⚠️ [TRANSLATOR] Step {i} action translation failed")

                # Translate expected
                translated_expected = self._translate_text(
                    step.expected_result,
                    connector,
                    context=f"step {i} expected result"
                )

                if translated_expected:
                    step.expected_result = translated_expected
                else:
                    logger.warning(f"⚠️ [TRANSLATOR] Step {i} expected translation failed")

            logger.warning("=" * 80)
            logger.warning("✅ [TRANSLATOR] Translation complete")
            logger.warning(f"Title: {test_case.title}")
            logger.warning("=" * 80)

            return test_case, True, "translation_successful"

        except Exception as e:
            logger.error(f"[TRANSLATOR] Translation failed: {e}")
            return test_case, False, f"translation_error: {str(e)}"

    def _strip_assistant_text(self, text: str) -> str:
        """
        CRITICAL: Remove any assistant-style commentary from translation.

        Forbidden patterns:
        - "I notice..."
        - "If you'd like..."
        - "Here is the translation..."
        - "I've translated..."
        - Any meta-commentary

        Returns:
            Clean Hebrew text only
        """
        if not text:
            return ""

        # Remove common assistant markers
        text = text.strip()

        # Remove lines starting with assistant markers
        assistant_markers = [
            "i notice", "i've", "i will", "if you'd", "if you would",
            "here is", "the translation", "i think", "i believe",
            "אני מבחין", "אנו מתרגמים", "התרגום הוא"
        ]

        lines = text.split('\n')
        filtered_lines = []

        for line in lines:
            line_lower = line.lower().strip()
            # Skip lines that start with assistant markers
            if not any(marker in line_lower for marker in assistant_markers):
                # Also skip empty lines at the start
                if filtered_lines or line.strip():
                    filtered_lines.append(line)

        # Rejoin and clean
        result = '\n'.join(filtered_lines).strip()

        # Remove any trailing meta-commentary
        if ':' in result:
            # Keep only Hebrew content, not "Hebrew: <text>" format
            parts = result.split(':')
            # Take the last meaningful part
            for i in range(len(parts) - 1, -1, -1):
                candidate = parts[i].strip()
                if candidate and not any(m in candidate.lower() for m in ["hebrew", "translation", "here"]):
                    result = candidate
                    break

        return result.strip()

    def _translate_text(
        self,
        text: str,
        ai_connector,
        context: str = "text"
    ) -> Optional[str]:
        """
        Translate single text to Hebrew.

        CRITICAL: Returns ONLY Hebrew text, strips all assistant commentary.

        Args:
            text: English text to translate
            ai_connector: AI connector
            context: Context for logging

        Returns:
            Translated Hebrew text (no assistant text) or None if failed
        """
        if not text or not text.strip():
            return ""

        # Check cache first
        cache_key = f"en_he:{text[:50]}"
        if cache_key in self.translation_cache:
            logger.debug(f"[TRANSLATOR] Using cached translation for: {text[:40]}")
            return self.translation_cache[cache_key]

        try:
            prompt = f"""Translate the following English text to Hebrew.
Return ONLY the Hebrew translation, nothing else. No introduction, no explanation.

English: {text}

Hebrew:"""

            translation = ai_connector.generate_completion(
                prompt,
                system_prompt="You are a translator. Translate English to Hebrew ONLY. Return ONLY Hebrew text. No explanations, no meta-text, no 'Here is...'. Just the Hebrew.",
                max_tokens=300
            )

            if translation and translation.strip():
                # CRITICAL: Strip assistant-style text
                clean_translation = self._strip_assistant_text(translation)

                if not clean_translation:
                    logger.warning(f"[TRANSLATOR] Translation resulted in no Hebrew text after stripping: {translation[:50]}")
                    return None

                # Cache the result
                self.translation_cache[cache_key] = clean_translation
                logger.debug(f"[TRANSLATOR] {context} translated (cleaned)")
                return clean_translation

            logger.warning(f"[TRANSLATOR] Empty translation for {context}")
            return None

        except Exception as e:
            logger.warning(f"[TRANSLATOR] Translation failed for {context}: {e}")
            return None

    def validate_hebrew_output(
        self,
        test_case: TestCase
    ) -> Tuple[bool, List[str]]:
        """
        Validate that test case is Hebrew.

        TOLERANT: Only returns False for actual English contamination,
        not for technical terms like DDL, ID, API, SQL.

        Args:
            test_case: TestCase to validate

        Returns:
            Tuple of (is_valid, english_words_found)
        """
        # Collect all text
        text_parts = [test_case.title]
        for step in test_case.test_steps:
            text_parts.append(step.action)
            text_parts.append(step.expected_result)

        combined_text = " ".join(text_parts)

        # Detect English words (with technical term exceptions)
        english_words = self._detect_english_words(combined_text)

        # TOLERANT: Only consider it invalid if we have REAL English words
        # (not technical terms)
        real_english = self._filter_technical_terms(english_words)

        is_valid = len(real_english) == 0

        if not is_valid:
            logger.warning(f"[TRANSLATOR] Real English contamination: {real_english[:5]}")
        elif english_words:
            logger.warning(f"[TRANSLATOR] Technical terms detected (acceptable): {english_words[:5]}")

        return is_valid, english_words

    def _detect_english_words(self, text: str) -> List[str]:
        """
        Detect English words (both strict and technical).

        Returns list of detected English words (up to 20).
        """
        # Pattern for common English words in test context
        pattern = r'\b([A-Za-z]{3,})\b'

        words = re.findall(pattern, text)
        english_words = []

        # Filter out Hebrew-related words
        exclusions = {
            'לך', 'את', 'על', 'כל', 'שלי', 'שלך', 'שלו', 'את',
            'כן', 'לא', 'היא', 'הוא', 'הם', 'הן', 'אני', 'אתה',
            'אתן', 'אתם', 'אנחנו', 'אנו', 'הוא', 'היא'
        }

        for word in words:
            if word.lower() not in exclusions and word.isascii():
                english_words.append(word)

        return english_words[:20]

    def _filter_technical_terms(self, words: List[str]) -> List[str]:
        """
        Filter out allowed technical terms from English word list.

        Technical terms (DDL, ID, API, SQL, etc.) are acceptable.

        Args:
            words: List of detected English words

        Returns:
            List of words that are NOT technical terms (real contamination)
        """
        allowed_technical = {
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

        return [w for w in words if w.lower() not in allowed_technical]


class TranslationStrategy:
    """
    Coordinate translation of test cases.

    Simple strategy: Always translate English → Hebrew when needed.
    """

    def __init__(self, ai_connector=None):
        self.translator = EnglishToHebrewTranslator(ai_connector)
        self.ai_connector = ai_connector

    def generate_and_translate(
        self,
        test_case: TestCase,
        language_mode: str = "english"
    ) -> Tuple[TestCase, str]:
        """
        Translate test case if needed.

        Args:
            test_case: TestCase (in English)
            language_mode: "english" or "hebrew"

        Returns:
            Tuple of (test_case, status)
        """
        # If English mode requested, return as-is
        if language_mode != "hebrew":
            logger.warning("[TRANSLATION] English mode - no translation needed")
            return test_case, "english_mode"

        # If Hebrew mode, translate
        logger.warning("[TRANSLATION] Hebrew mode - translating...")

        translated_test_case, success, details = self.translator.translate_test_case(
            test_case,
            self.ai_connector
        )

        if not success:
            logger.warning(f"[TRANSLATION] Translation failed: {details}")
            # Return as-is (fallback to English)
            return test_case, f"translation_failed: {details}"

        # Validate Hebrew output
        is_valid, english_words = self.translator.validate_hebrew_output(
            translated_test_case
        )

        if is_valid:
            logger.warning("✅ [TRANSLATION] Hebrew output validated")
            return translated_test_case, "translated_successfully"
        else:
            logger.warning(f"⚠️ [TRANSLATION] English words remain: {english_words}")
            # Return translated version anyway (best effort)
            return translated_test_case, f"translated_with_warnings: {len(english_words)} English words"


# Global instance
_translator = EnglishToHebrewTranslator()


def translate_test_case(
    test_case: TestCase,
    ai_connector=None
) -> Tuple[Optional[TestCase], bool, str]:
    """
    Convenience function: Translate test case to Hebrew.

    Args:
        test_case: English TestCase
        ai_connector: Optional AI connector

    Returns:
        (translated_test_case, success, details)
    """
    return _translator.translate_test_case(test_case, ai_connector)


def get_translator() -> EnglishToHebrewTranslator:
    """Get global translator instance."""
    return _translator
