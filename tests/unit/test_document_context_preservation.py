"""
Preservation property tests for document context bugfix.

These tests MUST PASS on unfixed code to establish baseline behavior.
After the fix, these same tests must continue to PASS to ensure no regressions.
"""
import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch
from app.core.models import Chapter, ParsedDocument
from app.knowledge.indexer import KnowledgeIndexer
from app.generation.scenario_generator import ScenarioGenerator
from app.generation.ai_connector import AIServiceConnector


class TestDocumentContextPreservation:
    """
    Test suite to ensure single document processing behavior is preserved.
    
    These tests validate that existing functionality continues to work correctly
    for scenarios that do NOT involve multiple document uploads or project resets.
    """
    
    def setup_method(self):
        """Setup test environment with mock AI connector."""
        # Mock AI connector to avoid external API calls
        self.mock_ai_connector = Mock(spec=AIServiceConnector)
        
        # Create test document content
        self.single_document_content = """
        Single Document: Project Management Process
        
        Project manager creates new project.
        Team members are assigned to project tasks.
        Project milestones are tracked and monitored.
        Project completion report is generated.
        """
        
        # Create chapter for single document
        self.single_chapter = Chapter(
            id="single_chapter_001",
            name="Project Management Process",
            content=self.single_document_content,
            description="Process for project management"
        )
    
    def test_single_document_processing_preservation(self):
        """
        Property 2: Preservation - Single Document Processing
        
        CRITICAL: This test MUST PASS on unfixed code.
        
        Validates that first document upload in a clean session works correctly
        and continues to work after the fix is implemented.
        
        Scenario:
        1. Process single document (no previous documents)
        2. Generate scenarios for the document
        3. Verify scenarios are generated correctly
        4. Verify no errors or unexpected behavior
        
        Expected Behavior (BOTH unfixed and fixed code):
        - Document processing works correctly
        - Scenarios are generated successfully
        - Content is properly extracted and used
        - No cache-related issues in single document scenario
        """
        # Setup AI mock to return appropriate scenarios
        import json
        single_doc_scenarios = [
            {"name": "Project manager creates new project"},
            {"name": "Team members assigned to project tasks"},
            {"name": "Project milestone tracking and monitoring"},
            {"name": "Project completion report generation"}
        ]
        
        def mock_ai_response(prompt):
            if "project" in prompt.lower():
                return json.dumps(single_doc_scenarios)
            else:
                return "[]"
        
        self.mock_ai_connector.generate_completion.side_effect = mock_ai_response
        
        # Process single document (clean session scenario)
        knowledge_indexer = KnowledgeIndexer()
        
        # Create temporary knowledge folder with single document
        with tempfile.TemporaryDirectory() as temp_dir:
            doc_path = Path(temp_dir) / "single_document.txt"
            doc_path.write_text(self.single_document_content, encoding='utf-8')
            
            # Index single document content
            knowledge_base = knowledge_indexer.index_folder(temp_dir)
            
            # Verify knowledge base is created correctly
            assert knowledge_base is not None, "Knowledge base should be created"
            assert len(knowledge_base.documents) > 0, "Knowledge base should contain documents"
            
            # Generate scenarios for single document
            scenario_gen = ScenarioGenerator(
                ai_connector=self.mock_ai_connector,
                knowledge_indexer=knowledge_indexer,
                min_scenarios=4
            )
            
            scenarios = scenario_gen.generate_scenarios(self.single_chapter, num_scenarios=4)
            
            # Validate single document processing works correctly
            assert len(scenarios) > 0, "Should generate scenarios for single document"
            
            scenario_names = [s.name for s in scenarios]
            
            # Verify scenarios contain expected project-related content
            project_indicators = ["project", "manager", "team", "milestone"]
            has_project_content = any(
                any(indicator.lower() in name.lower() for indicator in project_indicators)
                for name in scenario_names
            )
            
            assert has_project_content, \
                f"Single document scenarios should contain project-related content. Got: {scenario_names}"
            
            # Verify no unexpected content appears
            unexpected_indicators = ["restaurant", "license", "building", "permit"]
            has_unexpected_content = any(
                any(indicator.lower() in name.lower() for indicator in unexpected_indicators)
                for name in scenario_names
            )
            
            assert not has_unexpected_content, \
                f"Single document scenarios should not contain unrelated content. Got: {scenario_names}"
    
    def test_configuration_management_preservation(self):
        """
        Property 2: Preservation - Configuration Management
        
        CRITICAL: This test MUST PASS on unfixed code.
        
        Validates that configuration loading and management continues to work
        correctly and is not affected by the document context fix.
        
        Expected Behavior (BOTH unfixed and fixed code):
        - Configuration loading works correctly
        - AI connector initialization works
        - Knowledge indexer configuration is preserved
        - No configuration-related regressions
        """
        # Test configuration-related functionality
        knowledge_indexer = KnowledgeIndexer(max_folder_size_gb=0.5)
        
        # Verify configuration is applied correctly
        assert knowledge_indexer.max_folder_size_gb == 0.5, "Configuration should be applied"
        assert knowledge_indexer.max_folder_size_bytes == int(0.5 * 1024 * 1024 * 1024), \
            "Configuration conversion should work correctly"
        
        # Test knowledge indexer initialization
        assert knowledge_indexer._cached_index is None, "Initial cache should be empty"
        assert knowledge_indexer._cached_folder_path is None, "Initial path should be empty"
        
        # Test that parser factory is initialized
        assert knowledge_indexer.parser_factory is not None, "Parser factory should be initialized"
        
        # Test scenario generator configuration
        scenario_gen = ScenarioGenerator(
            ai_connector=self.mock_ai_connector,
            knowledge_indexer=knowledge_indexer,
            min_scenarios=3,
            language_mode="english",
            generation_mode="business_only"
        )
        
        # Verify configuration is preserved
        assert scenario_gen.min_scenarios == 3, "Min scenarios configuration should be preserved"
        assert scenario_gen.language_mode == "english", "Language mode should be preserved"
        assert scenario_gen.generation_mode == "business_only", "Generation mode should be preserved"
        assert scenario_gen.knowledge_indexer is knowledge_indexer, "Knowledge indexer reference should be preserved"
    
    def test_knowledge_folder_functionality_preservation(self):
        """
        Property 2: Preservation - Knowledge Folder Functionality
        
        CRITICAL: This test MUST PASS on unfixed code.
        
        Validates that knowledge folder processing continues to work correctly
        when used with a single document context (no contamination scenario).
        
        Expected Behavior (BOTH unfixed and fixed code):
        - Knowledge folder indexing works correctly
        - Context retrieval functions properly
        - File parsing and content extraction work
        - No functionality regressions in single-folder scenarios
        """
        knowledge_indexer = KnowledgeIndexer()
        
        # Create knowledge folder with single document
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create multiple files in knowledge folder
            doc1_path = Path(temp_dir) / "knowledge_doc1.txt"
            doc1_path.write_text("Project planning and requirements gathering.", encoding='utf-8')
            
            doc2_path = Path(temp_dir) / "knowledge_doc2.txt"
            doc2_path.write_text("Team coordination and task assignment procedures.", encoding='utf-8')
            
            # Index knowledge folder
            knowledge_base = knowledge_indexer.index_folder(temp_dir)
            
            # Verify indexing works correctly
            assert knowledge_base is not None, "Knowledge base should be created"
            assert len(knowledge_base.documents) == 2, "Should index both documents"
            assert knowledge_base.folder_path == str(Path(temp_dir)), "Folder path should be preserved"
            
            # Test context retrieval functionality
            context = knowledge_indexer.get_relevant_context("project planning")
            assert len(context) > 0, "Should retrieve relevant context"
            assert "project" in context.lower(), "Context should contain relevant terms"
            
            # Test that cache is populated correctly
            assert knowledge_indexer._cached_index is not None, "Cache should be populated after indexing"
            assert knowledge_indexer._cached_folder_path == str(Path(temp_dir)), \
                "Cached folder path should be set correctly"
            
            # Test refresh functionality
            refreshed_kb = knowledge_indexer.refresh_index()
            assert refreshed_kb is not None, "Refresh should work correctly"
            assert len(refreshed_kb.documents) == 2, "Refresh should maintain document count"
    
    def test_scenario_generation_quality_preservation(self):
        """
        Property 2: Preservation - Scenario Generation Quality
        
        CRITICAL: This test MUST PASS on unfixed code.
        
        Validates that scenario generation quality and functionality is preserved
        for single document processing scenarios.
        
        Expected Behavior (BOTH unfixed and fixed code):
        - Scenario generation produces quality results
        - Language detection works correctly
        - Generation modes function properly
        - Filtering and validation work as expected
        """
        # Setup AI mock with quality scenarios
        import json
        quality_scenarios = [
            {
                "name": "Project manager initiates project planning phase",
                "source_nodes": ["Project Planning Node"],
                "source_transitions": ["Planning to Execution"],
                "flow_type": "happy",
                "is_end_to_end": False
            },
            {
                "name": "Team coordination and task assignment workflow",
                "source_nodes": ["Team Assignment Node"],
                "source_transitions": ["Assignment to Tracking"],
                "flow_type": "component",
                "is_end_to_end": False
            }
        ]
        
        def mock_ai_response(prompt):
            return json.dumps(quality_scenarios)
        
        self.mock_ai_connector.generate_completion.side_effect = mock_ai_response
        
        # Test scenario generation with different modes
        knowledge_indexer = KnowledgeIndexer()
        
        # Test business_only mode (default)
        scenario_gen_business = ScenarioGenerator(
            ai_connector=self.mock_ai_connector,
            knowledge_indexer=knowledge_indexer,
            min_scenarios=2,
            language_mode="english",
            generation_mode="business_only"
        )
        
        scenarios_business = scenario_gen_business.generate_scenarios(
            self.single_chapter, 
            num_scenarios=2
        )
        
        # Verify business_only mode works correctly
        assert len(scenarios_business) > 0, "Business_only mode should generate scenarios"
        
        # Test mixed mode
        scenario_gen_mixed = ScenarioGenerator(
            ai_connector=self.mock_ai_connector,
            knowledge_indexer=knowledge_indexer,
            min_scenarios=2,
            language_mode="english",
            generation_mode="mixed"
        )
        
        scenarios_mixed = scenario_gen_mixed.generate_scenarios(
            self.single_chapter,
            num_scenarios=2
        )
        
        # Verify mixed mode works correctly
        assert len(scenarios_mixed) > 0, "Mixed mode should generate scenarios"
        
        # Verify scenario objects have correct structure
        for scenario in scenarios_business:
            assert hasattr(scenario, 'id'), "Scenario should have ID"
            assert hasattr(scenario, 'name'), "Scenario should have name"
            assert hasattr(scenario, 'chapter_id'), "Scenario should have chapter_id"
            assert scenario.chapter_id == self.single_chapter.id, "Chapter ID should match"
    
    def test_error_handling_preservation(self):
        """
        Property 2: Preservation - Error Handling
        
        CRITICAL: This test MUST PASS on unfixed code.
        
        Validates that error handling continues to work correctly and
        gracefully handles edge cases in single document scenarios.
        
        Expected Behavior (BOTH unfixed and fixed code):
        - Empty content handling works correctly
        - Invalid folder handling works correctly
        - AI service errors are handled gracefully
        - No new error conditions are introduced
        """
        knowledge_indexer = KnowledgeIndexer()
        
        # Test empty chapter handling
        empty_chapter = Chapter(
            id="empty_001",
            name="Empty Chapter",
            content="",
            description="Empty chapter for testing"
        )
        
        scenario_gen = ScenarioGenerator(
            ai_connector=self.mock_ai_connector,
            knowledge_indexer=knowledge_indexer,
            min_scenarios=1
        )
        
        # Should raise ValueError for empty content
        with pytest.raises(ValueError, match="Chapter content cannot be empty"):
            scenario_gen.generate_scenarios(empty_chapter, num_scenarios=1)
        
        # Test invalid folder handling
        with pytest.raises(FileNotFoundError):
            knowledge_indexer.index_folder("/nonexistent/folder/path")
        
        # Test that valid single document processing still works after errors
        with tempfile.TemporaryDirectory() as temp_dir:
            doc_path = Path(temp_dir) / "recovery_test.txt"
            doc_path.write_text("Recovery test content for project management.", encoding='utf-8')
            
            # Should work correctly after previous errors
            knowledge_base = knowledge_indexer.index_folder(temp_dir)
            assert knowledge_base is not None, "Should recover and work correctly after errors"
            assert len(knowledge_base.documents) > 0, "Should index documents correctly after errors"


if __name__ == "__main__":
    # Run the preservation tests
    pytest.main([__file__, "-v", "-s"])