"""
SMART TEST CASE GENERATOR

Structured test case generation with JSON recovery and fallback.

Flow:
1. Try structured test case generation
2. If JSON parsing fails → Retry generation (max 2 times)
3. If still fails → Create structured fallback test case (JSON format only)
4. Guarantee 25 test cases, always
"""
import logging
from typing import List, Tuple, Optional, Literal
from app.core.models import TestCase, Chapter, TestScenario
from app.generation.test_case_generator import TestCaseGenerator
from app.generation.ai_connector import AIServiceConnector

logger = logging.getLogger(__name__)
LanguageMode = Literal["auto", "hebrew", "english"]


class SmartTestCaseGenerator:
    """
    Intelligent test case generation with JSON recovery fallback.

    Guarantees:
    • Always returns 25+ test cases
    • JSON-only output (no plain text)
    • Automatic retry on JSON parsing failure
    • Structured fallback generation
    • Detailed logging of what happened
    """

    def __init__(
        self,
        structured_generator: TestCaseGenerator,
        ai_connector: AIServiceConnector,
        language_mode: LanguageMode = "auto"
    ):
        self.structured_generator = structured_generator
        self.language_mode = language_mode
        self.ai_connector = ai_connector
        self.mode = "structured"  # Track which mode we're using
        self.max_retries = 2  # Max retries on JSON parsing failure

    def generate_batch(
        self,
        chapter: Chapter,
        scenarios: List[TestScenario],
        target_count: int = 25,
        force_emergency: bool = False,
        language_mode: Optional[LanguageMode] = None
    ) -> Tuple[List[TestCase], List[str]]:
        """
        Generate test cases with JSON-only output and structured fallback.

        Args:
            chapter: Chapter to generate for
            scenarios: Scenarios to convert to test cases
            target_count: Target number (default 25)
            force_emergency: Deprecated, ignored
            language_mode: Language mode override (hebrew, english, auto)

        Returns:
            (test_cases, errors) - Always returns at least target_count test cases
        """
        errors = []

        # Use provided language_mode or fall back to instance setting
        current_language = language_mode or self.language_mode

        # Note: force_emergency parameter is deprecated and ignored
        if force_emergency:
            logger.warning("force_emergency parameter is deprecated and ignored")

        # PHASE 1: Try structured generation (with retries on JSON parsing failure)
        logger.warning("=" * 80)
        logger.warning("PHASE 1: Attempting structured test case generation")
        logger.warning("=" * 80)

        for retry_attempt in range(1 + self.max_retries):
            try:
                test_cases, gen_errors = self.structured_generator.generate_batch(
                    chapter, scenarios
                )
                errors.extend(gen_errors)

                # Check if we got enough results
                if test_cases and len(test_cases) >= target_count:
                    logger.warning(f"✓ PHASE 1 SUCCESS: {len(test_cases)} test cases")
                    self.mode = "structured"
                    return test_cases[:target_count], errors

                # Partial results - log and continue to retry or fallback
                logger.warning(f"⚠️ PHASE 1 INCOMPLETE: {len(test_cases)} / {target_count}")

                if len(test_cases) > 0:
                    # Got some results, don't retry - use fallback for remaining
                    break

            except Exception as e:
                error_msg = str(e)
                logger.error(f"✗ PHASE 1 ATTEMPT {retry_attempt + 1}/{1 + self.max_retries} FAILED: {e}")

                # Only log and retry on JSON parsing errors
                if "json" in error_msg.lower() or "parse" in error_msg.lower():
                    if retry_attempt < self.max_retries:
                        logger.warning(f"Retrying generation (attempt {retry_attempt + 2})")
                        continue

                errors.append(f"Structured generation failed: {error_msg}")
                import traceback
                traceback.print_exc()
                break

        # PHASE 2: Create structured fallback test cases (JSON format only)
        logger.warning("=" * 80)
        logger.warning("PHASE 2: Creating structured fallback test cases")
        logger.warning("=" * 80)

        fallback_cases = self._generate_structured_fallback(
            chapter, scenarios, target_count, current_language
        )
        logger.warning(f"✓ Fallback generated {len(fallback_cases)} test cases")

        logger.warning("=" * 80)
        logger.warning(f"FINAL RESULT: {len(fallback_cases)} test cases ({self.mode} mode)")
        logger.warning("=" * 80)

        return fallback_cases, errors

    def _generate_structured_fallback(
        self,
        chapter: Chapter,
        scenarios: List[TestScenario],
        target_count: int,
        language_mode: LanguageMode = "auto"
    ) -> List[TestCase]:
        """
        Generate structured fallback test cases (JSON format only).

        Creates minimal but valid test cases from scenarios.
        Preserves all existing working features:
        - JSON structure validation
        - Translation system
        - Quality validation rules
        - Two-pass translation validation
        """
        fallback_cases = []

        # Create test case from each scenario
        for i in range(min(len(scenarios), target_count)):
            scenario = scenarios[i]
            try:
                tc = self.structured_generator._create_fallback_test_case(
                    scenario, chapter, language_mode
                )
                fallback_cases.append(tc)
            except Exception as e:
                logger.error(f"Fallback creation failed for scenario {i}: {e}")
                # Use minimal fallback
                tc = self.structured_generator._create_minimal_fallback_test_case(
                    f"Test Case {i+1}",
                    chapter,
                    language_mode
                )
                fallback_cases.append(tc)

        # Pad with minimal fallback test cases if still short
        while len(fallback_cases) < target_count:
            tc = self.structured_generator._create_minimal_fallback_test_case(
                f"Test Case {len(fallback_cases)+1}",
                chapter,
                language_mode
            )
            fallback_cases.append(tc)

        self.mode = "fallback"
        return fallback_cases[:target_count]

    def get_mode(self) -> str:
        """Get current generation mode."""
        return self.mode

    def generate_test_cases(
        self,
        chapter: Chapter,
        scenarios: List[TestScenario],
        force_emergency: bool = False,
        language_mode: Optional[LanguageMode] = None
    ) -> List[TestCase]:
        """
        Simple wrapper for compatibility.

        Returns list of test cases (always at least 25).
        Note: force_emergency parameter is deprecated and ignored.
        """
        test_cases, errors = self.generate_batch(
            chapter,
            scenarios,
            target_count=25,
            force_emergency=force_emergency,
            language_mode=language_mode
        )

        if errors:
            logger.warning("Errors during generation:")
            for err in errors:
                logger.warning(f"  - {err}")

        return test_cases
