"""
Bug exploration test for document context contamination.

This test MUST FAIL on unfixed code to confirm the bug exists.
When the bug is fixed, this same test should PASS.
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


class TestDocumentContextContamination:
    """
    Test suite to demonstrate document context contamination bug.
    
    Bug Condition: When a user uploads Document B after Document A,
    scenario generation for Document B uses cached content from Document A
    instead of being isolated to Document B content only.
    """
    
    def setup_method(self):
        """Setup test environment with mock AI connector."""
        # Mock AI connector to avoid external API calls
        self.mock_ai_connector = Mock(spec=AIServiceConnector)
        
        # Create test documents with distinct content
        self.document_a_content = """
        Document A: License Request Process
        
        Business owner opens license request for restaurant.
        Manager reviews restaurant license application.
        System processes restaurant permit approval.
        Restaurant license is issued to business owner.
        """
        
        self.document_b_content = """
        Document B: Building Permit Process
        
        Contractor submits building permit application.
        Engineer reviews structural plans.
        System validates building code compliance.
        Building permit is approved and issued.
        """
        
        # Create chapters for each document
        self.chapter_a = Chapter(
            id="chapter_a_001",
            name="Restaurant License Process",
            content=self.document_a_content,
            description="Process for restaurant licensing"
        )
        
        self.chapter_b = Chapter(
            id="chapter_b_001", 
            name="Building Permit Process",
            content=self.document_b_content,
            description="Process for building permits"
        )
    
    def test_multi_document_cache_contamination(self):
        """
        Test Case 1: Multi-Document Cache Contamination
        
        CRITICAL: This test MUST FAIL on unfixed code.
        
        Scenario:
        1. Process Document A (restaurant license)
        2. Generate scenarios for Document A
        3. Process Document B (building permit) 
        4. Generate scenarios for Document B
        5. Verify Document B scenarios contain NO Document A content
        
        Expected Bug Behavior (UNFIXED CODE):
        - Document B scenarios may contain "restaurant", "license" terms from Document A
        - Knowledge indexer cache from Document A contaminates Document B processing
        
        Expected Fixed Behavior:
        - Document B scenarios contain ONLY "building", "permit", "contractor" terms
        - Complete isolation between document processing sessions
        """
        # Mock AI responses for each document
        document_a_scenarios = [
            {"name": "Business owner opens restaurant license request"},
            {"name": "Manager reviews restaurant license application"},
            {"name": "Restaurant license approval and issuance"}
        ]
        
        document_b_scenarios = [
            {"name": "Contractor submits building permit application"},
            {"name": "Engineer reviews structural building plans"},
            {"name": "Building permit approval and issuance"}
        ]
        
        # Setup AI mock to return appropriate scenarios
        import json
        def mock_ai_response(prompt):
            # Check chapter content first (more specific)
            if "Chapter Content:" in prompt:
                # Extract chapter content section
                chapter_start = prompt.find("Chapter Content:")
                if chapter_start != -1:
                    chapter_section = prompt[chapter_start:chapter_start + 500].lower()
                    if "building" in chapter_section and "permit" in chapter_section:
                        return json.dumps(document_b_scenarios)
                    elif "restaurant" in chapter_section and "license" in chapter_section:
                        return json.dumps(document_a_scenarios)
            
            # Fallback to general content check
            if "building" in prompt.lower() and "permit" in prompt.lower():
                return json.dumps(document_b_scenarios)
            elif "restaurant" in prompt.lower() and "license" in prompt.lower():
                return json.dumps(document_a_scenarios)
            else:
                return "[]"
        
        self.mock_ai_connector.generate_completion.side_effect = mock_ai_response
        
        # STEP 1: Process Document A with knowledge indexer
        knowledge_indexer = KnowledgeIndexer()  # Single instance to simulate real usage
        
        # Create temporary knowledge folder with Document A content
        with tempfile.TemporaryDirectory() as temp_dir_a:
            doc_a_path = Path(temp_dir_a) / "document_a.txt"
            doc_a_path.write_text(self.document_a_content, encoding='utf-8')
            
            # Index Document A content
            knowledge_base_a = knowledge_indexer.index_folder(temp_dir_a)
            
            # Generate scenarios for Document A
            scenario_gen_a = ScenarioGenerator(
                ai_connector=self.mock_ai_connector,
                knowledge_indexer=knowledge_indexer,
                min_scenarios=3
            )
            
            scenarios_a = scenario_gen_a.generate_scenarios(self.chapter_a, num_scenarios=3)
            
            # Verify Document A scenarios are correct
            scenario_names_a = [s.name for s in scenarios_a]
            assert any("restaurant" in name.lower() for name in scenario_names_a), \
                "Document A scenarios should contain restaurant-related content"
        
        # STEP 2: Process Document B with SAME knowledge indexer instance
        # BUG: This should create isolated context but may reuse cached data
        
        with tempfile.TemporaryDirectory() as temp_dir_b:
            doc_b_path = Path(temp_dir_b) / "document_b.txt"
            doc_b_path.write_text(self.document_b_content, encoding='utf-8')
            
            # Index Document B content (should be isolated from Document A)
            knowledge_base_b = knowledge_indexer.index_folder(temp_dir_b)
            
            # Generate scenarios for Document B
            scenario_gen_b = ScenarioGenerator(
                ai_connector=self.mock_ai_connector,
                knowledge_indexer=knowledge_indexer,  # Same instance
                min_scenarios=3
            )
            
            # Debug: Check what context is being retrieved for Document B
            debug_context = knowledge_indexer.get_relevant_context(self.chapter_b.content)
            print(f"DEBUG: Context retrieved for Document B: {debug_context[:200]}...")
            
            scenarios_b = scenario_gen_b.generate_scenarios(self.chapter_b, num_scenarios=3)
            
            # CRITICAL VALIDATION: Document B scenarios should be completely isolated
            scenario_names_b = [s.name for s in scenarios_b]
            
            # Check for contamination from Document A
            contamination_indicators = [
                "restaurant", "license", "business owner", "manager reviews"
            ]
            
            contaminated_scenarios = []
            for scenario_name in scenario_names_b:
                for indicator in contamination_indicators:
                    if indicator.lower() in scenario_name.lower():
                        contaminated_scenarios.append({
                            'scenario': scenario_name,
                            'contamination': indicator
                        })
            
            # ASSERTION: No Document A content should appear in Document B scenarios
            assert len(contaminated_scenarios) == 0, \
                f"Document B scenarios contaminated with Document A content: {contaminated_scenarios}"
            
            # Positive validation: Document B scenarios should contain building-related content
            building_indicators = ["building", "permit", "contractor", "engineer"]
            has_building_content = any(
                any(indicator.lower() in name.lower() for indicator in building_indicators)
                for name in scenario_names_b
            )
            
            assert has_building_content, \
                f"Document B scenarios should contain building-related content. Got: {scenario_names_b}"
    
    def test_knowledge_folder_contamination(self):
        """
        Test Case 2: Knowledge Folder Contamination
        
        CRITICAL: This test MUST FAIL on unfixed code.
        
        Scenario:
        1. Set knowledge folder with Document A content
        2. Generate scenarios for Document A
        3. Change to knowledge folder with Document B content
        4. Generate scenarios for Document B
        5. Verify no cross-contamination between knowledge folders
        
        Expected Bug Behavior (UNFIXED CODE):
        - Knowledge indexer cache persists across folder changes
        - Document B processing includes cached Document A knowledge
        
        Expected Fixed Behavior:
        - Knowledge indexer cache is cleared when folder changes
        - Complete isolation between knowledge folder contexts
        """
        # Setup AI mock
        def mock_ai_response(prompt):
            # Return scenarios based on the content in the prompt
            if "restaurant" in prompt.lower():
                return '[{"name": "Restaurant license processing"}]'
            elif "building" in prompt.lower():
                return '[{"name": "Building permit processing"}]'
            else:
                return "[]"
        
        self.mock_ai_connector.generate_completion.side_effect = mock_ai_response
        
        # Create knowledge indexer instance
        knowledge_indexer = KnowledgeIndexer()
        
        # STEP 1: Process with Document A knowledge folder
        with tempfile.TemporaryDirectory() as temp_dir_a:
            doc_a_path = Path(temp_dir_a) / "knowledge_a.txt"
            doc_a_path.write_text(self.document_a_content, encoding='utf-8')
            
            # Index Document A knowledge
            knowledge_indexer.index_folder(temp_dir_a)
            
            # Generate scenarios with Document A knowledge
            scenario_gen = ScenarioGenerator(
                ai_connector=self.mock_ai_connector,
                knowledge_indexer=knowledge_indexer,
                min_scenarios=1
            )
            
            scenarios_a = scenario_gen.generate_scenarios(self.chapter_a, num_scenarios=1)
            
            # Verify Document A processing
            assert len(scenarios_a) > 0, "Should generate scenarios for Document A"
        
        # STEP 2: Process with Document B knowledge folder (different content)
        with tempfile.TemporaryDirectory() as temp_dir_b:
            doc_b_path = Path(temp_dir_b) / "knowledge_b.txt"
            doc_b_path.write_text(self.document_b_content, encoding='utf-8')
            
            # BUG: This should clear previous cache but may not
            knowledge_indexer.index_folder(temp_dir_b)
            
            # Generate scenarios with Document B knowledge
            scenarios_b = scenario_gen.generate_scenarios(self.chapter_b, num_scenarios=1)
            
            # CRITICAL VALIDATION: Check for knowledge contamination
            # Get the knowledge context that would be retrieved
            context_b = knowledge_indexer.get_relevant_context(self.chapter_b.content)
            
            # Context should NOT contain Document A terms
            document_a_terms = ["restaurant", "license", "business owner"]
            contaminated_terms = [
                term for term in document_a_terms 
                if term.lower() in context_b.lower()
            ]
            
            assert len(contaminated_terms) == 0, \
                f"Knowledge context contaminated with Document A terms: {contaminated_terms}. Context: {context_b[:200]}..."
            
            # Context should contain Document B terms
            document_b_terms = ["building", "permit", "contractor"]
            has_document_b_content = any(
                term.lower() in context_b.lower() 
                for term in document_b_terms
            )
            
            assert has_document_b_content, \
                f"Knowledge context should contain Document B terms. Context: {context_b[:200]}..."
    
    def test_session_reset_cache_persistence(self):
        """
        Test Case 3: Session Reset Cache Persistence
        
        CRITICAL: This test MUST FAIL on unfixed code.
        
        Scenario:
        1. Process Document A and cache knowledge
        2. Simulate "Start New Project" session reset
        3. Process Document B
        4. Verify Document A cache is completely cleared
        
        Expected Bug Behavior (UNFIXED CODE):
        - Session reset doesn't clear knowledge indexer cache
        - Document B processing uses residual Document A cache
        
        Expected Fixed Behavior:
        - Session reset clears ALL cached document context
        - Document B processing starts with clean state
        """
        # Create persistent knowledge indexer (simulates session state)
        knowledge_indexer = KnowledgeIndexer()
        
        # STEP 1: Process Document A
        with tempfile.TemporaryDirectory() as temp_dir_a:
            doc_a_path = Path(temp_dir_a) / "session_doc_a.txt"
            doc_a_path.write_text(self.document_a_content, encoding='utf-8')
            
            # Index Document A (creates cache)
            knowledge_indexer.index_folder(temp_dir_a)
            
            # Verify cache is populated
            context_a = knowledge_indexer.get_relevant_context("restaurant license")
            assert "restaurant" in context_a.lower(), "Document A should be cached"
        
        # STEP 2: Simulate session reset (what "Start New Project" should do)
        # BUG: Current implementation may not clear knowledge indexer cache
        
        # This simulates the current session reset logic
        # In the actual bug, this doesn't clear the knowledge indexer cache
        session_state_keys = ['parsed_document', 'chapters', 'scenarios', 'test_cases']
        # Note: knowledge_indexer cache is NOT cleared in current implementation
        
        # STEP 3: Process Document B after "session reset"
        with tempfile.TemporaryDirectory() as temp_dir_b:
            doc_b_path = Path(temp_dir_b) / "session_doc_b.txt"
            doc_b_path.write_text(self.document_b_content, encoding='utf-8')
            
            # Index Document B (should start fresh but may use cached data)
            knowledge_indexer.index_folder(temp_dir_b)
            
            # CRITICAL VALIDATION: Check if Document A cache persists
            context_b = knowledge_indexer.get_relevant_context("building permit")
            
            # Should NOT contain Document A content after session reset
            document_a_indicators = ["restaurant", "license"]
            cache_contamination = [
                indicator for indicator in document_a_indicators
                if indicator.lower() in context_b.lower()
            ]
            
            assert len(cache_contamination) == 0, \
                f"Session reset failed to clear Document A cache. Found: {cache_contamination}. Context: {context_b[:200]}..."
            
            # Should contain Document B content
            assert "building" in context_b.lower() or "permit" in context_b.lower(), \
                f"Document B context should be present after session reset. Context: {context_b[:200]}..."


if __name__ == "__main__":
    # Run the bug exploration test
    pytest.main([__file__, "-v", "-s"])