"""
Unit tests for TemplateManager.
"""
import os
import tempfile
import pytest
from app.generation.template_manager import TemplateManager


class TestTemplateManager:
    """Test suite for TemplateManager class."""
    
    def test_instantiation(self):
        """Test TemplateManager can be instantiated."""
        tm = TemplateManager()
        assert tm is not None
        assert tm.template_path is None
    
    def test_instantiation_with_path(self):
        """Test TemplateManager with template path."""
        tm = TemplateManager(template_path="./templates/test.txt")
        assert tm.template_path == "./templates/test.txt"
    
    def test_get_default_template(self):
        """Test getting default template."""
        tm = TemplateManager()
        template = tm.get_default_template()
        
        assert template is not None
        assert len(template) > 0
        assert "{chapter_content}" in template
        assert "{scenario_name}" in template
        assert "{context_knowledge}" in template
    
    def test_validate_template_valid(self):
        """Test validation passes for valid template."""
        tm = TemplateManager()
        template = tm.get_default_template()
        
        assert tm.validate_template(template) is True
    
    def test_validate_template_missing_variable(self):
        """Test validation fails when required variable is missing."""
        tm = TemplateManager()
        template = "Test template with {chapter_content} and {scenario_name}"
        
        # Missing context_knowledge
        assert tm.validate_template(template) is False
    
    def test_validate_template_all_missing(self):
        """Test validation fails when all variables are missing."""
        tm = TemplateManager()
        template = "Test template with no variables"
        
        assert tm.validate_template(template) is False
    
    def test_render_template_success(self):
        """Test successful template rendering."""
        tm = TemplateManager()
        template = "Chapter: {chapter_content}, Scenario: {scenario_name}, Context: {context_knowledge}"
        
        variables = {
            "chapter_content": "User login requirements",
            "scenario_name": "Valid login",
            "context_knowledge": "System uses OAuth2"
        }
        
        rendered = tm.render_template(template, variables)
        
        assert "Chapter: User login requirements" in rendered
        assert "Scenario: Valid login" in rendered
        assert "Context: System uses OAuth2" in rendered
    
    def test_render_template_missing_variable(self):
        """Test rendering fails when required variable is missing."""
        tm = TemplateManager()
        template = "Chapter: {chapter_content}, Scenario: {scenario_name}, Context: {context_knowledge}"
        
        variables = {
            "chapter_content": "User login requirements",
            "scenario_name": "Valid login"
            # Missing context_knowledge
        }
        
        with pytest.raises(KeyError):
            tm.render_template(template, variables)
    
    def test_load_template_from_file(self):
        """Test loading template from file."""
        # Create temporary template file
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write("Test template: {chapter_content}, {scenario_name}, {context_knowledge}")
            temp_path = f.name
        
        try:
            tm = TemplateManager(template_path=temp_path)
            template = tm.load_template()
            
            assert "Test template:" in template
            assert "{chapter_content}" in template
        finally:
            os.unlink(temp_path)
    
    def test_load_template_file_not_found(self):
        """Test loading template from non-existent file."""
        tm = TemplateManager(template_path="./nonexistent/template.txt")
        
        with pytest.raises(FileNotFoundError):
            tm.load_template()
    
    def test_load_template_no_path(self):
        """Test loading template with no path returns default."""
        tm = TemplateManager()
        template = tm.load_template()
        
        # Should return default template
        assert template == tm.DEFAULT_TEMPLATE
    
    def test_get_template_with_fallback(self):
        """Test get_template falls back to default on error."""
        tm = TemplateManager(template_path="./nonexistent/template.txt")
        template = tm.get_template()
        
        # Should fall back to default
        assert template == tm.DEFAULT_TEMPLATE
    
    def test_get_template_from_file(self):
        """Test get_template loads from file when available."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write("Custom template: {chapter_content}, {scenario_name}, {context_knowledge}")
            temp_path = f.name
        
        try:
            tm = TemplateManager(template_path=temp_path)
            template = tm.get_template()
            
            assert "Custom template:" in template
            assert template != tm.DEFAULT_TEMPLATE
        finally:
            os.unlink(temp_path)
    
    def test_get_required_variables(self):
        """Test getting list of required variables."""
        tm = TemplateManager()
        required = tm.get_required_variables()
        
        assert "chapter_content" in required
        assert "scenario_name" in required
        assert "context_knowledge" in required
        assert len(required) == 3
    
    def test_template_caching(self):
        """Test that loaded template is cached."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write("Cached template: {chapter_content}, {scenario_name}, {context_knowledge}")
            temp_path = f.name
        
        try:
            tm = TemplateManager(template_path=temp_path)
            template1 = tm.load_template()
            
            # Cache should be set
            assert tm._template_cache is not None
            assert tm._template_cache == template1
        finally:
            os.unlink(temp_path)
    
    def test_render_with_extra_variables(self):
        """Test rendering with extra variables (should be ignored)."""
        tm = TemplateManager()
        template = "Chapter: {chapter_content}"
        
        variables = {
            "chapter_content": "User login",
            "scenario_name": "Valid login",
            "context_knowledge": "OAuth2",
            "extra_var": "Should be ignored"
        }
        
        rendered = tm.render_template(template, variables)
        assert "Chapter: User login" in rendered
