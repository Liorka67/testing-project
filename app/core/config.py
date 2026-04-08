"""Configuration management for the application"""

import yaml
import logging
from pathlib import Path
from typing import Dict, Any, Optional


class Config:
    """Application configuration manager"""
    
    def __init__(self, config_data: Dict[str, Any]):
        self.data = config_data
        self.application = config_data.get('application', {})
        self.ai_service = config_data.get('ai_service', {})
        self.document_processing = config_data.get('document_processing', {})
        self.test_generation = config_data.get('test_generation', {})
        self.knowledge = config_data.get('knowledge', {})
        self.logging_config = config_data.get('logging', {})
    
    @classmethod
    def load_from_file(cls, config_path: str) -> 'Config':
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                config_data = yaml.safe_load(f)
            return cls(config_data)
        except FileNotFoundError:
            logging.warning(f"Config file not found: {config_path}. Using defaults.")
            return cls(cls._get_defaults())
        except yaml.YAMLError as e:
            logging.error(f"Error parsing config file: {e}. Using defaults.")
            return cls(cls._get_defaults())
    
    @staticmethod
    def _get_defaults() -> Dict[str, Any]:
        """Return default configuration"""
        return {
            'application': {
                'name': 'Matrix Manual Testing Development',
                'version': '1.0.0-mvp',
                'storage_path': './output_store',
                'log_level': 'INFO'
            },
            'ai_service': {
                'provider': 'openai',
                'model': 'gpt-4',
                'temperature': 0.7,
                'max_tokens': 2000,
                'timeout': 60,
                'retry_attempts': 3,
                'require_consent': True
            },
            'document_processing': {
                'supported_formats': ['pdf', 'docx', 'txt', 'md'],
                'min_chapter_length': 100,
                'max_chapter_length': 10000
            },
            'test_generation': {
                'default_scenarios_per_chapter': 5,
                'template_path': './config/templates/test_case_template.txt'
            },
            'knowledge': {
                'max_folder_size_gb': 1,
                'cache_enabled': True
            },
            'logging': {
                'sanitize_content': True,
                'log_file': './logs/app.log'
            }
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key"""
        return self.data.get(key, default)
