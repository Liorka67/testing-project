"""
JSON Response Recovery System

Ensures JSON parsing never breaks the system.
Attempts intelligent recovery before fallback.

Flow:
  1. Try json.loads() directly
  2. If fails: attempt to fix response
     - Remove markdown code blocks (```json)
     - Remove prefix/suffix text
     - Extract first JSON array
  3. Retry json.loads()
  4. If still fails: fallback to structured generation
"""
import json
import logging
import re
from typing import Any, Optional, Tuple, List
from app.generation.json_cleaner import clean_json_response

logger = logging.getLogger(__name__)


class JSONRecoverySystem:
    """
    Intelligent JSON recovery without breaking the system.

    Never raises exceptions - always returns valid data.
    """

    def __init__(self, max_recovery_attempts: int = 3):
        self.max_recovery_attempts = max_recovery_attempts
        self.recovery_methods_used = []

    def recover_json(
        self,
        response: str,
        context: str = "unknown"
    ) -> Tuple[Optional[Any], bool, str]:
        """
        Attempt to recover valid JSON from response.

        Args:
            response: Raw response from AI
            context: What was being generated (for logging)

        Returns:
            Tuple of (parsed_data, success, recovery_method)
            - parsed_data: Parsed JSON if successful, None otherwise
            - success: Whether recovery succeeded
            - recovery_method: Which method worked (or "none")
        """
        if not response or not response.strip():
            logger.error("[JSON RECOVERY] Empty response received")
            return None, False, "empty_response"

        logger.warning("=" * 80)
        logger.warning("[JSON RECOVERY] STARTING JSON RECOVERY SEQUENCE")
        logger.warning(f"Context: {context}")
        logger.warning(f"Response length: {len(response)} chars")
        logger.warning("=" * 80)

        # ===== ATTEMPT 1: Direct parse =====
        logger.warning("[JSON RECOVERY] Attempt 1: Direct json.loads()")
        parsed = self._attempt_direct_parse(response)
        if parsed is not None:
            logger.warning("✅ [JSON RECOVERY] SUCCESS via direct parse")
            return parsed, True, "direct_parse"

        # ===== ATTEMPT 2: Remove markdown code blocks =====
        logger.warning("[JSON RECOVERY] Attempt 2: Remove markdown code blocks")
        cleaned = self._remove_markdown_blocks(response)
        if cleaned != response:
            parsed = self._attempt_direct_parse(cleaned)
            if parsed is not None:
                logger.warning("✅ [JSON RECOVERY] SUCCESS via markdown removal")
                return parsed, True, "markdown_removal"

        # ===== ATTEMPT 3: Extract first JSON array =====
        logger.warning("[JSON RECOVERY] Attempt 3: Extract first JSON array")
        extracted = self._extract_first_json_array(response)
        if extracted:
            parsed = self._attempt_direct_parse(extracted)
            if parsed is not None:
                logger.warning("✅ [JSON RECOVERY] SUCCESS via array extraction")
                return parsed, True, "array_extraction"

        # ===== ATTEMPT 4: Aggressive cleanup =====
        logger.warning("[JSON RECOVERY] Attempt 4: Aggressive cleanup")
        aggressive = self._aggressive_cleanup(response)
        if aggressive != response:
            parsed = self._attempt_direct_parse(aggressive)
            if parsed is not None:
                logger.warning("✅ [JSON RECOVERY] SUCCESS via aggressive cleanup")
                return parsed, True, "aggressive_cleanup"

        # ===== ATTEMPT 5: Extract any JSON object/array =====
        logger.warning("[JSON RECOVERY] Attempt 5: Extract any JSON structure")
        extracted_any = self._extract_any_json(response)
        if extracted_any:
            parsed = self._attempt_direct_parse(extracted_any)
            if parsed is not None:
                logger.warning("✅ [JSON RECOVERY] SUCCESS via JSON extraction")
                return parsed, True, "json_extraction"

        # ===== ALL ATTEMPTS FAILED =====
        logger.warning("=" * 80)
        logger.warning("❌ [JSON RECOVERY] All recovery attempts failed")
        logger.warning(f"Response preview: {response[:200]}")
        logger.warning("Falling back to structured generation")
        logger.warning("=" * 80)

        return None, False, "recovery_failed"

    def _attempt_direct_parse(self, text: str) -> Optional[Any]:
        """
        Attempt direct JSON parsing with markdown cleaning.

        Returns:
            Parsed JSON or None if failed
        """
        try:
            # Clean markdown before parsing
            text = self._clean_markdown_from_json(text)
            return json.loads(text.strip())
        except (json.JSONDecodeError, ValueError):
            return None

    def _clean_markdown_from_json(self, response: str) -> str:
        """
        Clean markdown wrapping from JSON response.

        Uses the global clean_json_response function.

        Args:
            response: Raw response that may contain markdown

        Returns:
            Cleaned JSON string ready for parsing
        """
        return clean_json_response(response)

    def _remove_markdown_blocks(self, text: str) -> str:
        """
        Remove markdown code block markers.

        Handles:
          ```json ... ```
          ```
          ... ```
          And backtick-wrapped JSON
        """
        logger.debug("[JSON RECOVERY] Removing markdown blocks")

        text = text.strip()

        # Remove markdown code blocks: ```json...``` or ```...```
        text = re.sub(r'```\s*(json)?\s*(.*?)\s*```', r'\2', text, flags=re.DOTALL)

        # Remove backtick wrapping if present
        if text.startswith('`') and text.endswith('`'):
            # Try splitting on backticks (handles single backticks)
            parts = text.split('`')
            # Find the middle part (usually at index 1 if `...(content)...``)
            if len(parts) >= 2:
                # If odd number of parts, take everything between first and last backtick
                middle = ''.join(parts[1:-1])
                if middle.strip():
                    text = middle

        # Remove optional "json" prefix
        text = re.sub(r'^\s*json\s*', '', text, flags=re.IGNORECASE)

        return text.strip()

    def _extract_first_json_array(self, text: str) -> Optional[str]:
        """
        Extract first JSON array [...] from response.

        Returns:
            First complete JSON array or None
        """
        logger.debug("[JSON RECOVERY] Extracting first JSON array")

        # Find first [ character
        start = text.find('[')
        if start == -1:
            logger.debug("No [ found")
            return None

        # Find matching ] using simple brace counting
        depth = 0
        in_string = False
        escape_next = False

        for i in range(start, len(text)):
            char = text[i]

            if escape_next:
                escape_next = False
                continue

            if char == '\\':
                escape_next = True
                continue

            if char == '"' and not escape_next:
                in_string = not in_string
                continue

            if not in_string:
                if char == '[':
                    depth += 1
                elif char == ']':
                    depth -= 1
                    if depth == 0:
                        extracted = text[start:i+1]
                        logger.debug(f"Extracted array: {extracted[:50]}...")
                        return extracted

        logger.debug("Could not find matching ]")
        return None

    def _aggressive_cleanup(self, text: str) -> str:
        """
        Aggressively clean response.

        - Remove leading text before JSON
        - Remove trailing text after JSON
        - Keep only JSON content
        """
        logger.debug("[JSON RECOVERY] Performing aggressive cleanup")

        # Remove common prefixes
        prefixes = [
            "Here's the JSON:",
            "Here's your JSON:",
            "The JSON is:",
            "JSON array:",
            "Response:",
            "Here's the test case:",
            "Here's the scenario:",
        ]

        for prefix in prefixes:
            if text.lower().startswith(prefix.lower()):
                text = text[len(prefix):].strip()
                logger.debug(f"Removed prefix: {prefix}")

        # Remove common suffixes
        suffixes = [
            "\n\nNote:",
            "\n\nPlease note:",
            "\n\nLet me know",
            "\n\nFeel free",
            "\n\nYou can",
        ]

        for suffix in suffixes:
            if suffix.lower() in text.lower():
                idx = text.lower().rfind(suffix.lower())
                if idx > 0:
                    text = text[:idx]
                    logger.debug(f"Removed suffix: {suffix}")

        return text.strip()

    def _extract_any_json(self, text: str) -> Optional[str]:
        """
        Extract any JSON structure (array or object).

        Tries to find balanced JSON structure.
        """
        logger.debug("[JSON RECOVERY] Extracting any JSON structure")

        # Try array first
        array_match = self._extract_first_json_array(text)
        if array_match:
            return array_match

        # Try object
        start = text.find('{')
        if start == -1:
            logger.debug("No { found")
            return None

        # Find matching } using simple brace counting
        depth = 0
        in_string = False
        escape_next = False

        for i in range(start, len(text)):
            char = text[i]

            if escape_next:
                escape_next = False
                continue

            if char == '\\':
                escape_next = True
                continue

            if char == '"' and not escape_next:
                in_string = not in_string
                continue

            if not in_string:
                if char == '{':
                    depth += 1
                elif char == '}':
                    depth -= 1
                    if depth == 0:
                        extracted = text[start:i+1]
                        logger.debug(f"Extracted object: {extracted[:50]}...")
                        return extracted

        logger.debug("Could not find matching }")
        return None

    def get_recovery_report(self) -> dict:
        """
        Get detailed recovery report.

        Returns:
            Dict with recovery statistics
        """
        return {
            "recovery_methods_used": self.recovery_methods_used,
            "total_recoveries": len(self.recovery_methods_used),
            "success_count": sum(1 for m in self.recovery_methods_used if m != "failed")
        }


# Global instance
_recovery_system = JSONRecoverySystem()


def recover_json(response: str, context: str = "unknown") -> Tuple[Optional[Any], bool, str]:
    """
    Convenience function: Recover JSON from response.

    Args:
        response: Raw AI response
        context: What was being generated

    Returns:
        (parsed_data, success, recovery_method)
    """
    return _recovery_system.recover_json(response, context)


def get_recovery_system() -> JSONRecoverySystem:
    """Get global recovery system instance."""
    return _recovery_system


# Export clean_json_response for backward compatibility
__all__ = ['recover_json', 'get_recovery_system', 'JSONRecoverySystem', 'clean_json_response']
