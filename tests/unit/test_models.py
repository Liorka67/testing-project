"""Unit tests for core data models"""

import pytest
import json
from datetime import datetime
from app.core.models import (
    DocumentSection,
    ParsedDocument,
    Chapter,
    TestScenario,
    TestStep,
    TestCase,
    KnowledgeDocument,
    KnowledgeBase,
    WorkflowState,
    ExportFormat
)


class TestDocumentSection:
    """Tests for DocumentSection model"""
    
    def test_instantiation(self):
        """Test creating a DocumentSection"""
        section = DocumentSection(
            level=1,
            title="Introduction",
            content="This is the introduction",
            start_position=0,
            end_position=100
        )
        assert section.level == 1
        assert section.title == "Introduction"
        assert section.content == "This is the introduction"
        assert section.start_position == 0
        assert section.end_position == 100
    
    def test_to_dict(self):
        """Test converting DocumentSection to dictionary"""
        section = DocumentSection(
            level=2,
            title="Chapter 1",
            content="Content here",
            start_position=100,
            end_position=200
        )
        data = section.to_dict()
        assert data['level'] == 2
        assert data['title'] == "Chapter 1"
        assert data['content'] == "Content here"
    
    def test_from_dict(self):
        """Test creating DocumentSection from dictionary"""
        data = {
            'level': 3,
            'title': "Section 1.1",
            'content': "Section content",
            'start_position': 200,
            'end_position': 300
        }
        section = DocumentSection.from_dict(data)
        assert section.level == 3
        assert section.title == "Section 1.1"
        assert section.content == "Section content"


class TestParsedDocument:
    """Tests for ParsedDocument model"""
    
    def test_instantiation(self):
        """Test creating a ParsedDocument"""
        sections = [
            DocumentSection(1, "Title", "Content", 0, 100)
        ]
        doc = ParsedDocument(
            file_path="/path/to/doc.pdf",
            file_type="pdf",
            content="Full document content",
            structure=sections
        )
        assert doc.file_path == "/path/to/doc.pdf"
        assert doc.file_type == "pdf"
        assert doc.content == "Full document content"
        assert len(doc.structure) == 1
        assert doc.parsed_at is not None
    
    def test_json_serialization(self):
        """Test JSON serialization and deserialization"""
        sections = [
            DocumentSection(1, "Title", "Content", 0, 100)
        ]
        doc = ParsedDocument(
            file_path="/path/to/doc.pdf",
            file_type="pdf",
            content="Full document content",
            structure=sections,
            metadata={"author": "Test Author"}
        )
        
        # Serialize to JSON
        json_str = doc.to_json()
        assert isinstance(json_str, str)
        
        # Deserialize from JSON
        doc_restored = ParsedDocument.from_json(json_str)
        assert doc_restored.file_path == doc.file_path
        assert doc_restored.file_type == doc.file_type
        assert doc_restored.content == doc.content
        assert len(doc_restored.structure) == 1
        assert doc_restored.metadata["author"] == "Test Author"


class TestChapter:
    """Tests for Chapter model"""
    
    def test_instantiation(self):
        """Test creating a Chapter"""
        chapter = Chapter(
            name="User Authentication",
            description="Authentication requirements",
            content="Detailed content here",
            source_document="/path/to/doc.pdf"
        )
        assert chapter.name == "User Authentication"
        assert chapter.description == "Authentication requirements"
        assert chapter.id is not None  # UUID generated
        assert chapter.created_at is not None
        assert chapter.modified_at is not None
    
    def test_json_serialization(self):
        """Test JSON serialization and deserialization"""
        chapter = Chapter(
            name="Payment Processing",
            description="Payment requirements",
            content="Payment content",
            source_document="/path/to/doc.pdf",
            metadata={"priority": "high"}
        )
        
        # Serialize to JSON
        json_str = chapter.to_json()
        assert isinstance(json_str, str)
        
        # Deserialize from JSON
        chapter_restored = Chapter.from_json(json_str)
        assert chapter_restored.name == chapter.name
        assert chapter_restored.description == chapter.description
        assert chapter_restored.id == chapter.id
        assert chapter_restored.metadata["priority"] == "high"


