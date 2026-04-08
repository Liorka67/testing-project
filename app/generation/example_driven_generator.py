"""
Example-Driven Test Case Generation

CRITICAL: Generate test cases that match the quality and specificity of the provided example.

NOT rules-based. EXAMPLE-BASED.

Example structure (GOLD STANDARD):
- Scenario: Clear, specific behavior being tested
- Step 1: User enters REAL values → System shows REAL error message
- Step 2: User corrects → System saves and shows confirmation
- NO vague language ("user performs", "operation successful")
- EVERY action has concrete values
- EVERY expected result is observable behavior
"""

import logging
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from app.core.models import TestCase, TestStep, Chapter

logger = logging.getLogger(__name__)


@dataclass
class ExampleTemplate:
    """The gold standard example all tests must match."""

    title: str = "Invalid shift time rejected"

    # Example structure requirements:
    # - Scenario name (clear, specific)
    # - Multiple steps (2-3)
    # - Each step: concrete action + observable expected
    # - Real values: times, messages, fields

    quality_markers = {
        "has_real_values": True,  # 18:00, 16:00, 20:00 (not "a time")
        "has_error_messages": True,  # "End time must be later than start time"
        "has_state_changes": True,  # "saves the shift", "displays confirmation"
        "has_multiple_steps": True,  # Shows progression (error → fix → success)
        "is_concrete": True,  # Not "user performs action"
        "is_observable": True,  # "displays error message" not "works"
    }


