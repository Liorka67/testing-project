"""
Factory for creating integration connectors.
"""
import logging
from typing import Dict, Any, Optional, List
from .base_connector import BaseConnector, ConnectionConfig
from .jira_connector import JiraConnector
from .tfs_connector import TfsConnector

logger = logging.getLogger(__name__)


class ConnectorFactory:
    """
    Factory class for creating integration connectors.
    
    Supports creating connectors for different external systems
    based on configuration.
    """
    
    _connector_classes = {
        'jira': JiraConnector,
        'tfs': TfsConnector,
        'azure_devops': TfsConnector,  # Alias for TFS
        'azuredevops': TfsConnector     # Alternative alias
    }
    
    @classmethod
    def create_connector(
        cls, 
        connector_type: str, 
        config: ConnectionConfig
    ) -> BaseConnector:
        """
        Create a connector instance for the specified type.
        
        Args:
            connector_type: Type of connector ('jira', 'tfs', 'azure_devops')
            config: Connection configuration
            
        Returns:
            Connector instance
            
        Raises:
            ValueError: If connector type is not supported
        """
        connector_type_lower = connector_type.lower()
        
        if connector_type_lower not in cls._connector_classes:
            supported_types = list(cls._connector_classes.keys())
            raise ValueError(
                f"Unsupported connector type: {connector_type}. "
                f"Supported types: {supported_types}"
            )
        
        connector_class = cls._connector_classes[connector_type_lower]
        
        try:
            connector = connector_class(config)
            logger.info(f"Created {connector_type} connector for {config.url}")
            return connector
        except Exception as e:
            logger.error(f"Failed to create {connector_type} connector: {e}")
            raise
    
    @classmethod
    def create_from_config(
        cls,
        integration_config: Dict[str, Any]
    ) -> BaseConnector:
        """
        Create connector from configuration dictionary.
        
        Args:
            integration_config: Configuration dictionary with:
                - type: Connector type
                - url: Server URL
                - username: Username
                - password: Password/Token
                - project_key: Project identifier
                - additional_params: Optional additional parameters
                
        Returns:
            Connector instance
        """
        required_fields = ['type', 'url', 'username', 'password', 'project_key']
        missing_fields = [field for field in required_fields if field not in integration_config]
        
        if missing_fields:
            raise ValueError(f"Missing required configuration fields: {missing_fields}")
        
        config = ConnectionConfig(
            url=integration_config['url'],
            username=integration_config['username'],
            password=integration_config['password'],
            project_key=integration_config['project_key'],
            additional_params=integration_config.get('additional_params', {})
        )
        
        return cls.create_connector(integration_config['type'], config)
    
    @classmethod
    def get_supported_types(cls) -> List[str]:
        """
        Get list of supported connector types.
        
        Returns:
            List of supported connector type strings
        """
        return list(cls._connector_classes.keys())
    
    @classmethod
    def register_connector(
        cls,
        connector_type: str,
        connector_class: type
    ):
        """
        Register a new connector type.
        
        Args:
            connector_type: Type identifier for the connector
            connector_class: Connector class (must inherit from BaseConnector)
        """
        if not issubclass(connector_class, BaseConnector):
            raise ValueError("Connector class must inherit from BaseConnector")
        
        cls._connector_classes[connector_type.lower()] = connector_class
        logger.info(f"Registered connector type: {connector_type}")