class TestTestScenario:
    """Tests for TestScenario model"""
    
    def test_instantiation(self):
        """Test creating a TestScenario"""
        scenario = TestScenario(
            chapter_id="chapter-123",
            name="Login with valid credentials",
            description="Test successful login"
        )
        assert scenario.chapter_id == "chapter-123"
        assert scenario.name == "Login with valid credentials"
        assert scenario.id is not None
        assert scenario.created_at is not None
    
    def test_json_serialization(self):
        """Test JSON serialization and deserialization"""
        scenario = TestScenario(
            chapter_id="chapter-456",
            name="Logout functionality",
            description="Test logout",
            metadata={"category": "authentication"}
        )
        
        # Serialize to JSON
        json_str = scenario.to_json()
        assert isinstance(json_str, str)
        
        # Deserialize from JSON
        scenario_restored = TestScenario.from_json(json_str)
        assert scenario_restored.chapter_id == scenario.chapter_id
        assert scenario_restored.name == scenario.name
        assert scenario_restored.id == scenario.id


class TestTestStep:
    """Tests for TestStep model"""
    
    def test_instantiation(self):
        """Test creating a TestStep"""
        step = TestStep(
            step_number=1,
            action="Click login button",
            expected_result="Login form appears",
            notes="Optional note"
        )
        assert step.step_number == 1
        assert step.action == "Click login button"
        assert step.expected_result == "Login form appears"
        assert step.notes == "Optional note"
    
    def test_to_dict(self):
        """Test converting TestStep to dictionary"""
        step = TestStep(
            step_number=2,
            action="Enter credentials",
            expected_result="Credentials accepted"
        )
        data = step.to_dict()
        assert data['step_number'] == 2
        assert data['action'] == "Enter credentials"
        assert data['expected_result'] == "Credentials accepted"


class TestTestCase:
    """Tests for TestCase model"""
    
    def test_instantiation(self):
        """Test creating a TestCase"""
        steps = [
            TestStep(1, "Open app", "App opens"),
            TestStep(2, "Click login", "Login form appears")
        ]
        test_case = TestCase(
            chapter_id="chapter-123",
            scenario_id="scenario-456",
            title="Test Login Flow",
            preconditions=["User is registered"],
            test_steps=steps,
            expected_results=["User is logged in"],
            priority="high",
            tags=["authentication", "critical"]
        )
        assert test_case.title == "Test Login Flow"
        assert len(test_case.test_steps) == 2
        assert test_case.priority == "high"
        assert len(test_case.tags) == 2
        assert test_case.version == 1
    
    def test_json_serialization(self):
        """Test JSON serialization and deserialization"""
        steps = [
            TestStep(1, "Step 1", "Result 1"),
            TestStep(2, "Step 2", "Result 2")
        ]
        test_case = TestCase(
            chapter_id="chapter-789",
            scenario_id="scenario-012",
            title="Test Case Title",
            preconditions=["Precondition 1"],
            test_steps=steps,
            expected_results=["Expected result"],
            postconditions=["Postcondition 1"],
            priority="medium",
            tags=["tag1", "tag2"],
            version=2,
            metadata={"author": "Tester"}
        )
        
        # Serialize to JSON
        json_str = test_case.to_json()
        assert isinstance(json_str, str)
        
        # Deserialize from JSON
        test_case_restored = TestCase.from_json(json_str)
        assert test_case_restored.title == test_case.title
        assert len(test_case_restored.test_steps) == 2
        assert test_case_restored.test_steps[0].action == "Step 1"
        assert test_case_restored.priority == "medium"
        assert test_case_restored.version == 2
        assert test_case_restored.metadata["author"] == "Tester"