class ExampleDrivenGenerator:
    """
    Generates test cases that match the example's level of quality.

    ENFORCES:
    - Real values (not placeholders)
    - Observable expected results (not generic outcomes)
    - Multi-step scenarios (showing progression)
    - Concrete, specific language
    """

    def __init__(self):
        """Initialize with example as template."""
        self.example = ExampleTemplate()
        logger.info("Example-Driven Generator initialized with gold standard example")

    def generate_from_scenario(
        self,
        scenario_name: str,
        feature_context: str,
        real_values: Dict[str, Any]
    ) -> Optional[TestCase]:
        """
        Generate a test case matching the example's quality.

        Args:
            scenario_name: What is being tested (e.g., "Invalid shift time rejected")
            feature_context: Context about the feature being tested
            real_values: Dictionary of REAL values to use:
                - field_names
                - test_values
                - error_messages
                - state_names
                - button_labels

        Returns:
            TestCase that matches example quality, or None if cannot generate.
        """
        logger.info(f"Generating test case for: {scenario_name}")

        # VALIDATE: Do we have real values?
        if not real_values or len(real_values) == 0:
            logger.error("Cannot generate: no real values provided")
            return None

        # BUILD: Multi-step test case following example structure
        test_case = TestCase(
            title=scenario_name,
            preconditions=self._build_preconditions(feature_context, real_values),
            test_steps=self._build_test_steps(scenario_name, real_values),
            expected_results=self._build_expected_results(real_values),
            priority="high",
            category="FUNCTIONAL",
            tags=self._extract_tags(scenario_name)
        )

        # VALIDATION: Does it match example quality?
        quality_check = self._check_example_quality(test_case)
        if not quality_check["passes"]:
            logger.error(f"Generated test case failed quality check: {quality_check['issues']}")
            return None

        logger.info(f"Generated test case matches example quality (score: {quality_check['score']})")
        return test_case

    def _build_preconditions(
        self,
        feature_context: str,
        real_values: Dict[str, Any]
    ) -> List[str]:
        """
        Build preconditions with real state values.

        NOT: "User is on the page"
        YES: "User is on the Shift Management page with existing shifts loaded"
        """
        preconditions = []

        # Get real page/context
        page = real_values.get("page_name", "the application")
        preconditions.append(f"User is on the {page} page")

        # Add state precondition if available
        if real_values.get("initial_state"):
            preconditions.append(f"{real_values['initial_state']}")

        # Add any loaded data
        if real_values.get("loaded_data"):
            preconditions.append(f"{real_values['loaded_data']}")

        return preconditions

    def _build_test_steps(
        self,
        scenario_name: str,
        real_values: Dict[str, Any]
    ) -> List[TestStep]:
        """
        Build test steps EXACTLY like the example.

        STRUCTURE:
        Step 1: User enters REAL values → System shows error/state change
        Step 2: User corrects/continues → System performs action and shows confirmation

        NEVER: "user performs action" or "operation successful"
        ALWAYS: Specific field names, real values, real messages
        """
        steps = []

        # STEP 1: Initial action that triggers scenario
        step1_action = self._build_concrete_action(
            real_values.get("field_name", "field"),
            real_values.get("invalid_value", "invalid value"),
            real_values.get("invalid_value2")  # For range/comparison tests
        )

        step1_expected = self._build_observable_expected(
            error_message=real_values.get("error_message"),
            system_behavior=real_values.get("system_behavior_on_error")
        )

        steps.append(TestStep(
            step_number=1,
            action=step1_action,
            expected_result=step1_expected
        ))

        # STEP 2: Correction/continuation (if applicable)
        if real_values.get("correction_action"):
            step2_action = real_values["correction_action"]
            step2_expected = self._build_observable_expected(
                success_message=real_values.get("success_message", "Saved successfully"),
                state_change=real_values.get("state_change"),
                system_behavior=real_values.get("system_behavior_on_success")
            )

            steps.append(TestStep(
                step_number=2,
                action=step2_action,
                expected_result=step2_expected
            ))

        # STEP 3: Verification (if applicable)
        if real_values.get("verification_action"):
            step3_action = real_values["verification_action"]
            step3_expected = self._build_observable_expected(
                visible_data=real_values.get("visible_data"),
                system_behavior=real_values.get("system_behavior_on_verify")
            )

            steps.append(TestStep(
                step_number=3,
                action=step3_action,
                expected_result=step3_expected
            ))

        return steps

    def _build_concrete_action(
        self,
        field_name: str,
        value1: Any,
        value2: Optional[Any] = None
    ) -> str:
        """
        Build action with REAL values.

        Example format: "User enters shift start time 18:00 and end time 16:00"

        NOT: "User enters a time" or "User enters value"
        YES: "User enters shift start time 18:00 and end time 16:00"
        """
        if value2:
            return f"User enters {field_name} {value1} and {value2}"
        else:
            return f"User enters {field_name} '{value1}' in the {field_name} field"

    def _build_observable_expected(
        self,
        error_message: Optional[str] = None,
        success_message: Optional[str] = None,
        system_behavior: Optional[str] = None,
        state_change: Optional[str] = None,
        visible_data: Optional[str] = None
    ) -> str:
        """
        Build expected result that is OBSERVABLE.

        OBSERVABLE: "displays error message 'X'", "saves the data", "shows confirmation"
        NOT OBSERVABLE: "works correctly", "operation successful", "results match"

        Example: "System displays error message 'End time must be later than start time' and prevents saving"
        """
        parts = []

        if error_message:
            parts.append(f"System displays error message '{error_message}'")

        if success_message:
            parts.append(f"System displays confirmation message '{success_message}'")

        if system_behavior:
            parts.append(system_behavior)

        if state_change:
            parts.append(f"The system {state_change}")

        if visible_data:
            parts.append(f"The {visible_data} is now visible in the system")

        return " and ".join(parts) if parts else "Action completes"

    def _build_expected_results(
        self,
        real_values: Dict[str, Any]
    ) -> List[str]:
        """
        Build summary expected results.

        These are the key outcomes that should be observable.
        """
        results = []

        if real_values.get("error_message"):
            results.append(f"Error validation prevents invalid {real_values.get('field_name', 'data')}")

        if real_values.get("success_message"):
            results.append(f"{real_values.get('success_message', 'Data is saved successfully')}")

        if real_values.get("state_change"):
            results.append(f"System state changes: {real_values['state_change']}")

        if not results:
            results.append("Test scenario completes as expected")

        return results

    def _check_example_quality(self, test_case: TestCase) -> Dict[str, Any]:
        """
        Check if generated test case matches example quality.

        Returns:
            Dict with:
            - passes: bool
            - score: float (0-100)
            - issues: List[str]
        """
        issues = []
        score = 100.0

        # CHECK 1: Has multiple steps?
        if len(test_case.test_steps) < 2:
            issues.append("Test case has < 2 steps (example has 2+ steps)")
            score -= 20

        # CHECK 2: Does it have real values?
        all_text = (
            test_case.title +
            " " + " ".join(test_case.preconditions) +
            " " + " ".join([s.action for s in test_case.test_steps]) +
            " " + " ".join([s.expected_result for s in test_case.test_steps])
        ).lower()

        generic_markers = [
            "user performs",
            "system performs",
            "user does",
            "operation successful",
            "results match",
            "value is correct",
            "data is valid",
            "works correctly",
            "should work",
            "enters value",
            "clicks button",
            "as expected"
        ]

        for marker in generic_markers:
            if marker in all_text:
                issues.append(f"Contains generic language: '{marker}'")
                score -= 15

        # CHECK 3: Are expected results observable?
        for step in test_case.test_steps:
            if step.expected_result:
                observable_keywords = [
                    "displays", "shows", "appears", "message",
                    "saves", "creates", "updates", "deletes",
                    "navigates", "redirects", "changes", "updates"
                ]
                if not any(kw in step.expected_result.lower() for kw in observable_keywords):
                    issues.append(
                        f"Step {step.step_number} has non-observable expected result: '{step.expected_result}'"
                    )
                    score -= 10

        # CHECK 4: Has error messages or state changes?
        has_error_or_state = False
        for step in test_case.test_steps:
            if "error message" in step.expected_result.lower() or \
               "confirmation" in step.expected_result.lower() or \
               "saves" in step.expected_result.lower():
                has_error_or_state = True

        if not has_error_or_state:
            issues.append("No error messages or state changes in expected results")
            score -= 10

        return {
            "passes": len(issues) == 0 and score >= 85.0,
            "score": max(0, score),
            "issues": issues
        }

    def _extract_tags(self, scenario_name: str) -> List[str]:
        """Extract tags from scenario name."""
        tags = []

        scenario_lower = scenario_name.lower()

        # Scenario type tags
        if "invalid" in scenario_lower or "error" in scenario_lower:
            tags.append("validation")
            tags.append("negative")
        elif "required" in scenario_lower:
            tags.append("validation")
        elif "boundary" in scenario_lower or "edge" in scenario_lower:
            tags.append("edge_case")
        else:
            tags.append("functional")

        # Feature tags
        if "shift" in scenario_lower:
            tags.append("shift_management")
        if "time" in scenario_lower:
            tags.append("time_validation")
        if "save" in scenario_lower or "create" in scenario_lower:
            tags.append("persistence")

        return list(set(tags))


