"""
Jira connector for test management integration.
"""
import logging
from typing import Dict, Any, List
import requests
from requests.auth import HTTPBasicAuth
from app.core.models import TestScenario, TestCase
from .base_connector import (
    BaseConnector, ConnectionConfig, ConnectionResult, 
    ConnectionStatus, ExportResult, IntegrationError
)

logger = logging.getLogger(__name__)


class JiraConnector(BaseConnector):
    """
    Jira connector for exporting test scenarios and test cases.
    
    Supports:
    - Connection validation via Jira REST API
    - Mapping test scenarios to Jira Test entities
    - Mapping test cases to Jira Test Case entities
    - Bulk export operations
    """
    
    @property
    def connector_type(self) -> str:
        return "jira"
    
    def validate_connection(self) -> ConnectionResult:
        """
        Validate connection to Jira instance.
        
        Tests:
        - API accessibility
        - Authentication
        - Project access
        - Required permissions
        """
        try:
            self.status = ConnectionStatus.CONNECTING
            
            # Test basic API access
            auth = HTTPBasicAuth(self.config.username, self.config.password)
            
            # Check server info
            server_info_url = f"{self.config.url.rstrip('/')}/rest/api/2/serverInfo"
            response = requests.get(server_info_url, auth=auth, timeout=10)
            
            if response.status_code == 401:
                self.status = ConnectionStatus.ERROR
                return ConnectionResult(
                    status=ConnectionStatus.ERROR,
                    message="Authentication failed. Check username and password.",
                    details={'status_code': 401}
                )
            
            if response.status_code != 200:
                self.status = ConnectionStatus.ERROR
                return ConnectionResult(
                    status=ConnectionStatus.ERROR,
                    message=f"Failed to connect to Jira server. Status: {response.status_code}",
                    details={'status_code': response.status_code}
                )
            
            server_info = response.json()
            
            # Check project access
            project_url = f"{self.config.url.rstrip('/')}/rest/api/2/project/{self.config.project_key}"
            project_response = requests.get(project_url, auth=auth, timeout=10)
            
            if project_response.status_code == 404:
                self.status = ConnectionStatus.ERROR
                return ConnectionResult(
                    status=ConnectionStatus.ERROR,
                    message=f"Project '{self.config.project_key}' not found or no access.",
                    details={'project_key': self.config.project_key}
                )
            
            if project_response.status_code != 200:
                self.status = ConnectionStatus.ERROR
                return ConnectionResult(
                    status=ConnectionStatus.ERROR,
                    message=f"Failed to access project. Status: {project_response.status_code}",
                    details={'status_code': project_response.status_code}
                )
            
            project_info = project_response.json()
            
            self.status = ConnectionStatus.CONNECTED
            return ConnectionResult(
                status=ConnectionStatus.CONNECTED,
                message="Successfully connected to Jira",
                details={
                    'server_version': server_info.get('version'),
                    'project_name': project_info.get('name'),
                    'project_key': project_info.get('key')
                }
            )
            
        except requests.exceptions.Timeout:
            self.status = ConnectionStatus.ERROR
            return ConnectionResult(
                status=ConnectionStatus.ERROR,
                message="Connection timeout. Check Jira URL and network connectivity."
            )
        except requests.exceptions.ConnectionError:
            self.status = ConnectionStatus.ERROR
            return ConnectionResult(
                status=ConnectionStatus.ERROR,
                message="Connection error. Check Jira URL and network connectivity."
            )
        except Exception as e:
            self.status = ConnectionStatus.ERROR
            logger.error(f"Jira connection validation failed: {e}")
            return ConnectionResult(
                status=ConnectionStatus.ERROR,
                message=f"Unexpected error: {str(e)}"
            )
    
    def map_test_scenario(self, scenario: TestScenario) -> Dict[str, Any]:
        """
        Map test scenario to Jira Test entity format.
        
        Maps to Jira issue with:
        - Issue type: Test
        - Summary: Scenario name
        - Description: Scenario details
        - Labels: Generated from metadata
        """
        return {
            'fields': {
                'project': {'key': self.config.project_key},
                'summary': scenario.name,
                'description': scenario.description or f"Generated test scenario: {scenario.name}",
                'issuetype': {'name': getattr(self.config, 'issue_type', 'Task')},
                'labels': [
                    'matrix-generated',
                    'test-scenario',
                    f'chapter-{scenario.chapter_id[:8]}' if scenario.chapter_id else 'no-chapter'
                ]
            }
        }
    
    def map_test_case(self, test_case: TestCase) -> Dict[str, Any]:
        """
        Map test case to Jira Test Case entity format.
        
        Maps to Jira issue with:
        - Issue type: Test Case
        - Summary: Test case title
        - Description: Formatted test steps and expected results
        - Test steps in custom field or description
        """
        # Format test steps for Jira description
        description_parts = []
        
        if test_case.preconditions:
            description_parts.append("*Preconditions:*")
            for precond in test_case.preconditions:
                description_parts.append(f"• {precond}")
            description_parts.append("")
        
        description_parts.append("*Test Steps:*")
        for i, step in enumerate(test_case.test_steps):
            step_num = getattr(step, 'step_number', i + 1)
            description_parts.append(f"{step_num}. *Action:* {step.action}")
            description_parts.append(f"   *Expected:* {step.expected_result}")
        
        if test_case.expected_results:
            description_parts.append("")
            description_parts.append("*Expected Results:*")
            for result in test_case.expected_results:
                description_parts.append(f"• {result}")
        
        return {
            'fields': {
                'project': {'key': self.config.project_key},
                'summary': test_case.title,
                'description': '\n'.join(description_parts),
                'issuetype': {'name': getattr(self.config, 'issue_type', 'Task')},
                'labels': [
                    'matrix-generated',
                    'test-case',
                    f'scenario-{test_case.scenario_id[:8]}' if test_case.scenario_id else 'no-scenario'
                ]
            }
        }
    
    def export_scenarios(self, scenarios: List[TestScenario]) -> ExportResult:
        """
        Export test scenarios to Jira as Test issues.
        
        Creates actual Jira issues via the REST API for each scenario.
        """
        try:
            # Validate connection first
            connection_result = self.validate_connection()
            if connection_result.status != ConnectionStatus.CONNECTED:
                return ExportResult(
                    success=False,
                    message=f"Connection failed: {connection_result.message}",
                    failed_count=len(scenarios)
                )
            
            exported_count = 0
            failed_count = 0
            external_ids = []
            errors = []
            
            for scenario in scenarios:
                try:
                    payload = self.map_test_scenario(scenario)
                    auth = HTTPBasicAuth(self.config.username, self.config.password)
                    create_url = f"{self.config.url.rstrip('/')}/rest/api/2/issue"
                    response = requests.post(
                        create_url,
                        json=payload,
                        auth=auth,
                        headers={"Content-Type": "application/json"},
                        timeout=30
                    )
                    if response.status_code in (200, 201):
                        issue_key = response.json().get('key', f"JIRA-TEST-{scenario.id[:8]}")
                        external_ids.append(issue_key)
                        exported_count += 1
                        logger.info(f"Created Jira issue {issue_key} for scenario: {scenario.name}")
                    else:
                        failed_count += 1
                        try:
                            response_json = response.json()
                            error_msg = response_json.get('errorMessages', []) or list(response_json.get('errors', {}).values()) or [response.text]
                        except Exception:
                            error_msg = [response.text]
                        errors.append(f"Scenario '{scenario.name}': {error_msg}")
                        logger.error(f"Failed to create Jira issue: {response.status_code} - {response.text}")
                    
                except Exception as e:
                    failed_count += 1
                    errors.append(f"Scenario '{scenario.name}': {str(e)}")
                    logger.error(f"Failed to prepare scenario {scenario.name}: {e}")
            
            return ExportResult(
                success=exported_count > 0,
                message=f"Exported {exported_count} scenarios to Jira",
                exported_count=exported_count,
                failed_count=failed_count,
                external_ids=external_ids,
                errors=errors
            )
            
        except Exception as e:
            logger.error(f"Jira scenario export failed: {e}")
            return ExportResult(
                success=False,
                message=f"Export failed: {str(e)}",
                failed_count=len(scenarios)
            )
    
    def export_test_cases(self, test_cases: List[TestCase]) -> ExportResult:
        """
        Export test cases to Jira as Test issues.
        
        Creates actual Jira issues via the REST API for each test case.
        """
        try:
            # Validate connection first
            connection_result = self.validate_connection()
            if connection_result.status != ConnectionStatus.CONNECTED:
                return ExportResult(
                    success=False,
                    message=f"Connection failed: {connection_result.message}",
                    failed_count=len(test_cases)
                )
            
            exported_count = 0
            failed_count = 0
            external_ids = []
            errors = []
            
            for test_case in test_cases:
                try:
                    payload = self.map_test_case(test_case)
                    auth = HTTPBasicAuth(self.config.username, self.config.password)
                    create_url = f"{self.config.url.rstrip('/')}/rest/api/2/issue"
                    response = requests.post(
                        create_url,
                        json=payload,
                        auth=auth,
                        headers={"Content-Type": "application/json"},
                        timeout=30
                    )
                    if response.status_code in (200, 201):
                        issue_key = response.json().get('key', f"JIRA-TC-{test_case.id[:8]}")
                        external_ids.append(issue_key)
                        exported_count += 1
                        logger.info(f"Created Jira issue {issue_key} for test case: {test_case.title}")
                    else:
                        failed_count += 1
                        try:
                            response_json = response.json()
                            error_msg = response_json.get('errorMessages', []) or list(response_json.get('errors', {}).values()) or [response.text]
                        except Exception:
                            error_msg = [response.text]
                        errors.append(f"Test case '{test_case.title}': {error_msg}")
                        logger.error(f"Failed to create Jira issue: {response.status_code} - {response.text}")
                    
                except Exception as e:
                    failed_count += 1
                    errors.append(f"Test case '{test_case.title}': {str(e)}")
                    logger.error(f"Failed to prepare test case {test_case.title}: {e}")
            
            return ExportResult(
                success=exported_count > 0,
                message=f"Exported {exported_count} test cases to Jira",
                exported_count=exported_count,
                failed_count=failed_count,
                external_ids=external_ids,
                errors=errors
            )
            
        except Exception as e:
            logger.error(f"Jira test case export failed: {e}")
            return ExportResult(
                success=False,
                message=f"Export failed: {str(e)}",
                failed_count=len(test_cases)
            )