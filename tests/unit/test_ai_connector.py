"""
Unit tests for AIServiceConnector.
"""
import time
import pytest
from unittest.mock import Mock, patch, MagicMock
from app.generation.ai_connector import (
    AIServiceConnector,
    ConsentNotGrantedError,
    AuthenticationError,
    RateLimitError,
    TimeoutError,
    AIServiceError
)
from app.core.config import Config


class TestAIServiceConnector:
    """Test suite for AIServiceConnector class."""
    
    def test_instantiation_without_consent(self):
        """Test that instantiation fails when consent is required."""
        # Default config has require_consent=true
        with pytest.raises(ConsentNotGrantedError):
            AIServiceConnector()
    
    def test_instantiation_with_consent(self):
        """Test successful instantiation when consent is granted."""
        # Create config with consent granted
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        assert connector is not None
        assert connector.provider == 'openai'
        assert connector.model == 'gpt-4'
    
    def test_configuration_loaded(self):
        """Test that configuration is properly loaded."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config_data['ai_service']['temperature'] = 0.5
        config_data['ai_service']['max_tokens'] = 1500
        config_data['ai_service']['retry_attempts'] = 5
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        assert connector.temperature == 0.5
        assert connector.max_tokens == 1500
        assert connector.retry_attempts == 5
    
    def test_check_consent_granted(self):
        """Test consent check when consent is granted."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        assert connector.check_consent() is True
    
    def test_check_consent_not_granted(self):
        """Test consent check when consent is not granted."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = True
        config = Config(config_data)
        
        # Can't instantiate without consent, so test the config directly
        assert config.ai_service.get('require_consent', True) is True
    
    def test_calculate_backoff(self):
        """Test exponential backoff calculation."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        # Test exponential backoff: 1, 2, 4, 8, 16, 30 (capped)
        assert connector._calculate_backoff(0) == 1
        assert connector._calculate_backoff(1) == 2
        assert connector._calculate_backoff(2) == 4
        assert connector._calculate_backoff(3) == 8
        assert connector._calculate_backoff(4) == 16
        assert connector._calculate_backoff(5) == 30  # Capped at 30
        assert connector._calculate_backoff(10) == 30  # Still capped
    
    def test_should_retry_rate_limit(self):
        """Test retry logic for rate limit errors."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config_data['ai_service']['retry_attempts'] = 3
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        error = RateLimitError("Rate limited")
        
        # Should retry on attempts 0, 1, 2
        assert connector._should_retry(error, 0) is True
        assert connector._should_retry(error, 1) is True
        assert connector._should_retry(error, 2) is True
        
        # Should not retry after max attempts
        assert connector._should_retry(error, 3) is False
    
    def test_should_retry_timeout(self):
        """Test retry logic for timeout errors."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config_data['ai_service']['retry_attempts'] = 3
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        error = TimeoutError("Request timed out")
        
        # Should retry on transient errors
        assert connector._should_retry(error, 0) is True
        assert connector._should_retry(error, 1) is True
    
    def test_should_not_retry_auth_error(self):
        """Test that authentication errors are not retried."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        error = AuthenticationError("Invalid API key")
        
        # Should never retry auth errors
        assert connector._should_retry(error, 0) is False
        assert connector._should_retry(error, 1) is False
    
    def test_generate_completion_success(self):
        """Test successful completion generation."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        # Mock the API call
        with patch.object(connector, '_call_api', return_value="Test response"):
            response = connector.generate_completion("Test prompt")
            
            assert response == "Test response"
    
    def test_generate_completion_with_overrides(self):
        """Test completion generation with parameter overrides."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        # Mock the API call
        with patch.object(connector, '_call_api', return_value="Test response") as mock_call:
            response = connector.generate_completion(
                "Test prompt",
                temperature=0.9,
                max_tokens=500
            )
            
            # Verify overrides were passed
            mock_call.assert_called_once_with("Test prompt", 0.9, 500)
            assert response == "Test response"
    
    def test_generate_completion_auth_error(self):
        """Test that authentication errors are raised immediately."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        # Mock API call to raise auth error
        with patch.object(connector, '_call_api', side_effect=AuthenticationError("Invalid key")):
            with pytest.raises(AuthenticationError):
                connector.generate_completion("Test prompt")
    
    def test_generate_completion_retry_on_rate_limit(self):
        """Test retry logic on rate limit errors."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config_data['ai_service']['retry_attempts'] = 2
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        # Mock API call to fail twice then succeed
        call_count = 0
        def mock_call(*args):
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                raise RateLimitError("Rate limited")
            return "Success after retry"
        
        with patch.object(connector, '_call_api', side_effect=mock_call):
            with patch('time.sleep'):  # Mock sleep to speed up test
                response = connector.generate_completion("Test prompt")
                
                assert response == "Success after retry"
                assert call_count == 3  # Failed twice, succeeded on third
    
    def test_generate_completion_max_retries_exceeded(self):
        """Test that error is raised after max retries."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config_data['ai_service']['retry_attempts'] = 2
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        # Mock API call to always fail
        with patch.object(connector, '_call_api', side_effect=RateLimitError("Rate limited")):
            with patch('time.sleep'):  # Mock sleep to speed up test
                with pytest.raises(RateLimitError):
                    connector.generate_completion("Test prompt")
    
    def test_generate_completion_timeout_retry(self):
        """Test retry logic on timeout errors."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config_data['ai_service']['retry_attempts'] = 1
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        # Mock API call to timeout once then succeed
        call_count = 0
        def mock_call(*args):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise TimeoutError("Timeout")
            return "Success after timeout"
        
        with patch.object(connector, '_call_api', side_effect=mock_call):
            with patch('time.sleep'):
                response = connector.generate_completion("Test prompt")
                
                assert response == "Success after timeout"
                assert call_count == 2
    
    def test_generate_completion_unexpected_error(self):
        """Test handling of unexpected errors."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        # Mock API call to raise unexpected error
        with patch.object(connector, '_call_api', side_effect=ValueError("Unexpected")):
            with pytest.raises(AIServiceError):
                connector.generate_completion("Test prompt")
    
    def test_exponential_backoff_timing(self):
        """Test that exponential backoff delays are applied."""
        config_data = Config._get_defaults()
        config_data['ai_service']['require_consent'] = False
        config_data['ai_service']['retry_attempts'] = 2
        config = Config(config_data)
        
        connector = AIServiceConnector(config=config)
        
        # Mock API call to always fail
        with patch.object(connector, '_call_api', side_effect=RateLimitError("Rate limited")):
            with patch('time.sleep') as mock_sleep:
                try:
                    connector.generate_completion("Test prompt")
                except RateLimitError:
                    pass
                
                # Verify sleep was called with exponential backoff
                assert mock_sleep.call_count == 2  # 2 retries
                # First retry: 1 second, second retry: 2 seconds
                mock_sleep.assert_any_call(1)
                mock_sleep.assert_any_call(2)
