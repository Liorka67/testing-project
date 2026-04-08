"""
Senior QA Quality Enforcer

Applies the Senior QA guidelines to generated test cases through:
1. Pre-generation prompting (guide AI to generate better)
2. Post-generation validation (check quality)
3. Automated improvement (fix common issues)
4. Feedback loops (learn what works)
"""

import logging
from typing import List, Dict, Tuple, Optional
from app.core.models import TestCase, Chapter
from app.generation.senior_qa_validator import SeniorQAValidator, ValidationResult
from app.generation.ai_connector import AIServiceConnector

logger = logging.getLogger(__name__)


class QAEnforcer:
    """
    Enforces Senior QA quality standards on test case generation.

    Workflow:
    1. Validate generated test cases
    2. If quality < threshold, regenerate weak tests
    3. Apply improvements to marginal cases
    4. Log quality metrics for optimization
    """

    # Quality thresholds
    QUALITY_EXCELLENT = 90.0
    QUALITY_GOOD = 75.0
    QUALITY_ACCEPTABLE = 60.0
    QUALITY_FAIL = 60.0

    def __init__(
        self,
        ai_connector: AIServiceConnector,
        validator: Optional[SeniorQAValidator] = None,
        min_quality_score: float = 75.0,
        auto_improve: bool = True
    ):
        """
        Initialize QA Enforcer.

        Args:
            ai_connector: AI service for regeneration.
            validator: Optional custom validator (uses default if None).
            min_quality_score: Minimum acceptable quality score.
            auto_improve: If True, automatically improve low-quality tests.
        """
        self.ai_connector = ai_connector
        self.validator = validator or SeniorQAValidator(
            strict_mode=False,
            min_quality_score=min_quality_score
        )
        self.min_quality_score = min_quality_score
        self.auto_improve = auto_improve

        # Track improvement metrics
        self.metrics = {
            "validated": 0,
            "excellent": 0,
            "good": 0,
            "acceptable": 0,
            "failed": 0,
            "regenerated": 0,
            "improved": 0,
            "avg_score": 0.0
        }

    def enforce_quality(
        self,
        test_cases: List[TestCase],
        chapter: Chapter,
        requirement_document: Optional[str] = None
    ) -> Tuple[List[TestCase], Dict[str, ValidationResult]]:
        """
        Enforce quality standards on test cases.

        Validates all test cases and optionally improves low-quality ones.

        Args:
            test_cases: Test cases to validate/improve.
            chapter: Source chapter for context.
            requirement_document: Optional requirement text for linkage.

        Returns:
            Tuple of (improved_test_cases, validation_results_dict).
        """
        results = {}
        improved_cases = []

        logger.info(f"Enforcing quality on {len(test_cases)} test cases (min score: {self.min_quality_score})")

        for test_case in test_cases:
            # Validate
            result = self.validator.validate_test_case(test_case, requirement_document)
            results[test_case.id] = result
            self.metrics["validated"] += 1

            # Track score distribution
            if result.quality_score >= self.QUALITY_EXCELLENT:
                self.metrics["excellent"] += 1
            elif result.quality_score >= self.QUALITY_GOOD:
                self.metrics["good"] += 1
            elif result.quality_score >= self.QUALITY_ACCEPTABLE:
                self.metrics["acceptable"] += 1
            else:
                self.metrics["failed"] += 1

            # Improve if quality is below threshold
            if self.auto_improve and result.quality_score < self.min_quality_score:
                improved_case = self._improve_test_case(
                    test_case,
                    result,
                    chapter,
                    requirement_document
                )
                if improved_case:
                    improved_cases.append(improved_case)
                    self.metrics["improved"] += 1
                    logger.info(
                        f"Improved test case {test_case.id}: "
                        f"score {result.quality_score:.1f} → "
                        f"{results[improved_case.id].quality_score:.1f}"
                    )
                else:
                    improved_cases.append(test_case)
            else:
                improved_cases.append(test_case)

        # Update average score
        scores = [r.quality_score for r in results.values()]
        self.metrics["avg_score"] = sum(scores) / len(scores) if scores else 0

        logger.info(f"Quality enforcement complete: {self.get_quality_summary()}")

        return improved_cases, results

    def validate_batch(
        self,
        test_cases: List[TestCase],
        requirement_document: Optional[str] = None
    ) -> Dict[str, ValidationResult]:
        """
        Validate batch of test cases without improvement.

        Args:
            test_cases: Test cases to validate.
            requirement_document: Optional requirement text.

        Returns:
            Dict of validation results.
        """
        return self.validator.validate_test_case_batch(test_cases, requirement_document)

    def _improve_test_case(
        self,
        test_case: TestCase,
        validation_result: ValidationResult,
        chapter: Chapter,
        requirement_document: Optional[str]
    ) -> Optional[TestCase]:
        """
        Attempt to improve a low-quality test case.

        Strategy:
        1. Try AI-based regeneration (expensive)
        2. Fall back to rule-based improvement (cheap)

        Args:
            test_case: Original test case.
            validation_result: Validation result identifying issues.
            chapter: Source chapter.
            requirement_document: Requirement text.

        Returns:
            Improved TestCase or None if improvement failed.
        """
        # First try rule-based improvements (cheaper, faster)
        improved = self._apply_rule_based_improvements(test_case, validation_result)
        if improved:
            self.metrics["improved"] += 1
            return improved

        # Fall back to AI regeneration (expensive)
        if self.ai_connector:
            logger.warning(
                f"Rule-based improvement failed for {test_case.id}. "
                f"Attempting AI regeneration..."
            )
            # TODO: Implement AI-based regeneration
            # This would call AI to regenerate just this test case

        return None

    def _apply_rule_based_improvements(
        self,
        test_case: TestCase,
        validation_result: ValidationResult
    ) -> Optional[TestCase]:
        """
        Apply rule-based improvements to common issues.

        Fixes:
        - Add concrete values where missing
        - Replace generic language
        - Fix passive voice
        - Add requirement links

        Args:
            test_case: Test case to improve.
            validation_result: Validation results identifying issues.

        Returns:
            Improved TestCase or None if no improvements applied.
        """
        from copy import deepcopy

        improved = deepcopy(test_case)
        made_changes = False

        # Fix title
        if any(e.component == "title" for e in validation_result.errors + validation_result.warnings):
            improved.title = self._improve_title(test_case.title)
            made_changes = True

        # Fix preconditions
        if any(e.component == "precondition" for e in validation_result.errors + validation_result.warnings):
            improved.preconditions = [self._improve_precondition(p) for p in test_case.preconditions]
            made_changes = True

        # Fix test steps
        if any(e.component == "step" for e in validation_result.errors + validation_result.warnings):
            improved.test_steps = [
                self._improve_test_step(step) for step in test_case.test_steps
            ]
            made_changes = True

        # Fix expected results
        if any(e.component == "expected_result" for e in validation_result.errors + validation_result.warnings):
            improved.expected_results = [
                self._improve_expected_result(r) for r in test_case.expected_results
            ]
            made_changes = True

        # Fix language (Hebrew)
        if any(e.error_type == "language" for e in validation_result.errors + validation_result.warnings):
            improved = self._fix_english_contamination(improved)
            made_changes = True

        # Re-validate
        if made_changes:
            revalidated = self.validator.validate_test_case(improved)
            if revalidated.quality_score >= self.min_quality_score:
                logger.debug(
                    f"Rule-based improvement successful: "
                    f"{validation_result.quality_score:.1f} → {revalidated.quality_score:.1f}"
                )
                return improved

        return None if made_changes else None

    def _improve_title(self, title: str) -> str:
        """Make title more concrete and specific."""
        # Replace vague verbs with specific ones
        replacements = {
            "test": "verify",
            "check": "validate",
            "verify user": "verify that user",
            "check system": "check that system",
        }

        improved = title
        for vague, better in replacements.items():
            if vague.lower() in improved.lower():
                improved = improved.replace(vague, better)

        # Ensure it describes what is being tested
        if not any(word in improved.lower() for word in ["when", "if", "after", "with"]):
            # Add context if missing
            improved = f"Verify: {improved}" if not improved.startswith("Verify") else improved

        return improved

    def _improve_precondition(self, precond: str) -> str:
        """Make precondition more concrete and testable."""
        if not precond:
            return precond

        # Add specificity
        improvements = {
            "user is logged in": "user is logged in with valid credentials",
            "system is ready": "system is initialized and responsive",
            "data exists": "required data is present in database",
            "page is open": "page has fully loaded",
        }

        improved = precond
        for generic, specific in improvements.items():
            if generic.lower() in improved.lower():
                improved = improved.replace(generic, specific)

        return improved

    def _improve_test_step(self, step):
        """Improve test step to be more concrete and observable."""
        from copy import deepcopy
        improved_step = deepcopy(step)

        # Fix passive voice in action
        if "should be" in improved_step.action.lower():
            improved_step.action = improved_step.action.replace("should be", "").strip()
            improved_step.action = improved_step.action.capitalize()

        # Add specificity to action
        if improved_step.action.lower() in ["click", "enter", "select"]:
            improved_step.action = f"{improved_step.action} on the input field"

        # Make expected result observable
        if improved_step.expected_result.lower() in ["works", "successful", "works correctly"]:
            improved_step.expected_result = "displays confirmation message"

        return improved_step

    def _improve_expected_result(self, result: str) -> str:
        """Make expected result observable and measurable."""
        if not result:
            return result

        # Replace vague outcomes with observable ones
        vague_to_observable = {
            "works": "displays successfully",
            "is correct": "matches expected value",
            "is valid": "passes validation",
            "works correctly": "displays without error",
            "successful": "shows confirmation message",
            "passes": "returns success status",
        }

        improved = result
        for vague, observable in vague_to_observable.items():
            if vague.lower() in improved.lower():
                improved = improved.replace(vague, observable)

        return improved

    def _fix_english_contamination(self, test_case: TestCase) -> TestCase:
        """Remove English words from test case (Hebrew mode)."""
        from copy import deepcopy

        improved = deepcopy(test_case)

        # Common English-to-Hebrew replacements in test context
        hebrew_replacements = {
            "click": "לחץ על",
            "enter": "הזן",
            "select": "בחר",
            "verify": "וודא",
            "check": "בדוק",
            "button": "כפתור",
            "field": "שדה",
            "error": "שגיאה",
            "success": "הצלחה",
        }

        for english, hebrew in hebrew_replacements.items():
            # Replace in title
            if english.lower() in improved.title.lower():
                improved.title = improved.title.replace(english, hebrew)

            # Replace in preconditions
            improved.preconditions = [
                p.replace(english, hebrew) if english.lower() in p.lower() else p
                for p in improved.preconditions
            ]

        return improved

    def get_quality_summary(self) -> str:
        """Get human-readable quality summary."""
        return (
            f"Excellent: {self.metrics['excellent']}, "
            f"Good: {self.metrics['good']}, "
            f"Acceptable: {self.metrics['acceptable']}, "
            f"Failed: {self.metrics['failed']}, "
            f"Avg Score: {self.metrics['avg_score']:.1f}"
        )

    def get_metrics(self) -> Dict[str, any]:
        """Get detailed metrics."""
        return self.metrics.copy()

    def reset_metrics(self):
        """Reset metrics counters."""
        self.metrics = {
            "validated": 0,
            "excellent": 0,
            "good": 0,
            "acceptable": 0,
            "failed": 0,
            "regenerated": 0,
            "improved": 0,
            "avg_score": 0.0
        }
