"""
Output storage for test artifacts with versioning support.
"""
import os
import json
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
from app.core.models import Chapter, TestScenario, TestCase

logger = logging.getLogger(__name__)


class OutputStore:
    """
    Manages hierarchical storage of test artifacts.
    
    Storage structure (Windows-friendly with short paths):
    base_path/
        p/
            {short_project_id}/
                meta.json
                ch/
                    {short_chapter_id}.json
                sc/
                    {short_scenario_id}.json
                tc/
                    {short_test_case_id}/
                        v1.json
                        v2.json
                        ...
    
    Note: Uses first 8 characters of UUIDs to keep paths short for Windows.
    """
    
    def __init__(self, base_path: str = "./output_store"):
        """
        Initialize OutputStore.
        
        Args:
            base_path: Base directory for storage.
        """
        self.base_path = Path(base_path)
        self._ensure_base_directory()
        
        logger.info(f"OutputStore initialized at: {self.base_path}")
    
    def _short_id(self, full_id: str) -> str:
        """
        Get short version of ID (first 8 characters).
        
        Args:
            full_id: Full UUID string.
        
        Returns:
            First 8 characters of the ID.
        """
        return full_id[:8] if len(full_id) >= 8 else full_id
    
    def _ensure_base_directory(self):
        """Create base directory if it doesn't exist."""
        self.base_path.mkdir(parents=True, exist_ok=True)
        projects_dir = self.base_path / "p"
        projects_dir.mkdir(exist_ok=True)
    
    def _get_project_path(self, project_id: str) -> Path:
        """Get path to project directory."""
        return self.base_path / "p" / self._short_id(project_id)
    
    def _get_chapters_dir(self, project_id: str) -> Path:
        """Get path to chapters directory."""
        return self._get_project_path(project_id) / "ch"
    
    def _get_scenarios_dir(self, project_id: str) -> Path:
        """Get path to scenarios directory."""
        return self._get_project_path(project_id) / "sc"
    
    def _get_test_cases_dir(self, project_id: str) -> Path:
        """Get path to test cases directory."""
        return self._get_project_path(project_id) / "tc"
    
    def _get_test_case_path(
        self,
        project_id: str,
        test_case_id: str
    ) -> Path:
        """Get path to test case directory."""
        return self._get_test_cases_dir(project_id) / self._short_id(test_case_id)
    
    def save_chapters(
        self,
        project_id: str,
        chapters: List[Chapter]
    ) -> None:
        """
        Save chapters for a project.
        
        Args:
            project_id: Project identifier.
            chapters: List of Chapter objects to save.
        """
        logger.info(f"Saving {len(chapters)} chapters for project {project_id}")
        
        chapters_dir = self._get_chapters_dir(project_id)
        chapters_dir.mkdir(parents=True, exist_ok=True)
        
        for chapter in chapters:
            # Save chapter data with short ID as filename
            chapter_file = chapters_dir / f"{self._short_id(chapter.id)}.json"
            with open(chapter_file, 'w', encoding='utf-8') as f:
                json.dump(chapter.to_dict(), f, indent=2, ensure_ascii=False)
            
            logger.debug(f"Saved chapter: {chapter.name} ({self._short_id(chapter.id)})")
    
    def get_chapters(self, project_id: str) -> List[Chapter]:
        """
        Retrieve chapters for a project.
        
        Args:
            project_id: Project identifier.
        
        Returns:
            List of Chapter objects.
        """
        chapters = []
        chapters_dir = self._get_chapters_dir(project_id)
        
        if not chapters_dir.exists():
            logger.warning(f"No chapters directory for project {project_id}")
            return chapters
        
        for chapter_file in chapters_dir.glob("*.json"):
            with open(chapter_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                chapters.append(Chapter.from_dict(data))
        
        logger.info(f"Retrieved {len(chapters)} chapters for project {project_id}")
        return chapters
    
    def save_scenarios(
        self,
        project_id: str,
        chapter_id: str,
        scenarios: List[TestScenario]
    ) -> None:
        """
        Save scenarios for a chapter.
        
        Args:
            project_id: Project identifier.
            chapter_id: Chapter identifier.
            scenarios: List of TestScenario objects to save.
        """
        logger.info(
            f"Saving {len(scenarios)} scenarios for chapter {chapter_id} "
            f"in project {project_id}"
        )
        
        scenarios_dir = self._get_scenarios_dir(project_id)
        scenarios_dir.mkdir(parents=True, exist_ok=True)
        
        for scenario in scenarios:
            # Save scenario data with short ID as filename
            scenario_file = scenarios_dir / f"{self._short_id(scenario.id)}.json"
            with open(scenario_file, 'w', encoding='utf-8') as f:
                json.dump(scenario.to_dict(), f, indent=2, ensure_ascii=False)
            
            logger.debug(f"Saved scenario: {scenario.name} ({self._short_id(scenario.id)})")
    
    def get_scenarios(
        self,
        project_id: str,
        chapter_id: str
    ) -> List[TestScenario]:
        """
        Retrieve scenarios for a chapter.
        
        Args:
            project_id: Project identifier.
            chapter_id: Chapter identifier (not used in flat structure, kept for API compatibility).
        
        Returns:
            List of TestScenario objects.
        """
        scenarios = []
        scenarios_dir = self._get_scenarios_dir(project_id)
        
        if not scenarios_dir.exists():
            logger.warning(f"No scenarios directory for project {project_id}")
            return scenarios
        
        for scenario_file in scenarios_dir.glob("*.json"):
            with open(scenario_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                scenario = TestScenario.from_dict(data)
                # Filter by chapter_id if needed
                if scenario.chapter_id == chapter_id:
                    scenarios.append(scenario)
        
        logger.info(f"Retrieved {len(scenarios)} scenarios for chapter {chapter_id}")
        return scenarios
    
    def save_test_case(
        self,
        project_id: str,
        test_case: TestCase
    ) -> int:
        """
        Save test case with automatic versioning.
        
        Args:
            project_id: Project identifier.
            test_case: TestCase object to save.
        
        Returns:
            Version number assigned to this test case.
        """
        test_case_path = self._get_test_case_path(project_id, test_case.id)
        test_case_path.mkdir(parents=True, exist_ok=True)
        
        # Determine next version number
        version = self._get_next_version(test_case_path)
        
        # Save test case with version
        version_file = test_case_path / f"v{version}.json"
        
        # Add metadata
        test_case_data = test_case.to_dict()
        test_case_data['version'] = version
        test_case_data['saved_at'] = datetime.now().isoformat()
        
        with open(version_file, 'w', encoding='utf-8') as f:
            json.dump(test_case_data, f, indent=2, ensure_ascii=False)
        
        logger.info(
            f"Saved test case: {test_case.title} ({self._short_id(test_case.id)}) "
            f"as version {version}"
        )
        
        return version
    
    def _get_next_version(self, test_case_path: Path) -> int:
        """
        Determine next version number for test case.
        
        Args:
            test_case_path: Path to test case directory.
        
        Returns:
            Next version number.
        """
        if not test_case_path.exists():
            return 1
        
        # Find existing versions
        versions = []
        for file in test_case_path.glob("v*.json"):
            try:
                version_num = int(file.stem[1:])  # Remove 'v' prefix
                versions.append(version_num)
            except ValueError:
                continue
        
        return max(versions) + 1 if versions else 1
    
    def get_test_case_versions(
        self,
        project_id: str,
        chapter_id: str,
        scenario_id: str,
        test_case_id: str
    ) -> List[TestCase]:
        """
        Retrieve all versions of a test case.
        
        Args:
            project_id: Project identifier.
            chapter_id: Chapter identifier (not used in flat structure, kept for API compatibility).
            scenario_id: Scenario identifier (not used in flat structure, kept for API compatibility).
            test_case_id: Test case identifier.
        
        Returns:
            List of TestCase objects, sorted by version (oldest first).
        """
        test_case_path = self._get_test_case_path(project_id, test_case_id)
        
        if not test_case_path.exists():
            logger.warning(f"No test case directory for {test_case_id}")
            return []
        
        versions = []
        for version_file in sorted(test_case_path.glob("v*.json")):
            with open(version_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                versions.append(TestCase.from_dict(data))
        
        logger.info(f"Retrieved {len(versions)} versions for test case {test_case_id}")
        return versions
    
    def get_latest_test_case(
        self,
        project_id: str,
        chapter_id: str,
        scenario_id: str,
        test_case_id: str
    ) -> Optional[TestCase]:
        """
        Retrieve latest version of a test case.
        
        Args:
            project_id: Project identifier.
            chapter_id: Chapter identifier (not used in flat structure, kept for API compatibility).
            scenario_id: Scenario identifier (not used in flat structure, kept for API compatibility).
            test_case_id: Test case identifier.
        
        Returns:
            Latest TestCase object or None if not found.
        """
        versions = self.get_test_case_versions(
            project_id,
            chapter_id,
            scenario_id,
            test_case_id
        )
        
        return versions[-1] if versions else None
    
    def save_project_metadata(
        self,
        project_id: str,
        metadata: Dict[str, Any]
    ) -> None:
        """
        Save project metadata.
        
        Args:
            project_id: Project identifier.
            metadata: Metadata dictionary.
        """
        project_path = self._get_project_path(project_id)
        project_path.mkdir(parents=True, exist_ok=True)
        
        metadata_file = project_path / "meta.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved metadata for project {project_id}")
    
    def get_project_metadata(self, project_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve project metadata.
        
        Args:
            project_id: Project identifier.
        
        Returns:
            Metadata dictionary or None if not found.
        """
        metadata_file = self._get_project_path(project_id) / "meta.json"
        
        if not metadata_file.exists():
            logger.warning(f"No metadata file for project {project_id}")
            return None
        
        with open(metadata_file, 'r', encoding='utf-8') as f:
            return json.load(f)
