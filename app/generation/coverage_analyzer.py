"""
Test coverage analyzer for scenario coverage mapping.

Analyzes scenario coverage based on:
- Flows covered (functional scenarios)
- Validations covered (business rule scenarios)
- Error handling (negative scenarios)
- Edge cases (edge case scenarios)
"""

import logging
import re
from typing import Dict, List, Set, Tuple, Any
from app.core.models import Chapter, TestScenario

logger = logging.getLogger(__name__)


class CoverageAnalyzer:
    """Analyzes test coverage of scenarios against chapter requirements."""

    # Category mappings for coverage
    CATEGORY_TO_COVERAGE = {
        'FUNCTIONAL': 'functional',
        'BUSINESS_RULE': 'validations',
        'NEGATIVE': 'error_handling',
        'EDGE_CASE': 'edge_cases',
        'INTEGRATION': 'integration'
    }

    def __init__(self):
        """Initialize CoverageAnalyzer."""
        logger.info("CoverageAnalyzer initialized")

    def analyze_coverage(self, scenarios: List[TestScenario], chapter: Chapter) -> Dict[str, Any]:
        """
        Analyze test coverage of scenarios against chapter using real scenario categories.

        Args:
            scenarios: List of test scenarios
            chapter: Chapter being tested

        Returns:
            Dictionary with coverage analysis using scenario categories
        """
        logger.info(f"Analyzing coverage for {len(scenarios)} scenarios using real categories")

        if not scenarios:
            return self._empty_coverage_result()

        # Map scenarios by their actual category
        functional_scenarios = []
        validation_scenarios = []
        error_scenarios = []
        edge_case_scenarios = []
        integration_scenarios = []

        for scenario in scenarios:
            category = getattr(scenario, 'category', 'FUNCTIONAL').upper()

            if category == 'FUNCTIONAL':
                functional_scenarios.append(scenario)
            elif category == 'BUSINESS_RULE':
                validation_scenarios.append(scenario)
            elif category == 'NEGATIVE':
                error_scenarios.append(scenario)
            elif category == 'EDGE_CASE':
                edge_case_scenarios.append(scenario)
            elif category == 'INTEGRATION':
                integration_scenarios.append(scenario)
            else:
                # Default to FUNCTIONAL if unknown
                functional_scenarios.append(scenario)

        # Calculate coverage based on presence of each category
        has_functional = len(functional_scenarios) > 0
        has_validation = len(validation_scenarios) > 0
        has_error = len(error_scenarios) > 0
        has_edge_case = len(edge_case_scenarios) > 0

        # Coverage percentages: if category is covered, it's 100%, else 0%
        functional_percent = 100.0 if has_functional else 0.0
        validation_percent = 100.0 if has_validation else 0.0
        error_percent = 100.0 if has_error else 0.0
        edge_case_percent = 100.0 if has_edge_case else 0.0

        # Calculate overall coverage score (percentage of covered categories)
        covered_categories = sum([has_functional, has_validation, has_error, has_edge_case])
        coverage_score = (covered_categories / 4) * 100

        result = {
            "total_scenarios": len(scenarios),
            "flows_coverage": {
                "functional": {
                    "covered": has_functional,
                    "count": len(functional_scenarios)
                }
            },
            "validations_coverage": {
                "business_rules": {
                    "covered": has_validation,
                    "count": len(validation_scenarios)
                }
            },
            "error_handling": {
                "negative": {
                    "covered": has_error,
                    "count": len(error_scenarios)
                }
            },
            "edge_cases_coverage": {
                "edge_cases": {
                    "covered": has_edge_case,
                    "count": len(edge_case_scenarios)
                }
            },
            "overall_coverage": {
                "flows_percent": functional_percent,
                "validations_percent": validation_percent,
                "error_handling_percent": error_percent,
                "edge_cases_percent": edge_case_percent
            },
            "category_breakdown": {
                "FUNCTIONAL": len(functional_scenarios),
                "BUSINESS_RULE": len(validation_scenarios),
                "NEGATIVE": len(error_scenarios),
                "EDGE_CASE": len(edge_case_scenarios),
                "INTEGRATION": len(integration_scenarios)
            },
            "missing_areas": self._identify_missing_areas(
                has_functional, has_validation, has_error, has_edge_case
            ),
            "coverage_score": coverage_score
        }

        logger.info(
            f"Coverage analysis complete using categories: "
            f"Functional={functional_percent:.0f}%, "
            f"Validations={validation_percent:.0f}%, "
            f"Error Handling={error_percent:.0f}%, "
            f"Edge Cases={edge_case_percent:.0f}% "
            f"(Overall: {coverage_score:.0f}%)"
        )

        return result

    def _identify_missing_areas(self, has_functional: bool, has_validation: bool,
                                has_error: bool, has_edge_case: bool) -> List[str]:
        """Identify missing coverage areas based on what's not covered."""
        missing = []
        if not has_functional:
            missing.append("Functional tests")
        if not has_validation:
            missing.append("Business rule validations")
        if not has_error:
            missing.append("Error/negative scenarios")
        if not has_edge_case:
            missing.append("Edge case scenarios")
        return missing


    def _empty_coverage_result(self) -> Dict[str, Any]:
        """Return empty coverage result."""
        return {
            "total_scenarios": 0,
            "flows_coverage": {
                "functional": {"covered": False, "count": 0}
            },
            "validations_coverage": {
                "business_rules": {"covered": False, "count": 0}
            },
            "error_handling": {
                "negative": {"covered": False, "count": 0}
            },
            "edge_cases_coverage": {
                "edge_cases": {"covered": False, "count": 0}
            },
            "overall_coverage": {
                "flows_percent": 0.0,
                "validations_percent": 0.0,
                "error_handling_percent": 0.0,
                "edge_cases_percent": 0.0
            },
            "category_breakdown": {
                "FUNCTIONAL": 0,
                "BUSINESS_RULE": 0,
                "NEGATIVE": 0,
                "EDGE_CASE": 0,
                "INTEGRATION": 0
            },
            "missing_areas": [
                "Functional tests",
                "Business rule validations",
                "Error/negative scenarios",
                "Edge case scenarios"
            ],
            "coverage_score": 0.0
        }

    def get_coverage_summary(self, coverage: Dict[str, Any]) -> str:
        """
        Get human-readable coverage summary.

        Args:
            coverage: Coverage analysis result

        Returns:
            Summary string
        """
        overall = coverage["overall_coverage"]
        breakdown = coverage.get("category_breakdown", {})
        return (
            f"Coverage: Functional {overall['flows_percent']:.0f}%, "
            f"Validations {overall['validations_percent']:.0f}%, "
            f"Error Handling {overall.get('error_handling_percent', 0):.0f}%, "
            f"Edge Cases {overall['edge_cases_percent']:.0f}% "
            f"(Overall: {coverage['coverage_score']:.0f}%) | "
            f"Scenarios: {breakdown.get('FUNCTIONAL', 0)}F/{breakdown.get('BUSINESS_RULE', 0)}V/"
            f"{breakdown.get('NEGATIVE', 0)}E/{breakdown.get('EDGE_CASE', 0)}EC"
        )
