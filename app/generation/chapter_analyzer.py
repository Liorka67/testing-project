"""
Chapter complexity analyzer for smart scenario count recommendations.

Analyzes chapter content to estimate optimal test scenario counts based on:
- Number of entities
- Number of user actions
- Number of fields/attributes
- Complexity of flows
- Business rules count
"""

import logging
import re
from typing import Dict, List, Tuple, Any
from app.core.models import Chapter, SystemModel

logger = logging.getLogger(__name__)


class ChapterAnalyzer:
    """Analyzes chapter complexity and recommends scenario counts."""

    # Complexity multipliers
    ENTITY_WEIGHT = 2        # Each entity adds 2 scenarios
    ACTION_WEIGHT = 1.5      # Each action adds 1.5 scenarios
    FIELD_WEIGHT = 0.5       # Each field adds 0.5 scenarios
    RULE_WEIGHT = 2          # Each business rule adds 2 scenarios
    FLOW_WEIGHT = 3          # Each flow adds 3 scenarios

    # Complexity thresholds for categories
    COMPLEXITY_THRESHOLDS = {
        "simple": (0, 10),      # 10-15 scenarios
        "medium": (10, 25),     # 20-30 scenarios
        "complex": (25, float('inf'))  # 40-60 scenarios
    }

    SCENARIO_RANGES = {
        "simple": (10, 15),
        "medium": (20, 30),
        "complex": (40, 60)
    }

    def __init__(self):
        """Initialize ChapterAnalyzer."""
        logger.info("ChapterAnalyzer initialized")

    def analyze_chapter(self, chapter: Chapter) -> Dict[str, Any]:
        """
        Analyze chapter complexity and recommend scenario count.

        Args:
            chapter: Chapter to analyze

        Returns:
            Dictionary with analysis results:
            {
                "complexity_level": "simple|medium|complex",
                "complexity_score": float,
                "recommended_count": int,
                "recommended_range": (int, int),
                "breakdown": {
                    "entities": int,
                    "actions": int,
                    "fields": int,
                    "business_rules": int,
                    "flows": int
                },
                "rationale": str
            }
        """
        logger.info(f"Analyzing chapter: {chapter.name}")

        content = chapter.content or ""
        if not content.strip():
            logger.warning(f"Chapter '{chapter.name}' has empty content")
            return self._default_recommendation()

        # Extract components
        entities = self._count_entities(content)
        actions = self._count_user_actions(content)
        fields = self._count_fields(content)
        business_rules = self._count_business_rules(content)
        flows = self._count_flows(content)

        # Calculate complexity score
        complexity_score = (
            entities * self.ENTITY_WEIGHT +
            actions * self.ACTION_WEIGHT +
            fields * self.FIELD_WEIGHT +
            business_rules * self.RULE_WEIGHT +
            flows * self.FLOW_WEIGHT
        )

        # Determine complexity level
        complexity_level = self._determine_complexity_level(complexity_score)

        # Get recommended range
        recommended_range = self.SCENARIO_RANGES[complexity_level]
        recommended_count = round((recommended_range[0] + recommended_range[1]) / 2)

        # Build rationale
        rationale = self._build_rationale(
            entities, actions, fields, business_rules, flows, complexity_level
        )

        result = {
            "complexity_level": complexity_level,
            "complexity_score": round(complexity_score, 2),
            "recommended_count": recommended_count,
            "recommended_range": recommended_range,
            "breakdown": {
                "entities": entities,
                "actions": actions,
                "fields": fields,
                "business_rules": business_rules,
                "flows": flows
            },
            "rationale": rationale
        }

        logger.info(
            f"Chapter analysis: {complexity_level} complexity (score: {complexity_score:.1f}), "
            f"recommended {recommended_count} scenarios ({recommended_range[0]}-{recommended_range[1]})"
        )

        return result

    def _count_entities(self, content: str) -> int:
        """
        Count distinct entities/objects mentioned in the content.

        Looks for patterns like:
        - "User", "Actor", "Customer", "Order", "Product", "Account", etc.
        - Capitalized nouns
        - Patterns like "the X", "a X" followed by capitalized word
        """
        content_lower = content.lower()

        # Common entity terms
        entity_keywords = {
            'user', 'actor', 'customer', 'employee', 'admin', 'manager',
            'account', 'order', 'product', 'item', 'service', 'request',
            'payment', 'transaction', 'document', 'form', 'record', 'entity',
            'organization', 'department', 'role', 'system', 'module', 'component'
        }

        entity_count = 0
        found_entities = set()

        for entity in entity_keywords:
            # Count occurrences of each entity keyword
            pattern = r'\b' + entity + r'\b'
            if re.search(pattern, content_lower):
                entity_count += 1
                found_entities.add(entity)

        # Also look for capitalized words (potential custom entities)
        capitalized_words = set(re.findall(r'\b[A-Z][a-z]+\b', content))
        # Filter out common words
        common_words = {'The', 'A', 'An', 'In', 'On', 'At', 'To', 'For', 'Or', 'And', 'If'}
        custom_entities = len(capitalized_words - common_words)

        # Combine counts (avoid double counting)
        total_entities = max(entity_count, custom_entities)

        # Ensure minimum of 1
        return max(1, min(total_entities, 15))  # Cap at 15 entities

    def _count_user_actions(self, content: str) -> int:
        """
        Count distinct user actions/interactions.

        Looks for patterns like:
        - "user clicks", "user enters", "user selects", "user submits"
        - Action verbs: click, select, enter, submit, navigate, edit, delete, etc.
        """
        content_lower = content.lower()

        # Common action verbs
        action_verbs = {
            'click', 'enter', 'select', 'submit', 'navigate', 'view', 'edit',
            'delete', 'create', 'update', 'save', 'cancel', 'refresh', 'search',
            'filter', 'sort', 'export', 'import', 'download', 'upload', 'login',
            'logout', 'authenticate', 'authorize', 'configure', 'validate', 'verify',
            'approve', 'reject', 'confirm', 'execute', 'process', 'modify'
        }

        action_count = 0
        found_actions = set()

        for action in action_verbs:
            pattern = r'\b' + action + r'\b'
            if re.search(pattern, content_lower):
                action_count += 1
                found_actions.add(action)

        # Ensure minimum of 1
        return max(1, min(action_count, 25))  # Cap at 25 actions

    def _count_fields(self, content: str) -> int:
        """
        Count distinct data fields/attributes.

        Looks for patterns like:
        - "field", "attribute", "property", "parameter"
        - "name", "email", "phone", "date", "status", etc.
        """
        content_lower = content.lower()

        # Common field types
        field_keywords = {
            'field', 'attribute', 'property', 'parameter', 'value',
            'name', 'email', 'phone', 'date', 'status', 'type',
            'description', 'note', 'comment', 'id', 'code', 'number',
            'amount', 'quantity', 'price', 'address', 'city', 'country',
            'state', 'zip', 'time', 'timestamp', 'user', 'owner'
        }

        field_count = 0
        found_fields = set()

        for field in field_keywords:
            pattern = r'\b' + field + r'\b'
            # Count each field occurrence
            matches = len(re.findall(pattern, content_lower))
            if matches > 0:
                field_count += 1
                found_fields.add(field)

        # Ensure minimum of 1
        return max(1, min(field_count, 30))  # Cap at 30 fields

    def _count_business_rules(self, content: str) -> int:
        """
        Count distinct business rules and constraints.

        Looks for patterns like:
        - "must", "should", "required", "mandatory", "optional"
        - "if", "only if", "except", "unless", "cannot"
        - "rule", "constraint", "validation", "condition"
        """
        content_lower = content.lower()

        # Rule indicators
        rule_indicators = {
            'must', 'should', 'required', 'mandatory', 'optional',
            'if', 'unless', 'except', 'cannot', 'not allowed',
            'rule', 'constraint', 'validation', 'condition', 'requirement',
            'business rule', 'policy', 'regulation', 'compliance'
        }

        rule_count = 0
        found_rules = set()

        for indicator in rule_indicators:
            pattern = r'\b' + indicator + r'\b'
            if re.search(pattern, content_lower):
                rule_count += 1
                found_rules.add(indicator)

        # Ensure minimum of 0
        return min(rule_count, 20)  # Cap at 20 rules

    def _count_flows(self, content: str) -> int:
        """
        Count distinct flows/paths in the chapter.

        Looks for patterns like:
        - "flow", "path", "scenario", "case", "step"
        - "happy path", "alternative flow", "error flow", "exception handling"
        - Numbered steps (1., 2., 3., etc.)
        """
        content_lower = content.lower()

        # Flow indicators
        flow_keywords = {
            'flow', 'path', 'scenario', 'case', 'step', 'process',
            'happy path', 'alternative', 'error', 'exception', 'edge case',
            'workflow', 'sequence', 'transaction', 'journey'
        }

        flow_count = 0
        found_flows = set()

        for keyword in flow_keywords:
            pattern = r'\b' + keyword + r'\b'
            if re.search(pattern, content_lower):
                flow_count += 1
                found_flows.add(keyword)

        # Also count numbered steps (1., 2., etc.)
        step_pattern = r'^\s*\d+\.\s'
        step_matches = re.findall(step_pattern, content, re.MULTILINE)
        flow_count += len(step_matches) // 3  # Every 3 steps = 1 flow

        # Ensure minimum of 1
        return max(1, min(flow_count, 15))  # Cap at 15 flows

    def _determine_complexity_level(self, complexity_score: float) -> str:
        """
        Determine complexity level based on score.

        Args:
            complexity_score: Calculated complexity score

        Returns:
            "simple", "medium", or "complex"
        """
        if complexity_score <= 10:
            return "simple"
        elif complexity_score <= 25:
            return "medium"
        else:
            return "complex"

    def _build_rationale(self, entities: int, actions: int, fields: int,
                        business_rules: int, flows: int, complexity_level: str) -> str:
        """
        Build a human-readable rationale for the recommendation.

        Args:
            entities: Number of entities
            actions: Number of user actions
            fields: Number of fields
            business_rules: Number of business rules
            flows: Number of flows
            complexity_level: Determined complexity level

        Returns:
            Rationale string
        """
        parts = []

        if entities > 5:
            parts.append(f"{entities} distinct entities to test")
        if actions > 10:
            parts.append(f"{actions} user actions with various outcomes")
        if business_rules > 5:
            parts.append(f"{business_rules} business rules requiring validation")
        if flows > 5:
            parts.append(f"{flows} different flow paths")

        if parts:
            reason = "This chapter is " + complexity_level + " due to: " + ", ".join(parts)
        else:
            reason = f"Recommended based on {complexity_level} chapter complexity"

        return reason

    def _default_recommendation(self) -> Dict[str, Any]:
        """
        Return default recommendation for empty/invalid chapters.

        Returns:
            Default analysis result
        """
        return {
            "complexity_level": "medium",
            "complexity_score": 0.0,
            "recommended_count": 20,
            "recommended_range": (15, 25),
            "breakdown": {
                "entities": 0,
                "actions": 0,
                "fields": 0,
                "business_rules": 0,
                "flows": 0
            },
            "rationale": "Default recommendation due to insufficient content analysis"
        }

    def recommend_scenario_count(self, chapter: Chapter) -> int:
        """
        Quick method to get recommended scenario count.

        Args:
            chapter: Chapter to analyze

        Returns:
            Recommended scenario count
        """
        analysis = self.analyze_chapter(chapter)
        return analysis["recommended_count"]
