#!/usr/bin/env python3
"""
Debug script to verify Claude API is working and trace the issue.
"""
import os
import sys
import json
import logging

# Fix encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Test 1: Check environment variable
print("=" * 80)
print("TEST 1: Check ANTHROPIC_API_KEY environment variable")
print("=" * 80)
api_key = os.getenv('ANTHROPIC_API_KEY')
if api_key:
    print(f"[OK] ANTHROPIC_API_KEY is set (length: {len(api_key)})")
    print(f"  First 10 chars: {api_key[:10]}...")
else:
    print("[ERROR] ANTHROPIC_API_KEY is NOT set")
    sys.exit(1)

# Test 2: Initialize Anthropic client
print("\n" + "=" * 80)
print("TEST 2: Initialize Anthropic client")
print("=" * 80)
try:
    from anthropic import Anthropic
    client = Anthropic(api_key=api_key)
    print("[OK] Anthropic client initialized successfully")
except Exception as e:
    print(f"[ERROR] Failed to initialize Anthropic client: {e}")
    sys.exit(1)

# Test 3: Make a simple API call
print("\n" + "=" * 80)
print("TEST 3: Make a simple API call")
print("=" * 80)
try:
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=100,
        messages=[
            {"role": "user", "content": "Say 'Hello, Claude works!' and nothing else."}
        ]
    )

    print(f"RAW RESPONSE: {response}")
    print(f"\nCLAUDE RESPONSE TYPE: {type(response)}")
    print(f"RESPONSE.CONTENT: {response.content}")
    print(f"RESPONSE.CONTENT TYPE: {type(response.content)}")

    if response.content and len(response.content) > 0:
        text = response.content[0].text
        print(f"\nEXTRACTED TEXT: {text}")
        print("[OK] Simple API call successful")
    else:
        print("[ERROR] Response has no content")
        sys.exit(1)

except Exception as e:
    print(f"[ERROR] API call failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 4: Test JSON generation
print("\n" + "=" * 80)
print("TEST 4: Test JSON scenario generation")
print("=" * 80)
try:
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=500,
        system="You are a QA expert. Return ONLY valid JSON array, nothing else.",
        messages=[
            {
                "role": "user",
                "content": """Generate exactly 2 test scenarios as a JSON array:
[{"name": "scenario 1"}, {"name": "scenario 2"}]

Return ONLY the JSON array, no explanations."""
            }
        ]
    )

    if response.content and len(response.content) > 0:
        text = response.content[0].text
        print(f"RAW RESPONSE TEXT:\n{text}")

        # Try to parse JSON
        try:
            parsed = json.loads(text)
            print(f"\n[OK] JSON parsing successful: {parsed}")
        except json.JSONDecodeError as e:
            print(f"\n[ERROR] JSON parsing failed: {e}")
            print(f"Response text: {text}")
    else:
        print("[ERROR] Response has no content")

except Exception as e:
    print(f"[ERROR] JSON generation failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 5: Test AIServiceConnector
print("\n" + "=" * 80)
print("TEST 5: Test AIServiceConnector")
print("=" * 80)
try:
    from app.generation.ai_connector import AIServiceConnector
    from app.core.config import Config

    config = Config(Config._get_defaults())
    connector = AIServiceConnector(config)
    print("[OK] AIServiceConnector initialized")

    # Generate completion
    response = connector.generate_completion(
        'Return exactly this JSON: [{"name": "test1"}, {"name": "test2"}]',
        system_prompt="Return ONLY valid JSON array, no explanations."
    )

    print(f"RAW CONNECTOR RESPONSE:\n{response}")

    # Try to parse
    try:
        parsed = json.loads(response)
        print(f"[OK] Connector response parsed: {parsed}")
    except json.JSONDecodeError as e:
        print(f"[ERROR] Failed to parse connector response: {e}")

except Exception as e:
    print(f"[ERROR] AIServiceConnector test failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print("DEBUG COMPLETE")
print("=" * 80)
