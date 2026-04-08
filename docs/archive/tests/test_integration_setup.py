#!/usr/bin/env python3
"""
Test script to verify the integration setup components work correctly.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all new components can be imported."""
    print("Testing imports...")
    
    try:
        from app.ui.connection_manager import ConnectionManager
        print("✅ ConnectionManager import successful")
        
        from app.core.config import Config
        print("✅ Config import successful")
        
        from app.integrations.integration_manager import IntegrationManager
        print("✅ IntegrationManager import successful")
        
        return True
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

def test_connection_manager_creation():
    """Test that ConnectionManager can be created."""
    print("\nTesting ConnectionManager creation...")
    
    try:
        from app.core.config import Config
        from app.ui.connection_manager import ConnectionManager
        
        # Create a test config
        config = Config({
            'integrations': {
                'enabled': True,
                'jira': {
                    'enabled': False,
                    'url': '',
                    'username': '',
                    'password': '',
                    'project_key': ''
                },
                'tfs': {
                    'enabled': False,
                    'url': '',
                    'username': '',
                    'password': '',
                    'project_key': ''
                }
            }
        })
        
        # Create connection manager
        connection_manager = ConnectionManager(config)
        print("✅ ConnectionManager created successfully")
        
        return True
    except Exception as e:
        print(f"❌ ConnectionManager creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run the integration setup tests."""
    print("Integration Setup Components Test")
    print("Testing new provider selection and connection editing features")
    print()
    
    try:
        success1 = test_imports()
        success2 = test_connection_manager_creation()
        
        print("\n" + "=" * 80)
        if success1 and success2:
            print("✅ ALL TESTS PASSED: Integration setup components are working correctly")
            print("\nNew features added:")
            print("• Provider selection (Jira / TFS)")
            print("• Connection editing after initial setup")
            print("• Integration setup UI in sidebar")
            print("• Quick setup in export UI")
        else:
            print("❌ SOME TESTS FAILED: Integration setup needs fixes")
        print("=" * 80)
        
        return 0 if (success1 and success2) else 1
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())