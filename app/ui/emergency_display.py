"""
EMERGENCY MODE UI: Display plain text test cases without JSON parsing.

Formats test cases for display, handling both structured and plain text modes.
"""
import logging
from typing import List, Dict, Any
from app.core.models import TestCase

logger = logging.getLogger(__name__)


class EmergencyDisplay:
    """
    Display test cases in EMERGENCY MODE.

    Handles:
    • Plain text test cases (no parsing required)
    • Structured test cases (normal display)
    • Raw metadata display (for debugging)
    """

    @staticmethod
    def format_test_case_for_display(test_case: TestCase) -> Dict[str, Any]:
        """
        Format a test case for UI display.

        Returns a dict with all information needed by the UI.
        Handles both structured and plain text test cases.
        """
        # Check if this is a plain text emergency case
        is_emergency = test_case.metadata.get("mode") == "emergency"

        if is_emergency and "plain_text" in test_case.metadata:
            # EMERGENCY MODE: Display raw text
            return {
                "id": test_case.id,
                "title": test_case.title,
                "type": "plain_text",
                "mode": "emergency",
                "plain_text": test_case.metadata.get("plain_text", ""),
                "steps": EmergencyDisplay._format_steps(test_case.test_steps),
                "metadata": test_case.metadata,
            }
        else:
            # NORMAL MODE: Display structured steps
            return {
                "id": test_case.id,
                "title": test_case.title,
                "type": "structured",
                "mode": "normal",
                "preconditions": test_case.preconditions,
                "steps": EmergencyDisplay._format_steps(test_case.test_steps),
                "expected_results": test_case.expected_results,
                "metadata": test_case.metadata,
            }

    @staticmethod
    def _format_steps(steps) -> List[Dict[str, Any]]:
        """Format test steps for display."""
        formatted_steps = []

        for i, step in enumerate(steps, 1):
            formatted_steps.append({
                "number": getattr(step, 'step_number', i),
                "action": getattr(step, 'action', ''),
                "expected": getattr(step, 'expected_result', ''),
            })

        return formatted_steps

    @staticmethod
    def format_for_streamlit(test_case: TestCase) -> str:
        """
        Format test case for Streamlit UI display.

        Returns Markdown-formatted string.
        """
        is_emergency = test_case.metadata.get("mode") == "emergency"

        md = f"""
### {test_case.title}

**Mode**: {'🚨 Emergency (Plain Text)' if is_emergency else 'Normal'}

"""

        # Display raw plain text if available
        if is_emergency and "plain_text" in test_case.metadata:
            md += f"""**Raw Response**:
```
{test_case.metadata.get('plain_text', '')}
```

"""

        # Display structured steps
        if test_case.test_steps:
            md += "**Test Steps**:\n"
            for i, step in enumerate(test_case.test_steps, 1):
                step_num = getattr(step, 'step_number', i)
                action = getattr(step, 'action', '')
                expected = getattr(step, 'expected_result', '')

                md += f"""
{step_num}. **Action**: {action}
   - **Expected**: {expected}
"""

        # Display preconditions
        if test_case.preconditions:
            md += "\n**Preconditions**:\n"
            for precond in test_case.preconditions:
                md += f"- {precond}\n"

        # Display expected results
        if test_case.expected_results:
            md += "\n**Expected Results**:\n"
            for result in test_case.expected_results:
                md += f"- {result}\n"

        return md

    @staticmethod
    def format_batch_for_display(test_cases: List[TestCase]) -> Dict[str, Any]:
        """
        Format a batch of test cases for display.

        Returns summary + detailed list.
        """
        emergency_count = sum(
            1 for tc in test_cases
            if tc.metadata.get("mode") == "emergency"
        )

        structured_count = len(test_cases) - emergency_count

        return {
            "total": len(test_cases),
            "emergency_mode_count": emergency_count,
            "structured_count": structured_count,
            "test_cases": [
                EmergencyDisplay.format_test_case_for_display(tc)
                for tc in test_cases
            ],
        }

    @staticmethod
    def print_summary(test_cases: List[TestCase]) -> None:
        """Print summary of generated test cases."""
        emergency_count = sum(
            1 for tc in test_cases
            if tc.metadata.get("mode") == "emergency"
        )
        structured_count = len(test_cases) - emergency_count

        logger.warning("=" * 80)
        logger.warning("TEST CASE GENERATION SUMMARY")
        logger.warning("=" * 80)
        logger.warning(f"Total test cases: {len(test_cases)}")
        logger.warning(f"  ├─ Structured:  {structured_count}")
        logger.warning(f"  └─ Emergency:   {emergency_count}")

        if emergency_count > 0:
            logger.warning(f"\n⚠️  {emergency_count} test cases in EMERGENCY MODE (plain text)")

        logger.warning("=" * 80)

    @staticmethod
    def export_as_json(test_cases: List[TestCase]) -> List[Dict[str, Any]]:
        """
        Export test cases as JSON-serializable format.

        Handles both structured and plain text cases.
        """
        result = []

        for tc in test_cases:
            item = {
                "id": tc.id,
                "title": tc.title,
                "mode": tc.metadata.get("mode", "normal"),
                "preconditions": tc.preconditions,
                "test_steps": [
                    {
                        "number": getattr(s, 'step_number', i),
                        "action": getattr(s, 'action', ''),
                        "expected_result": getattr(s, 'expected_result', ''),
                    }
                    for i, s in enumerate(tc.test_steps, 1)
                ],
                "expected_results": tc.expected_results,
            }

            # Add plain text if emergency mode
            if tc.metadata.get("mode") == "emergency":
                item["plain_text"] = tc.metadata.get("plain_text", "")

            result.append(item)

        return result
