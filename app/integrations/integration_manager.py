"""
Integration manager for coordinating external test management tool integrations.
"""
import logging
from typing import Dict, Any, List, Optional
from app.core.config import Config
from app.core.models import TestScenario, TestCase
from .base_connector import BaseConnector, ConnectionConfig, ConnectionResult, ExportResult, ConnectionStatus
from .connector_factory import ConnectorFactory

logger = logging.getLogger(__name__)


class IntegrationManager:
    """
    Manager class for handling integrations with external test management tools.
    
    Provides a unified interface for:
    - Managing multiple connector instances
    - Validating connections
    - Exporting test data to external systems
    - Configuration management
    """
    
    def __init__(self, config: Config):
        """
        Initialize integration manager with configuration.
        
        Args:
            config: Application configuration
        """
        self.config = config
        self._connectors: Dict[str, BaseConnector] = {}
        self._initialize_connectors()
    
    def _initialize_connectors(self):
        """Initialize connectors based on configuration."""
        integration_config = self.config.get('integrations', {})
        
        if not integration_config.get('enabled', False):
            logger.info("Integrations disabled in configuration")
            return
        
        # Initialize Jira connector if configured
        jira_config = integration_config.get('jira', {})
        if jira_config.get('enabled', False) and self._is_config_complete(jira_config):
            try:
                connector_config = ConnectionConfig(
                    url=jira_config['url'],
                    username=jira_config['username'],
                    password=jira_config['password'],
                    project_key=jira_config['project_key'],
                    additional_params=jira_config.get('additional_params', {})
                )
                self._connectors['jira'] = ConnectorFactory.create_connector('jira', connector_config)
                logger.info("Jira connector initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Jira connector: {e}")
        
        # Initialize TFS/Azure DevOps connector if configured
        tfs_config = integration_config.get('tfs', {})
        if tfs_config.get('enabled', False) and self._is_config_complete(tfs_config):
            try:
                connector_config = ConnectionConfig(
                    url=tfs_config['url'],
                    username=tfs_config['username'],
                    password=tfs_config['password'],
                    project_key=tfs_config['project_key'],
                    additional_params=tfs_config.get('additional_params', {})
                )
                self._connectors['tfs'] = ConnectorFactory.create_connector('tfs', connector_config)
                logger.info("TFS/Azure DevOps connector initialized")
            except Exception as e:
                logger.error(f"Failed to initialize TFS connector: {e}")
    
    def _is_config_complete(self, connector_config: Dict[str, Any]) -> bool:
        """Check if connector configuration is complete."""
        required_fields = ['url', 'username', 'password', 'project_key']
        return all(connector_config.get(field) for field in required_fields)
    
    def get_available_connectors(self) -> List[str]:
        """
        Get list of available (initialized) connectors.
        
        Returns:
            List of connector type names
        """
        return list(self._connectors.keys())
    
    def get_connector(self, connector_type: str) -> Optional[BaseConnector]:
        """
        Get connector instance by type.
        
        Args:
            connector_type: Type of connector ('jira', 'tfs')
            
        Returns:
            Connector instance or None if not available
        """
        return self._connectors.get(connector_type.lower())
    
    def validate_connection(self, connector_type: str) -> ConnectionResult:
        """
        Validate connection for specified connector type.
        
        Args:
            connector_type: Type of connector to validate
            
        Returns:
            ConnectionResult with validation status
        """
        connector = self.get_connector(connector_type)
        if not connector:
            return ConnectionResult(
                status=ConnectionStatus.ERROR,
                message=f"Connector '{connector_type}' not available or not configured"
            )
        
        try:
            return connector.validate_connection()
        except Exception as e:
            logger.error(f"Connection validation failed for {connector_type}: {e}")
            return ConnectionResult(
                status=ConnectionStatus.ERROR,
                message=f"Validation failed: {str(e)}"
            )
    
    def validate_all_connections(self) -> Dict[str, ConnectionResult]:
        """
        Validate connections for all available connectors.
        
        Returns:
            Dictionary mapping connector types to validation results
        """
        results = {}
        for connector_type in self.get_available_connectors():
            results[connector_type] = self.validate_connection(connector_type)
        return results
    
    def export_scenarios(
        self, 
        scenarios: List[TestScenario], 
        connector_type: str
    ) -> ExportResult:
        """
        Export test scenarios to specified external system.
        
        Args:
            scenarios: List of test scenarios to export
            connector_type: Target connector type
            
        Returns:
            ExportResult with operation status
        """
        connector = self.get_connector(connector_type)
        if not connector:
            return ExportResult(
                success=False,
                message=f"Connector '{connector_type}' not available",
                failed_count=len(scenarios)
            )
        
        try:
            return connector.export_scenarios(scenarios)
        except Exception as e:
            logger.error(f"Scenario export failed for {connector_type}: {e}")
            return ExportResult(
                success=False,
                message=f"Export failed: {str(e)}",
                failed_count=len(scenarios)
            )
    
    def export_test_cases(
        self, 
        test_cases: List[TestCase], 
        connector_type: str
    ) -> ExportResult:
        """
        Export test cases to specified external system.
        
        Args:
            test_cases: List of test cases to export
            connector_type: Target connector type
            
        Returns:
            ExportResult with operation status
        """
        connector = self.get_connector(connector_type)
        if not connector:
            return ExportResult(
                success=False,
                message=f"Connector '{connector_type}' not available",
                failed_count=len(test_cases)
            )
        
        try:
            return connector.export_test_cases(test_cases)
        except Exception as e:
            logger.error(f"Test case export failed for {connector_type}: {e}")
            return ExportResult(
                success=False,
                message=f"Export failed: {str(e)}",
                failed_count=len(test_cases)
            )
    
    def get_connection_info(self) -> Dict[str, Dict[str, Any]]:
        """
        Get connection information for all connectors.
        
        Returns:
            Dictionary mapping connector types to connection info
        """
        info = {}
        for connector_type, connector in self._connectors.items():
            info[connector_type] = connector.get_connection_info()
        return info
    
    def is_integration_enabled(self) -> bool:
        """
        Check if integration features are enabled.
        
        Returns:
            True if integrations are enabled and at least one connector is available
        """
        integration_config = self.config.get('integrations', {})
        return integration_config.get('enabled', False) and len(self._connectors) > 0