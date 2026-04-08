#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verify that the AI output override fixes are in place.
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from app.generation.emergency_generator import EmergencyTestCaseGenerator
from app.generation.smart_test_case_generator import SmartTestCaseGenerator

def verify_emergency_generator():
    """Check that emergency generator accepts language_mode."""
    try:
        # Check __init__ signature
        import inspect
        sig = inspect.signature(EmergencyTestCaseGenerator.__init__)
        params = list(sig.parameters.keys())

        assert 'language_mode' in params, "EmergencyTestCaseGenerator.__init__ missing language_mode"

        # Check generate_test_cases signature
        sig = inspect.signature(EmergencyTestCaseGenerator.generate_test_cases)
        params = list(sig.parameters.keys())

        assert 'language_mode' in params, "generate_test_cases missing language_mode"

        print("✓ EmergencyTestCaseGenerator language support verified")
        return True
    except Exception as e:
        print(f"✗ EmergencyTestCaseGenerator check failed: {e}")
        return False

def verify_smart_generator():
    """Check that smart generator accepts language_mode."""
    try:
        import inspect
        sig = inspect.signature(SmartTestCaseGenerator.__init__)
        params = list(sig.parameters.keys())

        assert 'language_mode' in params, "SmartTestCaseGenerator.__init__ missing language_mode"

        sig = inspect.signature(SmartTestCaseGenerator.generate_batch)
        params = list(sig.parameters.keys())

        assert 'language_mode' in params, "generate_batch missing language_mode"

        print("✓ SmartTestCaseGenerator language support verified")
        return True
    except Exception as e:
        print(f"✗ SmartTestCaseGenerator check failed: {e}")
        return False

def verify_no_hardcoded_prefixes():
    """Check that hardcoded prefixes are removed."""
    try:
        with open('app/generation/emergency_generator.py', 'r', encoding='utf-8') as f:
            content = f.read()

        # Check for removed patterns
        bad_patterns = [
            'f"Completion of: {',  # Old prefix pattern
            'f"Action: ',           # Old prefix pattern
            'f"Execute test step',  # Old template pattern
        ]

        for pattern in bad_patterns:
            if pattern in content:
                print(f"✗ Found hardcoded pattern: {pattern}")
                return False

        print("✓ No hardcoded prefixes found")
        return True
    except Exception as e:
        print(f"✗ Hardcoded prefix check failed: {e}")
        return False

def verify_hebrew_content():
    """Check that Hebrew fallback content exists."""
    try:
        with open('app/generation/emergency_generator.py', 'r', encoding='utf-8') as f:
            content = f.read()

        hebrew_patterns = ['גישה אל', 'ביצוע', 'אתחול', 'אימות']

        found_hebrew = sum(1 for pattern in hebrew_patterns if pattern in content)

        if found_hebrew >= 2:
            print(f"✓ Hebrew fallback content verified ({found_hebrew} Hebrew patterns found)")
            return True
        else:
            print(f"✗ Insufficient Hebrew content ({found_hebrew} patterns found)")
            return False
    except Exception as e:
        print(f"✗ Hebrew content check failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("VERIFYING AI OUTPUT OVERRIDE FIXES")
    print("=" * 60)

    checks = [
        verify_emergency_generator(),
        verify_smart_generator(),
        verify_no_hardcoded_prefixes(),
        verify_hebrew_content(),
    ]

    print("=" * 60)
    if all(checks):
        print("✓ ALL VERIFICATION CHECKS PASSED")
        sys.exit(0)
    else:
        print("✗ SOME VERIFICATION CHECKS FAILED")
        sys.exit(1)
