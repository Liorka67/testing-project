"""
Unit tests for integration components.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from app.core.config import Config
from app.core.models import TestScenario, TestCase, TestStep
from app.integrations.integration_manager import IntegrationManager
from app.integrations.base_connector import ConnectionStatus, ConnectionResult, ExportResult
from app.integrations.jira_connector import JiraConnector
from app.integrations.tfs_connector import TfsConnector
from app.integrations.connector_factory import ConnectorFactory


class TestIntegrationManager:
    """Test cases for IntegrationManager."""
    
    @pytest.fixture
    def config_disabled(self):
        """Config with integrations disabled."""
        return Config({
            'integrations': {
                'enabled': False
            }
        })
    
    @pytest.fixture
    def config_enabled_no_connectors(self):
        """Config with integrations enabled but no connectors configured."""
        return Config({
            'integrations': {
                'enabled': True,
                'jira': {'enabled': False},
                'tfs': {'enabled': False}
            }
        })
    
    @pytest.fixture
    def config_with_jira(self):
        """Config with Jira connector enabled."""
        return Config({
            'integrations': {
                'enabled': True,
                'jira': {
                    'enabled': True,
                    'url': 'https://test.atlassian.net',
                    'username': 'test@example.com',
                    'password': 'test-token',
                    'project_key': 'TEST'
                },
                'tfs': {'enabled': False}
            }
        })
    
    @pytest.fixture
    def sample_scenario(self):
        """Sample test scenario."""
        return TestScenario(
            chapter_id="ch1",
            name="User login scenario",
            description="Test user login functionality"
        )
    
    @pytest.fixture
    def sample_test_case(self):
        """Sample test case."""
        return TestCase(
            scenario_id="sc1",
            title="Valid user login",
            preconditions=["User account exists"],
            test_steps=[
                TestStep(
                    step_number=1,
                    action="Enter username and password",
                    expected_result="Login form accepts input"
                )
            ],
            expected_results=["User is logged in successfully"]
        )
    
    def test_init_disabled_integrations(self, config_disabled):
        """Test initialization with disabled integrations."""
        manager = IntegrationManager(config_disabled)
        
        assert manager.get_available_connectors() == []
        assert not manager.is_integration_enabled()
    
    def test_init_enabled_no_connectors(self, config_enabled_no_connectors):
        """Test initialization with enabled integrations but no connectors."""
        manager = IntegrationManager(config_enabled_no_connectors)
        
        assert manager.get_available_connectors() == []
        assert not manager.is_integration_enabled()
    
    @patch('app.integrations.integration_manager.ConnectorFactory.create_connector')
    def test_init_with_jira_connector(self, mock_create_connector, config_with_jira):
        """Test initialization with Jira connector."""
        mock_connector = Mock()
        mock_create_connector.return_value = mock_connector
        
        manager = IntegrationManager(config_with_jira)
        
        assert 'jira' in manager.get_available_connectors()
        assert manager.is_integration_enabled()
        assert manager.get_connector('jira') == mock_connector
    
    @patch('app.integrations.integration_manager.ConnectorFactory.create_connector')
    def test_init_connector_creation_failure(self, mock_create_connector, config_with_jira):
        """Test handling of connector creation failure."""
        mock_create_connector.side_effect = Exception("Connection failed")
        
        manager = IntegrationManager(config_with_jira)
        
        # Should handle the exception gracefully
        assert manager.get_available_connectors() == []
        assert not manager.is_integration_enabled()
    
    def test_get_connector_not_available(self, config_disabled):
        """Test getting connector that's not available."""
        manager = IntegrationManager(config_disabled)
        
        assert manager.get_connector('jira') is None
        assert manager.get_connector('tfs') is None
    
    def test_validate_connection_not_available(self, config_disabled):
        """Test validating connection for unavailable connector."""
        manager = IntegrationManager(config_disabled)
        
        result = manager.validate_connection('jira')
        
        assert result.status == ConnectionStatus.ERROR
        assert "not available" in result.message
    
    @patch('app.integrations.integration_manager.ConnectorFactory.create_connector')
    def test_validate_connection_success(self, mock_create_connector, config_with_jira):
        """Test successful connection validation."""
        mock_connector = Mock()
        mock_connector.validate_connection.return_value = ConnectionResult(
            status=ConnectionStatus.CONNECTED,
            message="Connection successful"
        )
        mock_create_connector.return_value = mock_connector
        
        manager = IntegrationManager(config_with_jira)
        result = manager.validate_connection('jira')
        
        assert result.status == ConnectionStatus.CONNECTED
        assert result.message == "Connection successful"
    
    @patch('app.integrations.integration_manager.ConnectorFactory.create_connector')
    def test_validate_connection_exception(self, mock_create_connector, config_with_jira):
        """Test connection validation with exception."""
        mock_connector = Mock()
        mock_connector.validate_connection.side_effect = Exception("Network error")
        mock_create_connector.return_value = mock_connector
        
        manager = IntegrationManager(config_with_jira)
        result = manager.validate_connection('jira')
        
        assert result.status == ConnectionStatus.ERROR
        assert "Network error" in result.message
    
    @patch('app.integrations.integration_manager.ConnectorFactory.create_connector')
    def test_validate_all_connections(self, mock_create_connector, config_with_jira):
        """Test validating all connections."""
        mock_connector = Mock()
        mock_connector.validate_connection.return_value = ConnectionResult(
            status=ConnectionStatus.CONNECTED,
            message="OK"
        )
        mock_create_connector.return_value = mock_connector
        
        manager = IntegrationManager(config_with_jira)
        results = manager.validate_all_connections()
        
        assert 'jira' in results
        assert results['jira'].status == ConnectionStatus.CONNECTED
    
    def test_export_scenarios_not_available(self, config_disabled, sample_scenario):
        """Test exporting scenarios with unavailable connector."""
        manager = IntegrationManager(config_disabled)
        
        result = manager.export_scenarios([sample_scenario], 'jira')
        
        assert not result.success
        assert "not available" in result.message
        assert result.failed_count == 1
    
    @patch('app.integrations.integration_manager.ConnectorFactory.create_connector')
    def test_export_scenarios_success(self, mock_create_connector, config_with_jira, sample_scenario):
        """Test successful scenario export."""
        mock_connector = Mock()
        mock_connector.export_scenarios.return_value = ExportResult(
            success=True,
            message="Export successful",
            exported_count=1
        )
        mock_create_connector.return_value = mock_connector
        
        manager = IntegrationManager(config_with_jira)
        result = manager.export_scenarios([sample_scenario], 'jira')
        
        assert result.success
        assert result.exported_count == 1
    
    @patch('app.integrations.integration_manager.ConnectorFactory.create_connector')
    def test_export_test_cases_success(self, mock_create_connector, config_with_jira, sample_test_case):
        """Test successful test case export."""
        mock_connector = Mock()
        mock_connector.export_test_cases.return_value = ExportResult(
            success=True,
            message="Export successful",
            exported_count=1
        )
        mock_create_connector.return_value = mock_connector
        
        manager = IntegrationManager(config_with_jira)
        result = manager.export_test_cases([sample_test_case], 'jira')
        
        assert result.success
        assert result.exported_count == 1
    
    @patch('app.integrations.integration_manager.ConnectorFactory.create_connector')
    def test_get_connection_info(self, mock_create_connector, config_with_jira):
        """Test getting connection information."""
        mock_connector = Mock()
        mock_connector.get_connection_info.return_value = {
            'type': 'jira',
            'url': 'https://test.atlassian.net',
            'username': 'test@example.com',
            'project_key': 'TEST',
            'status': 'connected'
        }
        mock_create_connector.return_value = mock_connector
        
        manager = IntegrationManager(config_with_jira)
        info = manager.get_connection_info()
        
        assert 'jira' in info
        assert info['jira']['type'] == 'jira'
        assert info['jira']['url'] == 'https://test.atlassian.net'


