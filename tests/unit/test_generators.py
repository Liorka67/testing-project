"""
Unit tests for ScenarioGenerator and TestCaseGenerator.
"""
import json
import pytest
from unittest.mock import Mock, patch, MagicMock
from app.core.models import Chapter, TestScenario, TestCase, TestStep
from app.core.config import Config
from app.generation.scenario_generator import ScenarioGenerator, LanguageMode
from app.generation.test_case_generator import TestCaseGenerator
from app.generation.ai_connector import AIServiceConnector
from app.generation.template_manager import TemplateManager
from app.knowledge.indexer import KnowledgeIndexer


class TestScenarioGenerator:
    """Test suite for ScenarioGenerator class."""
    
    @pytest.fixture
    def mock_ai_connector(self):
        """Create mock AI connector."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config = Config(config_data)
        connector = AIServiceConnector(config=config)
        return connector
    
    @pytest.fixture
    def mock_knowledge_indexer(self):
        """Create mock knowledge indexer."""
        indexer = Mock(spec=KnowledgeIndexer)
        indexer.get_relevant_context.return_value = "System uses OAuth2 authentication"
        return indexer
    
    @pytest.fixture
    def sample_chapter(self):
        """Create sample chapter."""
        return Chapter(
            id="chapter-1",
            name="User Authentication",
            content="The system shall allow users to login with username and password.",
            source_document="requirements.pdf"
        )
    
    def test_instantiation(self, mock_ai_connector):
        """Test ScenarioGenerator can be instantiated."""
        generator = ScenarioGenerator(
            ai_connector=mock_ai_connector,
            min_scenarios=5
        )
        
        assert generator is not None
        assert generator.min_scenarios == 5
    
    def test_instantiation_with_knowledge_indexer(self, mock_ai_connector, mock_knowledge_indexer):
        """Test ScenarioGenerator with knowledge indexer."""
        generator = ScenarioGenerator(
            ai_connector=mock_ai_connector,
            knowledge_indexer=mock_knowledge_indexer,
            min_scenarios=3
        )
        
        assert generator.knowledge_indexer is not None
        assert generator.min_scenarios == 3
    
    def test_generate_scenarios_success(self, mock_ai_connector, sample_chapter):
        """Test successful scenario generation."""
        generator = ScenarioGenerator(
            ai_connector=mock_ai_connector,
            min_scenarios=3
        )
        
        # Mock AI response
        mock_response = json.dumps([
            "Valid login with correct credentials",
            "Invalid login with wrong password",
            "Login with empty username"
        ])
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            scenarios = generator.generate_scenarios(sample_chapter)
            
            assert len(scenarios) == 3
            assert all(isinstance(s, TestScenario) for s in scenarios)
            assert scenarios[0].name == "Valid login with correct credentials"
            assert scenarios[0].chapter_id == sample_chapter.id
    
    def test_generate_scenarios_with_knowledge_context(
        self,
        mock_ai_connector,
        mock_knowledge_indexer,
        sample_chapter
    ):
        """Test scenario generation with knowledge context."""
        generator = ScenarioGenerator(
            ai_connector=mock_ai_connector,
            knowledge_indexer=mock_knowledge_indexer,
            min_scenarios=2
        )
        
        mock_response = json.dumps([
            "OAuth2 login flow",
            "Token refresh scenario"
        ])
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            scenarios = generator.generate_scenarios(sample_chapter)
            
            # Verify knowledge indexer was called
            mock_knowledge_indexer.get_relevant_context.assert_called_once()
            assert len(scenarios) == 2
    
    def test_generate_scenarios_custom_count(self, mock_ai_connector, sample_chapter):
        """Test scenario generation with custom count."""
        generator = ScenarioGenerator(
            ai_connector=mock_ai_connector,
            min_scenarios=5
        )
        
        mock_response = json.dumps([
            "Scenario 1",
            "Scenario 2"
        ])
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            scenarios = generator.generate_scenarios(sample_chapter, num_scenarios=2)
            
            assert len(scenarios) == 2
    
    def test_generate_scenarios_empty_chapter_content(self, mock_ai_connector):
        """Test that empty chapter content raises error."""
        generator = ScenarioGenerator(ai_connector=mock_ai_connector)
        
        empty_chapter = Chapter(
            id="chapter-1",
            name="Empty Chapter",
            content="",
            source_document="test.pdf"
        )
        
        with pytest.raises(ValueError, match="Chapter content cannot be empty"):
            generator.generate_scenarios(empty_chapter)
    
    def test_generate_scenarios_invalid_json_response(self, mock_ai_connector, sample_chapter):
        """Test handling of invalid JSON response."""
        generator = ScenarioGenerator(ai_connector=mock_ai_connector)
        
        # Mock invalid JSON response
        with patch.object(mock_ai_connector, 'generate_completion', return_value="Not a JSON array"):
            with pytest.raises(ValueError, match="does not contain a JSON array"):
                generator.generate_scenarios(sample_chapter)
    
    def test_generate_scenarios_non_array_json(self, mock_ai_connector, sample_chapter):
        """Test handling of non-array JSON response."""
        generator = ScenarioGenerator(ai_connector=mock_ai_connector)
        
        # Mock JSON object instead of array
        with patch.object(mock_ai_connector, 'generate_completion', return_value='{"key": "value"}'):
            with pytest.raises(ValueError, match="does not contain a JSON array"):
                generator.generate_scenarios(sample_chapter)
    
    def test_generate_scenarios_empty_array(self, mock_ai_connector, sample_chapter):
        """Test handling of empty scenario array."""
        generator = ScenarioGenerator(ai_connector=mock_ai_connector)
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value='[]'):
            with pytest.raises(ValueError, match="No valid scenario names"):
                generator.generate_scenarios(sample_chapter)
    
    def test_generate_scenarios_filters_empty_strings(self, mock_ai_connector, sample_chapter):
        """Test that empty strings are filtered from scenarios."""
        generator = ScenarioGenerator(ai_connector=mock_ai_connector)
        
        mock_response = json.dumps([
            "Valid scenario",
            "",
            "   ",
            "Another valid scenario"
        ])
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            scenarios = generator.generate_scenarios(sample_chapter)
            
            assert len(scenarios) == 2
            assert scenarios[0].name == "Valid scenario"
            assert scenarios[1].name == "Another valid scenario"
    
    def test_language_mode_english(self, mock_ai_connector, sample_chapter):
        """Test scenario generation with explicit English mode."""
        generator = ScenarioGenerator(
            ai_connector=mock_ai_connector,
            language_mode="english"
        )
        
        mock_response = json.dumps([
            "Valid login scenario",
            "Invalid login scenario"
        ])
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response) as mock_gen:
            scenarios = generator.generate_scenarios(sample_chapter)
            
            # Verify prompt contains English instruction
            call_args = mock_gen.call_args[0][0]
            assert "Generate all scenario names in English" in call_args
            assert len(scenarios) == 2
    
    def test_language_mode_hebrew(self, mock_ai_connector):
        """Test scenario generation with explicit Hebrew mode."""
        generator = ScenarioGenerator(
            ai_connector=mock_ai_connector,
            language_mode="hebrew"
        )
        
        hebrew_chapter = Chapter(
            id="chapter-1",
            name="אימות משתמש",
            content="המערכת תאפשר למשתמשים להתחבר עם שם משתמש וסיסמה.",
            source_document="requirements.pdf"
        )
        
        mock_response = json.dumps([
            "תרחיש התחברות תקינה",
            "תרחיש התחברות לא תקינה"
        ])
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response) as mock_gen:
            scenarios = generator.generate_scenarios(hebrew_chapter)
            
            # Verify prompt contains Hebrew instruction
            call_args = mock_gen.call_args[0][0]
            assert "Generate all scenario names in Hebrew" in call_args
            assert len(scenarios) == 2
            assert scenarios[0].name == "תרחיש התחברות תקינה"
    
    def test_language_mode_auto_detects_english(self, mock_ai_connector, sample_chapter):
        """Test auto language detection for English content."""
        generator = ScenarioGenerator(
            ai_connector=mock_ai_connector,
            language_mode="auto"
        )
        
        mock_response = json.dumps(["Scenario 1", "Scenario 2"])
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response) as mock_gen:
            scenarios = generator.generate_scenarios(sample_chapter)
            
            # Verify English was detected
            call_args = mock_gen.call_args[0][0]
            assert "Generate all scenario names in English" in call_args
    
    def test_language_mode_auto_detects_hebrew(self, mock_ai_connector):
        """Test auto language detection for Hebrew content."""
        generator = ScenarioGenerator(
            ai_connector=mock_ai_connector,
            language_mode="auto"
        )
        
        hebrew_chapter = Chapter(
            id="chapter-1",
            name="אימות משתמש",
            content="המערכת תאפשר למשתמשים להתחבר עם שם משתמש וסיסמה. זהו תיאור ארוך יותר.",
            source_document="requirements.pdf"
        )
        
        mock_response = json.dumps(["תרחיש 1", "תרחיש 2"])
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response) as mock_gen:
            scenarios = generator.generate_scenarios(hebrew_chapter)
            
            # Verify Hebrew was detected
            call_args = mock_gen.call_args[0][0]
            assert "Generate all scenario names in Hebrew" in call_args
    
    def test_language_mode_override(self, mock_ai_connector, sample_chapter):
        """Test language mode override per generation."""
        generator = ScenarioGenerator(
            ai_connector=mock_ai_connector,
            language_mode="english"
        )
        
        mock_response = json.dumps(["תרחיש 1"])
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response) as mock_gen:
            # Override to Hebrew for this generation
            scenarios = generator.generate_scenarios(sample_chapter, language_mode="hebrew")
            
            # Verify Hebrew instruction was used despite default being English
            call_args = mock_gen.call_args[0][0]
            assert "Generate all scenario names in Hebrew" in call_args


class TestTestCaseGenerator:
    """Test suite for TestCaseGenerator class."""
    
    @pytest.fixture
    def mock_ai_connector(self):
        """Create mock AI connector."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config = Config(config_data)
        connector = AIServiceConnector(config=config)
        return connector
    
    @pytest.fixture
    def mock_template_manager(self):
        """Create mock template manager."""
        manager = Mock(spec=TemplateManager)
        manager.get_template.return_value = "Template: {chapter_content}, {scenario_name}, {context_knowledge}"
        manager.render_template.return_value = "Rendered prompt"
        return manager
    
    @pytest.fixture
    def mock_knowledge_indexer(self):
        """Create mock knowledge indexer."""
        indexer = Mock(spec=KnowledgeIndexer)
        indexer.get_relevant_context.return_value = "OAuth2 context"
        return indexer
    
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
    
    def test_instantiation(self, mock_ai_connector, mock_template_manager):
        """Test TestCaseGenerator can be instantiated."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        assert generator is not None
        assert generator.template_manager is not None
    
    def test_instantiation_with_knowledge_indexer(
        self,
        mock_ai_connector,
        mock_template_manager,
        mock_knowledge_indexer
    ):
        """Test TestCaseGenerator with knowledge indexer."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager,
            knowledge_indexer=mock_knowledge_indexer
        )
        
        assert generator.knowledge_indexer is not None
    
    def test_generate_test_case_success(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter,
        sample_scenario
    ):
        """Test successful test case generation."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        # Mock AI response
        mock_response = json.dumps({
            "title": "Test valid login",
            "preconditions": ["User has valid credentials", "System is accessible"],
            "steps": [
                {"step_number": 1, "action": "Enter username", "expected": "Username field accepts input"},
                {"step_number": 2, "action": "Enter password", "expected": "Password field accepts input"},
                {"step_number": 3, "action": "Click login", "expected": "User is logged in"}
            ],
            "expected_result": "User successfully logged in"
        })
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            test_case = generator.generate_test_case(sample_chapter, sample_scenario)
            
            assert isinstance(test_case, TestCase)
            assert test_case.title == "Test valid login"
            assert len(test_case.preconditions) == 2
            assert len(test_case.test_steps) == 3
            assert test_case.test_steps[0].action == "Enter username"
            assert test_case.chapter_id == sample_chapter.id
            assert test_case.scenario_id == sample_scenario.id
    
    def test_generate_test_case_with_knowledge_context(
        self,
        mock_ai_connector,
        mock_template_manager,
        mock_knowledge_indexer,
        sample_chapter,
        sample_scenario
    ):
        """Test test case generation with knowledge context."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager,
            knowledge_indexer=mock_knowledge_indexer
        )
        
        mock_response = json.dumps({
            "title": "OAuth2 login test",
            "preconditions": ["OAuth2 configured"],
            "steps": [
                {"step_number": 1, "action": "Initiate OAuth2 flow", "expected": "Redirect to provider"}
            ],
            "expected_result": "Token received"
        })
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            test_case = generator.generate_test_case(sample_chapter, sample_scenario)
            
            # Verify knowledge indexer was called
            mock_knowledge_indexer.get_relevant_context.assert_called_once()
            assert test_case.title == "OAuth2 login test"
    
    def test_generate_test_case_empty_chapter_content(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_scenario
    ):
        """Test that empty chapter content raises error."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        empty_chapter = Chapter(
            id="chapter-1",
            name="Empty",
            content="",
            source_document="test.pdf"
        )
        
        with pytest.raises(ValueError, match="Chapter content cannot be empty"):
            generator.generate_test_case(empty_chapter, sample_scenario)
    
    def test_generate_test_case_empty_scenario_name(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter
    ):
        """Test that empty scenario name raises error."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        empty_scenario = TestScenario(
            id="scenario-1",
            chapter_id="chapter-1",
            name=""
        )
        
        with pytest.raises(ValueError, match="Scenario name cannot be empty"):
            generator.generate_test_case(sample_chapter, empty_scenario)
    
    def test_generate_test_case_invalid_json(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter,
        sample_scenario
    ):
        """Test handling of invalid JSON response."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value="Not JSON"):
            with pytest.raises(ValueError, match="does not contain a JSON object"):
                generator.generate_test_case(sample_chapter, sample_scenario)
    
    def test_generate_test_case_missing_title(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter,
        sample_scenario
    ):
        """Test handling of missing title in response."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        mock_response = json.dumps({
            "preconditions": [],
            "steps": [{"step_number": 1, "action": "Test", "expected": "Result"}],
            "expected_result": "Done"
        })
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            with pytest.raises(ValueError, match="title is missing or empty"):
                generator.generate_test_case(sample_chapter, sample_scenario)
    
    def test_generate_test_case_no_steps(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter,
        sample_scenario
    ):
        """Test handling of test case with no steps."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        mock_response = json.dumps({
            "title": "Test case",
            "preconditions": [],
            "steps": [],
            "expected_result": "Done"
        })
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            with pytest.raises(ValueError, match="must have at least one step"):
                generator.generate_test_case(sample_chapter, sample_scenario)
    
    def test_generate_batch_success(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter
    ):
        """Test successful batch generation."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        scenarios = [
            TestScenario(id="s1", chapter_id="chapter-1", name="Scenario 1"),
            TestScenario(id="s2", chapter_id="chapter-1", name="Scenario 2"),
            TestScenario(id="s3", chapter_id="chapter-1", name="Scenario 3")
        ]
        
        mock_response = json.dumps({
            "title": "Test case",
            "preconditions": ["Precondition"],
            "steps": [{"step_number": 1, "action": "Action", "expected": "Result"}],
            "expected_result": "Done"
        })
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            test_cases, errors = generator.generate_batch(sample_chapter, scenarios)
            
            assert len(test_cases) == 3
            assert len(errors) == 0
            assert all(isinstance(tc, TestCase) for tc in test_cases)
    
    def test_generate_batch_partial_failure(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter
    ):
        """Test batch generation with partial failures."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        scenarios = [
            TestScenario(id="s1", chapter_id="chapter-1", name="Scenario 1"),
            TestScenario(id="s2", chapter_id="chapter-1", name="Scenario 2"),
            TestScenario(id="s3", chapter_id="chapter-1", name="Scenario 3")
        ]
        
        # Mock responses: success, failure, success
        call_count = 0
        def mock_generate(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 2:
                raise ValueError("Generation failed")
            return json.dumps({
                "title": f"Test case {call_count}",
                "preconditions": [],
                "steps": [{"step_number": 1, "action": "Action", "expected": "Result"}],
                "expected_result": "Done"
            })
        
        with patch.object(mock_ai_connector, 'generate_completion', side_effect=mock_generate):
            test_cases, errors = generator.generate_batch(sample_chapter, scenarios)
            
            assert len(test_cases) == 2  # 2 successful
            assert len(errors) == 1  # 1 failed
            assert errors[0]['scenario'] == "Scenario 2"
            assert 'error' in errors[0]
    
    def test_generate_batch_empty_scenarios(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter
    ):
        """Test batch generation with empty scenario list."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        test_cases, errors = generator.generate_batch(sample_chapter, [])
        
        assert len(test_cases) == 0
        assert len(errors) == 0
    
    def test_generate_batch_all_failures(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter
    ):
        """Test batch generation where all scenarios fail."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        scenarios = [
            TestScenario(id="s1", chapter_id="chapter-1", name="Scenario 1"),
            TestScenario(id="s2", chapter_id="chapter-1", name="Scenario 2")
        ]
        
        with patch.object(mock_ai_connector, 'generate_completion', side_effect=ValueError("Failed")):
            test_cases, errors = generator.generate_batch(sample_chapter, scenarios)
            
            assert len(test_cases) == 0
            assert len(errors) == 2
    
    def test_language_mode_english(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter,
        sample_scenario
    ):
        """Test test case generation with explicit English mode."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager,
            language_mode="english"
        )
        
        mock_response = json.dumps({
            "title": "Test valid login",
            "preconditions": ["User has credentials"],
            "steps": [{"step_number": 1, "action": "Login", "expected": "Success"}],
            "expected_result": "Logged in"
        })
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            with patch.object(mock_template_manager, 'render_template', return_value="Rendered") as mock_render:
                test_case = generator.generate_test_case(sample_chapter, sample_scenario)
                
                # Verify English instruction was added to context
                call_args = mock_render.call_args[0][1]
                assert "Generate the entire test case in English" in call_args['context_knowledge']
    
    def test_language_mode_hebrew(
        self,
        mock_ai_connector,
        mock_template_manager
    ):
        """Test test case generation with explicit Hebrew mode."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager,
            language_mode="hebrew"
        )
        
        hebrew_chapter = Chapter(
            id="chapter-1",
            name="אימות משתמש",
            content="המערכת תאפשר למשתמשים להתחבר.",
            source_document="requirements.pdf"
        )
        
        hebrew_scenario = TestScenario(
            id="scenario-1",
            chapter_id="chapter-1",
            name="תרחיש התחברות תקינה"
        )
        
        mock_response = json.dumps({
            "title": "בדיקת התחברות תקינה",
            "preconditions": ["למשתמש יש אישורים"],
            "steps": [{"step_number": 1, "action": "התחבר", "expected": "הצלחה"}],
            "expected_result": "מחובר"
        })
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            with patch.object(mock_template_manager, 'render_template', return_value="Rendered") as mock_render:
                test_case = generator.generate_test_case(hebrew_chapter, hebrew_scenario)
                
                # Verify Hebrew instruction was added to context
                call_args = mock_render.call_args[0][1]
                assert "Generate the entire test case in Hebrew" in call_args['context_knowledge']
                assert test_case.title == "בדיקת התחברות תקינה"
    
    def test_language_mode_auto_detects_english(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter,
        sample_scenario
    ):
        """Test auto language detection for English content."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager,
            language_mode="auto"
        )
        
        mock_response = json.dumps({
            "title": "Test case",
            "preconditions": [],
            "steps": [{"step_number": 1, "action": "Action", "expected": "Result"}],
            "expected_result": "Done"
        })
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            with patch.object(mock_template_manager, 'render_template', return_value="Rendered") as mock_render:
                test_case = generator.generate_test_case(sample_chapter, sample_scenario)
                
                # Verify English was detected
                call_args = mock_render.call_args[0][1]
                assert "Generate the entire test case in English" in call_args['context_knowledge']
    
    def test_language_mode_auto_detects_hebrew(
        self,
        mock_ai_connector,
        mock_template_manager
    ):
        """Test auto language detection for Hebrew content."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager,
            language_mode="auto"
        )
        
        hebrew_chapter = Chapter(
            id="chapter-1",
            name="אימות משתמש",
            content="המערכת תאפשר למשתמשים להתחבר עם שם משתמש וסיסמה. זהו תיאור ארוך יותר.",
            source_document="requirements.pdf"
        )
        
        hebrew_scenario = TestScenario(
            id="scenario-1",
            chapter_id="chapter-1",
            name="תרחיש"
        )
        
        mock_response = json.dumps({
            "title": "בדיקה",
            "preconditions": [],
            "steps": [{"step_number": 1, "action": "פעולה", "expected": "תוצאה"}],
            "expected_result": "סיום"
        })
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            with patch.object(mock_template_manager, 'render_template', return_value="Rendered") as mock_render:
                test_case = generator.generate_test_case(hebrew_chapter, hebrew_scenario)
                
                # Verify Hebrew was detected
                call_args = mock_render.call_args[0][1]
                assert "Generate the entire test case in Hebrew" in call_args['context_knowledge']
    
    def test_language_mode_override(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter,
        sample_scenario
    ):
        """Test language mode override per generation."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager,
            language_mode="english"
        )
        
        mock_response = json.dumps({
            "title": "בדיקה",
            "preconditions": [],
            "steps": [{"step_number": 1, "action": "פעולה", "expected": "תוצאה"}],
            "expected_result": "סיום"
        })
        
        with patch.object(mock_ai_connector, 'generate_completion', return_value=mock_response):
            with patch.object(mock_template_manager, 'render_template', return_value="Rendered") as mock_render:
                # Override to Hebrew for this generation
                test_case = generator.generate_test_case(
                    sample_chapter,
                    sample_scenario,
                    language_mode="hebrew"
                )
                
                # Verify Hebrew instruction was used despite default being English
                call_args = mock_render.call_args[0][1]
                assert "Generate the entire test case in Hebrew" in call_args['context_knowledge']
    
    def test_determine_target_step_count_simple_scenario(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter
    ):
        """Test step count determination for simple scenarios."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        simple_scenario = TestScenario(
            id="s1",
            chapter_id="chapter-1",
            name="Login"  # Simple, 1 word
        )
        
        target_count = generator._determine_target_step_count(
            simple_scenario, sample_chapter, []
        )
        
        # Simple scenarios should get 3-5 steps
        assert 3 <= target_count <= 5
    
    def test_determine_target_step_count_complex_scenario(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter
    ):
        """Test step count determination for complex scenarios."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        complex_scenario = TestScenario(
            id="s1",
            chapter_id="chapter-1",
            name="[E2E] Complete user registration with approval workflow and notification processing"
        )
        
        target_count = generator._determine_target_step_count(
            complex_scenario, sample_chapter, []
        )
        
        # Complex E2E scenarios should get 8-20 steps
        assert 8 <= target_count <= 20
    
    def test_determine_target_step_count_with_source_nodes(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter
    ):
        """Test step count determination with source nodes."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        scenario_with_nodes = TestScenario(
            id="s1",
            chapter_id="chapter-1",
            name="User authentication process"
        )
        scenario_with_nodes.source_nodes = ["Login", "Validate", "Authorize", "Grant Access", "Log Activity"]
        
        target_count = generator._determine_target_step_count(
            scenario_with_nodes, sample_chapter, []
        )
        
        # Should be influenced by number of source nodes (5 nodes = higher complexity)
        assert target_count >= 5
    
    def test_validate_batch_step_count_anti_uniformity(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter,
        sample_scenario
    ):
        """Test anti-uniformity validation in batch generation."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        # Create test case with 5 steps
        test_case = TestCase(
            chapter_id="chapter-1",
            scenario_id="scenario-1",
            title="Test case",
            preconditions=[],
            test_steps=[
                TestStep(1, "Step 1", "Result 1"),
                TestStep(2, "Step 2", "Result 2"),
                TestStep(3, "Step 3", "Result 3"),
                TestStep(4, "Step 4", "Result 4"),
                TestStep(5, "Step 5", "Result 5")
            ],
            expected_results=[]
        )
        
        # First occurrence should be valid
        step_count_tracker = {}
        is_valid, reason = generator._validate_batch_step_count(
            test_case, step_count_tracker, 5
        )
        assert is_valid
        
        # Second occurrence should be valid
        step_count_tracker[5] = 1
        is_valid, reason = generator._validate_batch_step_count(
            test_case, step_count_tracker, 5
        )
        assert is_valid
        
        # Third occurrence should be invalid (anti-uniformity rule)
        step_count_tracker[5] = 2
        is_valid, reason = generator._validate_batch_step_count(
            test_case, step_count_tracker, 5
        )
        assert not is_valid
        assert "anti-uniformity" in reason
    
    def test_validate_test_case_quality_with_step_count(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_scenario
    ):
        """Test enhanced quality validation with step count."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        # Test case with correct step count
        good_test_case = TestCase(
            chapter_id="chapter-1",
            scenario_id="scenario-1",
            title="Test case",
            preconditions=[],
            test_steps=[
                TestStep(1, "Login to system", "Login page displayed"),
                TestStep(2, "Enter credentials", "Credentials accepted"),
                TestStep(3, "Click submit", "User logged in"),
                TestStep(4, "Navigate to dashboard", "Dashboard displayed"),
                TestStep(5, "Verify user info", "User info correct")
            ],
            expected_results=[]
        )
        
        is_valid, reason = generator._validate_test_case_quality_with_step_count(
            good_test_case, sample_scenario, 5
        )
        assert is_valid
        
        # Test case with too few steps
        bad_test_case = TestCase(
            chapter_id="chapter-1",
            scenario_id="scenario-1",
            title="Test case",
            preconditions=[],
            test_steps=[
                TestStep(1, "Login", "Success")
            ],
            expected_results=[]
        )
        
        is_valid, reason = generator._validate_test_case_quality_with_step_count(
            bad_test_case, sample_scenario, 5
        )
        assert not is_valid
        assert "minimum 3 required" in reason
        
        # Test case with too many steps
        too_many_steps = [TestStep(i, f"Step {i}", f"Result {i}") for i in range(1, 22)]
        excessive_test_case = TestCase(
            chapter_id="chapter-1",
            scenario_id="scenario-1",
            title="Test case",
            preconditions=[],
            test_steps=too_many_steps,
            expected_results=[]
        )
        
        is_valid, reason = generator._validate_test_case_quality_with_step_count(
            excessive_test_case, sample_scenario, 15
        )
        assert not is_valid
        assert "maximum 20 allowed" in reason
    
    def test_generate_batch_with_step_count_variation(
        self,
        mock_ai_connector,
        mock_template_manager,
        sample_chapter
    ):
        """Test batch generation produces varied step counts."""
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        scenarios = [
            TestScenario(id="s1", chapter_id="chapter-1", name="Simple login"),
            TestScenario(id="s2", chapter_id="chapter-1", name="User registration"),
            TestScenario(id="s3", chapter_id="chapter-1", name="Password reset")
        ]
        
        # Mock responses with different step counts to ensure variation
        call_count = 0
        def mock_generate_varied(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            # Generate different step counts for each call
            if call_count == 1:
                steps = [{"step_number": i, "action": f"Action {i}", "expected": f"Result {i}"} for i in range(1, 4)]  # 3 steps
            elif call_count == 2:
                steps = [{"step_number": i, "action": f"Action {i}", "expected": f"Result {i}"} for i in range(1, 6)]  # 5 steps
            else:
                steps = [{"step_number": i, "action": f"Action {i}", "expected": f"Result {i}"} for i in range(1, 8)]  # 7 steps
            
            return json.dumps({
                "title": f"Test case {call_count}",
                "preconditions": ["Precondition"],
                "steps": steps,
                "expected_result": "Done"
            })
        
        with patch.object(mock_ai_connector, 'generate_completion', side_effect=mock_generate_varied):
            test_cases, errors = generator.generate_batch(sample_chapter, scenarios)
            
            # Should generate test cases successfully
            assert len(test_cases) >= 2  # At least some should succeed
            assert len(errors) <= 1  # Some might fail due to step count validation
            
            # Check that we have some variation in step counts
            step_counts = [len(tc.test_steps) for tc in test_cases]
            unique_step_counts = set(step_counts)
            
            # Should have at least 2 different step counts for variety
            assert len(unique_step_counts) >= 2
    
    def test_log_batch_step_distribution(
        self,
        mock_ai_connector,
        mock_template_manager,
        caplog
    ):
        """Test batch step distribution logging."""
        import logging
        
        generator = TestCaseGenerator(
            ai_connector=mock_ai_connector,
            template_manager=mock_template_manager
        )
        
        step_count_tracker = {3: 2, 5: 1, 8: 2}
        
        with caplog.at_level(logging.INFO):
            generator._log_batch_step_distribution(step_count_tracker)
        
        # Check that distribution was logged
        log_messages = [record.message for record in caplog.records]
        distribution_log = next((msg for msg in log_messages if "step count distribution" in msg), None)
        
        assert distribution_log is not None
        assert "3 steps: 2 cases" in distribution_log
        assert "5 steps: 1 cases" in distribution_log
        assert "8 steps: 2 cases" in distribution_log