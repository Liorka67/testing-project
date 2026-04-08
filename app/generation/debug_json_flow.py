"""
CRITICAL DEBUG: JSON Output Flow Verification

This module enforces strict JSON-only output and prevents fallback to plain text.
Logs RAW responses, parsed JSON, and forces failure on parsing errors.

USAGE:
    from app.generation.debug_json_flow import DebugJSONFlowMonitor

    monitor = DebugJSONFlowMonitor()
    response = ai_connector.generate_completion(prompt, system_prompt)
    parsed, is_valid = monitor.verify_and_log(response, "test_case_generation")
"""
import json
import logging
from typing import Any, Tuple, Optional
from app.generation.json_cleaner import clean_json_response

logger = logging.getLogger(__name__)


class DebugJSONFlowMonitor:
    """
    Strict JSON verification and debugging monitor.

    Ensures:
    1. AI response is logged RAW
    2. JSON parsing is logged
    3. Fallback paths are disabled
    4. JSON failures raise exceptions (not silent fallbacks)
    """

    def __init__(self, force_strict_mode: bool = True):
        """
        Initialize debug monitor.

        Args:
            force_strict_mode: If True, raise exception on JSON parse failure.
                             If False, attempt fallback (not recommended).
        """
        self.force_strict_mode = force_strict_mode
        self.last_raw_response = None
        self.last_parsed_json = None
        self.parse_errors = []

    def verify_and_log(
        self,
        raw_response: str,
        context: str = "generation",
        attempt_num: int = 1
    ) -> Tuple[Optional[Any], bool]:
        """
        Verify AI response is JSON and log at all stages.

        Args:
            raw_response: Raw response from AI
            context: Context for logging (e.g., "test_case_generation")
            attempt_num: Which attempt this is (for logging)

        Returns:
            Tuple of (parsed_dict, is_valid_json)

        Raises:
            ValueError: If force_strict_mode=True and JSON parsing fails
        """
        self.last_raw_response = raw_response

        # ===== STEP 1: LOG RAW RESPONSE =====
        logger.warning("=" * 80)
        logger.warning(f"🔴 [DEBUG JSON FLOW] STEP 1: RAW AI RESPONSE (attempt #{attempt_num})")
        logger.warning("=" * 80)
        logger.warning(f"Context: {context}")
        logger.warning(f"Response length: {len(raw_response)} chars")
        logger.warning(f"Response (first 500 chars):\n{raw_response[:500]}")
        if len(raw_response) > 500:
            logger.warning(f"...truncated (full length {len(raw_response)})")
        logger.warning("=" * 80)

        # ===== STEP 2: DETECT RESPONSE TYPE =====
        response_clean = raw_response.strip()
        is_json_array = response_clean.startswith('[')
        is_json_object = response_clean.startswith('{')
        is_plaintext = not (is_json_array or is_json_object)

        logger.warning("🔴 [DEBUG JSON FLOW] STEP 2: RESPONSE TYPE DETECTION")
        logger.warning("=" * 80)
        logger.warning(f"Is JSON array: {is_json_array}")
        logger.warning(f"Is JSON object: {is_json_object}")
        logger.warning(f"Is plain text: {is_plaintext}")

        if is_plaintext:
            logger.error("⚠️ WARNING: Response is PLAIN TEXT, not JSON!")
            logger.error("This indicates system prompt or AI is not following JSON format.")
        logger.warning("=" * 80)

        # ===== STEP 3: ATTEMPT JSON PARSING =====
        logger.warning("🔴 [DEBUG JSON FLOW] STEP 3: JSON PARSING ATTEMPT")
        logger.warning("=" * 80)

        parsed_data = None
        is_valid = False
        parse_error = None

        try:
            response_clean = clean_json_response(response_clean)
            parsed_data = json.loads(response_clean)
            is_valid = True
            logger.warning("✅ JSON parse SUCCESS")
            self.last_parsed_json = parsed_data

        except json.JSONDecodeError as e:
            parse_error = str(e)
            logger.error(f"❌ JSON parse FAILED: {e}")
            logger.error(f"Error at line {e.lineno}, col {e.colno}")
            logger.error(f"Error msg: {e.msg}")
            self.parse_errors.append((context, e))

        except Exception as e:
            parse_error = str(e)
            logger.error(f"❌ Unexpected parse error: {e}")
            self.parse_errors.append((context, e))

        logger.warning("=" * 80)

        # ===== STEP 4: LOG PARSED JSON =====
        if is_valid:
            logger.warning("🔴 [DEBUG JSON FLOW] STEP 4: PARSED JSON STRUCTURE")
            logger.warning("=" * 80)
            logger.warning(f"Type: {type(parsed_data).__name__}")

            if isinstance(parsed_data, list):
                logger.warning(f"Array length: {len(parsed_data)}")
                if parsed_data:
                    logger.warning(f"First element type: {type(parsed_data[0]).__name__}")
                    if isinstance(parsed_data[0], dict):
                        logger.warning(f"First element keys: {list(parsed_data[0].keys())}")
                        logger.warning(f"First element (pretty): {json.dumps(parsed_data[0], indent=2)[:500]}")

            elif isinstance(parsed_data, dict):
                logger.warning(f"Object keys: {list(parsed_data.keys())}")
                logger.warning(f"Object (pretty): {json.dumps(parsed_data, indent=2)[:500]}")

            logger.warning("=" * 80)
        else:
            logger.error("🔴 [DEBUG JSON FLOW] STEP 4: PARSING FAILED - NO JSON STRUCTURE")
            logger.warning("=" * 80)

        # ===== STEP 5: FORCE FAILURE IF REQUIRED =====
        if not is_valid and self.force_strict_mode:
            logger.error("🔴 [DEBUG JSON FLOW] STEP 5: STRICT MODE ENFORCEMENT")
            logger.error("=" * 80)
            logger.error("❌ FORCING FAILURE: JSON parsing failed in STRICT MODE")
            logger.error("This prevents silent fallback to plain text parsing!")
            logger.error(f"Parse error was: {parse_error}")
            logger.error("=" * 80)

            # DO NOT FALLBACK - RAISE EXCEPTION
            raise ValueError(
                f"JSON parsing FAILED in {context}. "
                f"Response is not valid JSON (plain text detected). "
                f"Error: {parse_error}\n"
                f"Raw response: {raw_response[:200]}"
            )

        logger.warning("=" * 80)
        logger.warning(f"🟢 [DEBUG JSON FLOW] VERIFICATION COMPLETE")
        logger.warning(f"Valid JSON: {is_valid}")
        logger.warning(f"Strict mode: {self.force_strict_mode}")
        logger.warning("=" * 80)

        return parsed_data, is_valid

    def check_for_text_fallbacks(self, context_str: str) -> bool:
        """
        Search context for signs of plain-text fallback.

        Returns:
            True if plain-text fallback patterns detected
        """
        fallback_indicators = [
            "Action:",
            "Expected:",
            "1. Action:",
            "1. Expected:",
            "Test Step",
            "Step 1:",
            "---",
            "***"
        ]

        found_indicators = [ind for ind in fallback_indicators if ind in context_str]

        if found_indicators:
            logger.error("⚠️ FALLBACK DETECTION: Plain-text indicators found!")
            logger.error(f"Indicators: {found_indicators}")
            return True

        return False

    def get_debug_report(self) -> dict:
        """
        Get comprehensive debug report.

        Returns:
            Dict with debug information
        """
        return {
            "last_raw_response": self.last_raw_response[:500] if self.last_raw_response else None,
            "last_parsed_json": self.last_parsed_json,
            "parse_error_count": len(self.parse_errors),
            "parse_errors": [(ctx, str(e)) for ctx, e in self.parse_errors],
            "strict_mode": self.force_strict_mode
        }

    def reset(self):
        """Reset debug state for new test."""
        self.last_raw_response = None
        self.last_parsed_json = None
        self.parse_errors = []


# Global instance for use across system
_debug_monitor = DebugJSONFlowMonitor(force_strict_mode=True)


def get_debug_monitor() -> DebugJSONFlowMonitor:
    """Get global debug monitor instance."""
    return _debug_monitor


def verify_json_output(response: str, context: str) -> Tuple[Any, bool]:
    """
    Convenience function: Verify JSON and log.

    Args:
        response: Raw AI response
        context: What was being generated

    Returns:
        (parsed_data, is_valid)

    Raises:
        ValueError: If JSON parsing fails (strict mode enabled)
    """
    return _debug_monitor.verify_and_log(response, context)
