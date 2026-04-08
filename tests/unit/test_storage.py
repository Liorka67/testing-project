"""
Unit tests for OutputStore and ExportEngine.
"""
import os
import json
import csv
import tempfile
import shutil
import pytest
from pathlib import Path
from app.storage.output_store import OutputStore
from app.storage.export_engine import ExportEngine
from app.core.models import Chapter, TestScenario, TestCase, TestStep


class TestOutputStore:
    """Test suite for OutputStore class."""
    
    @pytest.fixture
    def temp_storage(self):
        """Create temporary storage directory."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def output_store(self, temp_storage):
        """Create OutputStore instance with temp directory."""
        return OutputStore(base_path=temp_storage)
    
    @pytest.fixture
    def sample_chapter(self):
        """Create sample chapter."""
        return Chapter(
            id="chapter-1",
            name="User Authentication",
            content="The system shall allow users to login.",
            source_document="requirements.pdf"
        )
    
    @pytest.fixture
    def sample_scenario(self):
        """Create sample scenario."""
        return TestScenario(
            id="scenario-1",
            chapter_id="chapter-1",
            name="Valid login with correct credentials"
        )
    
    @pytest.fixture
    def sample_test_case(self):
        """Create sample test case."""
        return TestCase(
            id="tc-1",
            chapter_id="chapter-1",
            scenario_id="scenario-1",
            title="Test valid login",
            preconditions=["User has valid credentials"],
            test_steps=[
                TestStep(step_number=1, action="Enter username", expected_result="Accepted"),
                TestStep(step_number=2, action="Enter password", expected_result="Accepted"),
                TestStep(step_number=3, action="Click login", expected_result="Logged in")
            ],
            expected_results=["User successfully logged in"]
        )
    
    def test_instantiation(self, temp_storage):
        """Test OutputStore can be instantiated."""
        store = OutputStore(base_path=temp_storage)
        
        assert store is not None
        assert store.base_path == Path(temp_storage)
        assert (Path(temp_storage) / "projects").exists()
    
    def test_save_and_get_chapters(self, output_store, sample_chapter):
        """Test saving and retrieving chapters."""
        project_id = "project-1"
        chapters = [sample_chapter]
        
        # Save chapters
        output_store.save_chapters(project_id, chapters)
        
        # Verify file exists
        chapter_file = output_store._get_chapter_path(project_id, sample_chapter.id) / "chapter.json"
        assert chapter_file.exists()
        
        # Retrieve chapters
        retrieved = output_store.get_chapters(project_id)
        
        assert len(retrieved) == 1
        assert retrieved[0].id == sample_chapter.id
        assert retrieved[0].name == sample_chapter.name
    
    def test_save_and_get_scenarios(self, output_store, sample_scenario):
        """Test saving and retrieving scenarios."""
        project_id = "project-1"
        chapter_id = "chapter-1"
        scenarios = [sample_scenario]
        
        # Save scenarios
        output_store.save_scenarios(project_id, chapter_id, scenarios)
        
        # Verify file exists
        scenario_file = output_store._get_scenario_path(
            project_id, chapter_id, sample_scenario.id
        ) / "scenario.json"
        assert scenario_file.exists()
        
        # Retrieve scenarios
        retrieved = output_store.get_scenarios(project_id, chapter_id)
        
        assert len(retrieved) == 1
        assert retrieved[0].id == sample_scenario.id
        assert retrieved[0].name == sample_scenario.name
    
    def test_save_test_case_creates_version(self, output_store, sample_test_case):
        """Test saving test case creates version 1."""
        project_id = "project-1"
        
        # Save test case
        version = output_store.save_test_case(project_id, sample_test_case)
        
        assert version == 1
        
        # Verify file exists
        test_case_file = output_store._get_test_case_path(
            project_id,
            sample_test_case.chapter_id,
            sample_test_case.scenario_id,
            sample_test_case.id
        ) / "v1.json"
        assert test_case_file.exists()
    
    def test_save_test_case_increments_version(self, output_store, sample_test_case):
        """Test saving test case multiple times increments version."""
        project_id = "project-1"
        
        # Save first version
        version1 = output_store.save_test_case(project_id, sample_test_case)
        assert version1 == 1
        
        # Modify and save second version
        sample_test_case.title = "Updated test case"
        version2 = output_store.save_test_case(project_id, sample_test_case)
        assert version2 == 2
        
        # Verify both files exist
        test_case_path = output_store._get_test_case_path(
            project_id,
            sample_test_case.chapter_id,
            sample_test_case.scenario_id,
            sample_test_case.id
        )
        assert (test_case_path / "v1.json").exists()
        assert (test_case_path / "v2.json").exists()
    
    def test_get_test_case_versions(self, output_store, sample_test_case):
        """Test retrieving all versions of a test case."""
        project_id = "project-1"
        
        # Save multiple versions
        output_store.save_test_case(project_id, sample_test_case)
        
        sample_test_case.title = "Updated title"
        output_store.save_test_case(project_id, sample_test_case)
        
        sample_test_case.title = "Final title"
        output_store.save_test_case(project_id, sample_test_case)
        
        # Retrieve all versions
        versions = output_store.get_test_case_versions(
            project_id,
            sample_test_case.chapter_id,
            sample_test_case.scenario_id,
            sample_test_case.id
        )
        
        assert len(versions) == 3
        assert versions[0].title == "Test valid login"
        assert versions[1].title == "Updated title"
        assert versions[2].title == "Final title"
    
    def test_get_latest_test_case(self, output_store, sample_test_case):
        """Test retrieving latest version of a test case."""
        project_id = "project-1"
        
        # Save multiple versions
        output_store.save_test_case(project_id, sample_test_case)
        
        sample_test_case.title = "Latest version"
        output_store.save_test_case(project_id, sample_test_case)
        
        # Retrieve latest
        latest = output_store.get_latest_test_case(
            project_id,
            sample_test_case.chapter_id,
            sample_test_case.scenario_id,
            sample_test_case.id
        )
        
        assert latest is not None
        assert latest.title == "Latest version"
    
    def test_get_latest_test_case_not_found(self, output_store):
        """Test retrieving latest test case when none exists."""
        latest = output_store.get_latest_test_case(
            "project-1",
            "chapter-1",
            "scenario-1",
            "tc-999"
        )
        
        assert latest is None
    
    def test_save_and_get_project_metadata(self, output_store):
        """Test saving and retrieving project metadata."""
        project_id = "project-1"
        metadata = {
            "name": "Test Project",
            "created_at": "2024-01-01",
            "description": "Test project description"
        }
        
        # Save metadata
        output_store.save_project_metadata(project_id, metadata)
        
        # Retrieve metadata
        retrieved = output_store.get_project_metadata(project_id)
        
        assert retrieved is not None
        assert retrieved["name"] == "Test Project"
        assert retrieved["description"] == "Test project description"
    
    def test_get_project_metadata_not_found(self, output_store):
        """Test retrieving metadata for non-existent project."""
        metadata = output_store.get_project_metadata("non-existent")
        
        assert metadata is None
    
    def test_hebrew_content_preservation(self, output_store):
        """Test that Hebrew content is preserved in storage."""
        project_id = "project-1"
        
        hebrew_chapter = Chapter(
            id="chapter-hebrew",
            name="אימות משתמש",
            content="המערכת תאפשר למשתמשים להתחבר.",
            source_document="requirements.pdf"
        )
        
        # Save and retrieve
        output_store.save_chapters(project_id, [hebrew_chapter])
        retrieved = output_store.get_chapters(project_id)
        
        assert len(retrieved) == 1
        assert retrieved[0].name == "אימות משתמש"
        assert retrieved[0].content == "המערכת תאפשר למשתמשים להתחבר."


class TestExportEngine:
    """Test suite for ExportEngine class."""
    
    @pytest.fixture
    def temp_export_dir(self):
        """Create temporary export directory."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def export_engine(self, temp_export_dir):
        """Create ExportEngine instance with temp directory."""
        return ExportEngine(output_dir=temp_export_dir)
    
    @pytest.fixture
    def sample_test_cases(self):
        """Create sample test cases."""
        return [
            TestCase(
                id="tc-1",
                chapter_id="chapter-1",
                scenario_id="scenario-1",
                title="Test valid login",
                preconditions=["User has credentials"],
                test_steps=[
                    TestStep(1, "Enter username", "Accepted"),
                    TestStep(2, "Click login", "Logged in")
                ],
                expected_results=["User logged in successfully"]
            ),
            TestCase(
                id="tc-2",
                chapter_id="chapter-1",
                scenario_id="scenario-2",
                title="Test invalid login",
                preconditions=["User has invalid credentials"],
                test_steps=[
                    TestStep(1, "Enter wrong password", "Error shown")
                ],
                expected_results=["Login fails with error"]
            )
        ]
    
    def test_instantiation(self, temp_export_dir):
        """Test ExportEngine can be instantiated."""
        engine = ExportEngine(output_dir=temp_export_dir)
        
        assert engine is not None
        assert engine.output_dir == Path(temp_export_dir)
        assert Path(temp_export_dir).exists()
    
    def test_export_test_cases_json(self, export_engine, sample_test_cases):
        """Test exporting test cases to JSON."""
        output_path = export_engine.export_test_cases_json(
            sample_test_cases,
            filename="test_export.json"
        )
        
        assert os.path.exists(output_path)
        
        # Verify JSON content
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert "test_cases" in data
        assert len(data["test_cases"]) == 2
        assert data["test_cases"][0]["title"] == "Test valid login"
        assert "metadata" in data
        assert data["metadata"]["total_count"] == 2
    
    def test_export_test_cases_json_without_metadata(self, export_engine, sample_test_cases):
        """Test exporting test cases to JSON without metadata."""
        output_path = export_engine.export_test_cases_json(
            sample_test_cases,
            filename="test_no_meta.json",
            include_metadata=False
        )
        
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert "test_cases" in data
        assert "metadata" not in data
    
    def test_export_test_cases_csv(self, export_engine, sample_test_cases):
        """Test exporting test cases to CSV."""
        output_path = export_engine.export_test_cases_csv(
            sample_test_cases,
            filename="test_export.csv"
        )
        
        assert os.path.exists(output_path)
        
        # Verify CSV content
        with open(output_path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.reader(f)
            rows = list(reader)
        
        assert len(rows) == 3  # Header + 2 test cases
        assert rows[0][0] == "Test Case ID"
        assert rows[1][1] == "Test valid login"
        assert rows[2][1] == "Test invalid login"
    
    def test_export_test_cases_csv_without_steps(self, export_engine, sample_test_cases):
        """Test exporting test cases to CSV without detailed steps."""
        output_path = export_engine.export_test_cases_csv(
            sample_test_cases,
            filename="test_no_steps.csv",
            include_steps=False
        )
        
        with open(output_path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.reader(f)
            rows = list(reader)
        
        # Verify "Steps" column is not present
        assert "Steps" not in rows[0]
    
    def test_export_scenarios_csv(self, export_engine):
        """Test exporting scenarios to CSV."""
        scenarios = [
            TestScenario(
                id="s1",
                chapter_id="c1",
                name="Valid login scenario"
            ),
            TestScenario(
                id="s2",
                chapter_id="c1",
                name="Invalid login scenario"
            )
        ]
        
        output_path = export_engine.export_scenarios_csv(
            scenarios,
            filename="scenarios.csv"
        )
        
        assert os.path.exists(output_path)
        
        with open(output_path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.reader(f)
            rows = list(reader)
        
        assert len(rows) == 3  # Header + 2 scenarios
        assert rows[1][2] == "Valid login scenario"
    
    def test_export_project_summary_json(self, export_engine):
        """Test exporting complete project summary."""
        chapters = [
            Chapter(id="c1", name="Authentication", content="Auth content", source_document="req.pdf")
        ]
        
        scenarios = {
            "c1": [
                TestScenario(id="s1", chapter_id="c1", name="Valid login")
            ]
        }
        
        test_cases = {
            "s1": [
                TestCase(
                    id="tc1",
                    chapter_id="c1",
                    scenario_id="s1",
                    title="Test login",
                    preconditions=[],
                    test_steps=[TestStep(1, "Login", "Success")],
                    expected_results=[]
                )
            ]
        }
        
        output_path = export_engine.export_project_summary_json(
            "project-1",
            chapters,
            scenarios,
            test_cases,
            filename="summary.json"
        )
        
        assert os.path.exists(output_path)
        
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert data["project_id"] == "project-1"
        assert data["summary"]["total_chapters"] == 1
        assert data["summary"]["total_scenarios"] == 1
        assert data["summary"]["total_test_cases"] == 1
        assert len(data["chapters"]) == 1
        assert len(data["chapters"][0]["scenarios"]) == 1
    
    def test_hebrew_content_in_json_export(self, export_engine):
        """Test that Hebrew content is preserved in JSON export."""
        hebrew_test_cases = [
            TestCase(
                id="tc-hebrew",
                chapter_id="chapter-1",
                scenario_id="scenario-1",
                title="בדיקת התחברות תקינה",
                preconditions=["למשתמש יש אישורים"],
                test_steps=[
                    TestStep(1, "הזן שם משתמש", "התקבל"),
                    TestStep(2, "לחץ על התחבר", "מחובר")
                ],
                expected_results=["המשתמש התחבר בהצלחה"]
            )
        ]
        
        output_path = export_engine.export_test_cases_json(
            hebrew_test_cases,
            filename="hebrew_test.json"
        )
        
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert data["test_cases"][0]["title"] == "בדיקת התחברות תקינה"
        assert data["test_cases"][0]["preconditions"][0] == "למשתמש יש אישורים"
    
    def test_hebrew_content_in_csv_export(self, export_engine):
        """Test that Hebrew content is preserved in CSV export."""
        hebrew_test_cases = [
            TestCase(
                id="tc-hebrew",
                chapter_id="chapter-1",
                scenario_id="scenario-1",
                title="בדיקת התחברות תקינה",
                preconditions=["למשתמש יש אישורים"],
                test_steps=[
                    TestStep(1, "הזן שם משתמש", "התקבל")
                ],
                expected_results=["המשתמש התחבר בהצלחה"]
            )
        ]
        
        output_path = export_engine.export_test_cases_csv(
            hebrew_test_cases,
            filename="hebrew_test.csv"
        )
        
        with open(output_path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.reader(f)
            rows = list(reader)
        
        assert rows[1][1] == "בדיקת התחברות תקינה"
        assert "למשתמש יש אישורים" in rows[1][4]
