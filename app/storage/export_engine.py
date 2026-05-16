"""
Export engine for test artifacts to JSON and CSV formats.
"""
import json
import csv
import time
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
        
        t_start = time.time()
        
        # Build export data
        t_serialize = time.time()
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
        t_serialize_done = time.time()
        logger.info(f"⏱️ [EXPORT JSON] Serialization: {t_serialize_done - t_serialize:.3f}s ({len(test_cases)} test cases)")
        
        # Write with UTF-8 encoding and ensure_ascii=False for Unicode support
        t_write = time.time()
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        t_write_done = time.time()
        logger.info(f"⏱️ [EXPORT JSON] File write: {t_write_done - t_write:.3f}s")
        
        logger.info(f"⏱️ [EXPORT JSON] Total: {t_write_done - t_start:.3f}s - Exported {len(test_cases)} test cases to: {output_path}")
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
        
        t_start = time.time()
        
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
        
        t_end = time.time()
        logger.info(f"⏱️ [EXPORT CSV] Total: {t_end - t_start:.3f}s - Exported {len(test_cases)} test cases to: {output_path}")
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

    def export_test_cases_excel(
        self,
        test_cases: List[TestCase],
        chapter_name: str = "",
        title: str = "",
        filename: Optional[str] = None
    ) -> str:
        """
        Export test cases to Excel format matching the required Hebrew template.

        Format:
        - Row 1: 'תסריטי בדיקות למסך [chapter name]' merged, bold, size 14
        - Row 2: Empty
        - Row 3: Headers '#', 'שם הבדיקה', 'הסבר על הבדיקה', 'תנאי קדם (Pre-conditions)', 'שלבי בדיקה', 'תוצאה צפויה', 'עבר\\נכשל'
        - For each test type group: merged header row (bold, light blue) then test cases
        - Multiple steps per test case appear as additional rows (empty #/name/desc/precond)
        - Sequential numbering across ALL groups

        Args:
            test_cases: List of TestCase objects to export.
            chapter_name: Name of the chapter for the title.
            title: Override title (if empty, uses chapter_name).
            filename: Output filename. If None, generates timestamped name.

        Returns:
            Path to exported file.
        """
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
        except ImportError:
            logger.error("openpyxl is required for Excel export. Install with: pip install openpyxl")
            raise ImportError("openpyxl is required for Excel export. Install with: pip install openpyxl")

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"test_cases_{timestamp}.xlsx"

        output_path = self.output_dir / filename

        t_start = time.time()

        # Test type display names and order
        test_type_display = {
            "functional": "בדיקות פונקציונליות",
            "permissions": "בדיקות משתמשים והרשאות",
            "ui": "בדיקות  UI",
            "accessibility": "בדיקות נגישות",
            "load": "בדיקות עומסים",
            "e2e": "בדיקות EndToEnd"
        }
        test_type_order = ["functional", "permissions", "ui", "accessibility", "load", "e2e"]

        # Group test cases by test_type
        t_group = time.time()
        grouped: Dict[str, List[TestCase]] = {}
        for tc in test_cases:
            test_type = "functional"  # default
            if hasattr(tc, 'metadata') and isinstance(tc.metadata, dict):
                test_type = tc.metadata.get('test_type', 'functional')
            logger.debug(f"📋 [GROUP] Test case '{tc.title[:40]}' -> test_type='{test_type}' (metadata={tc.metadata if hasattr(tc, 'metadata') else 'N/A'})")
            if test_type not in grouped:
                grouped[test_type] = []
            grouped[test_type].append(tc)
        t_group_done = time.time()
        logger.info(f"⏱️ [EXPORT EXCEL] Grouping: {t_group_done - t_group:.3f}s ({len(test_cases)} test cases into {len(grouped)} groups)")
        for type_key, type_cases in grouped.items():
            logger.info(f"  📂 {type_key}: {len(type_cases)} test cases")

        # Create workbook
        t_wb_create = time.time()
        wb = Workbook()
        ws = wb.active
        ws.title = "תסריטי בדיקות"
        ws.sheet_view.rightToLeft = True

        # Styles
        title_font = Font(name='Arial', size=14, bold=True)
        header_font = Font(name='Arial', size=10, bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        group_font = Font(name='Arial', size=10, bold=True)
        group_fill = PatternFill(start_color='BDD7EE', end_color='BDD7EE', fill_type='solid')
        cell_font = Font(name='Arial', size=10)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # Row 1: Title (merged)
        sheet_title = title or f"תסריטי בדיקות למסך {chapter_name}" if chapter_name else "תסריטי בדיקות"
        ws.merge_cells('A1:G1')
        ws['A1'] = sheet_title
        ws['A1'].font = title_font
        ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

        # Row 2: Empty

        # Row 3: Headers
        headers = ['#', 'שם הבדיקה', 'הסבר על הבדיקה', 'תנאי קדם (Pre-conditions)', 'שלבי בדיקה', 'תוצאה צפויה', 'עבר\\נכשל']
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=3, column=col_idx)
            cell.value = header
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.border = thin_border

        # Set column widths: A=5, B=25, C=30, D=35, E=35, F=35, G=12
        col_widths = {'A': 5, 'B': 25, 'C': 30, 'D': 35, 'E': 35, 'F': 35, 'G': 12}
        for col_letter, width in col_widths.items():
            ws.column_dimensions[col_letter].width = width

        # Write grouped test cases
        t_write_cells = time.time()
        logger.info(f"⏱️ [EXPORT EXCEL] Workbook setup: {t_write_cells - t_wb_create:.3f}s")
        current_row = 4
        test_number = 1

        for type_key in test_type_order:
            if type_key not in grouped:
                continue

            type_cases = grouped[type_key]
            display_name = test_type_display.get(type_key, type_key)

            # Group header row - merged, bold, light blue background
            ws.merge_cells(f'A{current_row}:G{current_row}')
            cell = ws.cell(row=current_row, column=1)
            cell.value = display_name
            cell.font = group_font
            cell.fill = group_fill
            cell.alignment = Alignment(horizontal='right', vertical='center')
            cell.border = thin_border
            # Apply border to all merged cells in the row
            for col_idx in range(2, 8):
                c = ws.cell(row=current_row, column=col_idx)
                c.fill = group_fill
                c.border = thin_border
            current_row += 1

            # Write test cases for this group
            for tc in type_cases:
                # Format preconditions as single string
                preconditions_str = "\n".join(tc.preconditions) if tc.preconditions else ""

                # Description
                description = ""
                if hasattr(tc, 'description') and tc.description:
                    description = tc.description

                # Get steps
                steps = tc.test_steps if tc.test_steps else []

                if not steps:
                    # No steps - single row
                    row_data = [test_number, tc.title, description, preconditions_str, "", "", ""]
                    for col_idx, value in enumerate(row_data, 1):
                        cell = ws.cell(row=current_row, column=col_idx)
                        cell.value = value
                        cell.font = cell_font
                        cell.alignment = Alignment(vertical='top', wrap_text=True)
                        cell.border = thin_border
                    current_row += 1
                else:
                    # First step row - includes #, name, description, preconditions
                    first_step = steps[0]
                    first_expected = first_step.expected_result if hasattr(first_step, 'expected_result') else ""

                    row_data = [
                        test_number,
                        tc.title,
                        description,
                        preconditions_str,
                        first_step.action,
                        first_expected,
                        ""
                    ]
                    for col_idx, value in enumerate(row_data, 1):
                        cell = ws.cell(row=current_row, column=col_idx)
                        cell.value = value
                        cell.font = cell_font
                        cell.alignment = Alignment(vertical='top', wrap_text=True)
                        cell.border = thin_border
                    current_row += 1

                    # Additional step rows - only columns E (step) and F (expected)
                    for step in steps[1:]:
                        step_expected = step.expected_result if hasattr(step, 'expected_result') else ""
                        # Empty cells for A-D, step in E, expected in F, empty G
                        for col_idx in range(1, 8):
                            cell = ws.cell(row=current_row, column=col_idx)
                            cell.border = thin_border
                            cell.font = cell_font
                            cell.alignment = Alignment(vertical='top', wrap_text=True)
                            if col_idx == 5:  # E - step
                                cell.value = step.action
                            elif col_idx == 6:  # F - expected
                                cell.value = step_expected
                            else:
                                cell.value = ""
                        current_row += 1

                test_number += 1

        # Handle test cases with types not in the predefined order
        remaining_types = [k for k in grouped.keys() if k not in test_type_order]
        for type_key in remaining_types:
            type_cases = grouped[type_key]
            display_name = test_type_display.get(type_key, type_key)

            ws.merge_cells(f'A{current_row}:G{current_row}')
            cell = ws.cell(row=current_row, column=1)
            cell.value = display_name
            cell.font = group_font
            cell.fill = group_fill
            cell.alignment = Alignment(horizontal='right', vertical='center')
            cell.border = thin_border
            for col_idx in range(2, 8):
                c = ws.cell(row=current_row, column=col_idx)
                c.fill = group_fill
                c.border = thin_border
            current_row += 1

            for tc in type_cases:
                preconditions_str = "\n".join(tc.preconditions) if tc.preconditions else ""
                description = tc.description if hasattr(tc, 'description') and tc.description else ""
                steps = tc.test_steps if tc.test_steps else []

                if not steps:
                    row_data = [test_number, tc.title, description, preconditions_str, "", "", ""]
                    for col_idx, value in enumerate(row_data, 1):
                        cell = ws.cell(row=current_row, column=col_idx)
                        cell.value = value
                        cell.font = cell_font
                        cell.alignment = Alignment(vertical='top', wrap_text=True)
                        cell.border = thin_border
                    current_row += 1
                else:
                    first_step = steps[0]
                    row_data = [
                        test_number, tc.title, description, preconditions_str,
                        first_step.action,
                        first_step.expected_result if hasattr(first_step, 'expected_result') else "",
                        ""
                    ]
                    for col_idx, value in enumerate(row_data, 1):
                        cell = ws.cell(row=current_row, column=col_idx)
                        cell.value = value
                        cell.font = cell_font
                        cell.alignment = Alignment(vertical='top', wrap_text=True)
                        cell.border = thin_border
                    current_row += 1

                    for step in steps[1:]:
                        for col_idx in range(1, 8):
                            cell = ws.cell(row=current_row, column=col_idx)
                            cell.border = thin_border
                            cell.font = cell_font
                            cell.alignment = Alignment(vertical='top', wrap_text=True)
                            if col_idx == 5:
                                cell.value = step.action
                            elif col_idx == 6:
                                cell.value = step.expected_result if hasattr(step, 'expected_result') else ""
                            else:
                                cell.value = ""
                        current_row += 1

                test_number += 1

        # Save workbook
        t_save = time.time()
        logger.info(f"⏱️ [EXPORT EXCEL] Cell writing: {t_save - t_write_cells:.3f}s ({test_number - 1} test cases written)")
        wb.save(output_path)
        t_end = time.time()
        logger.info(f"⏱️ [EXPORT EXCEL] File save: {t_end - t_save:.3f}s")
        logger.info(f"⏱️ [EXPORT EXCEL] Total: {t_end - t_start:.3f}s - Exported {len(test_cases)} test cases to: {output_path}")
        return str(output_path)

    def export_test_cases_excel_bytes(
        self,
        test_cases: List[TestCase],
        chapter_name: str = "",
        title: str = ""
    ) -> bytes:
        """
        Export test cases to Excel format and return as bytes for direct download.

        Same format as export_test_cases_excel but returns bytes instead of saving to file.

        Args:
            test_cases: List of TestCase objects to export.
            chapter_name: Name of the chapter for the title.
            title: Override title (if empty, uses chapter_name).

        Returns:
            Excel file content as bytes.
        """
        from io import BytesIO

        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        except ImportError:
            raise ImportError("openpyxl is required for Excel export. Install with: pip install openpyxl")

        t_start = time.time()

        # Test type display names and order
        test_type_display = {
            "functional": "בדיקות פונקציונליות",
            "permissions": "בדיקות משתמשים והרשאות",
            "ui": "בדיקות  UI",
            "accessibility": "בדיקות נגישות",
            "load": "בדיקות עומסים",
            "e2e": "בדיקות EndToEnd"
        }
        test_type_order = ["functional", "permissions", "ui", "accessibility", "load", "e2e"]

        # Group test cases by test_type
        grouped: Dict[str, List[TestCase]] = {}
        for tc in test_cases:
            test_type = "functional"
            if hasattr(tc, 'metadata') and isinstance(tc.metadata, dict):
                test_type = tc.metadata.get('test_type', 'functional')
            logger.debug(f"📋 [GROUP] Test case '{tc.title[:40]}' -> test_type='{test_type}'")
            if test_type not in grouped:
                grouped[test_type] = []
            grouped[test_type].append(tc)
        logger.info(f"📊 [EXPORT EXCEL BYTES] Grouped {len(test_cases)} test cases into {len(grouped)} groups")
        for type_key, type_cases in grouped.items():
            logger.info(f"  📂 {type_key}: {len(type_cases)} test cases")

        # Create workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "תסריטי בדיקות"
        ws.sheet_view.rightToLeft = True

        # Styles
        title_font = Font(name='Arial', size=14, bold=True)
        header_font = Font(name='Arial', size=10, bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        group_font = Font(name='Arial', size=10, bold=True)
        group_fill = PatternFill(start_color='BDD7EE', end_color='BDD7EE', fill_type='solid')
        cell_font = Font(name='Arial', size=10)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # Row 1: Title (merged)
        sheet_title = title or (f"תסריטי בדיקות למסך {chapter_name}" if chapter_name else "תסריטי בדיקות")
        ws.merge_cells('A1:G1')
        ws['A1'] = sheet_title
        ws['A1'].font = title_font
        ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

        # Row 3: Headers
        headers = ['#', 'שם הבדיקה', 'הסבר על הבדיקה', 'תנאי קדם (Pre-conditions)', 'שלבי בדיקה', 'תוצאה צפויה', 'עבר\\נכשל']
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=3, column=col_idx)
            cell.value = header
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.border = thin_border

        # Column widths
        col_widths = {'A': 5, 'B': 25, 'C': 30, 'D': 35, 'E': 35, 'F': 35, 'G': 12}
        for col_letter, width in col_widths.items():
            ws.column_dimensions[col_letter].width = width

        # Write grouped test cases
        current_row = 4
        test_number = 1

        for type_key in test_type_order:
            if type_key not in grouped:
                continue

            type_cases = grouped[type_key]
            display_name = test_type_display.get(type_key, type_key)

            # Group header row
            ws.merge_cells(f'A{current_row}:G{current_row}')
            cell = ws.cell(row=current_row, column=1)
            cell.value = display_name
            cell.font = group_font
            cell.fill = group_fill
            cell.alignment = Alignment(horizontal='right', vertical='center')
            cell.border = thin_border
            for col_idx in range(2, 8):
                c = ws.cell(row=current_row, column=col_idx)
                c.fill = group_fill
                c.border = thin_border
            current_row += 1

            for tc in type_cases:
                preconditions_str = "\n".join(tc.preconditions) if tc.preconditions else ""
                description = tc.description if hasattr(tc, 'description') and tc.description else ""
                steps = tc.test_steps if tc.test_steps else []

                if not steps:
                    row_data = [test_number, tc.title, description, preconditions_str, "", "", ""]
                    for col_idx, value in enumerate(row_data, 1):
                        cell = ws.cell(row=current_row, column=col_idx)
                        cell.value = value
                        cell.font = cell_font
                        cell.alignment = Alignment(vertical='top', wrap_text=True)
                        cell.border = thin_border
                    current_row += 1
                else:
                    first_step = steps[0]
                    row_data = [
                        test_number,
                        tc.title,
                        description,
                        preconditions_str,
                        first_step.action,
                        first_step.expected_result if hasattr(first_step, 'expected_result') else "",
                        ""
                    ]
                    for col_idx, value in enumerate(row_data, 1):
                        cell = ws.cell(row=current_row, column=col_idx)
                        cell.value = value
                        cell.font = cell_font
                        cell.alignment = Alignment(vertical='top', wrap_text=True)
                        cell.border = thin_border
                    current_row += 1

                    for step in steps[1:]:
                        for col_idx in range(1, 8):
                            cell = ws.cell(row=current_row, column=col_idx)
                            cell.border = thin_border
                            cell.font = cell_font
                            cell.alignment = Alignment(vertical='top', wrap_text=True)
                            if col_idx == 5:
                                cell.value = step.action
                            elif col_idx == 6:
                                cell.value = step.expected_result if hasattr(step, 'expected_result') else ""
                            else:
                                cell.value = ""
                        current_row += 1

                test_number += 1

        # Handle remaining types
        remaining_types = [k for k in grouped.keys() if k not in test_type_order]
        for type_key in remaining_types:
            type_cases = grouped[type_key]
            display_name = test_type_display.get(type_key, type_key)

            ws.merge_cells(f'A{current_row}:G{current_row}')
            cell = ws.cell(row=current_row, column=1)
            cell.value = display_name
            cell.font = group_font
            cell.fill = group_fill
            cell.alignment = Alignment(horizontal='right', vertical='center')
            cell.border = thin_border
            for col_idx in range(2, 8):
                c = ws.cell(row=current_row, column=col_idx)
                c.fill = group_fill
                c.border = thin_border
            current_row += 1

            for tc in type_cases:
                preconditions_str = "\n".join(tc.preconditions) if tc.preconditions else ""
                description = tc.description if hasattr(tc, 'description') and tc.description else ""
                steps = tc.test_steps if tc.test_steps else []

                if not steps:
                    row_data = [test_number, tc.title, description, preconditions_str, "", "", ""]
                    for col_idx, value in enumerate(row_data, 1):
                        cell = ws.cell(row=current_row, column=col_idx)
                        cell.value = value
                        cell.font = cell_font
                        cell.alignment = Alignment(vertical='top', wrap_text=True)
                        cell.border = thin_border
                    current_row += 1
                else:
                    first_step = steps[0]
                    row_data = [
                        test_number, tc.title, description, preconditions_str,
                        first_step.action,
                        first_step.expected_result if hasattr(first_step, 'expected_result') else "",
                        ""
                    ]
                    for col_idx, value in enumerate(row_data, 1):
                        cell = ws.cell(row=current_row, column=col_idx)
                        cell.value = value
                        cell.font = cell_font
                        cell.alignment = Alignment(vertical='top', wrap_text=True)
                        cell.border = thin_border
                    current_row += 1

                    for step in steps[1:]:
                        for col_idx in range(1, 8):
                            cell = ws.cell(row=current_row, column=col_idx)
                            cell.border = thin_border
                            cell.font = cell_font
                            cell.alignment = Alignment(vertical='top', wrap_text=True)
                            if col_idx == 5:
                                cell.value = step.action
                            elif col_idx == 6:
                                cell.value = step.expected_result if hasattr(step, 'expected_result') else ""
                            else:
                                cell.value = ""
                        current_row += 1

                test_number += 1

        # Save to BytesIO and return bytes
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        t_end = time.time()
        logger.info(f"⏱️ [EXPORT EXCEL BYTES] Total: {t_end - t_start:.3f}s - {len(test_cases)} test cases")
        return buffer.getvalue()
