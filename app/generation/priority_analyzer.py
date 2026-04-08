"""
Priority distribution and balancing for test scenarios.

Implements intelligent priority classification with balanced distribution:
- HIGH: 20-30% (critical business flows, security, data integrity)
- MEDIUM: 40-50% (standard flows, validation scenarios)
- LOW: 20-30% (edge cases, rare scenarios)
"""

import logging
from typing import List, Dict, Tuple
from app.core.models import TestScenario

logger = logging.getLogger(__name__)


class PriorityAnalyzer:
    """Analyzes and balances priority distribution across scenarios."""

    # Priority distribution targets (as percentages)
    PRIORITY_TARGETS = {
        "HIGH": (0.20, 0.30),    # 20-30%
        "MEDIUM": (0.40, 0.50),  # 40-50%
        "LOW": (0.20, 0.30)      # 20-30%
    }

    # Keywords that indicate scenario type
    CRITICAL_KEYWORDS = {
        'login', 'authentication', 'authorization', 'payment', 'transaction',
        'security', 'data integrity', 'core flow', 'critical', 'crucial',
        'settlement', 'billing', 'financial', 'compliance', 'validation',
        'system state', 'business rule', 'contract'
    }

    VALIDATION_KEYWORDS = {
        'validate', 'validation', 'verify', 'verification', 'check',
        'constraint', 'business logic', 'error handling', 'constraint',
        'format', 'length', 'range', 'required field'
    }

    EDGE_CASE_KEYWORDS = {
        'edge', 'boundary', 'corner case', 'rare', 'uncommon',
        'extreme', 'unusual', 'exception', 'special case', 'outlier',
        'limit', 'maximum', 'minimum', 'null', 'empty'
    }

    def __init__(self, target_high: Tuple[float, float] = None,
                 target_medium: Tuple[float, float] = None,
                 target_low: Tuple[float, float] = None):
        """
        Initialize PriorityAnalyzer with optional custom targets.

        Args:
            target_high: Tuple of (min, max) percentage for HIGH priority (default 0.20-0.30)
            target_medium: Tuple of (min, max) percentage for MEDIUM priority (default 0.40-0.50)
            target_low: Tuple of (min, max) percentage for LOW priority (default 0.20-0.30)
        """
        self.targets = {
            "HIGH": target_high or self.PRIORITY_TARGETS["HIGH"],
            "MEDIUM": target_medium or self.PRIORITY_TARGETS["MEDIUM"],
            "LOW": target_low or self.PRIORITY_TARGETS["LOW"]
        }
        logger.info(
            f"PriorityAnalyzer initialized with targets: "
            f"HIGH={self.targets['HIGH']}, MEDIUM={self.targets['MEDIUM']}, LOW={self.targets['LOW']}"
        )

    def classify_scenario_priority(self, scenario: TestScenario) -> str:
        """
        Classify scenario priority based on content and keywords.

        Args:
            scenario: TestScenario to classify

        Returns:
            Priority level: "HIGH", "MEDIUM", or "LOW"
        """
        name_lower = scenario.name.lower()
        description_lower = (scenario.description or "").lower()
        rationale_lower = (scenario.rationale or "").lower()

        # Combine all text for analysis
        full_text = f"{name_lower} {description_lower} {rationale_lower}"

        # Check for critical business flow indicators
        critical_count = sum(1 for keyword in self.CRITICAL_KEYWORDS if keyword in full_text)
        validation_count = sum(1 for keyword in self.VALIDATION_KEYWORDS if keyword in full_text)
        edge_case_count = sum(1 for keyword in self.EDGE_CASE_KEYWORDS if keyword in full_text)

        # Decision logic
        if critical_count >= 2 or (critical_count >= 1 and validation_count == 0):
            return "HIGH"
        elif edge_case_count >= 2 and critical_count == 0:
            return "LOW"
        elif validation_count >= 1 and critical_count == 0 and edge_case_count == 0:
            return "MEDIUM"
        else:
            # Default to MEDIUM for standard flows
            return "MEDIUM"

    def balance_priorities(self, scenarios: List[TestScenario]) -> List[TestScenario]:
        """
        Balance priority distribution across scenarios to meet targets.

        This method:
        1. Classifies each scenario's initial priority
        2. Calculates current distribution
        3. Redistributes scenarios to meet target ranges
        4. Ensures critical scenarios stay HIGH

        Args:
            scenarios: List of TestScenario objects

        Returns:
            List of TestScenario objects with balanced priorities
        """
        if not scenarios:
            return scenarios

        logger.info(f"Balancing priorities for {len(scenarios)} scenarios")

        # Step 1: Classify initial priorities
        classified_scenarios = []
        for scenario in scenarios:
            initial_priority = self.classify_scenario_priority(scenario)
            classified_scenarios.append({
                'scenario': scenario,
                'initial_priority': initial_priority,
                'is_critical': any(kw in scenario.name.lower() for kw in self.CRITICAL_KEYWORDS)
            })

        # Step 2: Calculate current distribution
        high_scenarios = [s for s in classified_scenarios if s['initial_priority'] == "HIGH"]
        medium_scenarios = [s for s in classified_scenarios if s['initial_priority'] == "MEDIUM"]
        low_scenarios = [s for s in classified_scenarios if s['initial_priority'] == "LOW"]

        total = len(scenarios)
        current_dist = {
            "HIGH": len(high_scenarios) / total,
            "MEDIUM": len(medium_scenarios) / total,
            "LOW": len(low_scenarios) / total
        }

        logger.info(
            f"Current distribution - HIGH: {current_dist['HIGH']:.1%}, "
            f"MEDIUM: {current_dist['MEDIUM']:.1%}, LOW: {current_dist['LOW']:.1%}"
        )

        # Step 3: Identify reassignment candidates
        # Candidates for upgrade to HIGH (but not critical)
        upgrade_to_high_candidates = [
            s for s in medium_scenarios + low_scenarios
            if not s['is_critical'] and any(kw in s['scenario'].name.lower()
                                            for kw in self.VALIDATION_KEYWORDS)
        ]

        # Candidates for downgrade from HIGH (not critical)
        downgrade_from_high_candidates = [
            s for s in high_scenarios
            if not s['is_critical']
        ]

        # Step 4: Redistribute to meet targets
        target_high_count = max(1, round(total * self.targets["HIGH"][0]))
        target_medium_count = max(1, round(total * self.targets["MEDIUM"][0]))
        target_low_count = total - target_high_count - target_medium_count

        logger.info(
            f"Target counts - HIGH: {target_high_count}, "
            f"MEDIUM: {target_medium_count}, LOW: {target_low_count}"
        )

        # Adjust HIGH priority
        current_high = len(high_scenarios)
        if current_high < target_high_count and upgrade_to_high_candidates:
            to_upgrade = min(
                len(upgrade_to_high_candidates),
                target_high_count - current_high
            )
            for item in upgrade_to_high_candidates[:to_upgrade]:
                item['initial_priority'] = "HIGH"
                high_scenarios.append(item)
                medium_scenarios.remove(item)
                logger.debug(f"Upgraded to HIGH: {item['scenario'].name}")

        # Adjust LOW priority
        if current_dist["LOW"] < self.targets["LOW"][0] and downgrade_from_high_candidates:
            to_downgrade = min(
                len(downgrade_from_high_candidates),
                total - len(high_scenarios) - len(medium_scenarios)
            )
            for item in downgrade_from_high_candidates[:to_downgrade]:
                item['initial_priority'] = "LOW"
                low_scenarios.append(item)
                high_scenarios.remove(item)
                logger.debug(f"Downgraded to LOW: {item['scenario'].name}")

        # Step 5: Update scenarios with balanced priorities
        balanced_scenarios = []
        for item in classified_scenarios:
            scenario = item['scenario']
            new_priority = item['initial_priority']

            # Update priority
            old_priority = scenario.priority
            scenario.priority = new_priority

            # Log if changed
            if old_priority != new_priority:
                logger.info(f"Rebalanced '{scenario.name}': {old_priority} → {new_priority}")

            balanced_scenarios.append(scenario)

        # Step 6: Log final distribution
        final_high = len([s for s in balanced_scenarios if s.priority == "HIGH"])
        final_medium = len([s for s in balanced_scenarios if s.priority == "MEDIUM"])
        final_low = len([s for s in balanced_scenarios if s.priority == "LOW"])

        logger.info(
            f"Final distribution - HIGH: {final_high/total:.1%} ({final_high}), "
            f"MEDIUM: {final_medium/total:.1%} ({final_medium}), LOW: {final_low/total:.1%} ({final_low})"
        )

        return balanced_scenarios

    def get_priority_statistics(self, scenarios: List[TestScenario]) -> Dict[str, any]:
        """
        Get priority distribution statistics.

        Args:
            scenarios: List of scenarios to analyze

        Returns:
            Dictionary with distribution statistics
        """
        if not scenarios:
            return {
                "total": 0,
                "distribution": {"HIGH": 0, "MEDIUM": 0, "LOW": 0},
                "percentages": {"HIGH": 0.0, "MEDIUM": 0.0, "LOW": 0.0}
            }

        total = len(scenarios)
        high_count = len([s for s in scenarios if s.priority == "HIGH"])
        medium_count = len([s for s in scenarios if s.priority == "MEDIUM"])
        low_count = len([s for s in scenarios if s.priority == "LOW"])

        return {
            "total": total,
            "distribution": {
                "HIGH": high_count,
                "MEDIUM": medium_count,
                "LOW": low_count
            },
            "percentages": {
                "HIGH": high_count / total if total > 0 else 0.0,
                "MEDIUM": medium_count / total if total > 0 else 0.0,
                "LOW": low_count / total if total > 0 else 0.0
            },
            "targets": self.targets
        }
