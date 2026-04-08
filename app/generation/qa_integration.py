"""
QA Integration - Connects all quality components

Provides high-level API for:
1. Generating test cases with quality enforcement
2. Validating existing test cases
3. Improving test case quality
4. Reporting quality metrics
"""

import logging
from typing import List, Optional, Dict, Any, Tuple
from app.core.models import TestCase, Chapter
from app.generation.ai_connector import AIServiceConnector
from app.generation.senior_qa_validator import SeniorQAValidator, ValidationResult
from app.generation.qa_enforcer import QAEnforcer
from app.generation.senior_qa_prompt_builder import SeniorQAPromptBuilder
from app.generation.hard_quality_gate import HardQualityGate
from app.generation.example_driven_generator import ExampleDrivenGenerator, ExampleQualityValidator

logger = logging.getLogger(__name__)


class QAIntegration:
    """
    High-level QA integration for the application.

    Provides a single entry point for:
    - Quality-guided generation
    - Validation
    - Improvement
    - Metrics reporting
    """

    def __init__(
        self,
        ai_connector: AIServiceConnector,
        min_quality_score: float = 75.0,
        strict_mode: bool = False
    ):
        """
        Initialize QA Integration.

        Args:
            ai_connector: AI service connector.
            min_quality_score: Minimum acceptable quality score.
            strict_mode: If True, fail on any warnings.
        """
        self.ai_connector = ai_connector
        self.min_quality_score = min_quality_score

        # Initialize all quality components
        self.validator = SeniorQAValidator(
            strict_mode=strict_mode,
            min_quality_score=min_quality_score
        )
        self.enforcer = QAEnforcer(
            ai_connector=ai_connector,
            validator=self.validator,
            min_quality_score=min_quality_score,
            auto_improve=True
        )
        self.prompt_builder = SeniorQAPromptBuilder()

        # HARD QUALITY GATE - Never returns low-quality test cases
        self.hard_gate = HardQualityGate(
            ai_connector=ai_connector,
            validator=self.validator,
            min_quality_score=min_quality_score
        )

        # EXAMPLE-DRIVEN GENERATION - Match example quality level
        self.example_generator = ExampleDrivenGenerator()
        self.example_validator = ExampleQualityValidator()

        logger.info(
            f"QA Integration initialized: "
            f"min_score={min_quality_score}, strict={strict_mode} "
            f"[HARD QUALITY GATE + EXAMPLE-DRIVEN]"
        )

    def generate_test_cases_with_quality(
        self,
        chapter: Chapter,
        num_test_cases: int,
        requirement_text: Optional[str] = None,
        language: str = "hebrew",
        auto_improve: bool = True
    ) -> Tuple[List[TestCase], Dict[str, ValidationResult]]:
        """
        Generate test cases with quality enforcement.

        Workflow:
        1. Build quality-focused prompt
        2. Call AI to generate test cases
        3. Parse results
        4. Validate quality
        5. Improve low-quality cases
        6. Return validated and improved test cases

        Args:
            chapter: Chapter to generate tests for.
            num_test_cases: Number of test cases to generate.
            requirement_text: Optional requirement document.
            language: Output language ("hebrew" or "english").
            auto_improve: Automatically improve low-quality tests.

        Returns:
            Tuple of (test_cases, validation_results).
        """
        logger.info(
            f"Generating {num_test_cases} test cases for '{chapter.name}' "
            f"with quality enforcement (min_score={self.min_quality_score})"
        )

        # 1. Build quality-focused prompt
        prompt = self.prompt_builder.build_test_case_generation_prompt(
            chapter=chapter,
            num_test_cases=num_test_cases,
            requirement_text=requirement_text,
            language=language,
            include_quality_guidelines=True
        )

        # 2. Call AI (placeholder - integrate with your AI connector)
        # This assumes ai_connector has a method to generate test cases
        # TODO: Implement actual AI call
        logger.debug(f"Generated prompt: {prompt[:200]}...")

        # For now, return empty list
        # In production, this would:
        # generated_cases = self.ai_connector.generate_test_cases(prompt, chapter)
        generated_cases = []

        # 3. Validate all cases
        validation_results = self.enforcer.validate_batch(
            generated_cases,
            requirement_text
        )

        # 4. Enforce quality
        if auto_improve:
            improved_cases, validation_results = self.enforcer.enforce_quality(
                generated_cases,
                chapter,
                requirement_text
            )
        else:
            improved_cases = generated_cases

        # 5. CRITICAL: Hard quality gate - NEVER return low-quality cases
        final_cases = self.hard_gate.enforce_gate(
            improved_cases,
            chapter,
            requirement_text
        )

        # 6. Log results
        quality_summary = self.enforcer.get_quality_summary()
        logger.info(
            f"Generation complete: {quality_summary} "
            f"[Hard gate: {len(improved_cases)} → {len(final_cases)} passed]"
        )

        return final_cases, validation_results

    def validate_test_cases(
        self,
        test_cases: List[TestCase],
        requirement_text: Optional[str] = None,
        detailed_report: bool = False
    ) -> Dict[str, Any]:
        """
        Validate existing test cases.

        Args:
            test_cases: Test cases to validate.
            requirement_text: Optional requirement text.
            detailed_report: If True, include detailed error messages.

        Returns:
            Validation report with metrics and details.
        """
        logger.info(f"Validating {len(test_cases)} test cases")

        results = self.enforcer.validate_batch(test_cases, requirement_text)

        # Build report
        report = {
            "total_cases": len(test_cases),
            "valid_cases": sum(1 for r in results.values() if r.is_valid),
            "invalid_cases": sum(1 for r in results.values() if not r.is_valid),
            "avg_quality_score": sum(r.quality_score for r in results.values()) / len(results) if results else 0,
            "results": results if detailed_report else {}
        }

        # Categorize by quality
        quality_distribution = {
            "excellent": sum(
                1 for r in results.values()
                if r.quality_score >= 90
            ),
            "good": sum(
                1 for r in results.values()
                if 75 <= r.quality_score < 90
            ),
            "acceptable": sum(
                1 for r in results.values()
                if 60 <= r.quality_score < 75
            ),
            "poor": sum(
                1 for r in results.values()
                if r.quality_score < 60
            )
        }

        report["quality_distribution"] = quality_distribution

        logger.info(
            f"Validation complete: {report['valid_cases']}/{report['total_cases']} valid, "
            f"avg_score={report['avg_quality_score']:.1f}"
        )

        return report

    def improve_test_cases(
        self,
        test_cases: List[TestCase],
        chapter: Chapter,
        requirement_text: Optional[str] = None
    ) -> Tuple[List[TestCase], Dict[str, Any]]:
        """
        Improve test cases quality.

        Args:
            test_cases: Test cases to improve.
            chapter: Source chapter.
            requirement_text: Optional requirement text.

        Returns:
            Tuple of (improved_cases, improvement_report).
        """
        logger.info(f"Improving quality of {len(test_cases)} test cases")

        # Enforce quality (which includes improvement)
        improved_cases, results = self.enforcer.enforce_quality(
            test_cases,
            chapter,
            requirement_text
        )

        # Build improvement report
        report = {
            "original_cases": len(test_cases),
            "improved_cases": len(improved_cases),
            "cases_improved": self.enforcer.metrics.get("improved", 0),
            "avg_score_before": sum(
                r.quality_score for r in results.values()
            ) / len(results) if results else 0,
            "metrics": self.enforcer.get_metrics()
        }

        logger.info(
            f"Improvement complete: {report['cases_improved']} cases improved, "
            f"avg_score={report['avg_score_before']:.1f}"
        )

        return improved_cases, report

    def get_quality_report(
        self,
        test_cases: List[TestCase],
        requirement_text: Optional[str] = None,
        include_recommendations: bool = True
    ) -> Dict[str, Any]:
        """
        Generate comprehensive quality report.

        Args:
            test_cases: Test cases to analyze.
            requirement_text: Optional requirement text.
            include_recommendations: Include improvement recommendations.

        Returns:
            Comprehensive quality report.
        """
        logger.info(f"Generating quality report for {len(test_cases)} test cases")

        # Validate all
        validation_results = {}
        for test_case in test_cases:
            validation_results[test_case.id] = self.validator.validate_test_case(
                test_case,
                requirement_text
            )

        # Aggregate results
        all_valid = all(r.is_valid for r in validation_results.values())
        avg_score = sum(r.quality_score for r in validation_results.values()) / len(validation_results) if validation_results else 0

        # Collect all errors and warnings
        all_errors = []
        all_warnings = []
        all_recommendations = []

        for result in validation_results.values():
            all_errors.extend(result.errors)
            all_warnings.extend(result.warnings)
            all_recommendations.extend(result.recommendations)

        # Build report
        report = {
            "summary": {
                "total_cases": len(test_cases),
                "all_valid": all_valid,
                "avg_quality_score": avg_score,
                "min_quality_score": self.min_quality_score,
                "compliance": avg_score >= self.min_quality_score
            },
            "error_summary": {
                "total_errors": len(all_errors),
                "by_type": self._group_by_type(all_errors),
                "by_component": self._group_by_component(all_errors)
            },
            "warning_summary": {
                "total_warnings": len(all_warnings),
                "by_type": self._group_by_type(all_warnings),
                "by_component": self._group_by_component(all_warnings)
            },
            "quality_distribution": self._analyze_distribution(validation_results),
            "improvement_opportunities": self._identify_improvements(validation_results),
        }

        if include_recommendations:
            # Merge and deduplicate recommendations
            unique_recommendations = list(set(all_recommendations))
            report["recommendations"] = unique_recommendations[:10]  # Top 10

        return report

    def get_quality_guidelines(self, language: str = "hebrew") -> str:
        """
        Get the Senior QA quality guidelines.

        Args:
            language: "hebrew" or "english".

        Returns:
            Quality guidelines as string.
        """
        if language == "hebrew":
            return SeniorQAPromptBuilder.QUALITY_GUIDELINES
        else:
            return SeniorQAPromptBuilder._translate_guidelines_to_english()

    def get_anti_patterns(self, language: str = "hebrew") -> str:
        """
        Get anti-pattern examples to avoid.

        Args:
            language: "hebrew" or "english".

        Returns:
            Anti-patterns as string.
        """
        if language == "hebrew":
            return SeniorQAPromptBuilder.ANTI_PATTERNS
        else:
            return SeniorQAPromptBuilder._translate_antipatterns_to_english()

    # --- Helper methods ---

    def _group_by_type(self, errors: List) -> Dict[str, int]:
        """Group errors by type."""
        groups = {}
        for error in errors:
            error_type = error.error_type
            groups[error_type] = groups.get(error_type, 0) + 1
        return groups

    def _group_by_component(self, errors: List) -> Dict[str, int]:
        """Group errors by component."""
        groups = {}
        for error in errors:
            component = error.component
            groups[component] = groups.get(component, 0) + 1
        return groups

    def _analyze_distribution(self, results: Dict[str, ValidationResult]) -> Dict[str, int]:
        """Analyze quality score distribution."""
        return {
            "excellent": sum(1 for r in results.values() if r.quality_score >= 90),
            "good": sum(1 for r in results.values() if 75 <= r.quality_score < 90),
            "acceptable": sum(1 for r in results.values() if 60 <= r.quality_score < 75),
            "poor": sum(1 for r in results.values() if r.quality_score < 60)
        }

    def _identify_improvements(self, results: Dict[str, ValidationResult]) -> List[str]:
        """Identify common improvement opportunities."""
        improvements = []
        error_counts = {}

        for result in results.values():
            for error in result.errors + result.warnings:
                key = f"{error.error_type}:{error.component}"
                error_counts[key] = error_counts.get(key, 0) + 1

        # Sort by frequency
        top_issues = sorted(error_counts.items(), key=lambda x: x[1], reverse=True)

        for issue_key, count in top_issues[:5]:
            error_type, component = issue_key.split(":")
            improvements.append(
                f"Focus on '{component}' component: {count} cases have '{error_type}' issues"
            )

        return improvements

    def hard_enforce_quality(
        self,
        test_cases: List[TestCase],
        chapter: Chapter,
        requirement_text: Optional[str] = None
    ) -> List[TestCase]:
        """
        HARD QUALITY ENFORCEMENT - Only return passing test cases.

        CRITICAL METHOD:
        - NO test case returns if quality < threshold
        - Automatically regenerates failing tests (max 3 attempts)
        - Uses structured fallback with REAL values if needed
        - Rejects test cases with generic/vague content
        - EXAMPLE-DRIVEN: Validates against example quality level

        Args:
            test_cases: Test cases to enforce.
            chapter: Source chapter for regeneration context.
            requirement_text: Requirement text for real value extraction.

        Returns:
            ONLY high-quality test cases (all passing hard quality gate).

        Raises:
            Nothing - returns empty list if all fail (never returns low-quality).
        """
        logger.info(
            f"HARD QUALITY ENFORCEMENT: Processing {len(test_cases)} test cases "
            f"(minimum score: {self.hard_gate.min_quality_score}) [EXAMPLE-DRIVEN]"
        )

        final_cases = self.hard_gate.enforce_gate(
            test_cases,
            chapter,
            requirement_text
        )

        logger.info(
            f"HARD QUALITY ENFORCEMENT COMPLETE: "
            f"{len(final_cases)}/{len(test_cases)} passed quality gate (example-quality)"
        )

        return final_cases

    def generate_example_driven_test_case(
        self,
        scenario_name: str,
        feature_context: str,
        real_values: Dict[str, Any]
    ) -> Optional[TestCase]:
        """
        Generate test case following example template.

        EXAMPLE-DRIVEN GENERATION:
        - Builds test case matching the provided example's structure
        - Requires REAL values (not placeholders)
        - Validates against example quality level

        Args:
            scenario_name: What is being tested (e.g., "Invalid shift time rejected")
            feature_context: Context about the feature
            real_values: Dict with REAL values:
                - field_name: e.g., "shift start time"
                - invalid_value: e.g., "18:00"
                - invalid_value2: e.g., "16:00"
                - error_message: e.g., "End time must be later than start time"
                - correction_action: e.g., "User corrects end time to 20:00 and clicks save"
                - success_message: e.g., "Shift saved successfully"

        Returns:
            TestCase matching example quality, or None if generation fails.

        Example:
        ```python
        test_case = qa.generate_example_driven_test_case(
            scenario_name="Invalid shift time rejected",
            feature_context="Shift Management - time validation",
            real_values={
                "page_name": "Shift Management",
                "field_name": "shift start time and end time",
                "invalid_value": "18:00",
                "invalid_value2": "16:00",
                "error_message": "End time must be later than start time",
                "system_behavior_on_error": "prevents saving",
                "correction_action": "User corrects end time to 20:00 and clicks save",
                "success_message": "Shift saved successfully",
                "system_behavior_on_success": "displays confirmation message"
            }
        )
        ```
        """
        logger.info(f"Generating example-driven test case: {scenario_name}")

        test_case = self.example_generator.generate_from_scenario(
            scenario_name,
            feature_context,
            real_values
        )

        if not test_case:
            logger.error(f"Example-driven generation failed for: {scenario_name}")
            return None

        # Validate against example
        example_check = self.example_validator.validate_against_example(test_case)
        logger.info(
            f"Generated test case (example quality: {example_check['score']:.1f}/100): "
            f"{scenario_name}"
        )

        return test_case
