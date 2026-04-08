"""
Export engine for test artifacts to JSON and CSV formats.
"""
import json
import csv
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.core.models import TestCase, Chapter, TestScenario

logger = logging.getLogger(__name__)


class ExportEngine:
    """
    Handles export of test artifacts to various formats.
    
    Supports JSON and CSV export with full Unicode support.
    """
    
    def __init__(self, output_dir: str = "./exports"):
        """
        Initialize ExportEngine.
        
        Args:
            output_dir: Directory for export files.
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"ExportEngine initialized at: {self.output_dir}")
    
    def export_test_cases_json(
        self,
        test_cases: List[TestCase],
        filename: Optional[str] = None,
        include_metadata: bool = True
    ) -> str:
        """
        Export test cases to JSON format.
        
        Args:
            test_cases: List of TestCase objects to export.
            filename: Output filename. If None, generates timestamped name.
            include_metadata: Whether to include export metadata.
        
        Returns:
            Path to exported file.
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"test_cases_{timestamp}.json"
        
        output_path = self.output_dir / filename
        
        # Build export data
        export_data = {
            "test_cases": [tc.to_dict() for tc in test_cases]
        }
        
        if include_metadata:
            export_data["metadata"] = {
                "exported_at": datetime.now().isoformat(),
                "total_count": len(test_cases),
                "format": "json",
                "version": "1.0"
            }
        
        # Write with UTF-8 encoding and ensure_ascii=False for Unicode support
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Exported {len(test_cases)} test cases to JSON: {output_path}")
        return str(output_path)
    
    def export_test_cases_csv(
        self,
        test_cases: List[TestCase],
        filename: Optional[str] = None,
        include_steps: bool = True
    ) -> str:
        """
        Export test cases to CSV format.
        
        Args:
            test_cases: List of TestCase objects to export.
            filename: Output filename. If None, generates timestamped name.
            include_steps: Whether to include detailed steps in separate columns.
        
        Returns:
            Path to exported file.
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"test_cases_{timestamp}.csv"
        
        output_path = self.output_dir / filename
        
        # Define CSV headers
        if include_steps:
            headers = [
                "Test Case ID",
                "Title",
                "Chapter ID",
                "Scenario ID",
                "Preconditions",
                "Steps",
                "Expected Results",
                "Priority",
                "Tags",
                "Version",
                "Created At"
            ]
        else:
            headers = [
                "Test Case ID",
                "Title",
                "Chapter ID",
                "Scenario ID",
                "Preconditions",
                "Expected Results",
                "Priority",
                "Tags",
                "Version",
                "Created At"
            ]
        
        # Write CSV with UTF-8 BOM encoding for Excel compatibility
        with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            
            for tc in test_cases:
                # Format preconditions as numbered list
                preconditions_str = "; ".join(tc.preconditions) if tc.preconditions else ""
                
                # Format steps as numbered list
                if include_steps:
                    steps_str = "; ".join([
                        f"{getattr(step, 'step_number', i + 1)}. {step.action} -> {step.expected_result}"
                        for i, step in enumerate(tc.test_steps)
                    ])
                
                # Format expected results
                expected_str = "; ".join(tc.expected_results) if tc.expected_results else ""
                
                # Format tags
                tags_str = ", ".join(tc.tags) if tc.tags else ""
                
                # Build row
                if include_steps:
                    row = [
                        tc.id,
                        tc.title,
                        tc.chapter_id,
                        tc.scenario_id,
                        preconditions_str,
                        steps_str,
                        expected_str,
                        tc.priority or "",
                        tags_str,
                        tc.version,
                        tc.created_at
                    ]
                else:
                    row = [
                        tc.id,
                        tc.title,
                        tc.chapter_id,
                        tc.scenario_id,
                        preconditions_str,
                        expected_str,
                        tc.priority or "",
                        tags_str,
                        tc.version,
                        tc.created_at
                    ]
                
                writer.writerow(row)
        
        logger.info(f"Exported {len(test_cases)} test cases to CSV: {output_path}")
        return str(output_path)
    
    def export_project_summary_json(
        self,
        project_id: str,
        chapters: List[Chapter],
        scenarios: Dict[str, List[TestScenario]],
        test_cases: Dict[str, List[TestCase]],
        filename: Optional[str] = None
    ) -> str:
        """
        Export complete project summary to JSON.
        
        Args:
            project_id: Project identifier.
            chapters: List of Chapter objects.
            scenarios: Dict mapping chapter_id to list of TestScenario objects.
            test_cases: Dict mapping scenario_id to list of TestCase objects.
            filename: Output filename. If None, generates timestamped name.
        
        Returns:
            Path to exported file.
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"project_{project_id}_{timestamp}.json"
        
        output_path = self.output_dir / filename
        
        # Build hierarchical export data
        export_data = {
            "project_id": project_id,
            "exported_at": datetime.now().isoformat(),
            "summary": {
                "total_chapters": len(chapters),
                "total_scenarios": sum(len(s) for s in scenarios.values()),
                "total_test_cases": sum(len(tc) for tc in test_cases.values())
            },
            "chapters": []
        }
        
        # Build hierarchical structure
        for chapter in chapters:
            chapter_data = chapter.to_dict()
            chapter_scenarios = scenarios.get(chapter.id, [])
            
            chapter_data["scenarios"] = []
            for scenario in chapter_scenarios:
                scenario_data = scenario.to_dict()
                scenario_test_cases = test_cases.get(scenario.id, [])
                
                scenario_data["test_cases"] = [tc.to_dict() for tc in scenario_test_cases]
                chapter_data["scenarios"].append(scenario_data)
            
            export_data["chapters"].append(chapter_data)
        
        # Write with UTF-8 encoding
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Exported project summary to JSON: {output_path}")
        return str(output_path)
    
    def export_scenarios_csv(
        self,
        scenarios: List[TestScenario],
        filename: Optional[str] = None
    ) -> str:
        """
        Export scenarios to CSV format with risk-based prioritization fields.
        
        Args:
            scenarios: List of TestScenario objects to export.
            filename: Output filename. If None, generates timestamped name.
        
        Returns:
            Path to exported file.
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"scenarios_{timestamp}.csv"
        
        output_path = self.output_dir / filename
        
        headers = [
            "Scenario ID",
            "Chapter ID",
            "Name",
            "Description",
            "Priority",
            "Risk Score",
            "Impact Score",
            "Likelihood Score",
            "Rationale",
            "Risk Type",
            "Affected Entity",
            "Created At"
        ]
        
        with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            
            for scenario in scenarios:
                row = [
                    scenario.id,
                    scenario.chapter_id,
                    scenario.name,
                    scenario.description or "",
                    getattr(scenario, 'priority', 'MEDIUM'),
                    getattr(scenario, 'risk_score', 0.0),
                    getattr(scenario, 'impact_score', 0.0),
                    getattr(scenario, 'likelihood_score', 0.0),
                    getattr(scenario, 'rationale', ''),
                    scenario.metadata.get('risk_type', '') if hasattr(scenario, 'metadata') else '',
                    scenario.metadata.get('affected_entity', '') if hasattr(scenario, 'metadata') else '',
                    scenario.created_at
                ]
                writer.writerow(row)
        
        logger.info(f"Exported {len(scenarios)} scenarios to CSV: {output_path}")
        return str(output_path)
