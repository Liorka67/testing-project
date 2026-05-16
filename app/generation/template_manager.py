"""
Template management for test case generation prompts.
"""
import os
import re
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class TemplateManager:
    """
    Manages prompt templates for test case generation.
    
    Supports loading templates from files, validating required variables,
    and rendering templates with variable substitution.
    """
    
    # Default template - SENIOR QA FOCUSED
    DEFAULT_TEMPLATE = """You are a senior QA engineer with 10+ years of experience writing manual test cases for enterprise systems.

SCENARIO TO TEST:
{scenario_name}

SYSTEM CONTEXT:
{chapter_content}

{context_knowledge}

TASK: Write exactly ONE detailed test case for the scenario above.

MANDATORY OUTPUT FORMAT - Return ONLY this JSON, nothing else:
[{{
  "title": "concise test case title (5-12 words)",
  "description": "one sentence explaining what this test validates and why it's important",
  "preconditions": ["מסך התחלה: [screen name]", "prerequisite 2", "prerequisite 3"],
  "steps": [{{
    "action": "precise user or system action (10-25 words)",
    "expected": "specific verifiable system response with state change (15-35 words)"
  }}]
}}]

PRECONDITIONS RULES:
- First precondition MUST be "מסך התחלה: [name of the screen where the test starts]"
- Include required user role/permissions (e.g. "משתמש מחובר כמנהל נפה")
- Include required system state (e.g. "קיים סידור עבודה לשבוע", "קיימות הגדרות במסך הגדרות אגפיות")
- Include required test data (e.g. "קיים פקח עם מכסת שעות נוספות מלאה")

SENIOR QA STANDARDS - each test case MUST:
1. Have 4-8 steps that tell a complete business story
2. Each action = what the user/actor does (concrete, operational)
3. Each expected = what the system does in response (specific state, data, status)
4. At least one step must test a constraint, validation, or business rule
5. At least one step must verify a status change or unique identifier assignment
6. Steps must show clear PROGRESSION (setup → action → validation → outcome)

STRICTLY FORBIDDEN in expected results:
- "Operation completed successfully"
- "Action performed"  
- "Process completed"
- "System responds as expected"
- "Page loads successfully"
- Any phrase that restates the action without adding system state information

RETURN ONLY THE JSON ARRAY. NO markdown. NO explanations. NO text before or after."""
    
    REQUIRED_VARIABLES = ["chapter_content", "scenario_name", "context_knowledge"]
    
    def __init__(self, template_path: Optional[str] = None):
        """
        Initialize TemplateManager.
        
        Args:
            template_path: Path to template file. If None, uses default template.
        """
        self.template_path = template_path
        self._template_cache: Optional[str] = None
        logger.info(f"TemplateManager initialized with path: {template_path}")
    
    def load_template(self, path: Optional[str] = None) -> str:
        """
        Load template from file.
        
        Args:
            path: Template file path. If None, uses instance template_path.
        
        Returns:
            Template content as string.
        
        Raises:
            FileNotFoundError: If template file doesn't exist.
            IOError: If template file cannot be read.
        """
        template_path = path or self.template_path
        
        if not template_path:
            logger.info("No template path provided, using default template")
            return self.DEFAULT_TEMPLATE
        
        if not os.path.exists(template_path):
            logger.warning(f"Template file not found: {template_path}, using default")
            raise FileNotFoundError(f"Template file not found: {template_path}")
        
        try:
            with open(template_path, 'r', encoding='utf-8') as f:
                template = f.read()
            
            logger.info(f"Template loaded from {template_path}")
            self._template_cache = template
            return template
        
        except Exception as e:
            logger.error(f"Error reading template file {template_path}: {e}")
            raise IOError(f"Cannot read template file: {e}")
    
    def validate_template(self, template: str) -> bool:
        """
        Validate that template contains all required variables.
        
        Args:
            template: Template string to validate.
        
        Returns:
            True if all required variables are present, False otherwise.
        """
        missing_vars = []
        
        for var in self.REQUIRED_VARIABLES:
            pattern = r'\{' + var + r'\}'
            if not re.search(pattern, template):
                missing_vars.append(var)
        
        if missing_vars:
            logger.warning(f"Template missing required variables: {missing_vars}")
            return False
        
        logger.debug("Template validation passed")
        return True
    
    def render_template(self, template: str, variables: Dict[str, str]) -> str:
        """
        Render template by substituting variables.
        
        Args:
            template: Template string with {variable} placeholders.
            variables: Dictionary mapping variable names to values.
        
        Returns:
            Rendered template string.
        
        Raises:
            KeyError: If required variables are missing from variables dict.
        """
        # Check for missing required variables
        missing = [var for var in self.REQUIRED_VARIABLES if var not in variables]
        if missing:
            logger.error(f"Missing required variables: {missing}")
            raise KeyError(f"Missing required variables: {missing}")
        
        try:
            rendered = template.format(**variables)
            logger.debug("Template rendered successfully")
            return rendered
        
        except KeyError as e:
            logger.error(f"Variable substitution failed: {e}")
            raise
    
    def get_default_template(self) -> str:
        """
        Get the default built-in template.
        
        Returns:
            Default template string.
        """
        logger.debug("Returning default template")
        return self.DEFAULT_TEMPLATE
    
    def get_template(self) -> str:
        """
        Get template with fallback logic.
        
        Attempts to load from file, falls back to default on error.
        
        Returns:
            Template string (from file or default).
        """
        try:
            return self.load_template()
        except (FileNotFoundError, IOError) as e:
            logger.warning(f"Failed to load template, using default: {e}")
            return self.get_default_template()
    
    def get_required_variables(self) -> List[str]:
        """
        Get list of required template variables.
        
        Returns:
            List of required variable names.
        """
        return self.REQUIRED_VARIABLES.copy()
