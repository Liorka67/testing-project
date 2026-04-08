"""
Base connector interface for external test management tools.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Any, List, Optional
from app.core.models import TestScenario, TestCase


class ConnectionStatus(Enum):
    """Connection status enumeration."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


class IntegrationError(Exception):
    """Base exception for integration errors."""
    pass


@dataclass
class ConnectionConfig:
    """Base connection configuration."""
    url: str
    username: str
    password: str
    project_key: str
    additional_params: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.additional_params is None:
            self.additional_params = {}


@dataclass
class ConnectionResult:
    """Result of connection validation."""
    status: ConnectionStatus
    message: str
    details: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.details is None:
            self.details = {}


@dataclass
class ExportResult:
    """Result of test case export operation."""
    success: bool
    message: str
    exported_count: int = 0
    failed_count: int = 0
    external_ids: List[str] = None
    errors: List[str] = None
    
    def __post_init__(self):
        if self.external_ids is None:
            self.external_ids = []
        if self.errors is None:
            self.errors = []


class BaseConnector(ABC):
    """
    Abstract base class for external test management tool connectors.
    
    Provides the interface that all connectors must implement for:
    - Connection validation
    - Test case mapping and export
    - Configuration management
    """
    
    def __init__(self, config: ConnectionConfig):
        """
        Initialize connector with configuration.
        
        Args:
            config: Connection configuration
        """
        self.config = config
        self.status = ConnectionStatus.DISCONNECTED
        self._connection = None
    
    @property
    @abstractmethod
    def connector_type(self) -> str:
        """Return the connector type identifier."""
        pass
    
    @abstractmethod
    def validate_connection(self) -> ConnectionResult:
        """
        Validate connection to external system.
        
        Returns:
            ConnectionResult with status and details
        """
        pass
    
    @abstractmethod
    def map_test_scenario(self, scenario: TestScenario) -> Dict[str, Any]:
        """
        Map internal test scenario to external system format.
        
        Args:
            scenario: Internal test scenario
            
        Returns:
            Dictionary representing external test entity
        """
        pass
    
    @abstractmethod
    def map_test_case(self, test_case: TestCase) -> Dict[str, Any]:
        """
        Map internal test case to external system format.
        
        Args:
            test_case: Internal test case
            
        Returns:
            Dictionary representing external test entity
        """
        pass
    
    @abstractmethod
    def export_scenarios(self, scenarios: List[TestScenario]) -> ExportResult:
        """
        Export test scenarios to external system.
        
        Args:
            scenarios: List of test scenarios to export
            
        Returns:
            ExportResult with success status and details
        """
        pass
    
    @abstractmethod
    def export_test_cases(self, test_cases: List[TestCase]) -> ExportResult:
        """
        Export test cases to external system.
        
        Args:
            test_cases: List of test cases to export
            
        Returns:
            ExportResult with success status and details
        """
        pass
    
    def get_connection_info(self) -> Dict[str, Any]:
        """
        Get connection information for display.
        
        Returns:
            Dictionary with connection details (sanitized)
        """
        return {
            'type': self.connector_type,
            'url': self.config.url,
            'username': self.config.username,
            'project_key': self.config.project_key,
            'status': self.status.value
        }
    
    def disconnect(self):
        """Disconnect from external system."""
        self._connection = None
        self.status = ConnectionStatus.DISCONNECTED