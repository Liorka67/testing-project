"""
Coverage analysis module for test scenarios and test cases.
Provides insights into chapter and project-level coverage.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from app.core.models import Chapter, TestScenario, TestCase
import re
import logging

logger = logging.getLogger(__name__)


@dataclass
class ChapterCoverage:
    """Coverage analysis for a single chapter"""
    chapter_id: str
    chapter_name: str
    content_length: int
    scenario_count: int
    test_case_count: int
    key_terms: List[str] = field(default_factory=list)
    covered_terms: List[str] = field(default_factory=list)
    uncovered_terms: List[str] = field(default_factory=list)
    coverage_percentage: float = 0.0
    coverage_quality: str = "Unknown"  # Poor, Fair, Good, Excellent
    suggestions: List[str] = field(default_factory=list)


@dataclass
class ProjectCoverage:
    """Overall project coverage analysis"""
    total_chapters: int
    total_scenarios: int
    total_test_cases: int
    chapters_with_scenarios: int
    chapters_with_test_cases: int
    overall_coverage_percentage: float
    coverage_quality: str
    chapter_coverages: List[ChapterCoverage] = field(default_factory=list)
    uncovered_chapters: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


class CoverageAnalyzer:
    """Analyzes test coverage for chapters and projects"""
    
    def __init__(self):
        self.stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this',
            'that', 'these', 'those', 'it', 'its', 'they', 'them', 'their'
        }
    
    def extract_key_terms(self, text: str, max_terms: int = 20) -> List[str]:
        """Extract key terms from text for coverage analysis"""
        if not text:
            return []
        
        # Clean and normalize text
        text = text.lower()
        
        # Extract words (including Hebrew)
        words = re.findall(r'[\w\u0590-\u05FF]+', text)
        
        # Filter meaningful words
        meaningful_words = [
            word for word in words 
            if len(word) >= 3 and word not in self.stop_words
        ]
        
        # Count frequency and get most common terms
        from collections import Counter
        word_counts = Counter(meaningful_words)
        key_terms = [word for word, count in word_counts.most_common(max_terms)]
        
        return key_terms
    
    def calculate_term_coverage(self, chapter_terms: List[str], scenario_terms: List[str]) -> Tuple[List[str], List[str], float]:
        """Calculate which terms are covered by scenarios"""
        if not chapter_terms:
            return [], [], 0.0
        
        chapter_set = set(chapter_terms)
        scenario_set = set(scenario_terms)
        
        covered_terms = list(chapter_set.intersection(scenario_set))
        uncovered_terms = list(chapter_set - scenario_set)
        
        coverage_percentage = len(covered_terms) / len(chapter_terms) * 100 if chapter_terms else 0.0
        
        return covered_terms, uncovered_terms, coverage_percentage
    
    def get_coverage_quality(self, coverage_percentage: float) -> str:
        """Determine coverage quality based on percentage"""
        if coverage_percentage >= 80:
            return "Excellent"
        elif coverage_percentage >= 60:
            return "Good"
        elif coverage_percentage >= 40:
            return "Fair"
        else:
            return "Poor"
    
    def generate_chapter_suggestions(self, chapter_coverage: ChapterCoverage) -> List[str]:
        """Generate suggestions for improving chapter coverage"""
        suggestions = []
        
        if chapter_coverage.scenario_count == 0:
            suggestions.append("Generate test scenarios for this chapter")
        elif chapter_coverage.scenario_count < 3:
            suggestions.append("Consider adding more test scenarios to improve coverage")
        
        if chapter_coverage.test_case_count == 0 and chapter_coverage.scenario_count > 0:
            suggestions.append("Generate test cases from existing scenarios")
        
        if chapter_coverage.coverage_percentage < 50:
            suggestions.append("Focus on uncovered areas: " + ", ".join(chapter_coverage.uncovered_terms[:5]))
        
        if len(chapter_coverage.uncovered_terms) > 10:
            suggestions.append("Many terms are uncovered - consider edge cases and error scenarios")
        
        return suggestions
    
    def analyze_chapter_coverage(
        self,
        chapter: Chapter,
        scenarios: List[TestScenario],
        test_cases: List[TestCase]
    ) -> ChapterCoverage:
        """Analyze coverage for a single chapter using scenario categories"""

        # Extract key terms from chapter content
        chapter_terms = self.extract_key_terms(chapter.content)

        # Analyze scenarios by category
        category_counts = {
            'FUNCTIONAL': 0,
            'BUSINESS_RULE': 0,
            'NEGATIVE': 0,
            'EDGE_CASE': 0,
            'INTEGRATION': 0
        }

        for scenario in scenarios:
            category = getattr(scenario, 'category', 'FUNCTIONAL').upper()
            if category in category_counts:
                category_counts[category] += 1
            else:
                # Default to FUNCTIONAL for unknown categories
                category_counts['FUNCTIONAL'] += 1

        # Calculate coverage percentage based on scenario diversity
        # Coverage = how many different test types are present / expected coverage areas
        covered_categories = sum(1 for count in category_counts.values() if count > 0)
        expected_categories = 4  # FUNCTIONAL, BUSINESS_RULE, NEGATIVE, EDGE_CASE

        # If we have test cases or scenarios, minimum coverage is not 0%
        if len(test_cases) > 0 or len(scenarios) > 0:
            # Base coverage on test case count and scenario diversity
            base_coverage = (len(test_cases) / max(len(scenarios), 1) * 50) if scenarios else 50
            category_coverage = (covered_categories / expected_categories) * 50
            coverage_percentage = min(100, base_coverage + category_coverage)
        else:
            coverage_percentage = 0.0

        # Extract terms from scenarios (names + descriptions)
        scenario_text_parts = []
        for scenario in scenarios:
            scenario_text_parts.append(scenario.name)
            if hasattr(scenario, 'description') and scenario.description:
                scenario_text_parts.append(scenario.description)
            if hasattr(scenario, 'rationale') and scenario.rationale:
                scenario_text_parts.append(scenario.rationale)

        # Extract terms from test cases
        test_case_text_parts = []
        for test_case in test_cases:
            if hasattr(test_case, 'title') and test_case.title:
                test_case_text_parts.append(test_case.title)
            if hasattr(test_case, 'test_steps') and test_case.test_steps:
                for step in test_case.test_steps:
                    if hasattr(step, 'action') and step.action:
                        test_case_text_parts.append(step.action)

        # Combine all test-related text
        all_test_text = " ".join(scenario_text_parts + test_case_text_parts)
        test_terms = self.extract_key_terms(all_test_text)

        # Calculate term coverage
        covered_terms, uncovered_terms, term_coverage = self.calculate_term_coverage(
            chapter_terms, test_terms
        )

        # Determine coverage quality based on calculated percentage
        coverage_quality = self.get_coverage_quality(coverage_percentage)

        # Create chapter coverage object
        chapter_coverage = ChapterCoverage(
            chapter_id=chapter.id,
            chapter_name=chapter.name,
            content_length=len(chapter.content),
            scenario_count=len(scenarios),
            test_case_count=len(test_cases),
            key_terms=chapter_terms,
            covered_terms=covered_terms,
            uncovered_terms=uncovered_terms,
            coverage_percentage=coverage_percentage,
            coverage_quality=coverage_quality
        )

        # Generate suggestions
        chapter_coverage.suggestions = self.generate_chapter_suggestions(chapter_coverage)

        logger.info(
            f"Chapter '{chapter.name}' coverage: {coverage_percentage:.1f}% ({coverage_quality}) | "
            f"Categories: F={category_counts['FUNCTIONAL']}, "
            f"BR={category_counts['BUSINESS_RULE']}, "
            f"N={category_counts['NEGATIVE']}, "
            f"EC={category_counts['EDGE_CASE']}"
        )
        logger.debug(f"  - Chapter terms: {len(chapter_terms)}, Covered: {len(covered_terms)}, Uncovered: {len(uncovered_terms)}")
        logger.debug(f"  - Scenarios: {len(scenarios)}, Test cases: {len(test_cases)}")

        return chapter_coverage
    
    def analyze_project_coverage(
        self,
        chapters: List[Chapter],
        all_scenarios: Dict[str, List[TestScenario]],
        all_test_cases: Dict[str, List[TestCase]]
    ) -> ProjectCoverage:
        """Analyze overall project coverage"""
        
        chapter_coverages = []
        total_scenarios = 0
        total_test_cases = 0
        chapters_with_scenarios = 0
        chapters_with_test_cases = 0
        uncovered_chapters = []
        
        # Analyze each chapter
        for chapter in chapters:
            scenarios = all_scenarios.get(chapter.id, [])
            test_cases = all_test_cases.get(chapter.id, [])
            
            chapter_coverage = self.analyze_chapter_coverage(chapter, scenarios, test_cases)
            chapter_coverages.append(chapter_coverage)
            
            total_scenarios += len(scenarios)
            total_test_cases += len(test_cases)
            
            if len(scenarios) > 0:
                chapters_with_scenarios += 1
            else:
                uncovered_chapters.append(chapter.name)
            
            if len(test_cases) > 0:
                chapters_with_test_cases += 1
        
        # Calculate overall coverage percentage
        if chapter_coverages:
            overall_coverage_percentage = sum(cc.coverage_percentage for cc in chapter_coverages) / len(chapter_coverages)
        else:
            overall_coverage_percentage = 0.0
        
        # Determine overall coverage quality
        coverage_quality = self.get_coverage_quality(overall_coverage_percentage)
        
        # Generate project-level suggestions
        suggestions = self.generate_project_suggestions(
            chapters, chapter_coverages, uncovered_chapters
        )
        
        project_coverage = ProjectCoverage(
            total_chapters=len(chapters),
            total_scenarios=total_scenarios,
            total_test_cases=total_test_cases,
            chapters_with_scenarios=chapters_with_scenarios,
            chapters_with_test_cases=chapters_with_test_cases,
            overall_coverage_percentage=overall_coverage_percentage,
            coverage_quality=coverage_quality,
            chapter_coverages=chapter_coverages,
            uncovered_chapters=uncovered_chapters,
            suggestions=suggestions
        )
        
        logger.info(f"Project coverage: {overall_coverage_percentage:.1f}% ({coverage_quality})")
        
        return project_coverage
    
    def generate_project_suggestions(
        self,
        chapters: List[Chapter],
        chapter_coverages: List[ChapterCoverage],
        uncovered_chapters: List[str]
    ) -> List[str]:
        """Generate project-level improvement suggestions"""
        suggestions = []
        
        if uncovered_chapters:
            suggestions.append(f"Generate scenarios for {len(uncovered_chapters)} uncovered chapters: {', '.join(uncovered_chapters[:3])}")
        
        poor_coverage_chapters = [cc for cc in chapter_coverages if cc.coverage_quality == "Poor"]
        if poor_coverage_chapters:
            suggestions.append(f"Improve coverage for {len(poor_coverage_chapters)} chapters with poor coverage")
        
        chapters_without_tests = [cc for cc in chapter_coverages if cc.scenario_count > 0 and cc.test_case_count == 0]
        if chapters_without_tests:
            suggestions.append(f"Generate test cases for {len(chapters_without_tests)} chapters that have scenarios but no test cases")
        
        if len(chapter_coverages) > 0:
            avg_scenarios_per_chapter = sum(cc.scenario_count for cc in chapter_coverages) / len(chapter_coverages)
            if avg_scenarios_per_chapter < 3:
                suggestions.append("Consider generating more scenarios per chapter (current average: {:.1f})".format(avg_scenarios_per_chapter))
        
        return suggestions