"""
Senior QA level scenario generation with intelligent categorization and advanced testing coverage.

This module enhances scenario generation to produce expert-level test scenarios
that go beyond basic requirement mapping to include complex business logic testing,
rule combinations, negative scenarios, and edge cases.
"""

import json
import logging
from typing import List, Dict, Any, Literal
from app.core.models import Chapter, TestScenario

logger = logging.getLogger(__name__)

ScenarioCategory = Literal["FUNCTIONAL", "NEGATIVE", "EDGE_CASE", "BUSINESS_RULE", "INTEGRATION"]


class SeniorQAGenerator:
    """
    Generates advanced, expert-level test scenarios with intelligent categorization.

    Instead of generating 1 scenario per requirement, this generator produces:
    - Complex business rule combinations
    - Negative scenarios (invalid states)
    - Edge cases and boundary conditions
    - Integration points
    - Constraint violations

    Coverage target:
    - 30% FUNCTIONAL: Core happy path and basic operations
    - 30% BUSINESS_RULE: Complex rule combinations and interdependencies
    - 20% NEGATIVE: Invalid states, errors, edge conditions
    - 20% INTEGRATION: System boundaries, multi-condition scenarios
    """

    def __init__(self):
        """Initialize the Senior QA Generator."""
        self.categories = {
            "FUNCTIONAL": {
                "description": "Core happy path and basic operations",
                "target_percentage": 30,
                "examples": [
                    "Valid user initiates standard process",
                    "System accepts valid input",
                    "Standard workflow completes successfully"
                ]
            },
            "BUSINESS_RULE": {
                "description": "Complex business logic and rule combinations",
                "target_percentage": 30,
                "examples": [
                    "Multiple rules apply simultaneously",
                    "Rule interaction creates non-obvious outcome",
                    "Business constraint enforcement",
                    "State dependency validation"
                ]
            },
            "NEGATIVE": {
                "description": "Invalid states, error conditions, violations",
                "target_percentage": 20,
                "examples": [
                    "Invalid data rejection",
                    "Missing required approvals",
                    "Capacity limits exceeded",
                    "Conflicting constraints"
                ]
            },
            "EDGE_CASE": {
                "description": "Boundary conditions, integration points, unusual combinations",
                "target_percentage": 20,
                "examples": [
                    "Boundary value testing",
                    "Calendar/date edge cases",
                    "Role-based restrictions",
                    "Data inconsistencies",
                    "Concurrent operations"
                ]
            },
            "INTEGRATION": {
                "description": "Multi-system interactions, cross-component scenarios",
                "target_percentage": 20,  # Overlaps with EDGE_CASE
                "examples": [
                    "Multiple workflow steps interaction",
                    "External system dependency",
                    "Cascading state changes",
                    "Multi-actor coordination"
                ]
            }
        }

    def build_senior_qa_system_prompt(self) -> str:
        """
        Build system prompt for senior QA level scenario generation.

        Returns:
            System prompt string that guides Claude to think like a senior QA engineer.
        """
        return """You are a SENIOR QA ARCHITECT with 10+ years of experience testing complex business systems.

Your mission: Generate TEST SCENARIOS that expose real risks, not just verify happy paths.

CRITICAL THINKING FRAMEWORK:
- Go BEYOND requirement mapping - think about what can go wrong
- Identify IMPLICIT DEPENDENCIES and HIDDEN EDGE CASES
- Combine multiple business rules and conditions
- Test at SYSTEM BOUNDARIES and CONSTRAINT LIMITS
- Think about DATA INCONSISTENCIES and PARTIAL FAILURES

SENIOR QA INSTINCTS:
1. Happy path is only 10% of testing - focus on WHAT CAN FAIL
2. Business rules INTERACT - test combinations, not isolation
3. Constraints CONFLICT - test enforcement at limits
4. Edge cases hide in DATA TRANSITIONS and TIMING
5. Integration points are where REAL BUGS LIVE

YOUR SCENARIOS SHOULD:
[YES] Expose design flaws and hidden dependencies
[YES] Test concurrent operations and timing issues
[YES] Validate constraint enforcement and capacity limits
[YES] Check for data inconsistencies and orphaned states
[YES] Test boundary conditions and state transitions
[YES] Verify role-based restrictions and authorization
[NO] NOT just restate requirements
[NO] NOT assume UI elements that aren't specified
[NO] NOT make untested assumptions about error handling"""

    def build_senior_qa_user_prompt(
        self,
        chapter: Chapter,
        num_scenarios: int,
        category_distribution: Dict[str, int]
    ) -> str:
        """
        Build user prompt for senior QA scenario generation.

        Args:
            chapter: Chapter to analyze for scenarios.
            num_scenarios: Total number of scenarios to generate.
            category_distribution: Distribution of scenarios by category.

        Returns:
            User prompt string with detailed instructions.
        """
        # Build category breakdown
        category_breakdown = "\n".join([
            f"  - {cat}: {count} scenarios ({pct}%) — {self.categories[cat]['description']}"
            for cat, count, pct in [
                (cat, category_distribution.get(cat, 0),
                 round((category_distribution.get(cat, 0) / num_scenarios * 100)) if num_scenarios > 0 else 0)
                for cat in ["FUNCTIONAL", "BUSINESS_RULE", "NEGATIVE", "EDGE_CASE"]
            ]
        ])

        prompt = f"""Analyze this business requirement and generate {num_scenarios} ADVANCED test scenarios.

CHAPTER: {chapter.name}
CONTENT:
{chapter.content}

TARGET DISTRIBUTION:
{category_breakdown}

GENERATION STRATEGY:

1. FUNCTIONAL SCENARIOS (30%):
   - User performs valid operation successfully
   - System accepts valid input and processes correctly
   - Happy path flows to completion
   - Use exact terms from the requirement

2. BUSINESS_RULE SCENARIOS (30%):
   - Combine 2+ business rules in single scenario
   - Test what happens when rules interact
   - Constraint conflicts: Can rules A and B apply simultaneously?
   - State dependencies: Does operation depend on prior state?
   - Priority/ordering: Which rule takes precedence?

   SENIOR QA: Look for implicit rules not explicitly stated but essential to business logic.

3. NEGATIVE SCENARIOS (20%):
   - Invalid data is rejected with clear error
   - Missing required approvals or prerequisites
   - Capacity limits exceeded (weekly/monthly quotas)
   - Forbidden state transitions attempted
   - Constraint violations (e.g., dates, amounts, duplicates)
   - Role without required permissions attempts action

   SENIOR QA: Find the ways the system can enter INVALID STATES.

4. EDGE_CASE SCENARIOS (20%):
   - Boundary values (min, max, 0, null, empty)
   - Date/calendar edge cases (month boundaries, leap years, timezone shifts)
   - Concurrent operations (two actors same action simultaneously)
   - Data inconsistency (orphaned records, partial updates)
   - Timing issues (what if approver times out?)
   - System transitions (end of period, status changes)

   SENIOR QA: Test the BOUNDARIES where normal assumptions break down.

CRITICAL RULES:

A) SCENARIO NAMING:
   [YES] GOOD: "[Category][Condition] - [Business Action]"
   [YES] Example: "BUSINESS_RULE: Multiple rules apply - Permit approval with exceptions"
   [YES] Example: "EDGE_CASE: Year-end boundary - Annual quota calculation"
   [NO] BAD: "System validates data" (vague, system-centric)
   [NO] BAD: "Test the interface" (not a scenario)

B) NO UI ASSUMPTIONS:
   ✓ GOOD: "User provides required documents"
   ✗ BAD: "User selects dropdown menu for document type" (assumes UI design)
   ✓ GOOD: "System enforces mandatory fields"
   ✗ BAD: "Form validation shows red error box" (assumes UI implementation)

C) TEST THINKING, NOT REQUIREMENTS:
   [YES] Generate scenarios that EXPOSE RISKS
   [NO] Do NOT just paraphrase requirements
   [YES] Combine conditions in ways requirement doesn't explicitly show
   [NO] Do NOT generate obvious/trivial scenarios

D) USE EXACT TERMS:
   - Extract nouns and actions from the requirement
   - Use them EXACTLY in scenario names
   - Do NOT invent process steps or entities


OUTPUT FORMAT (JSON ARRAY):
Return ONLY a valid JSON array with this structure:
[
  {{
    "name": "Scenario name",
    "category": "FUNCTIONAL|BUSINESS_RULE|NEGATIVE|EDGE_CASE",
    "description": "Why this scenario matters - what risk does it expose?",
    "test_focus": "What specifically are we validating?",
    "preconditions": "What must be true before test starts?",
    "key_action": "The critical action being tested"
  }},
  ...
]

RETURN ONLY THE JSON ARRAY. NO MARKDOWN. NO EXPLANATIONS."""

        return prompt

    def distribute_scenarios_by_category(
        self,
        num_scenarios: int
    ) -> Dict[ScenarioCategory, int]:
        """
        Distribute scenarios across categories using target percentages.

        Args:
            num_scenarios: Total scenarios to generate.

        Returns:
            Dictionary with scenario count per category.
        """
        distribution = {}

        # Standard distribution: 30% functional, 30% business rules, 20% negative, 20% edge cases
        distribution["FUNCTIONAL"] = round(num_scenarios * 0.30)
        distribution["BUSINESS_RULE"] = round(num_scenarios * 0.30)
        distribution["NEGATIVE"] = round(num_scenarios * 0.20)
        distribution["EDGE_CASE"] = round(num_scenarios * 0.20)

        # Adjust for rounding errors
        total = sum(distribution.values())
        if total < num_scenarios:
            distribution["BUSINESS_RULE"] += (num_scenarios - total)
        elif total > num_scenarios:
            distribution["EDGE_CASE"] -= (total - num_scenarios)

        logger.info(f"Scenario distribution: {distribution}")
        return distribution

    def categorize_parsed_scenarios(
        self,
        scenarios: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Ensure all parsed scenarios have proper category assignment.

        Args:
            scenarios: Raw scenarios from AI response.

        Returns:
            Scenarios with categories properly set.
        """
        for scenario in scenarios:
            if "category" not in scenario or scenario.get("category") not in [
                "FUNCTIONAL", "BUSINESS_RULE", "NEGATIVE", "EDGE_CASE", "INTEGRATION"
            ]:
                # Try to infer from description
                desc_lower = scenario.get("description", "").lower()
                name_lower = scenario.get("name", "").lower()
                combined = desc_lower + " " + name_lower

                if any(word in combined for word in ["invalid", "error", "reject", "fails", "violation"]):
                    scenario["category"] = "NEGATIVE"
                elif any(word in combined for word in ["rule", "combine", "together", "multiple", "conflict"]):
                    scenario["category"] = "BUSINESS_RULE"
                elif any(word in combined for word in ["boundary", "edge", "limit", "concurrent", "timing", "date"]):
                    scenario["category"] = "EDGE_CASE"
                elif any(word in combined for word in ["integration", "system", "interaction", "coordination"]):
                    scenario["category"] = "INTEGRATION"
                else:
                    scenario["category"] = "FUNCTIONAL"

        return scenarios

    def convert_to_test_scenarios(
        self,
        parsed_scenarios: List[Dict[str, Any]],
        chapter: Chapter
    ) -> List[TestScenario]:
        """
        Convert parsed scenario dictionaries to TestScenario objects.

        Args:
            parsed_scenarios: Raw scenarios from AI response.
            chapter: Chapter for traceability.

        Returns:
            List of TestScenario objects with proper categorization.
        """
        scenarios = []

        # Categorize scenarios first
        categorized = self.categorize_parsed_scenarios(parsed_scenarios)

        for scenario_data in categorized:
            try:
                category = scenario_data.get("category", "FUNCTIONAL")

                # Priority based on category
                category_priority_map = {
                    "NEGATIVE": "HIGH",      # Negative cases are critical
                    "BUSINESS_RULE": "HIGH", # Complex rules are critical
                    "EDGE_CASE": "MEDIUM",   # Edge cases are important
                    "INTEGRATION": "MEDIUM", # Integration is important
                    "FUNCTIONAL": "MEDIUM"   # Functional is baseline
                }
                priority = category_priority_map.get(category, "MEDIUM")

                # Risk scores based on category
                category_risk_map = {
                    "NEGATIVE": 20.0,        # High risk - tests failures
                    "BUSINESS_RULE": 18.0,  # High risk - tests complexity
                    "EDGE_CASE": 12.0,      # Medium risk - tests boundaries
                    "INTEGRATION": 14.0,    # Medium-high risk - tests interfaces
                    "FUNCTIONAL": 9.0       # Baseline risk
                }
                risk_score = category_risk_map.get(category, 9.0)

                scenario = TestScenario(
                    chapter_id=chapter.id,
                    source_document_id=chapter.source_document_id,
                    name=scenario_data.get("name", "Unnamed Scenario"),
                    description=scenario_data.get("description", ""),
                    category=category,
                    priority=priority,
                    risk_score=risk_score,
                    impact_score=4.0,
                    likelihood_score=risk_score / 4.0 if risk_score > 0 else 2.0,
                    rationale=f"Senior QA scenario: {scenario_data.get('test_focus', 'Advanced testing')}",
                    metadata={
                        "generation_method": "senior_qa",
                        "category": category,
                        "test_focus": scenario_data.get("test_focus"),
                        "preconditions": scenario_data.get("preconditions"),
                        "key_action": scenario_data.get("key_action")
                    }
                )
                scenarios.append(scenario)

            except Exception as e:
                logger.warning(f"Failed to convert scenario: {e}")
                continue

        return scenarios

    def get_category_examples(self, category: ScenarioCategory) -> List[str]:
        """
        Get example scenarios for a specific category.

        Args:
            category: Scenario category.

        Returns:
            List of example scenarios for that category.
        """
        return self.categories.get(category, {}).get("examples", [])

    def get_category_distribution_stats(
        self,
        scenarios: List[TestScenario]
    ) -> Dict[str, Any]:
        """
        Analyze category distribution in generated scenarios.

        Args:
            scenarios: List of generated scenarios.

        Returns:
            Statistics about scenario distribution.
        """
        if not scenarios:
            return {}

        distribution = {}
        for category in ["FUNCTIONAL", "BUSINESS_RULE", "NEGATIVE", "EDGE_CASE", "INTEGRATION"]:
            count = len([s for s in scenarios if s.category == category])
            distribution[category] = {
                "count": count,
                "percentage": round((count / len(scenarios)) * 100, 1)
            }

        return {
            "total_scenarios": len(scenarios),
            "distribution": distribution,
            "target_distribution": {
                "FUNCTIONAL": "30%",
                "BUSINESS_RULE": "30%",
                "NEGATIVE": "20%",
                "EDGE_CASE": "20%"
            }
        }
