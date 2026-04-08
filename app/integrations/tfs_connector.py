"""
TFS/Azure DevOps connector for test management integration.
"""
import logging
from typing import Dict, Any, List
import requests
from requests.auth import HTTPBasicAuth
import base64
from app.core.models import TestScenario, TestCase
from .base_connector import (
    BaseConnector, ConnectionConfig, ConnectionResult, 
    ConnectionStatus, ExportResult, IntegrationError
)

logger = logging.getLogger(__name__)


class TfsConnector(BaseConnector):
    """
    TFS/Azure DevOps connector for exporting test scenarios and test cases.
    
    Supports:
    - Connection validation via Azure DevOps REST API
    - Mapping test scenarios to Test Plans
    - Mapping test cases to Test Cases
    - Bulk export operations
    """
    
    @property
    def connector_type(self) -> str:
        return "tfs"
    
    def _get_auth_header(self) -> Dict[str, str]:
        """Get authentication header for Azure DevOps API."""
        # Azure DevOps uses Personal Access Token (PAT) in password field
        token = self.config.password
        encoded_token = base64.b64encode(f":{token}".encode()).decode()
        return {'Authorization': f'Basic {encoded_token}'}
    
    def validate_connection(self) -> ConnectionResult:
        """
        Validate connection to TFS/Azure DevOps instance.
        
        Tests:
        - API accessibility
        - Authentication (PAT)
        - Project access
        - Test management permissions
        """
        try:
            self.status = ConnectionStatus.CONNECTING
            
            headers = self._get_auth_header()
            headers['Content-Type'] = 'application/json'
            
            # Extract organization from URL
            # Expected format: https://dev.azure.com/{organization} or https://{server}/{collection}
            base_url = self.config.url.rstrip('/')
            
            # Test basic API access - get projects
            projects_url = f"{base_url}/_apis/projects?api-version=6.0"
            response = requests.get(projects_url, headers=headers, timeout=10)
            
            if response.status_code == 401:
                self.status = ConnectionStatus.ERROR
                return ConnectionResult(
                    status=ConnectionStatus.ERROR,
                    message="Authentication failed. Check Personal Access Token (PAT).",
                    details={'status_code': 401}
                )
            
            if response.status_code != 200:
                self.status = ConnectionStatus.ERROR
                return ConnectionResult(
                    status=ConnectionStatus.ERROR,
                    message=f"Failed to connect to Azure DevOps. Status: {response.status_code}",
                    details={'status_code': response.status_code}
                )
            
            projects_data = response.json()
            
            # Check if specified project exists
            project_found = False
            project_info = None
            for project in projects_data.get('value', []):
                if project.get('name') == self.config.project_key:
                    project_found = True
                    project_info = project
                    break
            
            if not project_found:
                self.status = ConnectionStatus.ERROR
                return ConnectionResult(
                    status=ConnectionStatus.ERROR,
                    message=f"Project '{self.config.project_key}' not found or no access.",
                    details={'project_key': self.config.project_key}
                )
            
            # Test test management API access
            test_plans_url = f"{base_url}/{self.config.project_key}/_apis/test/plans?api-version=6.0"
            test_response = requests.get(test_plans_url, headers=headers, timeout=10)
            
            if test_response.status_code == 403:
                self.status = ConnectionStatus.ERROR
                return ConnectionResult(
                    status=ConnectionStatus.ERROR,
                    message="No access to test management features. Check permissions.",
                    details={'status_code': 403}
                )
            
            self.status = ConnectionStatus.CONNECTED
            return ConnectionResult(
                status=ConnectionStatus.CONNECTED,
                message="Successfully connected to Azure DevOps",
                details={
                    'organization': base_url.split('/')[-1] if 'dev.azure.com' in base_url else 'On-Premises',
                    'project_name': project_info.get('name'),
                    'project_id': project_info.get('id'),
                    'test_management_available': test_response.status_code == 200
                }
            )
            
        except requests.exceptions.Timeout:
            self.status = ConnectionStatus.ERROR
            return ConnectionResult(
                status=ConnectionStatus.ERROR,
                message="Connection timeout. Check Azure DevOps URL and network connectivity."
            )
        except requests.exceptions.ConnectionError:
            self.status = ConnectionStatus.ERROR
            return ConnectionResult(
                status=ConnectionStatus.ERROR,
                message="Connection error. Check Azure DevOps URL and network connectivity."
            )
        except Exception as e:
            self.status = ConnectionStatus.ERROR
            logger.error(f"TFS connection validation failed: {e}")
            return ConnectionResult(
                status=ConnectionStatus.ERROR,
                message=f"Unexpected error: {str(e)}"
            )
    
    def map_test_scenario(self, scenario: TestScenario) -> Dict[str, Any]:
        """
        Map test scenario to Azure DevOps Test Plan format.
        
        Maps to Test Plan with:
        - Name: Scenario name
        - Description: Scenario details
        - Area path and iteration from project
        """
        return {
            'name': scenario.name,
            'description': scenario.description or f"Generated test scenario: {scenario.name}",
            'areaPath': self.config.project_key,
            'iteration': self.config.project_key,
            'state': 'Active',
            'owner': {
                'displayName': self.config.username
            },
            'properties': {
                'MatrixGeneratedId': scenario.id,
                'MatrixChapterId': scenario.chapter_id,
                'MatrixFlowType': scenario.flow_type or 'standard',
                'MatrixEndToEnd': str(scenario.is_end_to_end)
            }
        }
    
    def map_test_case(self, test_case: TestCase) -> Dict[str, Any]:
        """
        Map test case to Azure DevOps Test Case work item format.
        
        Maps to Test Case work item with:
        - Title: Test case title
        - Steps: Formatted test steps
        - Expected results
        - Preconditions
        """
        # Format test steps for Azure DevOps
        steps_xml = []
        for i, step in enumerate(test_case.test_steps):
            step_num = getattr(step, 'step_number', i + 1)
            step_xml = f"""
            <step id="{step_num}" type="ActionStep">
                <parameterizedString isformatted="true">
                    <DIV><P>{step.action}</P></DIV>
                </parameterizedString>
                <parameterizedString isformatted="true">
                    <DIV><P>{step.expected_result}</P></DIV>
                </parameterizedString>
                <description/>
            </step>"""
            steps_xml.append(step_xml)
        
        steps_field = f'<steps id="0" last="{len(test_case.test_steps)}">{"".join(steps_xml)}</steps>'
        
        # Format preconditions
        preconditions_html = ""
        if test_case.preconditions:
            preconditions_html = "<ul>" + "".join([f"<li>{precond}</li>" for precond in test_case.preconditions]) + "</ul>"
        
        # Format expected results
        expected_results_html = ""
        if test_case.expected_results:
            expected_results_html = "<ul>" + "".join([f"<li>{result}</li>" for result in test_case.expected_results]) + "</ul>"
        
        return {
            'fields': {
                'System.WorkItemType': 'Test Case',
                'System.Title': test_case.title,
                'System.AreaPath': self.config.project_key,
                'System.IterationPath': self.config.project_key,
                'System.State': 'Design',
                'Microsoft.VSTS.TCM.Steps': steps_field,
                'Microsoft.VSTS.Common.Priority': 2,
                'System.Description': preconditions_html,
                'Microsoft.VSTS.TCM.LocalDataSource': expected_results_html,
                'System.Tags': 'matrix-generated; test-case',
                'Custom.MatrixGeneratedId': test_case.id,
                'Custom.MatrixScenarioId': test_case.scenario_id
            }
        }
    
    def export_scenarios(self, scenarios: List[TestScenario]) -> ExportResult:
        """
        Export test scenarios to Azure DevOps as Test Plans.
        
        For MVP: Validates connection and prepares payload mapping.
        Full implementation would create actual Test Plans.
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
            
            # For MVP: Prepare payloads without actual export
            exported_count = 0
            failed_count = 0
            external_ids = []
            errors = []
            
            for scenario in scenarios:
                try:
                    payload = self.map_test_scenario(scenario)
                    # MVP: Simulate successful export
                    external_ids.append(f"TFS-PLAN-{scenario.id[:8]}")
                    exported_count += 1
                    logger.info(f"Prepared Azure DevOps payload for scenario: {scenario.name}")
                    
                except Exception as e:
                    failed_count += 1
                    errors.append(f"Scenario '{scenario.name}': {str(e)}")
                    logger.error(f"Failed to prepare scenario {scenario.name}: {e}")
            
            return ExportResult(
                success=exported_count > 0,
                message=f"Prepared {exported_count} scenarios for Azure DevOps export",
                exported_count=exported_count,
                failed_count=failed_count,
                external_ids=external_ids,
                errors=errors
            )
            
        except Exception as e:
            logger.error(f"TFS scenario export failed: {e}")
            return ExportResult(
                success=False,
                message=f"Export failed: {str(e)}",
                failed_count=len(scenarios)
            )
    
    def export_test_cases(self, test_cases: List[TestCase]) -> ExportResult:
        """
        Export test cases to Azure DevOps as Test Case work items.
        
        For MVP: Validates connection and prepares payload mapping.
        Full implementation would create actual Test Case work items.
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
            
            # For MVP: Prepare payloads without actual export
            exported_count = 0
            failed_count = 0
            external_ids = []
            errors = []
            
            for test_case in test_cases:
                try:
                    payload = self.map_test_case(test_case)
                    # MVP: Simulate successful export
                    external_ids.append(f"TFS-TC-{test_case.id[:8]}")
                    exported_count += 1
                    logger.info(f"Prepared Azure DevOps payload for test case: {test_case.title}")
                    
                except Exception as e:
                    failed_count += 1
                    errors.append(f"Test case '{test_case.title}': {str(e)}")
                    logger.error(f"Failed to prepare test case {test_case.title}: {e}")
            
            return ExportResult(
                success=exported_count > 0,
                message=f"Prepared {exported_count} test cases for Azure DevOps export",
                exported_count=exported_count,
                failed_count=failed_count,
                external_ids=external_ids,
                errors=errors
            )
            
        except Exception as e:
            logger.error(f"TFS test case export failed: {e}")
            return ExportResult(
                success=False,
                message=f"Export failed: {str(e)}",
                failed_count=len(test_cases)
            )