class ExampleQualityValidator:
    """
    Validates that generated test cases match the example quality.

    Uses the example as the gold standard template.
    """

    def __init__(self):
        """Initialize with example template."""
        self.template = ExampleTemplate()
        logger.info("Example Quality Validator initialized")

    def validate_against_example(self, test_case: TestCase) -> Dict[str, Any]:
        """
        Validate test case against example quality standards.

        Returns detailed comparison.
        """
        all_text = (
            test_case.title +
            " " + " ".join(test_case.preconditions) +
            " " + " ".join([s.action for s in test_case.test_steps])
        ).lower()

        checks = {
            "has_real_values": self._check_real_values(test_case),
            "has_concrete_actions": self._check_concrete_actions(test_case),
            "has_observable_results": self._check_observable_results(test_case),
            "no_generic_language": self._check_no_generic(all_text),
            "has_multiple_steps": len(test_case.test_steps) >= 2,
            "has_error_or_state": self._check_error_or_state(test_case),
        }

        # Calculate score
        score = sum(1 for v in checks.values() if v) / len(checks) * 100

        return {
            "all_checks_pass": all(checks.values()),
            "score": score,
            "checks": checks,
            "is_example_quality": score >= 85.0
        }

    def _check_real_values(self, test_case: TestCase) -> bool:
        """Check if test case contains real values (not generic placeholders)."""
        all_text = (
            test_case.title +
            " " + " ".join([s.action for s in test_case.test_steps])
        )

        # Look for specific values
        has_numbers = any(c.isdigit() for c in all_text)
        has_quoted = "'" in all_text or '"' in all_text

        generic_only = [
            "value", "data", "field", "item", "option",
            "button", "click", "enter"
        ]

        has_specific = not all(g in all_text.lower() for g in generic_only)

        return has_numbers or has_quoted or has_specific

    def _check_concrete_actions(self, test_case: TestCase) -> bool:
        """Check if actions are concrete (not vague)."""
        for step in test_case.test_steps:
            action_lower = step.action.lower()

            # Reject completely generic actions
            if any(x in action_lower for x in ["user performs", "user does", "system performs"]):
                return False

            # Accept specific actions
            if any(x in action_lower for x in ["enters", "clicks", "selects", "navigates"]):
                return True

        return False

    def _check_observable_results(self, test_case: TestCase) -> bool:
        """Check if expected results are observable."""
        for step in test_case.test_steps:
            result_lower = step.expected_result.lower()

            # Look for observable keywords
            observable = [
                "displays", "shows", "appears",
                "saves", "creates", "updates",
                "message", "confirmation",
                "changes", "navigates"
            ]

            if not any(kw in result_lower for kw in observable):
                return False

        return True

    def _check_no_generic(self, text: str) -> bool:
        """Check for absence of completely generic language."""
        generics = [
            "results match", "operation successful",
            "should work", "works correctly",
            "user performs action"
        ]

        return not any(g in text for g in generics)

    def _check_error_or_state(self, test_case: TestCase) -> bool:
        """Check if has error messages or state changes (like example)."""
        all_text = (
            " ".join([s.expected_result for s in test_case.test_steps]) +
            " ".join(test_case.expected_results)
        ).lower()

        return any(x in all_text for x in [
            "error message", "displays", "confirmation",
            "saves", "creates", "updates", "prevents"
        ])
