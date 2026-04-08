"""
Persistent storage manager for scenarios and project data.
"""
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from app.core.models import Chapter, TestScenario, TestCase

logger = logging.getLogger(__name__)


class PersistenceManager:
    """Manages persistent storage of project data including scenarios and chapters."""

    def __init__(self, base_path: str = "./projects"):
        """
        Initialize PersistenceManager.

        Args:
            base_path: Base directory for storing project data.
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"PersistenceManager initialized with base_path: {self.base_path}")

    def _get_project_dir(self, project_id: str) -> Path:
        """Get project directory path."""
        project_dir = self.base_path / project_id
        project_dir.mkdir(parents=True, exist_ok=True)
        return project_dir

    def save_scenarios(
        self, project_id: str, scenarios: Dict[str, List[TestScenario]]
    ) -> bool:
        """
        Save scenarios for a project.

        Args:
            project_id: Project ID.
            scenarios: Dict mapping chapter_id to list of TestScenario objects.

        Returns:
            True if successful, False otherwise.
        """
        try:
            project_dir = self._get_project_dir(project_id)
            scenarios_file = project_dir / "scenarios.json"

            # Convert scenarios to dict format
            scenarios_data = {}
            for chapter_id, scenario_list in scenarios.items():
                scenarios_data[chapter_id] = [s.to_dict() for s in scenario_list]

            with open(scenarios_file, "w") as f:
                json.dump(scenarios_data, f, indent=2)

            logger.info(f"Saved scenarios for project {project_id}: {len(scenarios_data)} chapters")
            return True
        except Exception as e:
            logger.error(f"Failed to save scenarios: {e}")
            return False

    def load_scenarios(self, project_id: str) -> Optional[Dict[str, List[TestScenario]]]:
        """
        Load scenarios for a project.

        Args:
            project_id: Project ID.

        Returns:
            Dict mapping chapter_id to list of TestScenario objects, or None if not found.
        """
        try:
            project_dir = self._get_project_dir(project_id)
            scenarios_file = project_dir / "scenarios.json"

            if not scenarios_file.exists():
                logger.debug(f"No scenarios file found for project {project_id}")
                return None

            with open(scenarios_file, "r") as f:
                scenarios_data = json.load(f)

            # Convert dict format back to TestScenario objects
            scenarios = {}
            for chapter_id, scenario_list in scenarios_data.items():
                scenarios[chapter_id] = [TestScenario.from_dict(s) for s in scenario_list]

            logger.info(f"Loaded scenarios for project {project_id}: {len(scenarios)} chapters")
            return scenarios
        except Exception as e:
            logger.error(f"Failed to load scenarios: {e}")
            return None

    def save_chapters(self, project_id: str, chapters: List[Chapter]) -> bool:
        """
        Save chapters for a project.

        Args:
            project_id: Project ID.
            chapters: List of Chapter objects.

        Returns:
            True if successful, False otherwise.
        """
        try:
            project_dir = self._get_project_dir(project_id)
            chapters_file = project_dir / "chapters.json"

            # Convert chapters to dict format
            chapters_data = [ch.to_dict() for ch in chapters]

            with open(chapters_file, "w") as f:
                json.dump(chapters_data, f, indent=2)

            logger.info(f"Saved {len(chapters_data)} chapters for project {project_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to save chapters: {e}")
            return False

    def load_chapters(self, project_id: str) -> Optional[List[Chapter]]:
        """
        Load chapters for a project.

        Args:
            project_id: Project ID.

        Returns:
            List of Chapter objects, or None if not found.
        """
        try:
            project_dir = self._get_project_dir(project_id)
            chapters_file = project_dir / "chapters.json"

            if not chapters_file.exists():
                logger.debug(f"No chapters file found for project {project_id}")
                return None

            with open(chapters_file, "r") as f:
                chapters_data = json.load(f)

            # Convert dict format back to Chapter objects
            chapters = [Chapter.from_dict(ch) for ch in chapters_data]

            logger.info(f"Loaded {len(chapters)} chapters for project {project_id}")
            return chapters
        except Exception as e:
            logger.error(f"Failed to load chapters: {e}")
            return None

    def save_test_cases(
        self, project_id: str, test_cases: Dict[str, List[TestCase]]
    ) -> bool:
        """
        Save test cases for a project.

        Args:
            project_id: Project ID.
            test_cases: Dict mapping scenario_id to list of TestCase objects.

        Returns:
            True if successful, False otherwise.
        """
        try:
            project_dir = self._get_project_dir(project_id)
            test_cases_file = project_dir / "test_cases.json"

            # Convert test_cases to dict format
            test_cases_data = {}
            for scenario_id, test_case_list in test_cases.items():
                test_cases_data[scenario_id] = [tc.to_dict() for tc in test_case_list]

            with open(test_cases_file, "w") as f:
                json.dump(test_cases_data, f, indent=2)

            logger.info(f"Saved test cases for project {project_id}: {len(test_cases_data)} scenarios")
            return True
        except Exception as e:
            logger.error(f"Failed to save test cases: {e}")
            return False

    def load_test_cases(self, project_id: str) -> Optional[Dict[str, List[TestCase]]]:
        """
        Load test cases for a project.

        Args:
            project_id: Project ID.

        Returns:
            Dict mapping scenario_id to list of TestCase objects, or None if not found.
        """
        try:
            project_dir = self._get_project_dir(project_id)
            test_cases_file = project_dir / "test_cases.json"

            if not test_cases_file.exists():
                logger.debug(f"No test cases file found for project {project_id}")
                return None

            with open(test_cases_file, "r") as f:
                test_cases_data = json.load(f)

            # Convert dict format back to TestCase objects
            test_cases = {}
            for scenario_id, test_case_list in test_cases_data.items():
                test_cases[scenario_id] = [TestCase.from_dict(tc) for tc in test_case_list]

            logger.info(f"Loaded test cases for project {project_id}: {len(test_cases)} scenarios")
            return test_cases
        except Exception as e:
            logger.error(f"Failed to load test cases: {e}")
            return None

    def save_project(
        self,
        project_id: str,
        chapters: List[Chapter],
        scenarios: Dict[str, List[TestScenario]],
        test_cases: Optional[Dict[str, List[TestCase]]] = None,
    ) -> bool:
        """
        Save entire project data atomically.

        Args:
            project_id: Project ID.
            chapters: List of chapters.
            scenarios: Dict of scenarios by chapter_id.
            test_cases: Optional dict of test_cases by scenario_id.

        Returns:
            True if all saves successful, False otherwise.
        """
        try:
            chapters_ok = self.save_chapters(project_id, chapters)
            scenarios_ok = self.save_scenarios(project_id, scenarios)
            test_cases_ok = True
            if test_cases:
                test_cases_ok = self.save_test_cases(project_id, test_cases)

            success = chapters_ok and scenarios_ok and test_cases_ok
            if success:
                logger.info(f"Project {project_id} saved successfully")
            return success
        except Exception as e:
            logger.error(f"Failed to save project {project_id}: {e}")
            return False

    def load_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """
        Load entire project data.

        Args:
            project_id: Project ID.

        Returns:
            Dict with keys 'chapters', 'scenarios', 'test_cases', or None if not found.
        """
        try:
            chapters = self.load_chapters(project_id)
            scenarios = self.load_scenarios(project_id)
            test_cases = self.load_test_cases(project_id)

            if chapters is None and scenarios is None and test_cases is None:
                logger.debug(f"No project data found for {project_id}")
                return None

            logger.info(f"Project {project_id} loaded successfully")
            return {
                "chapters": chapters or [],
                "scenarios": scenarios or {},
                "test_cases": test_cases or {},
            }
        except Exception as e:
            logger.error(f"Failed to load project {project_id}: {e}")
            return None

    def project_exists(self, project_id: str) -> bool:
        """Check if project data exists."""
        project_dir = self._get_project_dir(project_id)
        return (project_dir / "scenarios.json").exists() or (project_dir / "chapters.json").exists()
