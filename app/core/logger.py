"""Logging configuration with content sanitization"""

import logging
import re
from pathlib import Path
from typing import Optional


class SanitizingFormatter(logging.Formatter):
    """Custom formatter that sanitizes log messages to remove document content"""
    
    # Patterns that might indicate document content
    CONTENT_PATTERNS = [
        r'content["\']?\s*:\s*["\'](.{50,})["\']',  # Long content fields
        r'text["\']?\s*:\s*["\'](.{50,})["\']',     # Long text fields
    ]
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record with content sanitization"""
        # Get the original formatted message
        original_message = super().format(record)
        
        # Sanitize content patterns
        sanitized_message = original_message
        for pattern in self.CONTENT_PATTERNS:
            sanitized_message = re.sub(
                pattern,
                r'content: [SANITIZED]',
                sanitized_message
            )
        
        return sanitized_message


def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None, sanitize: bool = True) -> None:
    """
    Set up application logging with optional content sanitization
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional path to log file
        sanitize: Whether to sanitize document content from logs
    """
    # Create logs directory if needed
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure formatter
    if sanitize:
        formatter = SanitizingFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (if specified)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    logging.info(f"Logging initialized at {log_level} level")