class TestKnowledgeDocument:
    """Tests for KnowledgeDocument model"""
    
    def test_instantiation(self):
        """Test creating a KnowledgeDocument"""
        doc = KnowledgeDocument(
            file_path="/path/to/knowledge.pdf",
            file_type="pdf",
            content="Knowledge content",
            summary="Summary of knowledge",
            keywords=["api", "authentication"]
        )
        assert doc.file_path == "/path/to/knowledge.pdf"
        assert doc.file_type == "pdf"
        assert doc.content == "Knowledge content"
        assert len(doc.keywords) == 2
        assert doc.indexed_at is not None


class TestKnowledgeBase:
    """Tests for KnowledgeBase model"""
    
    def test_instantiation(self):
        """Test creating a KnowledgeBase"""
        docs = [
            KnowledgeDocument("/path/doc1.pdf", "pdf", "Content 1"),
            KnowledgeDocument("/path/doc2.md", "md", "Content 2")
        ]
        kb = KnowledgeBase(
            folder_path="/path/to/knowledge",
            documents=docs,
            total_size_bytes=1024
        )
        assert kb.folder_path == "/path/to/knowledge"
        assert len(kb.documents) == 2
        assert kb.total_size_bytes == 1024
        assert kb.indexed_at is not None
    
    def test_json_serialization(self):
        """Test JSON serialization and deserialization"""
        docs = [
            KnowledgeDocument("/path/doc1.pdf", "pdf", "Content 1")
        ]
        kb = KnowledgeBase(
            folder_path="/path/to/knowledge",
            documents=docs,
            total_size_bytes=2048
        )
        
        # Serialize to JSON
        json_str = kb.to_json()
        assert isinstance(json_str, str)
        
        # Deserialize from JSON
        kb_restored = KnowledgeBase.from_json(json_str)
        assert kb_restored.folder_path == kb.folder_path
        assert len(kb_restored.documents) == 1
        assert kb_restored.total_size_bytes == 2048


class TestWorkflowState:
    """Tests for WorkflowState model"""
    
    def test_instantiation(self):
        """Test creating a WorkflowState"""
        chapters = [
            Chapter(name="Chapter 1", content="Content 1")
        ]
        state = WorkflowState(
            current_phase=2,
            requirement_document="/path/to/req.pdf",
            knowledge_folder="/path/to/knowledge",
            chapters=chapters
        )
        assert state.current_phase == 2
        assert state.requirement_document == "/path/to/req.pdf"
        assert len(state.chapters) == 1
        assert state.project_id is not None
    
    def test_json_serialization(self):
        """Test JSON serialization and deserialization"""
        chapters = [
            Chapter(name="Chapter 1", content="Content 1")
        ]
        scenarios = {
            "chapter-1": [
                TestScenario(chapter_id="chapter-1", name="Scenario 1")
            ]
        }
        state = WorkflowState(
            current_phase=3,
            requirement_document="/path/to/req.pdf",
            knowledge_folder="/path/to/knowledge",
            chapters=chapters,
            scenarios=scenarios
        )
        
        # Serialize to JSON
        json_str = state.to_json()
        assert isinstance(json_str, str)
        
        # Deserialize from JSON
        state_restored = WorkflowState.from_json(json_str)
        assert state_restored.current_phase == 3
        assert state_restored.requirement_document == "/path/to/req.pdf"
        assert len(state_restored.chapters) == 1
        assert "chapter-1" in state_restored.scenarios
        assert len(state_restored.scenarios["chapter-1"]) == 1


class TestExportFormat:
    """Tests for ExportFormat enum"""
    
    def test_enum_values(self):
        """Test ExportFormat enum values"""
        assert ExportFormat.JSON.value == "json"
        assert ExportFormat.CSV.value == "csv"
    
    def test_enum_members(self):
        """Test ExportFormat enum members"""
        formats = [f.value for f in ExportFormat]
        assert "json" in formats
        assert "csv" in formats
        assert len(formats) == 2
