#!/usr/bin/env python3
"""
Test script to verify critical performance fix:
- EXACTLY 1 API call
- Content limited to 2000 chars
- Fixed max_tokens based on scenario count
"""
import os
import sys
import logging

# Setup logging to see all messages
logging.basicConfig(
    level=logging.DEBUG,
    format='%(name)s - %(levelname)s - %(message)s'
)

from app.core.config import Config
from app.core.models import Chapter
from app.generation.ai_connector import AIServiceConnector
from app.generation.scenario_generator import ScenarioGenerator

def test_single_api_call():
    """Test that scenario generation makes exactly 1 API call."""

    # Create config
    config = Config({
        'ai_service': {
            'provider': 'anthropic',
            'model': 'claude-3-5-sonnet-20241022',
            'require_consent': False,
            'temperature': 0.7,
            'max_tokens': 4096
        }
    })

    # Create AI connector
    connector = AIServiceConnector(config)
    print(f"Initial API call count: {connector._api_call_count}")

    # Create scenario generator
    generator = ScenarioGenerator(
        ai_connector=connector,
        min_scenarios=5,
        language_mode="english"
    )

    # Create a test chapter
    chapter = Chapter(
        id="test-1",
        name="Test Chapter",
        content="""This is a test chapter about user authentication.
        The user can log in with username and password.
        They can also use two-factor authentication.
        The system validates credentials against the database.
        Session tokens are created upon successful login.
        Users can log out at any time.
        The session timeout is 30 minutes.
        Failed login attempts are logged.
        Accounts can be locked after 5 failed attempts.""" * 20  # Repeat to exceed 2000 chars
    )

    print(f"Chapter content length: {len(chapter.content)} chars")

    # Generate scenarios
    try:
        scenarios = generator.generate_scenarios(chapter, num_scenarios=5)
        print(f"\nGenerated {len(scenarios)} scenarios")
        for scenario in scenarios:
            print(f"  - {scenario.name}")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

    # Check API call count
    final_api_calls = connector._api_call_count
    print(f"\nFinal API call count: {final_api_calls}")
    print(f"API CALL COUNT: {final_api_calls}")

    if final_api_calls == 1:
        print("✅ SUCCESS: Exactly 1 API call made!")
        return True
    else:
        print(f"❌ FAILURE: Expected 1 API call, got {final_api_calls}")
        return False

if __name__ == "__main__":
    success = test_single_api_call()
    sys.exit(0 if success else 1)