class TestConnectorFactory:
    """Test cases for ConnectorFactory."""
    
    @pytest.fixture
    def connection_config(self):
        """Sample connection configuration."""
        from app.integrations.base_connector import ConnectionConfig
        return ConnectionConfig(
            url="https://test.example.com",
            username="test@example.com",
            password="test-token",
            project_key="TEST"
        )
    
    def test_create_jira_connector(self, connection_config):
        """Test creating Jira connector."""
        connector = ConnectorFactory.create_connector('jira', connection_config)
        
        assert isinstance(connector, JiraConnector)
        assert connector.config == connection_config
    
    def test_create_tfs_connector(self, connection_config):
        """Test creating TFS connector."""
        connector = ConnectorFactory.create_connector('tfs', connection_config)
        
        assert isinstance(connector, TfsConnector)
        assert connector.config == connection_config
    
    def test_create_unknown_connector(self, connection_config):
        """Test creating unknown connector type."""
        with pytest.raises(ValueError, match="Unsupported connector type"):
            ConnectorFactory.create_connector('unknown', connection_config)
    
    def test_get_supported_types(self):
        """Test getting supported connector types."""
        types = ConnectorFactory.get_supported_types()
        
        assert 'jira' in types
        assert 'tfs' in types
        assert len(types) >= 2  # May include aliases


class TestBaseConnectorDataClasses:
    """Test cases for base connector data classes."""
    
    def test_connection_config_defaults(self):
        """Test ConnectionConfig with default values."""
        from app.integrations.base_connector import ConnectionConfig
        
        config = ConnectionConfig(
            url="https://test.com",
            username="user",
            password="pass",
            project_key="TEST"
        )
        
        assert config.additional_params == {}
    
    def test_connection_result_defaults(self):
        """Test ConnectionResult with default values."""
        from app.integrations.base_connector import ConnectionResult
        
        result = ConnectionResult(
            status=ConnectionStatus.CONNECTED,
            message="OK"
        )
        
        assert result.details == {}
    
    def test_export_result_defaults(self):
        """Test ExportResult with default values."""
        from app.integrations.base_connector import ExportResult
        
        result = ExportResult(
            success=True,
            message="Export completed"
        )
        
        assert result.exported_count == 0
        assert result.failed_count == 0
        assert result.external_ids == []
        assert result.errors == []


if __name__ == '__main__':
    pytest.main([__file__])