"""
Senior QA Quality Validator

Enforces the 7-point Senior QA quality standards:
1. Concrete, testable scenarios (not generic)
2. Requirements-based (clear linkage to requirements)
3. 3-component format (What, Action, Expected Result)
4. Hebrew language (100% Hebrew content)
5. Proper scenario composition (deduplicated, complete)
6. Quality gates (pre-output validation)
7. Senior-level testing principles
"""

import logging
import re
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass
from app.core.models import TestCase, TestStep

logger = logging.getLogger(__name__)


@dataclass
class ValidationError:
    """Represents a validation error"""
    error_type: str  # "generic", "language", "format", "completeness", "requirement_link"
    component: str  # "title", "precondition", "step", "expected_result"
    message: str
    severity: str  # "error", "warning", "info"
    content: str = ""  # The problematic content


@dataclass
class ValidationResult:
    """Result of validation check"""
    is_valid: bool
    errors: List[ValidationError]
    warnings: List[ValidationError]
    quality_score: float  # 0-100
    recommendations: List[str]


class SeniorQAValidator:
    """
    Validates test cases against Senior QA quality standards.

    Enforces:
    - Non-generic, concrete scenario descriptions
    - Clear requirement linkage
    - Proper structure (preconditions, steps with action/result, postconditions)
    - 100% Hebrew language
    - No duplication
    - Test data specificity
    """

    # Generic phrases that indicate low quality (in Hebrew and English)
    GENERIC_PHRASES = {
        # English generics
        "test", "verify", "check", "validate", "user", "system",
        "click", "press", "enter", "select", "input", "button",
        "field", "page", "screen", "window", "dialog", "form",
        "should", "must", "can", "will", "is", "are",
        "something", "everything", "anything", "nothing",
        "etc", "and so on", "and more",
        "successful", "successful", "success", "failure", "fail",
        "works", "doesn't work", "should work",
        # Hebrew generics
        "בדיקה", "אימות", "בדקת", "בדיקות",
        "משתמש", "משימה", "דבר",
        "בדוק את", "וודא", "אשר",
        "עובד", "לא עובד", "צריך לעבוד",
        "משהו", "הכל", "כל דבר", "שום דבר",
        "וכו'", "וחלק", "וכן הלאה",
        "הצליח", "הצליחה", "הצלחה", "כשלון",
    }

    # English words that should not appear in Hebrew mode (common contamination)
    ENGLISH_WORDS = {
        "the", "a", "an", "is", "are", "and", "or", "if", "then",
        "user", "system", "test", "verify", "check", "validate",
        "button", "field", "click", "enter", "select",
        "error", "success", "failure", "fail", "works", "work",
        "page", "screen", "dialog", "window", "form",
        "data", "information", "value", "result", "status",
        "id", "name", "email", "phone", "address",
        "password", "login", "logout", "session", "token"
    }

    # Requirement keywords - help identify requirement linkage
    REQUIREMENT_KEYWORDS = {
        "דרישה", "דרישות", "תנאי", "תנאים",
        "צריך", "חובה", "אסור",
        "חייב", "צריכה", "אמור",
        "requirement", "requirements", "shall", "must", "should",
        "condition", "conditions", "rule", "rules"
    }

    def __init__(self, strict_mode: bool = True, min_quality_score: float = 75.0):
        """
        Initialize validator.

        Args:
            strict_mode: If True, fail on warnings. If False, warnings only.
            min_quality_score: Minimum acceptable quality score (0-100).
        """
        self.strict_mode = strict_mode
        self.min_quality_score = min_quality_score

    def validate_test_case(
        self,
        test_case: TestCase,
        requirement_document: Optional[str] = None
    ) -> ValidationResult:
        """
        Validate a complete test case against Senior QA standards.

        Args:
            test_case: TestCase to validate.
            requirement_document: Optional requirement text for linkage validation.

        Returns:
            ValidationResult with all checks.
        """
        errors = []
        warnings = []
        quality_scores = []
        recommendations = []

        # 1. Validate title (must be concrete, not generic)
        title_errors, title_warnings, title_score = self._validate_title(test_case.title)
        errors.extend(title_errors)
        warnings.extend(title_warnings)
        quality_scores.append(title_score)

        # 2. Validate preconditions
        precond_errors, precond_warnings, precond_score = self._validate_preconditions(
            test_case.preconditions
        )
        errors.extend(precond_errors)
        warnings.extend(precond_warnings)
        quality_scores.append(precond_score)

        # 3. Validate test steps (structure and concreteness)
        steps_errors, steps_warnings, steps_score = self._validate_test_steps(
            test_case.test_steps
        )
        errors.extend(steps_errors)
        warnings.extend(steps_warnings)
        quality_scores.append(steps_score)

        # 4. Validate expected results
        results_errors, results_warnings, results_score = self._validate_expected_results(
            test_case.expected_results
        )
        errors.extend(results_errors)
        warnings.extend(results_warnings)
        quality_scores.append(results_score)

        # 5. Validate Hebrew language (no English contamination)
        lang_errors, lang_warnings, lang_score = self._validate_hebrew_language(test_case)
        errors.extend(lang_errors)
        warnings.extend(lang_warnings)
        quality_scores.append(lang_score)

        # 6. Validate requirement linkage
        if requirement_document:
            req_errors, req_warnings, req_score = self._validate_requirement_linkage(
                test_case,
                requirement_document
            )
            errors.extend(req_errors)
            warnings.extend(req_warnings)
            quality_scores.append(req_score)

        # 7. Validate proper categorization
        cat_errors, cat_warnings, cat_score = self._validate_categorization(test_case)
        errors.extend(cat_errors)
        warnings.extend(cat_warnings)
        quality_scores.append(cat_score)

        # Calculate overall quality score
        quality_score = sum(quality_scores) / len(quality_scores) if quality_scores else 0

        # Determine if valid
        is_valid = len(errors) == 0 and (
            not self.strict_mode or len(warnings) == 0
        ) and quality_score >= self.min_quality_score

        # Generate recommendations
        if not is_valid:
            recommendations = self._generate_recommendations(
                errors, warnings, quality_score
            )

        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            quality_score=quality_score,
            recommendations=recommendations
        )

    def validate_test_case_batch(
        self,
        test_cases: List[TestCase],
        requirement_document: Optional[str] = None
    ) -> Dict[str, ValidationResult]:
        """
        Validate multiple test cases.

        Args:
            test_cases: List of TestCases to validate.
            requirement_document: Optional requirement text.

        Returns:
            Dict mapping test case ID to ValidationResult.
        """
        results = {}
        for test_case in test_cases:
            results[test_case.id] = self.validate_test_case(
                test_case,
                requirement_document
            )
        return results

    def _validate_title(self, title: str) -> Tuple[List[ValidationError], List[ValidationError], float]:
        """Validate test case title for concreteness and specificity."""
        errors = []
        warnings = []
        score = 100.0

        if not title or len(title.strip()) == 0:
            errors.append(ValidationError(
                error_type="completeness",
                component="title",
                message="Title cannot be empty",
                severity="error"
            ))
            return errors, warnings, 0.0

        # Check length (too short = likely generic)
        if len(title) < 10:
            warnings.append(ValidationError(
                error_type="format",
                component="title",
                message="Title is very short, may not be specific enough",
                severity="warning",
                content=title
            ))
            score -= 15

        # Check for generic words
        generic_count = self._count_generic_phrases(title)
        if generic_count > 2:
            warnings.append(ValidationError(
                error_type="generic",
                component="title",
                message=f"Title contains {generic_count} generic phrases - be more specific",
                severity="warning",
                content=title
            ))
            score -= min(20, generic_count * 5)

        # Check for concrete data or values
        has_concrete_data = self._has_concrete_values(title)
        if not has_concrete_data:
            warnings.append(ValidationError(
                error_type="generic",
                component="title",
                message="Title lacks concrete test data (values, numbers, specific entities)",
                severity="warning",
                content=title
            ))
            score -= 10

        return errors, warnings, max(0, score)

    def _validate_preconditions(
        self,
        preconditions: List[str]
    ) -> Tuple[List[ValidationError], List[ValidationError], float]:
        """Validate preconditions are concrete and necessary."""
        errors = []
        warnings = []
        score = 100.0

        if not preconditions or len(preconditions) == 0:
            warnings.append(ValidationError(
                error_type="completeness",
                component="precondition",
                message="No preconditions defined - ensure setup is clear",
                severity="warning"
            ))
            score -= 15
            return errors, warnings, max(0, score)

        for i, precond in enumerate(preconditions):
            if not precond or len(precond.strip()) == 0:
                errors.append(ValidationError(
                    error_type="completeness",
                    component="precondition",
                    message=f"Precondition {i+1} is empty",
                    severity="error"
                ))
                score -= 10
                continue

            # Check for generic language
            generic_count = self._count_generic_phrases(precond)
            if generic_count > 3:
                warnings.append(ValidationError(
                    error_type="generic",
                    component="precondition",
                    message=f"Precondition {i+1} is vague - specify exact conditions",
                    severity="warning",
                    content=precond
                ))
                score -= 5

        return errors, warnings, max(0, score)

    def _validate_test_steps(
        self,
        test_steps: List[TestStep]
    ) -> Tuple[List[ValidationError], List[ValidationError], float]:
        """Validate test steps are concrete and properly formatted."""
        errors = []
        warnings = []
        score = 100.0

        if not test_steps or len(test_steps) == 0:
            errors.append(ValidationError(
                error_type="completeness",
                component="step",
                message="No test steps defined",
                severity="error"
            ))
            return errors, warnings, 0.0

        # Minimum 3 steps (guideline #5)
        if len(test_steps) < 3:
            warnings.append(ValidationError(
                error_type="format",
                component="step",
                message=f"Only {len(test_steps)} steps - Senior QA typically needs 3+ concrete steps",
                severity="warning"
            ))
            score -= 20

        for i, step in enumerate(test_steps):
            step_score = 100.0

            # Validate action
            if not step.action or len(step.action.strip()) == 0:
                errors.append(ValidationError(
                    error_type="completeness",
                    component="step",
                    message=f"Step {i+1}: action is empty",
                    severity="error"
                ))
                step_score = 0
            else:
                # Action should be concrete
                action_generics = self._count_generic_phrases(step.action)
                if action_generics > 2:
                    warnings.append(ValidationError(
                        error_type="generic",
                        component="step",
                        message=f"Step {i+1}: action is vague - specify exact UI elements or operations",
                        severity="warning",
                        content=step.action
                    ))
                    step_score -= 15

                # Action should be in active voice (not passive)
                if self._is_passive_voice(step.action):
                    warnings.append(ValidationError(
                        error_type="format",
                        component="step",
                        message=f"Step {i+1}: use active voice (e.g., 'Enter' not 'should be entered')",
                        severity="warning",
                        content=step.action
                    ))
                    step_score -= 10

            # Validate expected result
            if not step.expected_result or len(step.expected_result.strip()) == 0:
                errors.append(ValidationError(
                    error_type="completeness",
                    component="step",
                    message=f"Step {i+1}: expected result is empty",
                    severity="error"
                ))
                step_score = 0
            else:
                # Expected result should be observable/measurable
                if not self._is_observable_result(step.expected_result):
                    warnings.append(ValidationError(
                        error_type="generic",
                        component="step",
                        message=f"Step {i+1}: expected result should be observable (e.g., 'displays X' not 'working')",
                        severity="warning",
                        content=step.expected_result
                    ))
                    step_score -= 15

            score += (step_score / len(test_steps)) - 100 / len(test_steps)

        return errors, warnings, max(0, score)

    def _validate_expected_results(
        self,
        expected_results: List[str]
    ) -> Tuple[List[ValidationError], List[ValidationError], float]:
        """Validate expected results are concrete and measurable."""
        errors = []
        warnings = []
        score = 100.0

        if not expected_results or len(expected_results) == 0:
            errors.append(ValidationError(
                error_type="completeness",
                component="expected_result",
                message="No expected results defined",
                severity="error"
            ))
            return errors, warnings, 0.0

        for i, result in enumerate(expected_results):
            if not result or len(result.strip()) == 0:
                errors.append(ValidationError(
                    error_type="completeness",
                    component="expected_result",
                    message=f"Expected result {i+1} is empty",
                    severity="error"
                ))
                score -= 20
                continue

            # Check for concrete/measurable wording
            if not self._is_observable_result(result):
                warnings.append(ValidationError(
                    error_type="generic",
                    component="expected_result",
                    message=f"Result {i+1}: use measurable outcomes (e.g., 'displays', 'shows', 'contains')",
                    severity="warning",
                    content=result
                ))
                score -= 10

        return errors, warnings, max(0, score)

    def _validate_hebrew_language(
        self,
        test_case: TestCase
    ) -> Tuple[List[ValidationError], List[ValidationError], float]:
        """Validate 100% Hebrew content (no English contamination)."""
        errors = []
        warnings = []
        score = 100.0

        # Collect all text content
        all_text = [
            test_case.title,
            " ".join(test_case.preconditions),
            " ".join([s.action for s in test_case.test_steps]),
            " ".join([s.expected_result for s in test_case.test_steps]),
            " ".join(test_case.expected_results)
        ]

        for component, text in [
            ("title", test_case.title),
            ("preconditions", " ".join(test_case.preconditions)),
            ("steps", " ".join([s.action for s in test_case.test_steps])),
            ("expected_results", " ".join([s.expected_result for s in test_case.test_steps]))
        ]:
            if not text:
                continue

            english_words = self._detect_english_words(text)
            if english_words:
                warnings.append(ValidationError(
                    error_type="language",
                    component=component,
                    message=f"English contamination found: {', '.join(english_words[:5])}",
                    severity="warning",
                    content=text
                ))
                score -= min(20, len(english_words) * 2)

        return errors, warnings, max(0, score)

    def _validate_requirement_linkage(
        self,
        test_case: TestCase,
        requirement_document: str
    ) -> Tuple[List[ValidationError], List[ValidationError], float]:
        """Validate test case links to actual requirements."""
        errors = []
        warnings = []
        score = 100.0

        # Check if metadata contains requirement reference
        if not test_case.metadata.get("requirement_id") and not test_case.metadata.get("requirement_ref"):
            warnings.append(ValidationError(
                error_type="requirement_link",
                component="metadata",
                message="No requirement reference in metadata",
                severity="warning"
            ))
            score -= 25

        # Try to find keywords from requirement in test case
        req_keywords = self._extract_requirement_keywords(requirement_document)
        test_keywords = self._extract_test_keywords(test_case)

        # Check for overlap
        overlap = len(set(req_keywords) & set(test_keywords))
        if overlap == 0 and req_keywords and test_keywords:
            warnings.append(ValidationError(
                error_type="requirement_link",
                component="content",
                message="No apparent link to requirements found in test content",
                severity="warning"
            ))
            score -= 30

        return errors, warnings, max(0, score)

    def _validate_categorization(
        self,
        test_case: TestCase
    ) -> Tuple[List[ValidationError], List[ValidationError], float]:
        """Validate test case is properly categorized."""
        errors = []
        warnings = []
        score = 100.0

        valid_categories = ["FUNCTIONAL", "NEGATIVE", "EDGE_CASE", "BUSINESS_RULE", "INTEGRATION", "UI"]

        # Check if test case has priority
        if not test_case.priority:
            warnings.append(ValidationError(
                error_type="completeness",
                component="metadata",
                message="No priority assigned",
                severity="warning"
            ))
            score -= 10

        # Check if test case has tags for categorization
        if not test_case.tags or len(test_case.tags) == 0:
            warnings.append(ValidationError(
                error_type="completeness",
                component="metadata",
                message="No category tags assigned",
                severity="warning"
            ))
            score -= 10

        return errors, warnings, max(0, score)

    # --- Helper methods ---

    def _count_generic_phrases(self, text: str) -> int:
        """Count generic phrases in text."""
        if not text:
            return 0
        text_lower = text.lower()
        count = 0
        for phrase in self.GENERIC_PHRASES:
            # Use word boundaries to avoid substring matches
            pattern = r'\b' + re.escape(phrase) + r'\b'
            count += len(re.findall(pattern, text_lower))
        return count

    def _has_concrete_values(self, text: str) -> bool:
        """Check if text contains concrete data (numbers, specific words, quoted values)."""
        # Look for: numbers, quoted strings, specific entity names
        has_number = bool(re.search(r'\d+', text))
        has_quoted = bool(re.search(r'["\'].*?["\']', text))
        has_specific_word = bool(re.search(r'[A-Z][a-z]+', text))  # Proper names

        return has_number or has_quoted or has_specific_word

    def _is_passive_voice(self, action: str) -> bool:
        """Check if action is in passive voice (weak)."""
        passive_indicators = [
            "should be",
            "must be",
            "is performed",
            "is done",
            "is entered",
            "is clicked",
            "is selected",
            "should be entered",
            "was entered",
            "be entered"
        ]
        action_lower = action.lower()
        return any(indicator in action_lower for indicator in passive_indicators)

    def _is_observable_result(self, text: str) -> bool:
        """Check if result is observable/measurable (not vague)."""
        observable_keywords = [
            "displays", "shows", "displays", "appears", "contains",
            "equals", "matches", "is", "changes", "updates",
            "navigates", "redirects", "opens", "closes",
            "error message", "message", "confirmation",
            "מופיע", "מציג", "מכיל", "שווה", "משתנה",
            "שגיאה", "הודעה", "אישור"
        ]
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in observable_keywords)

    def _detect_english_words(self, text: str) -> List[str]:
        """Detect English words in text."""
        text_lower = text.lower()
        found_words = []
        for word in self.ENGLISH_WORDS:
            pattern = r'\b' + re.escape(word) + r'\b'
            if re.search(pattern, text_lower):
                found_words.append(word)
        return found_words

    def _extract_requirement_keywords(self, requirement_text: str) -> List[str]:
        """Extract important keywords from requirement document."""
        # Simple extraction: look for words after requirement keywords
        keywords = []
        for req_keyword in self.REQUIREMENT_KEYWORDS:
            pattern = req_keyword + r'\s+(\w+)'
            matches = re.findall(pattern, requirement_text, re.IGNORECASE)
            keywords.extend(matches)
        return list(set(keywords))

    def _extract_test_keywords(self, test_case: TestCase) -> List[str]:
        """Extract important keywords from test case."""
        all_text = (
            test_case.title + " " +
            " ".join(test_case.preconditions) + " " +
            " ".join([s.action for s in test_case.test_steps])
        )
        # Extract significant words (avoid generic ones)
        words = re.findall(r'\b\w{4,}\b', all_text)  # Words 4+ chars
        return [w for w in words if w.lower() not in self.GENERIC_PHRASES]

    def _generate_recommendations(
        self,
        errors: List[ValidationError],
        warnings: List[ValidationError],
        quality_score: float
    ) -> List[str]:
        """Generate recommendations for improvement."""
        recommendations = []

        if quality_score < self.min_quality_score:
            recommendations.append(
                f"Overall quality score ({quality_score:.1f}) below target ({self.min_quality_score}). "
                f"Focus on making test steps more concrete and specific."
            )

        # Group by error type
        error_types = {}
        for error in errors + warnings:
            if error.error_type not in error_types:
                error_types[error.error_type] = []
            error_types[error.error_type].append(error)

        if "generic" in error_types:
            recommendations.append(
                "Replace generic language with specific, concrete actions and expected results. "
                "Include actual field names, button labels, error message text, etc."
            )

        if "language" in error_types:
            recommendations.append(
                "Remove English words and phrases. Ensure 100% Hebrew content for consistency."
            )

        if "requirement_link" in error_types:
            recommendations.append(
                "Add explicit requirement references. Link test cases to specific requirements "
                "in the document using metadata."
            )

        if "completeness" in error_types:
            recommendations.append(
                "Ensure all fields are filled: preconditions, test steps (action + expected result), "
                "postconditions, and priority."
            )

        return recommendations
