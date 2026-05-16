"""
Connection management UI component for integration providers.
"""
import json
import os
import streamlit as st
import logging
from typing import Dict, Any, Optional
from app.core.config import Config
from app.integrations.base_connector import ConnectionConfig, ConnectionStatus
from app.integrations.integration_manager import IntegrationManager

logger = logging.getLogger(__name__)

JIRA_CONFIG_PATH = "config/jira_config.json"


class ConnectionManager:
    """UI component for managing integration connections."""
    
    def __init__(self, config: Config):
        self.config = config
        self.integration_manager = IntegrationManager(config)
        # Auto-load saved Jira config on initialization
        self._load_jira_config_from_file()
    
    def display_connection_setup(self) -> bool:
        """
        Display connection setup UI.
        
        Returns:
            True if connections are configured and valid
        """
        st.subheader("🔗 Integration Setup")
        
        # Provider selection
        provider = st.selectbox(
            "Select Integration Provider",
            options=["None", "Jira", "TFS/Azure DevOps"],
            index=0,
            help="Choose your test management system"
        )
        
        if provider == "None":
            st.info("💡 Select a provider to configure integration")
            return False
        
        # Display provider-specific configuration
        if provider == "Jira":
            return self._display_jira_config()
        elif provider == "TFS/Azure DevOps":
            return self._display_tfs_config()
        
        return False
    
    def _display_jira_config(self) -> bool:
        """Display Jira configuration form."""
        st.markdown("#### 🔧 Jira Configuration")
        
        # Get current config
        current_config = self.config.get('integrations', {}).get('jira', {})
        
        with st.form("jira_config"):
            url = st.text_input(
                "Jira URL",
                value=current_config.get('url', ''),
                placeholder="https://your-domain.atlassian.net",
                help="Your Jira instance URL"
            )
            
            username = st.text_input(
                "Username/Email",
                value=current_config.get('username', ''),
                placeholder="your-email@company.com",
                help="Your Jira username or email"
            )
            
            password = st.text_input(
                "API Token",
                value=current_config.get('password', ''),
                type="password",
                placeholder="Your Jira API token",
                help="Generate API token from Jira Account Settings"
            )
            
            project_key = st.text_input(
                "Project Key",
                value=current_config.get('project_key', ''),
                placeholder="TEST",
                help="Jira project key where test cases will be created"
            )
            
            # Advanced settings
            with st.expander("Advanced Settings"):
                issue_type = st.text_input(
                    "Issue Type for Test Cases",
                    value=current_config.get('additional_params', {}).get('issue_type_test', 'Test'),
                    help="Jira issue type to use for test cases"
                )
            
            submitted = st.form_submit_button("💾 Save & Test Connection")
            
            if submitted:
                if not all([url, username, password, project_key]):
                    st.error("❌ Please fill in all required fields")
                    return False
                
                # Update configuration
                self._update_jira_config(url, username, password, project_key, issue_type)
                
                # Test connection
                return self._test_connection('jira')
        
        # Show current status if config exists
        if current_config.get('enabled'):
            self._display_connection_status('jira')
            return True
        
        return False
    
    def _display_tfs_config(self) -> bool:
        """Display TFS/Azure DevOps configuration form."""
        st.markdown("#### 🔧 TFS/Azure DevOps Configuration")
        
        # Get current config
        current_config = self.config.get('integrations', {}).get('tfs', {})
        
        with st.form("tfs_config"):
            url = st.text_input(
                "TFS/Azure DevOps URL",
                value=current_config.get('url', ''),
                placeholder="https://dev.azure.com/your-org or https://tfs.company.com/DefaultCollection",
                help="Your TFS or Azure DevOps URL"
            )
            
            username = st.text_input(
                "Username",
                value=current_config.get('username', ''),
                placeholder="your-username",
                help="Your TFS/Azure DevOps username"
            )
            
            password = st.text_input(
                "Personal Access Token",
                value=current_config.get('password', ''),
                type="password",
                placeholder="Your PAT token",
                help="Personal Access Token with work item permissions"
            )
            
            project_key = st.text_input(
                "Project Name",
                value=current_config.get('project_key', ''),
                placeholder="MyProject",
                help="TFS/Azure DevOps project name"
            )
            
            # Advanced settings
            with st.expander("Advanced Settings"):
                area_path = st.text_input(
                    "Area Path",
                    value=current_config.get('additional_params', {}).get('area_path', ''),
                    placeholder="MyProject\\Testing",
                    help="Optional: Specific area path for test cases"
                )
                
                iteration_path = st.text_input(
                    "Iteration Path",
                    value=current_config.get('additional_params', {}).get('iteration_path', ''),
                    placeholder="MyProject\\Sprint 1",
                    help="Optional: Specific iteration path"
                )
            
            submitted = st.form_submit_button("💾 Save & Test Connection")
            
            if submitted:
                if not all([url, username, password, project_key]):
                    st.error("❌ Please fill in all required fields")
                    return False
                
                # Update configuration
                self._update_tfs_config(url, username, password, project_key, area_path, iteration_path)
                
                # Test connection
                return self._test_connection('tfs')
        
        # Show current status if config exists
        if current_config.get('enabled'):
            self._display_connection_status('tfs')
            return True
        
        return False
    
    def _update_jira_config(self, url: str, username: str, password: str, project_key: str, issue_type: str):
        """Update Jira configuration in session state and persist to file."""
        if 'integrations' not in st.session_state.config.data:
            st.session_state.config.data['integrations'] = {}
        
        jira_config = {
            'enabled': True,
            'url': url,
            'username': username,
            'password': password,
            'project_key': project_key,
            'additional_params': {
                'issue_type_test': issue_type,
                'issue_type_test_case': issue_type,
                'custom_field_internal_id': 'customfield_10000',
                'custom_field_scenario_link': 'customfield_10001'
            }
        }
        
        st.session_state.config.data['integrations']['enabled'] = True
        st.session_state.config.data['integrations']['jira'] = jira_config
        
        # Persist to file
        self._save_jira_config_to_file(jira_config)
        
        # Reinitialize integration manager with new config
        st.session_state.integration_manager = IntegrationManager(st.session_state.config)

    def _save_jira_config_to_file(self, jira_config: Dict[str, Any]):
        """Save Jira configuration to local JSON file."""
        try:
            os.makedirs(os.path.dirname(JIRA_CONFIG_PATH), exist_ok=True)
            with open(JIRA_CONFIG_PATH, 'w', encoding='utf-8') as f:
                json.dump(jira_config, f, indent=2, ensure_ascii=False)
            logger.info(f"Jira configuration saved to {JIRA_CONFIG_PATH}")
        except Exception as e:
            logger.error(f"Failed to save Jira config to file: {e}")

    def _load_jira_config_from_file(self):
        """Load Jira configuration from local JSON file if it exists."""
        if not os.path.exists(JIRA_CONFIG_PATH):
            return
        
        try:
            with open(JIRA_CONFIG_PATH, 'r', encoding='utf-8') as f:
                jira_config = json.load(f)
            
            if not jira_config.get('enabled'):
                return
            
            # Apply to config
            if 'integrations' not in self.config.data:
                self.config.data['integrations'] = {}
            
            self.config.data['integrations']['enabled'] = True
            self.config.data['integrations']['jira'] = jira_config
            
            # Also update session state config if available
            if hasattr(st, 'session_state') and 'config' in st.session_state:
                if 'integrations' not in st.session_state.config.data:
                    st.session_state.config.data['integrations'] = {}
                st.session_state.config.data['integrations']['enabled'] = True
                st.session_state.config.data['integrations']['jira'] = jira_config
            
            logger.info(f"Jira configuration loaded from {JIRA_CONFIG_PATH} (url={jira_config.get('url')})")
        except Exception as e:
            logger.warning(f"Failed to load Jira config from file: {e}")
    
    def _update_tfs_config(self, url: str, username: str, password: str, project_key: str, area_path: str, iteration_path: str):
        """Update TFS configuration in session state."""
        if 'integrations' not in st.session_state.config.data:
            st.session_state.config.data['integrations'] = {}
        
        st.session_state.config.data['integrations']['enabled'] = True
        st.session_state.config.data['integrations']['tfs'] = {
            'enabled': True,
            'url': url,
            'username': username,
            'password': password,
            'project_key': project_key,
            'additional_params': {
                'area_path': area_path,
                'iteration_path': iteration_path,
                'test_plan_prefix': 'Matrix Generated'
            }
        }
        
        # Reinitialize integration manager with new config
        st.session_state.integration_manager = IntegrationManager(st.session_state.config)
    
    def _test_connection(self, provider: str) -> bool:
        """Test connection for specified provider."""
        with st.spinner(f"Testing {provider.upper()} connection..."):
            try:
                result = st.session_state.integration_manager.validate_connection(provider)
                
                if result.status == ConnectionStatus.CONNECTED:
                    st.success(f"✅ {result.message}")
                    return True
                elif result.status == ConnectionStatus.ERROR:
                    st.error(f"❌ {result.message}")
                    return False
                else:
                    st.warning(f"⚠️ {result.message}")
                    return False
            except Exception as e:
                st.error(f"❌ Connection test failed: {e}")
                return False
    
    def _display_connection_status(self, provider: str):
        """Display current connection status."""
        st.markdown("#### 📊 Connection Status")
        
        try:
            result = st.session_state.integration_manager.validate_connection(provider)
            connection_info = st.session_state.integration_manager.get_connection_info().get(provider, {})
            
            col1, col2 = st.columns(2)
            
            with col1:
                if result.status == ConnectionStatus.CONNECTED:
                    st.success("✅ Connected")
                elif result.status == ConnectionStatus.ERROR:
                    st.error("❌ Connection Failed")
                else:
                    st.warning("⚠️ Connection Issues")
                
                st.caption(f"Status: {result.message}")
            
            with col2:
                if connection_info:
                    st.info(f"URL: {connection_info.get('url', 'N/A')}")
                    st.info(f"Project: {connection_info.get('project_key', 'N/A')}")
                
                # Test connection button
                if st.button(f"🔄 Test {provider.upper()} Connection", key=f"test_{provider}"):
                    self._test_connection(provider)
                    st.rerun()
        
        except Exception as e:
            st.error(f"❌ Error checking connection status: {e}")
    
    def display_quick_setup(self) -> Optional[str]:
        """
        Display quick setup for integration selection.
        
        Returns:
            Selected provider or None
        """
        st.markdown("### 🚀 Quick Integration Setup")
        
        # Check current configuration
        current_providers = []
        integrations_config = self.config.get('integrations', {})
        
        if integrations_config.get('jira', {}).get('enabled'):
            current_providers.append('Jira')
        if integrations_config.get('tfs', {}).get('enabled'):
            current_providers.append('TFS/Azure DevOps')
        
        if current_providers:
            st.success(f"✅ Configured providers: {', '.join(current_providers)}")
            
            # Provider selection for export
            selected = st.selectbox(
                "Select provider for export:",
                options=current_providers,
                help="Choose which provider to use for this export"
            )
            
            # Map display name to internal name
            provider_map = {
                'Jira': 'jira',
                'TFS/Azure DevOps': 'tfs'
            }
            
            return provider_map.get(selected)
        else:
            st.info("💡 No integration providers configured yet")
            
            if st.button("⚙️ Configure Integration"):
                st.session_state.show_integration_setup = True
                st.rerun()
            
            return None