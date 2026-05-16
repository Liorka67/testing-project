"""
AI service connector for generating test scenarios and test cases using Anthropic Claude.
"""
import os
import time
import logging
from typing import Optional, Dict, Any, List
from app.core.config import Config

logger = logging.getLogger(__name__)


class ConsentNotGrantedError(Exception):
    """Raised when external AI calls are attempted without user consent."""
    pass


class AIServiceError(Exception):
    """Base exception for AI service errors."""
    pass


class AuthenticationError(AIServiceError):
    """Raised when API authentication fails."""
    pass


class RateLimitError(AIServiceError):
    """Raised when API rate limit is exceeded."""
    pass


class TimeoutError(AIServiceError):
    """Raised when API request times out."""
    pass


class AIServiceConnector:
    """
    Connector for Anthropic Claude API with retry logic and error handling.

    Supports multimodal input (text + images) for test scenario generation.
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize AIServiceConnector for Anthropic Claude.

        Args:
            config: Configuration object. If None, creates config with defaults.

        Raises:
            ConsentNotGrantedError: If require_consent is True in config.
            ValueError: If ANTHROPIC_API_KEY environment variable is not set.
        """
        self.config = config or Config(Config._get_defaults())

        # Check consent before initializing
        if self.config.ai_service.get('require_consent', True):
            logger.error("AI service requires user consent. Set require_consent=false in config.")
            raise ConsentNotGrantedError(
                "External AI calls require user consent. "
                "Set 'require_consent: false' in config.yaml under ai_service section."
            )

        # Get API key from environment variable
        self.api_key = os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            logger.error("ANTHROPIC_API_KEY environment variable not set")
            raise ValueError(
                "ANTHROPIC_API_KEY environment variable is required. "
                "Please set it before running the application."
            )

        self.provider = self.config.ai_service.get('provider', 'anthropic')
        self.model = self.config.ai_service.get('model', 'claude-3-5-sonnet-20241022')
        self.temperature = self.config.ai_service.get('temperature', 0.7)
        self.max_tokens = self.config.ai_service.get('max_tokens', 8192)
        self.timeout = self.config.ai_service.get('timeout', 60)
        self.retry_attempts = self.config.ai_service.get('retry_attempts', 3)

        # Initialize Anthropic client
        self._client = None

        # API call tracking
        self._api_call_count = 0

        logger.info(f"AIServiceConnector initialized: provider={self.provider}, model={self.model}")

    def _get_client(self):
        """
        Get or create Anthropic API client.

        Returns:
            Anthropic client instance.
        """
        if self._client is None:
            try:
                from anthropic import Anthropic
                self._client = Anthropic(api_key=self.api_key)
                logger.debug("Anthropic client initialized")
            except ImportError:
                logger.error("anthropic package not installed")
                raise AIServiceError("anthropic package is required. Install with: pip install anthropic")
        return self._client

    def _should_retry(self, error: Exception, attempt: int) -> bool:
        """
        Determine if request should be retried.

        Args:
            error: Exception that occurred.
            attempt: Current attempt number (0-indexed).

        Returns:
            True if should retry, False otherwise.
        """
        # Don't retry if we've exhausted attempts
        if attempt >= self.retry_attempts:
            return False

        # Retry on transient errors
        if isinstance(error, (RateLimitError, TimeoutError)):
            return True

        # Don't retry on authentication errors
        if isinstance(error, AuthenticationError):
            return False

        return False

    def _calculate_backoff(self, attempt: int) -> float:
        """
        Calculate exponential backoff delay.

        Args:
            attempt: Current attempt number (0-indexed).

        Returns:
            Delay in seconds.
        """
        # Exponential backoff: 1s, 2s, 4s, 8s, ...
        return min(2 ** attempt, 30)  # Cap at 30 seconds

    def generate_completion(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system_prompt: Optional[str] = None,
        images: Optional[List[str]] = None
    ) -> str:
        """
        Generate completion from Anthropic Claude with retry logic.

        Args:
            prompt: Input prompt for generation.
            temperature: Override default temperature.
            max_tokens: Override default max tokens.
            system_prompt: Optional system prompt (defaults to generic QA expert).
            images: Optional list of base64-encoded images for multimodal requests.

        Returns:
            Generated completion text.

        Raises:
            ConsentNotGrantedError: If consent not granted.
            AuthenticationError: If API authentication fails.
            RateLimitError: If rate limit exceeded after retries.
            TimeoutError: If request times out after retries.
            AIServiceError: For other API errors.
        """
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens if max_tokens is not None else self.max_tokens

        # Limit images to max 3 to control token usage
        images_to_send = images[:3] if images else None

        if images_to_send:
            logger.info(f"Generating multimodal completion: temp={temp}, max_tokens={tokens}, images={len(images_to_send)}")
        else:
            logger.info(f"Generating completion: temp={temp}, max_tokens={tokens}")

        last_error = None

        for attempt in range(self.retry_attempts + 1):
            try:
                logger.debug(f"Attempt {attempt + 1}/{self.retry_attempts + 1}")

                # Call Anthropic API (multimodal if images provided)
                if images_to_send:
                    response = self._call_api_multimodal(prompt, images_to_send, temp, tokens, system_prompt)
                else:
                    response = self._call_api(prompt, temp, tokens, system_prompt)

                logger.info("Completion generated successfully")
                return response

            except (RateLimitError, TimeoutError) as e:
                last_error = e

                if self._should_retry(e, attempt):
                    backoff = self._calculate_backoff(attempt)
                    logger.warning(
                        f"Transient error on attempt {attempt + 1}: {e}. "
                        f"Retrying in {backoff}s..."
                    )
                    time.sleep(backoff)
                else:
                    logger.error(f"Max retries exceeded: {e}")
                    raise

            except AuthenticationError as e:
                logger.error(f"Authentication failed: {e}")
                raise

            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                raise AIServiceError(f"AI service error: {e}")

        # Should not reach here, but just in case
        if last_error:
            raise last_error
        raise AIServiceError("Failed to generate completion")

    def generate_with_images(
        self,
        text: str,
        images: List[str],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Generate completion with multimodal input (text + images).

        Args:
            text: Text prompt.
            images: List of base64-encoded image strings.
            system_prompt: Optional system prompt.
            temperature: Override default temperature.
            max_tokens: Override default max tokens.

        Returns:
            Generated completion text.

        Raises:
            AIServiceError: If generation fails.
        """
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens if max_tokens is not None else self.max_tokens

        logger.info(f"Generating completion with {len(images)} images: temp={temp}, max_tokens={tokens}")

        last_error = None

        for attempt in range(self.retry_attempts + 1):
            try:
                logger.debug(f"Attempt {attempt + 1}/{self.retry_attempts + 1}")

                # Call Anthropic API with multimodal content
                response = self._call_api_multimodal(text, images, temp, tokens, system_prompt)

                logger.info("Multimodal completion generated successfully")
                return response

            except (RateLimitError, TimeoutError) as e:
                last_error = e

                if self._should_retry(e, attempt):
                    backoff = self._calculate_backoff(attempt)
                    logger.warning(
                        f"Transient error on attempt {attempt + 1}: {e}. "
                        f"Retrying in {backoff}s..."
                    )
                    time.sleep(backoff)
                else:
                    logger.error(f"Max retries exceeded: {e}")
                    raise

            except AuthenticationError as e:
                logger.error(f"Authentication failed: {e}")
                raise

            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                raise AIServiceError(f"AI service error: {e}")

        if last_error:
            raise last_error
        raise AIServiceError("Failed to generate multimodal completion")

    def _call_api(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Make actual Anthropic Claude API call.

        Args:
            prompt: Input prompt.
            temperature: Temperature parameter.
            max_tokens: Max tokens parameter.
            system_prompt: Optional system prompt.

        Returns:
            API response text.

        Raises:
            AuthenticationError: If authentication fails.
            RateLimitError: If rate limited.
            TimeoutError: If request times out.
            AIServiceError: For other errors.
        """
        try:
            client = self._get_client()

            # Use provided system prompt or default
            system = system_prompt or "You are a helpful QA expert assistant."

            logger.debug(f"Calling Anthropic API with model: {self.model}")

            # Increment API call counter
            self._api_call_count += 1
            logger.info(f"API CALL #{self._api_call_count}: Sending request to {self.model}")

            # Make Anthropic API call
            response = client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature
            )

            logger.debug(f"API Response received. Content blocks: {len(response.content) if response.content else 0}")

            # Extract response text
            if response.content and len(response.content) > 0:
                content = response.content[0].text
                if content:
                    logger.debug(f"Extracted text (first 200 chars): {content[:200]}")
                    return content.strip()

            logger.error("Empty response from Anthropic API - no content blocks")
            raise AIServiceError("Empty response from Anthropic API")

        except Exception as e:
            # Log the full error for debugging
            logger.error(f"API call exception: {type(e).__name__}: {str(e)}")

            # Map Anthropic exceptions to our custom exceptions
            error_str = str(e).lower()

            if 'authentication' in error_str or 'api key' in error_str or 'unauthorized' in error_str:
                raise AuthenticationError(f"Anthropic authentication failed: {e}")
            elif 'rate limit' in error_str or 'quota' in error_str:
                raise RateLimitError(f"Anthropic rate limit exceeded: {e}")
            elif 'timeout' in error_str:
                raise TimeoutError(f"Anthropic request timed out: {e}")
            elif '404' in error_str or 'not found' in error_str or 'not_found' in error_str:
                # Model not found or not available for this API key
                logger.error(f"Model {self.model} not found or not accessible with this API key")
                raise AIServiceError(f"Model '{self.model}' not found or not accessible. Error: {e}")
            else:
                raise AIServiceError(f"Anthropic API error: {e}")

    def _call_api_multimodal(
        self,
        text: str,
        images: List[str],
        temperature: float,
        max_tokens: int,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Make Anthropic Claude API call with multimodal content (text + images).

        Args:
            text: Text prompt.
            images: List of base64-encoded image strings.
            temperature: Temperature parameter.
            max_tokens: Max tokens parameter.
            system_prompt: Optional system prompt.

        Returns:
            API response text.

        Raises:
            AIServiceError: For API errors.
        """
        try:
            client = self._get_client()

            # Build content blocks: text first, then images
            content = [{"type": "text", "text": text}]

            for img_base64 in images:
                content.append({
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": img_base64
                    }
                })

            # Use provided system prompt or default
            system = system_prompt or "You are a helpful QA expert assistant."

            logger.debug(f"Calling Anthropic API with {len(images)} images and model: {self.model}")

            # Increment API call counter
            self._api_call_count += 1
            logger.info(f"API CALL #{self._api_call_count}: Sending multimodal request to {self.model} with {len(images)} images")

            # Make Anthropic API call
            response = client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[
                    {"role": "user", "content": content}
                ],
                temperature=temperature
            )

            logger.debug(f"API Response received. Content blocks: {len(response.content) if response.content else 0}")

            # Extract response text
            if response.content and len(response.content) > 0:
                content_response = response.content[0].text
                if content_response:
                    logger.debug(f"Extracted text (first 200 chars): {content_response[:200]}")
                    return content_response.strip()

            logger.error("Empty response from Anthropic API - no content blocks")
            raise AIServiceError("Empty response from Anthropic API")

        except Exception as e:
            logger.error(f"Multimodal API call exception: {type(e).__name__}: {str(e)}")

            error_str = str(e).lower()

            if 'authentication' in error_str or 'api key' in error_str or 'unauthorized' in error_str:
                raise AuthenticationError(f"Anthropic authentication failed: {e}")
            elif 'rate limit' in error_str or 'quota' in error_str:
                raise RateLimitError(f"Anthropic rate limit exceeded: {e}")
            elif 'timeout' in error_str:
                raise TimeoutError(f"Anthropic request timed out: {e}")
            elif '404' in error_str or 'not found' in error_str or 'not_found' in error_str:
                logger.error(f"Model {self.model} not found or not accessible with this API key")
                raise AIServiceError(f"Model '{self.model}' not found or not accessible. Error: {e}")
            else:
                raise AIServiceError(f"Anthropic API error: {e}")

    def check_consent(self) -> bool:
        """
        Check if user has granted consent for external AI calls.

        Returns:
            True if consent granted, False otherwise.
        """
        return not self.config.ai_service.get('require_consent', True)
